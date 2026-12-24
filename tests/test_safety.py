import unittest
from dataclasses import dataclass, field

from qcy_h3s.safety import (
    WriteGuard, ReadOnlyError, ConfirmationRequired, classify_packet,
    confirm_token,
)
from qcy_h3s.rcsp import OpCode, Packet


class TestClassify(unittest.TestCase):
    def test_read_custom(self):
        self.assertEqual(classify_packet(Packet(op_code=OpCode.CUSTOM, params=b"\xfe\x01\x17")), ("read", None))
        self.assertEqual(classify_packet(Packet(op_code=OpCode.GET_ADV_INFO, params=b"\x00\x00\x00\x01")), ("read", None))

    def test_write_and_destructive(self):
        self.assertEqual(classify_packet(Packet(op_code=OpCode.CUSTOM, params=b"\x22\x01\x00")), ("write", None))
        self.assertEqual(classify_packet(Packet(op_code=OpCode.CUSTOM, params=b"\x23\x01\x01")), ("destructive", "set_ldac"))
        self.assertEqual(classify_packet(Packet(op_code=OpCode.CUSTOM, params=b"\x24\x01\x01")), ("destructive", "set_multipoint"))
        self.assertEqual(classify_packet(Packet(op_code=OpCode.CUSTOM, params=b"\x03\x00")), ("destructive", "factory_reset"))

    def test_confirm_token(self):
        self.assertEqual(confirm_token("set_ldac"), "SET_LDAC")


class TestWriteGuard(unittest.IsolatedAsyncioTestCase):
    async def test_read_only_blocks_writes_but_not_reads(self):
        g = WriteGuard(read_only=True, min_write_interval=0)
        kind, _ = await g.before_send(Packet(op_code=OpCode.CUSTOM, params=b"\xfe\x01\x17"))
        self.assertEqual(kind, "read")
        with self.assertRaises(ReadOnlyError):
            await g.before_send(Packet(op_code=OpCode.CUSTOM, params=b"\x22\x01\x00"))

    async def test_pacing_interval(self):
        now = [1000.0]
        sleeps = []
        g = WriteGuard(min_write_interval=1.5, clock=lambda: now[0])
        import qcy_h3s.safety as safety_mod
        orig_sleep = safety_mod.asyncio.sleep
        async def fake_sleep(delay):
            sleeps.append(delay)
            now[0] += delay
        safety_mod.asyncio.sleep = fake_sleep
        try:
            w = Packet(op_code=OpCode.CUSTOM, params=b"\x22\x01\x00")
            await g.before_send(w)
            now[0] += 0.2
            await g.before_send(w)
            self.assertEqual(len(sleeps), 1)
            self.assertAlmostEqual(sleeps[0], 1.3, places=3)
        finally:
            safety_mod.asyncio.sleep = orig_sleep

    async def test_destructive_cooldown(self):
        now = [2000.0]
        sleeps = []
        g = WriteGuard(min_write_interval=0, clock=lambda: now[0],
                       cooldowns={"set_ldac": 12.0})
        import qcy_h3s.safety as safety_mod
        orig_sleep = safety_mod.asyncio.sleep
        async def fake_sleep(delay):
            sleeps.append(delay)
            now[0] += delay
        safety_mod.asyncio.sleep = fake_sleep
        try:
            ldac = Packet(op_code=OpCode.CUSTOM, params=b"\x23\x01\x01")
            await g.before_send(ldac)
            g.after_send(ldac)
            await g.before_send(Packet(op_code=OpCode.CUSTOM, params=b"\x22\x01\x00"))
            self.assertEqual(len(sleeps), 1)
            self.assertAlmostEqual(sleeps[0], 12.0, places=3)
        finally:
            safety_mod.asyncio.sleep = orig_sleep

    async def test_require_confirm(self):
        g = WriteGuard()
        ldac = Packet(op_code=OpCode.CUSTOM, params=b"\x23\x01\x00")
        with self.assertRaises(ConfirmationRequired):
            g.require_confirm(ldac, None)
        with self.assertRaises(ConfirmationRequired):
            g.require_confirm(ldac, "wrong")
        g.require_confirm(ldac, "set_ldac")
        g.require_confirm(Packet(op_code=OpCode.CUSTOM, params=b"\x17\x03\x02\x00\x00"), None)


if __name__ == "__main__":
    unittest.main()