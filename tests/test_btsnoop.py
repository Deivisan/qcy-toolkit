import importlib.util
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "qcy_btsnoop_analyze", ROOT / "tools" / "android" / "qcy-btsnoop-analyze.py"
)
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)

from qcy_h3s.rcsp import Packet  # noqa: E402


def btsnoop_record(payload: bytes, ts_us: int = 1_700_000_000_000_000) -> bytes:
    hdr = struct.pack(">IIIIQ", len(payload), len(payload), 0, 0, ts_us)
    return hdr + payload


def btsnoop(packets: list[bytes]) -> bytes:
    head = b"btsnoop\x00" + struct.pack(">II", 1, 1001)
    return head + b"".join(btsnoop_record(p) for p in packets)


def hci_event(ev: int, body: bytes) -> bytes:
    return bytes([0x04, ev, len(body)]) + body


def hci_acl(att_bytes: bytes, handle: int = 0x0005, pb: int = 0x2) -> bytes:
    l2cap = struct.pack("<HH", len(att_bytes), 0x0004) + att_bytes  # len, CID=ATT
    acl = struct.pack("<HH", handle | (pb << 12), len(l2cap)) + l2cap
    return b"\x02" + acl


class TestBtsnoop(unittest.TestCase):
    def test_parse_ad(self):
        name = b"QCY H3S"
        ad = (
            bytes([2, 0x01, 0x06])
            + bytes([1 + len(name), 0x09]) + name
            + bytes([3, 0x03, 0x02, 0xA0])  # UUID16 0xA002 little
            + bytes([5, 0xFF, 0x54, 0x36, 0xAA, 0xBB])  # manufacturer 0x3654
        )
        out = MOD.parse_ad(ad)
        self.assertIn("QCY H3S", out["names"])
        self.assertIn("0xA002", out["uuids16"])
        self.assertEqual(out["mfr"][0]["company"], 0x3654)
        self.assertEqual(out["mfr"][0]["data"], "aabb")

    def test_analyze_adv_conn_att_rcsp(self):
        addr = bytes([0x66, 0x55, 0x44, 0x33, 0x22, 0x11])  # placeholder little-endian
        name = b"QCY H3S"
        ad = bytes([2, 1, 6]) + bytes([1 + len(name), 9]) + name
        adv_report = bytes([0, 1]) + addr + bytes([len(ad)]) + ad + bytes([0xB0])
        le_adv = hci_event(0x3E, bytes([0x02, 1]) + adv_report)

        conn = bytes([0x00]) + struct.pack("<H", 0x0040) + bytes([0x01, 0x01]) + addr + bytes([0x06, 0, 0, 0, 0x48, 0x00, 0x00, 0x00])
        le_conn = hci_event(0x3E, bytes([0x01]) + conn)

        # RCSP CUSTOM ANC command (op 0xFF, payload [0x17, 0x00, 0x01])
        fr = Packet(op_code=0xFF, type=1, has_response=1, sn=1, params=bytes([0x17, 0x00, 0x01])).encode()
        att_write_cmd = bytes([0x52]) + struct.pack("<H", 0x0010) + fr
        pkt_write = hci_acl(att_write_cmd, handle=0x0040)

        # RCSP response notification (type=0 response, status 0)
        fr_rsp = Packet(op_code=0xFF, type=0, has_response=0, status=0, sn=1, params=bytes([0x17, 0x00, 0x01])).encode()
        att_notify = bytes([0x1B]) + struct.pack("<H", 0x0012) + fr_rsp
        pkt_notify = hci_acl(att_notify, handle=0x0040, pb=0x1)

        # raw non-RCSP (possible auth)
        raw = bytes([0x00]) + bytes(range(16))
        att_write_req = bytes([0x12]) + struct.pack("<H", 0x0010) + raw
        pkt_raw = hci_acl(att_write_req, handle=0x0040)

        data = btsnoop([le_adv, le_conn, pkt_write, pkt_notify, pkt_raw])
        res = MOD.analyze(data, show_discovery=True)

        self.assertEqual(len(res["le_adv"]), 1)
        self.assertEqual(res["le_adv"][0]["addr"], "11:22:33:44:55:66")
        self.assertIn("QCY H3S", res["le_adv"][0]["ad"]["names"])
        self.assertEqual(len(res["le_conn"]), 1)
        self.assertEqual(res["le_conn"][0]["addr"], "11:22:33:44:55:66")

        rcsps = res["rcsp"]
        self.assertGreaterEqual(len(rcsps), 2)
        names = [r["frame"].op_name for r in rcsps]
        self.assertTrue(all(n == "CUSTOM/ANC" for n in names))
        self.assertEqual(rcsps[0]["frame"].custom_sub, 0x17)
        self.assertEqual(rcsps[0]["frame"].payload, bytes([0x17, 0x00, 0x01]))
        # response tem status capturado
        self.assertIsNotNone(rcsps[1]["frame"].status)
        self.assertEqual(rcsps[1]["frame"].status, 0)

        # bytes crus de auth
        self.assertTrue(any(r["hex"].startswith("00") for r in res["raw"]))

    def test_empty_or_bad_file(self):
        with self.assertRaises(ValueError):
            list(MOD.iter_btsnoop(b"not-a-btsnoop-file"))
        self.assertEqual(MOD.analyze(btsnoop([]))["counts"]["packets"], 0)


if __name__ == "__main__":
    unittest.main()