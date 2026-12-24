import unittest

from qcy_h3s.rcsp import HEADER, FOOTER, Packet, OpCode, TYPE_RESPONSE, parse_tlv
from qcy_h3s.device import H3SDevice, ANCMode
from qcy_h3s.safety import WriteGuard, ReadOnlyError


class FakeCharacteristic:
    max_write_without_response_size = 20


class FakeServices:
    def get_characteristic(self, _uuid):
        return FakeCharacteristic()


class FakeClient:
    is_connected = True
    services = FakeServices()

    def __init__(self):
        self.fragments = []

    async def write_gatt_char(self, _uuid, data, response=False):
        assert response is False
        self.fragments.append(bytes(data))


def make_device():
    d = H3SDevice("00:00:00:00:00:00", guard=WriteGuard(min_write_interval=0))
    d._client = FakeClient()
    return d


class RcspTests(unittest.TestCase):
    def test_encode_decode_roundtrip(self):
        p = Packet(op_code=OpCode.CUSTOM, params=b"\x17\x03\x02\x00\x00")
        data = p.encode()
        self.assertTrue(data.startswith(HEADER))
        self.assertEqual(data[-1], FOOTER)
        q = Packet.decode(data)
        self.assertEqual(q.op_code, OpCode.CUSTOM)
        self.assertEqual(q.params, b"\x17\x03\x02\x00\x00")

    def test_decode_rejects_empty_response_body(self):
        # frame com param_len=1 e type=response: só status, falta sn
        bad = HEADER + bytes([0x00, 0xFF, 0x00, 0x01, 0x00]) + bytes([FOOTER])
        self.assertIsNone(Packet.decode(bad))

    def test_decode_response(self):
        p = Packet(op_code=OpCode.CUSTOM, type=TYPE_RESPONSE, status=0, sn=7,
                   params=b"\x1d\x02\x04\x08")
        q = Packet.decode(p.encode())
        self.assertEqual(q.type, TYPE_RESPONSE)
        self.assertEqual(q.status, 0)
        self.assertEqual(q.sn, 7)
        self.assertEqual(q.params, b"\x1d\x02\x04\x08")

    def test_parse_tlv_partial(self):
        # L=2 T=1 V=0xAA completo; depois lixo incompleto -> para sem devolver lixo
        self.assertEqual(parse_tlv(bytes([2, 1, 0xAA, 5, 2])), [(1, b"\xaa")])


class DevicePayloadTests(unittest.IsolatedAsyncioTestCase):
    async def test_fragmentation(self):
        d = make_device()
        pkt = Packet(op_code=OpCode.CUSTOM, has_response=0, params=bytes(range(73)))
        res = await d.send(pkt)
        self.assertIsNone(res)
        self.assertGreater(len(d._client.fragments), 1)
        self.assertTrue(all(len(part) <= 20 for part in d._client.fragments))
        self.assertEqual(b"".join(d._client.fragments), pkt.encode())

    async def test_set_anc_mode_uses_validated_table(self):
        d = make_device()
        # sem response esperada -> has_response True vai dar timeout de 2s; use has_response False via patch
        sent = []
        async def fake_send(pkt, timeout=2.0):
            sent.append(pkt)
        d.send = fake_send
        await d.set_anc_mode(1)
        self.assertEqual(sent[-1].params, ANCMode.ALL[1])
        self.assertEqual(sent[-1].params, ANCMode.TRANSPARENCY)
        with self.assertRaises(ValueError):
            await d.set_anc_mode(99)

    async def test_tone_volume_two_byte_payload(self):
        d = make_device()
        sent = []
        async def fake_send(pkt, timeout=2.0):
            sent.append(pkt)
        d.send = fake_send
        await d.set_tone_volume(4)
        self.assertEqual(sent[-1].params, bytes([0x1D, 0x02, 4, 0x00]))

    async def test_sync_time_december_is_12(self):
        d = make_device()
        sent = []
        async def fake_send(pkt, timeout=2.0):
            sent.append(pkt)
        d.send = fake_send
        await d.sync_time(26, 12, 24, 13, 0, 0, 4)
        self.assertEqual(sent[-1].params[3], 12)

    async def test_eq_missing_bands_returns_none(self):
        d = make_device()
        async def fake_send(_pkt, timeout=2.0):
            # resposta com só 2 bandas válidas
            payload = bytearray(b"\x22\x00")
            body = bytearray()
            body += bytes([0, 70, 254])
            for freq in (0x0037, 0x00DC):
                body += freq.to_bytes(2, "little") + (0).to_bytes(2, "little", signed=True)
                body += (100).to_bytes(2, "little") + bytes([2])
            payload[1] = len(body)
            payload += body
            return Packet(op_code=OpCode.CUSTOM, type=TYPE_RESPONSE, status=0, sn=1, params=bytes(payload))
        d.send = fake_send
        self.assertIsNone(await d.get_eq())

    async def test_read_only_device_does_not_write(self):
        d = H3SDevice("00:00:00:00:00:00", guard=WriteGuard(read_only=True))
        d._client = FakeClient()
        with self.assertRaises(ReadOnlyError):
            await d.set_volume(50, 50)
        self.assertEqual(d._client.fragments, [])

    async def test_pending_correlation_requires_response_and_op(self):
        d = make_device()
        loop_import = __import__("asyncio")
        fut = loop_import.get_running_loop().create_future()
        d._pending[5] = (OpCode.CUSTOM, fut)
        # comando (type=1) com mesmo sn NÃO resolve
        cmd_pkt = Packet(op_code=OpCode.CUSTOM, type=1, sn=5, params=b"\x17\x03\x02\x00\x00")
        d._handle_notify(None, bytearray(cmd_pkt.encode()))
        self.assertFalse(fut.done())
        # resposta com op diferente NÃO resolve
        resp_wrong = Packet(op_code=OpCode.GET_ADV_INFO, type=TYPE_RESPONSE, sn=5, params=b"\x01")
        d._handle_notify(None, bytearray(resp_wrong.encode()))
        self.assertFalse(fut.done())
        # resposta com mesmo op resolve
        resp_ok = Packet(op_code=OpCode.CUSTOM, type=TYPE_RESPONSE, status=0, sn=5, params=b"\x17\x03\x02\x00\x00")
        d._handle_notify(None, bytearray(resp_ok.encode()))
        self.assertTrue(fut.done())


if __name__ == "__main__":
    unittest.main()