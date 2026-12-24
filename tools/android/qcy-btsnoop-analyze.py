#!/usr/bin/env python3
"""Analisa um btsnoop_hci.log do Android (captura HCI) do QCY H3S — offline, so leitura.

Nao fala com o fone: so le o arquivo de captura. Extrai:
  - eventos LE (advertising reports: nome/endereco/UUIDs/manufacturer data; conexao LE);
  - ATT (GATT): discovery, reads, writes, notifications;
  - frames RCSP (FE DC BA ... EF) achados em writes/notifications/reads;
  - bytes crus (ex.: possivel handshake de auth RcspAuth 0x00/0x01/0x02).

Uso:
    python3 tools/android/qcy-btsnoop-analyze.py btsnoop_hci.log
    python3 tools/android/qcy-btsnoop-analyze.py btsnoop_hci.log --show-discovery --max 200
    python3 tools/android/qcy-btsnoop-analyze.py btsnoop_hci.log --json
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

BTSNOOP_MAGIC = b"btsnoop\x00"
EPOCH_OFFSET_US = 62135596800000000  # 0001-01-01 -> 1970-01-01

ATT_NAMES = {
    0x01: "ERROR_RSP", 0x02: "MTU_REQ", 0x03: "MTU_RSP",
    0x04: "FIND_INFO_REQ", 0x05: "FIND_INFO_RSP", 0x06: "FIND_BY_TYPE_VALUE_REQ",
    0x07: "FIND_BY_TYPE_VALUE_RSP", 0x08: "READ_BY_TYPE_REQ", 0x09: "READ_BY_TYPE_RSP",
    0x0A: "READ_REQ", 0x0B: "READ_RSP", 0x0C: "READ_BLOB_REQ", 0x0D: "READ_BLOB_RSP",
    0x0E: "READ_MULTIPLE_REQ", 0x0F: "READ_MULTIPLE_RSP",
    0x10: "READ_BY_GROUP_TYPE_REQ", 0x11: "READ_BY_GROUP_TYPE_RSP",
    0x12: "WRITE_REQ", 0x13: "WRITE_RSP", 0x16: "PREPARE_WRITE_REQ",
    0x17: "PREPARE_WRITE_RSP", 0x18: "EXECUTE_WRITE_REQ", 0x19: "EXECUTE_WRITE_RSP",
    0x1B: "NOTIFY", 0x1D: "INDICATE", 0x1E: "CONFIRM",
    0x1F: "READ_MULTIPLE_VARIABLE_REQ", 0x20: "READ_MULTIPLE_VARIABLE_RSP",
    0x21: "WRITE_MULTIPLE_REQ", 0x52: "WRITE_CMD", 0xD2: "SIGNED_WRITE_CMD",
}
DISCOVERY_OPS = {0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x10, 0x11, 0x1F, 0x20, 0x21}
DATA_OPS = {0x0A, 0x0B, 0x0C, 0x0D, 0x12, 0x1B, 0x1D, 0x52, 0xD2}

RCSP_HEADER = bytes([0xFE, 0xDC, 0xBA])
RCSP_FOOTER = 0xEF
OPC_NAMES = {
    1: "DATA(xm)", 3: "GET_TARGET_INFO", 4: "START_SPEECH", 5: "STOP_SPEECH",
    6: "DISCONNECT_CLASSIC_BT", 7: "GET_SYS_INFO", 8: "SET_SYS_INFO",
    9: "UPDATE_SYS_INFO", 10: "PHONE_CALL_REQUEST", 11: "NOTIFY_COMMUNICATION_WAY",
    14: "FUNCTION", 38: "BATCH", 192: "SET_ADV_INFO", 193: "GET_ADV_INFO",
    194: "NOTIFY_ADV_INFO", 209: "SETTINGS_MTU", 212: "GET_DEV_MD5",
    225: "OTA_GET_FILE_FLAG_OFFSET", 226: "OTA_INQUIRE_CAN_UPDATE",
    227: "OTA_ENTER_UPDATE_MODE", 228: "OTA_EXIT_UPDATE_MODE",
    229: "OTA_SEND_BLOCK", 230: "OTA_GET_REFRESH_STATUS", 231: "REBOOT_DEVICE",
    232: "OTA_NOTIFY_CONTENT_SIZE", 255: "CUSTOM",
}
CUSTOM_NAMES = {
    0x17: "ANC", 0x22: "EQ", 0x23: "LDAC", 0x24: "MULTIPOINT", 0x2D: "SPATIAL",
    0x2E: "MUSIC_MODE", 0x2F: "BATTERY", 0x30: "VERSION", 0x08: "VOLUME",
    0x04: "MUSIC", 0x2B: "KEY_SETTINGS_ALT",
}


def fmt_addr(b: bytes) -> str:
    return ":".join(f"{x:02X}" for x in reversed(b[:6]))


def fmt_uuid16(b: bytes) -> str:
    return f"0x{int.from_bytes(b, 'little'):04X}"


def parse_ad(data: bytes) -> dict:
    """Decodifica AD structures de um advertising report (parcial, o que importa)."""
    out = {"names": [], "uuids16": [], "uuids128": [], "mfr": [], "service_data": [], "flags": None}
    i = 0
    while i + 1 < len(data):
        ln = data[i]
        if ln == 0:
            break
        typ = data[i + 1]
        val = data[i + 2:i + 1 + ln]
        i += 1 + ln
        if typ in (0x08, 0x09):  # short/complete local name
            out["names"].append(val.decode("utf-8", "replace"))
        elif typ in (0x02, 0x03):
            out["uuids16"] += [fmt_uuid16(val[j:j + 2]) for j in range(0, len(val) - 1, 2)]
        elif typ in (0x06, 0x07):
            for j in range(0, len(val) - 15, 16):
                out["uuids128"].append(val[j:j + 16].hex())
        elif typ == 0xFF and len(val) >= 2:
            out["mfr"].append({"company": int.from_bytes(val[:2], "little"), "data": val[2:].hex()})
        elif typ == 0x16 and len(val) >= 2:
            out["service_data"].append({"uuid16": fmt_uuid16(val[:2]), "data": val[2:].hex()})
        elif typ == 0x01 and val:
            out["flags"] = val[0]
    return out


@dataclass
class FrameInfo:
    flag: int
    op: int
    op_name: str
    sn: int
    status: int | None
    payload: bytes
    custom_sub: int | None
    raw: bytes


def decode_rcsp_frames(data: bytes) -> list[FrameInfo]:
    frames: list[FrameInfo] = []
    i = 0
    while True:
        idx = data.find(RCSP_HEADER, i)
        if idx < 0:
            break
        d = data[idx:]
        if len(d) < 8:
            break
        flag = d[3]
        op = d[4]
        plen = (d[5] << 8) | d[6]
        total = 7 + plen + 1
        if len(d) < total or d[total - 1] != RCSP_FOOTER:
            i = idx + 1
            continue
        ptype = (flag >> 7) & 1
        j = 7
        status = None
        if ptype == 0:
            status = d[j]
            j += 1
        if j >= total - 1:
            i = idx + 1
            continue
        sn = d[j]
        j += 1
        if op == 1:
            j += 1  # xmOp
        payload = bytes(d[j:total - 1])
        name = OPC_NAMES.get(op, f"OP_0x{op:02X}")
        sub = None
        if op == 255 and payload:
            sub = payload[0]
            cname = CUSTOM_NAMES.get(sub)
            name = f"CUSTOM/{cname or f'0x{sub:02X}'}"
        frames.append(FrameInfo(flag, op, name, sn, status, payload, sub, bytes(d[:total])))
        i = idx + total
    return frames


@dataclass
class AttItem:
    dir: str
    op: int
    name: str
    handle: int | None
    value: bytes
    frames: list[FrameInfo] = field(default_factory=list)


def parse_att(op: int, payload: bytes, direction: str) -> AttItem:
    name = ATT_NAMES.get(op, f"OP_0x{op:02X}")
    handle = None
    value = b""
    if op in (0x12, 0x52, 0x1B, 0x1D, 0x16):  # write req/cmd, notify, indicate, prepare
        if len(payload) >= 2:
            handle = int.from_bytes(payload[:2], "little")
            value = payload[2:]
    elif op in (0x0A, 0x0C):  # read req
        if len(payload) >= 2:
            handle = int.from_bytes(payload[:2], "little")
    elif op in (0x0B, 0x0D, 0x1E):  # read rsp / blob rsp / confirm
        value = payload
    elif op in (0x09, 0x11, 0x05):  # read by type/group rsp, find info rsp
        value = payload
    return AttItem(direction, op, name, handle, value, decode_rcsp_frames(value))


@dataclass
class EventInfo:
    kind: str
    data: dict
    time: str = ""


def parse_hci_packet(h4_type: int, pkt: bytes, ts: str) -> list[EventInfo]:
    out: list[EventInfo] = []
    if h4_type == 0x02 and len(pkt) >= 4:  # ACL
        handle_flags = int.from_bytes(pkt[0:2], "little")
        dlen = int.from_bytes(pkt[2:4], "little")
        l2 = pkt[4:4 + dlen]
        if len(l2) >= 4:
            cid = int.from_bytes(l2[2:4], "little")
            if cid == 0x0004 and len(l2) >= 5:
                op = l2[4]
                att = parse_att(op, l2[5:], "C->D" if (handle_flags & 0x3000) == 0x2000 else "?")
                out.append(EventInfo("ATT", {"att": att, "handle": handle_flags & 0x0FFF}, ts))
    elif h4_type == 0x04 and len(pkt) >= 2:  # HCI Event
        ev = pkt[0]
        plen = pkt[1]
        body = pkt[2:2 + plen]
        if ev == 0x3E and len(body) >= 2:  # LE Meta
            sub = body[0]
            d = body[1:]
            if sub == 0x02:  # LE Advertising Report
                num = d[0] if d else 0
                k = 1
                for _ in range(num):
                    if k + 9 > len(d):
                        break
                    et = d[k]
                    at = d[k + 1]
                    addr = fmt_addr(d[k + 2:k + 8])
                    dlen = d[k + 8]
                    adata = d[k + 9:k + 9 + dlen]
                    rssi = d[k + 9 + dlen] if k + 9 + dlen < len(d) else None
                    k += 9 + dlen + (1 if rssi is not None else 0)
                    out.append(EventInfo("LE_ADV", {"evt_type": et, "addr_type": at, "addr": addr,
                                                    "rssi": None if rssi is None else rssi - 256 if rssi > 127 else rssi,
                                                    "ad": parse_ad(adata), "raw": adata.hex()}, ts))
            elif sub == 0x01 and len(d) >= 18:  # LE Connection Complete
                status = d[0]
                handle = int.from_bytes(d[1:3], "little")
                role = d[3]
                at = d[4]
                addr = fmt_addr(d[5:11])
                out.append(EventInfo("LE_CONN", {"status": status, "handle": handle, "role": role,
                                                  "addr_type": at, "addr": addr}, ts))
            elif sub == 0x0A and len(d) >= 18:  # LE Enhanced Connection Complete
                status = d[0]
                at = d[5]
                addr = fmt_addr(d[6:12])
                out.append(EventInfo("LE_CONN", {"status": status, "addr_type": at, "addr": addr,
                                                  "enhanced": True}, ts))
    return out


def iter_btsnoop(data: bytes):
    """Gera (timestamp_us, h4_type, payload) dos pacotes HCI."""
    if not data.startswith(BTSNOOP_MAGIC):
        raise ValueError("nao e btsnoop (magic ausente)")
    if len(data) < 16:
        return
    version, datalink = struct.unpack(">II", data[8:16])
    off = 16
    while off + 24 <= len(data):
        orig_len, incl_len, flags, drops, ts = struct.unpack(">IIIIQ", data[off:off + 24])
        off += 24
        pkt = data[off:off + incl_len]
        off += incl_len
        if not pkt:
            break
        if datalink in (1001, 1002) and pkt[0] in (0x01, 0x02, 0x04, 0x05):
            yield ts, pkt[0], pkt[1:]
        else:
            yield ts, 0, pkt


def iter_records(data: bytes):
    """Gera (ts_us, raw_pkt) para uso em testes/fuzzing."""
    for ts, h4, pkt in iter_btsnoop(data):
        yield ts, h4, pkt


def fmt_time(ts_us: int) -> str:
    try:
        sec = (ts_us - EPOCH_OFFSET_US) / 1_000_000
        if sec < 0:
            return str(ts_us)
        return datetime.fromtimestamp(sec, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    except Exception:
        return str(ts_us)


def analyze(data: bytes, show_discovery: bool = False, max_items: int = 0):
    """Retorna dicionario com tudo que o parser entendeu (testavel sem CLI)."""
    res = {
        "le_adv": [], "le_conn": [], "att": [], "rcsp": [], "raw": [],
        "counts": {"packets": 0, "att": 0, "rcsp": 0},
    }
    seen_adv = set()
    for ts, h4, pkt in iter_btsnoop(data):
        res["counts"]["packets"] += 1
        ts_s = fmt_time(ts)
        for ev in parse_hci_packet(h4, pkt, ts_s):
            if ev.kind == "LE_ADV":
                key = (ev.data["addr"], ev.data["raw"])
                if key in seen_adv:
                    continue
                seen_adv.add(key)
                res["le_adv"].append(ev.data)
            elif ev.kind == "LE_CONN":
                res["le_conn"].append(ev.data)
            elif ev.kind == "ATT":
                att: AttItem = ev.data["att"]
                res["counts"]["att"] += 1
                if att.op in DISCOVERY_OPS and not show_discovery:
                    continue
                if max_items and len(res["att"]) >= max_items:
                    continue
                res["att"].append(att)
                if att.frames:
                    for f in att.frames:
                        res["counts"]["rcsp"] += 1
                        res["rcsp"].append({"dir": att.dir, "op": att.name, "handle": att.handle,
                                            "time": ts_s, "frame": f})
                elif att.value and att.op not in DISCOVERY_OPS:
                    # bytes crus (auth/outros) em writes/notifications
                    if att.op in (0x12, 0x52, 0x1B, 0x1D):
                        res["raw"].append({"dir": att.dir, "op": att.name, "handle": att.handle,
                                           "time": ts_s, "hex": att.value.hex()})
    return res


def dump_report(res: dict, out=sys.stdout) -> None:
    def p(*a):
        print(*a, file=out)
    p(f"# pacotes HCI: {res['counts']['packets']}  ATT: {res['counts']['att']}  RCSP: {res['counts']['rcsp']}")
    if res["le_adv"]:
        p("\n== LE Advertising reports ==")
        for a in res["le_adv"]:
            ad = a["ad"]
            names = ",".join(ad["names"]) or "-"
            p(f"  {a['addr']} type={a['addr_type']} rssi={a['rssi']} name={names}")
            if ad["uuids16"]:
                p(f"    uuids16: {', '.join(ad['uuids16'])}")
            if ad["uuids128"]:
                p(f"    uuids128: {', '.join(ad['uuids128'])}")
            if ad["mfr"]:
                p(f"    manufacturer: {ad['mfr']}")
            if ad["service_data"]:
                p(f"    service_data: {ad['service_data']}")
    if res["le_conn"]:
        p("\n== LE Connection ==")
        for c in res["le_conn"]:
            p(f"  addr={c.get('addr')} type={c.get('addr_type')} status={c.get('status')} {c}")
    p(f"\n== ATT/Traffic ({len(res['att'])} itens) ==")
    for it in res["att"]:
        h = f"h=0x{it.handle:04X}" if it.handle is not None else "h=-"
        p(f"  [{it.dir}] {it.name} {h} len={len(it.value)}")
        if it.value and not it.frames:
            p(f"    data: {it.value.hex()}")
        for f in it.frames:
            st = "-" if f.status is None else str(f.status)
            p(f"    RCSP flag=0x{f.flag:02X} op=0x{f.op:02X} {f.op_name} sn={f.sn} status={st} payload={f.payload.hex()}")
    if res["raw"]:
        p(f"\n== ATT cru (possivel auth/desconhecido) ({len(res['raw'])}) ==")
        for r in res["raw"]:
            p(f"  [{r['dir']}] {r['op']} h=0x{r['handle']:04X} data={r['hex']}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Analisa btsnoop do QCY H3S (read-only, offline)")
    ap.add_argument("file", help="btsnoop_hci.log / bugreport com btsnoop")
    ap.add_argument("--show-discovery", action="store_true", help="mostra ATT discovery/MTU")
    ap.add_argument("--max", type=int, default=0, help="limita itens ATT exibidos (0=todos)")
    ap.add_argument("--json", action="store_true", help="saida JSON (resumo)")
    args = ap.parse_args(argv)
    data = open(args.file, "rb").read()
    res = analyze(data, show_discovery=args.show_discovery, max_items=args.max)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2, default=lambda o: getattr(o, "__dict__", str(o))))
    else:
        dump_report(res)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
