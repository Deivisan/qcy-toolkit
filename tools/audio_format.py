"""Le e troca o formato padrao (sample rate / bits) de um endpoint de audio.

Por que existe: no A2DP do Windows nada e configuravel pela API do driver — mas
o **formato do endpoint** e uma propriedade do MMDevice
(`PKEY_AudioEngine_DeviceFormat`) que aceita escrita pelo servico de audio. E a
mesma coisa que o combo "Formato padrao" em Propriedades do dispositivo.

Serve para testar a hipotese de reamostragem: o encoder AAC do Windows 11 e
fixo, e a suspeita e que ele codifique em 44,1 kHz. Se o endpoint estiver em
48 kHz, todo conteudo sofre uma reamostragem antes do encoder. Trocar o endpoint
para 44,1 kHz (com conteudo 44,1 kHz) elimina essa etapa.

Sem garantia de ganho audivel: e um teste A/B, nao uma melhoria provada.

Uso:
    python tools/audio_format.py                       # mostra o formato atual
    python tools/audio_format.py --rate 44100          # troca (guarda o anterior)
    python tools/audio_format.py --bits 24             # troca profundidade
    python tools/audio_format.py --restore             # volta tudo ao backup
    python tools/audio_format.py --flow capture --rate 16000
    python tools/audio_format.py --list                # inclui endpoints inativos

Por padrao so mexe em endpoints de **render** (saida). Microfone fica intocado
a menos que `--flow capture` seja pedido.

Requer: pycaw, comtypes. Escrita exige o servico de audio no ar (nao exige admin).
"""
import argparse
import json
import os
import struct
import sys
import tempfile
import warnings
from ctypes import (
    POINTER,
    Structure,
    Union,
    addressof,
    byref,
    c_ubyte,
    c_uint32,
    c_ushort,
    c_void_p,
    cast,
    string_at,
)

warnings.filterwarnings("ignore")

from comtypes import GUID  # noqa: E402
from comtypes.automation import VT_BLOB  # noqa: E402
from pycaw.pycaw import AudioUtilities  # noqa: E402
from pycaw.api.mmdeviceapi.depend.structures import (  # noqa: E402
    PROPERTYKEY,
    PROPVARIANT,
)

STGM_READWRITE = 0x00000002
PKEY_AUDIOENGINE_DEVICEFORMAT = ("{f19f064d-082c-4e27-bc73-6882a1bb8e4c}", 0)
BACKUP = os.path.join(tempfile.gettempdir(), "qcy_audio_format_backup.json")


# pycaw's PROPVARIANT union has no blob member; this mirrors its layout.
class _BLOB(Structure):
    _fields_ = [("cbSize", c_uint32), ("pBlobData", c_void_p)]


class _UNION(Union):
    _fields_ = [("blob", _BLOB), ("puuid", GUID)]


class _PV(Structure):
    _fields_ = [
        ("vt", c_ushort),
        ("r1", c_ushort),
        ("r2", c_ushort),
        ("r3", c_ushort),
        ("u", _UNION),
    ]


def _pkey() -> PROPERTYKEY:
    fmtid, pid = PKEY_AUDIOENGINE_DEVICEFORMAT
    key = PROPERTYKEY()
    key.fmtid = GUID(fmtid)
    key.pid = pid
    return key


PKEY = _pkey()


def flow_of(dev) -> str:
    """`0.0.1.` = captura, `0.0.0.` = render (formato do id de endpoint)."""
    return "capture" if "{0.0.1." in dev.id else "render"


def decode(raw: bytes) -> dict:
    tag, ch, rate, byte_rate, align, bits = struct.unpack("<HHIIHH", raw[:16])
    out = {
        "tag": tag,
        "channels": ch,
        "rate": rate,
        "bits": bits,
        "block_align": align,
        "bytes_per_sec": byte_rate,
    }
    if tag == 0xFFFE and len(raw) >= 40:
        valid, mask = struct.unpack("<HI", raw[18:24])
        out["valid_bits"] = valid
        out["channel_mask"] = f"0x{mask:X}"
    return out


def encode(raw: bytes, rate: int | None, bits: int | None) -> bytes:
    out = bytearray(raw)
    _, ch, old_rate, _, old_align, old_bits = struct.unpack("<HHIIHH", raw[:16])
    new_rate = rate or old_rate
    new_bits = bits or old_bits
    align = ch * ((new_bits + 7) // 8)
    struct.pack_into("<I", out, 4, new_rate)
    struct.pack_into("<I", out, 8, new_rate * align)
    struct.pack_into("<H", out, 12, align)
    struct.pack_into("<H", out, 14, new_bits)
    if len(out) >= 20 and struct.unpack("<H", out[:2])[0] == 0xFFFE:
        struct.pack_into("<H", out, 18, new_bits if new_bits <= old_bits else old_bits)
    return bytes(out)


def pick(needle: str, flow: str, only_active: bool = True):
    found = []
    for dev in AudioUtilities.GetAllDevices():
        name = getattr(dev, "FriendlyName", "") or ""
        if needle.lower() not in name.lower():
            continue
        if flow != "both" and flow_of(dev) != flow:
            continue
        if only_active and str(getattr(dev, "state", "")).split(".")[-1] != "Active":
            continue
        found.append(dev)
    return found


def read_format(dev):
    store = dev._dev.OpenPropertyStore(STGM_READWRITE)
    pv = store.GetValue(PKEY)
    if pv.vt != VT_BLOB:
        return None, None, store
    view = _PV.from_address(addressof(pv))
    raw = string_at(view.u.blob.pBlobData, view.u.blob.cbSize)
    return raw, decode(raw), store


def write_format(store, raw: bytes) -> None:
    buf = (c_ubyte * len(raw)).from_buffer_copy(raw)
    pv = _PV()
    pv.vt = VT_BLOB
    pv.u.blob.cbSize = len(raw)
    pv.u.blob.pBlobData = cast(buf, c_void_p)
    store.SetValue(PKEY, cast(byref(pv), POINTER(PROPVARIANT)))
    store.Commit()


def load_backup() -> dict:
    if not os.path.exists(BACKUP):
        return {}
    with open(BACKUP, encoding="utf-8") as fh:
        return json.load(fh)


def save_backup(data: dict) -> None:
    with open(BACKUP, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--endpoint", default="QCY")
    ap.add_argument("--flow", default="render", choices=("render", "capture", "both"))
    ap.add_argument("--rate", type=int)
    ap.add_argument("--bits", type=int, choices=(16, 24, 32))
    ap.add_argument("--restore", action="store_true")
    ap.add_argument("--list", action="store_true", help="inclui endpoints inativos")
    args = ap.parse_args()

    devs = pick(args.endpoint, args.flow, only_active=not args.list)
    if not devs:
        print(f"nenhum endpoint ({args.flow}) com '{args.endpoint}' no nome")
        return 1

    backup = load_backup()
    status = 0

    for dev in devs:
        raw, fmt, store = read_format(dev)
        print(f"[{flow_of(dev)}] {dev.FriendlyName}  {dev.id}")
        if fmt is None:
            print("  sem DeviceFormat legivel")
            continue
        print(
            f"  {fmt['rate']} Hz / {fmt['bits']} bit / {fmt['channels']} ch "
            f"({fmt['bytes_per_sec']} B/s, tag 0x{fmt['tag']:04X})"
        )

        if args.restore:
            saved = backup.get(dev.id)
            if not saved:
                print("  sem backup deste endpoint")
                continue
            write_format(store, bytes.fromhex(saved["blob"]))
            print(f"  restaurado: {saved['rate']} Hz / {saved['bits']} bit")
            continue

        if args.rate is None and args.bits is None:
            continue

        if dev.id not in backup:
            backup[dev.id] = {
                "name": dev.FriendlyName,
                "rate": fmt["rate"],
                "bits": fmt["bits"],
                "blob": raw.hex(),
            }
            save_backup(backup)

        write_format(store, encode(raw, args.rate, args.bits))
        _, depois, _ = read_format(dev)
        print(f"  -> {depois['rate']} Hz / {depois['bits']} bit")
        if (args.rate and depois["rate"] != args.rate) or (
            args.bits and depois["bits"] != args.bits
        ):
            print("  ATENCAO: o driver recusou o valor; ficou o anterior.")
            status = 2

    if (args.restore or args.rate or args.bits) and backup:
        print(f"backup: {BACKUP}")
    return status


if __name__ == "__main__":
    sys.exit(main())
