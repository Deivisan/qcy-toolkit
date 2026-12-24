"""CLI unificada do QCY H3S (Linux e Windows) — RCSP/BLE.

Uso: qcy [--address MAC] [--read-only] [--confirm TOKEN] [--json] COMANDO ...
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import subprocess
import sys

from . import __version__
from .device import ANCMode, EQ_PRESET_NAMES, H3SDevice, scan
from .rcsp import OpCode, Packet
from .safety import WriteGuard, classify_packet, confirm_token

ANC_ALIASES = {
    "off": 0, "anc-off": 0,
    "trans": 1, "transparency": 1,
    "low": 2, "medium": 3, "med": 3, "high": 4, "max": 5, "ultra": 6,
    "adaptive": 7, "ai": 7,
}
MUSIC_ACTIONS = {"play": 1, "pause": 2, "prev": 3, "next": 4}


def _parse_address(args) -> str | None:
    return (args.address or os.environ.get("QCY_H3_BLE_ADDRESS") or "").strip() or None


def _build_guard(args) -> WriteGuard:
    guard = WriteGuard.from_env()
    if args.read_only:
        guard.read_only = True
    return guard


async def _resolve_address(explicit: str | None) -> str:
    if explicit:
        return explicit
    items = await scan(timeout=6.0, only_qcy=True)
    matches = [
        (a, n) for a, n, _rssi in items
        if n and any(m in n.casefold() for m in ("nyc", "h3", "qcy", "kcey"))
    ]
    if len(matches) == 1:
        return matches[0][0]
    if not matches:
        raise RuntimeError(
            "Nenhum QCY H3/H3S encontrado. Ligue o fone e defina QCY_H3_BLE_ADDRESS "
            "(endereco BLE/GATT, que pode diferir do MAC classic no Windows)."
        )
    listing = ", ".join(f"{a} ({n})" for a, n in matches)
    raise RuntimeError(f"Mais de um candidato: {listing}. Use --address ou QCY_H3_BLE_ADDRESS.")


async def _connect(args) -> H3SDevice:
    address = await _resolve_address(_parse_address(args))
    dev = H3SDevice(address, guard=_build_guard(args))
    await dev.connect()
    await dev.notify_communication_way(way=0, reconnect=0)
    await asyncio.sleep(0.3)
    return dev


def _print_resp(label: str, resp: Packet | None) -> None:
    if resp is None:
        print(f"{label}: sem resposta (timeout)")
        return
    print(f"{label}: status={resp.status} params={resp.params.hex(' ')}")


async def _read_back_mode(dev: H3SDevice) -> int | None:
    await asyncio.sleep(0.3)
    mode = await dev.get_mode()
    if mode is not None:
        print(f"leitura 0x17 -> {mode} ({ANCMode.NAMES[mode]})")
    else:
        print("leitura 0x17 -> sem resposta/fora da tabela")
    return mode


async def cmd_scan(args) -> int:
    items = await scan(timeout=6.0, only_qcy=False)
    for address, name, rssi in items:
        print(f"{address}  {name or '?'}  rssi={rssi}")
    if not items:
        print("nenhum dispositivo BLE encontrado (o dongle Barrot nao entrega anuncios em alguns casos)")
    return 0


async def cmd_state(args) -> int:
    dev = await _connect(args)
    try:
        state = await dev.get_state()
    finally:
        await dev.disconnect()
    if args.json:
        print(json.dumps(state, indent=2, default=str))
        return 0
    for key, value in state.items():
        if key == "anc_index" and value is not None:
            print(f"{key}: {value} ({ANCMode.NAMES[value]})")
        elif key == "version_raw" and value:
            print(f"version_raw: {value}")
        else:
            print(f"{key}: {value}")
    return 0


async def cmd_battery(args) -> int:
    dev = await _connect(args)
    try:
        pct = await dev.get_battery_percent()
    finally:
        await dev.disconnect()
    print(f"{pct}%" if pct is not None else "bateria desconhecida")
    return 0 if pct is not None else 1


async def cmd_anc(args) -> int:
    value = args.mode
    if value in ANC_ALIASES:
        idx = ANC_ALIASES[value]
    else:
        try:
            idx = int(value)
        except ValueError:
            raise SystemExit(f"modo ANC invalido: {value}")
    if not 0 <= idx < len(ANCMode.ALL):
        raise SystemExit(f"indice ANC deve ser 0..{len(ANCMode.ALL) - 1}")
    dev = await _connect(args)
    try:
        print(f"enviando ANC {idx} ({ANCMode.NAMES[idx]})...")
        resp = await dev.set_anc_mode(idx)
        _print_resp("ack", resp)
        observed = await _read_back_mode(dev)
        if observed is not None and observed != idx:
            print("AVISO: leitura diferente do pedido (o firmware pode ecoar o payload)")
    finally:
        await dev.disconnect()
    return 0


async def cmd_game(args) -> int:
    dev = await _connect(args)
    try:
        if args.mode == "status":
            value = await dev.get_work_mode()
            print("game mode:", "on" if value else "off" if value is False else "desconhecido")
            return 0
        enabled = args.mode == "on"
        resp = await dev.set_game_mode(enabled)
        _print_resp("ack", resp)
        await asyncio.sleep(0.25)
        actual = await dev.get_work_mode()
        print("game mode lido:", "on" if actual else "off" if actual is False else "desconhecido")
        return 0
    finally:
        await dev.disconnect()


async def cmd_eq(args) -> int:
    dev = await _connect(args)
    try:
        if args.eq_cmd == "get":
            values = await dev.get_eq()
            if values is None:
                print("EQ: sem leitura")
                return 1
            print("EQ (centesimos de dB):", values)
            return 0
        if len(args.values) != 10:
            raise SystemExit("eq set exige exatamente 10 valores (-1200..1200)")
        values = [int(v) for v in args.values]
        resp = await dev.set_eq(values, preset_id=args.preset)
        _print_resp("ack", resp)
        await asyncio.sleep(0.25)
        actual = await dev.get_eq()
        print("EQ lido:", actual)
        if actual is not None and actual != values:
            print("AVISO: fone nao aplicou exatamente os valores pedidos")
        return 0
    finally:
        await dev.disconnect()


async def cmd_volume(args) -> int:
    right = args.right if args.right is not None else args.left
    dev = await _connect(args)
    try:
        resp = await dev.set_volume(int(args.left), int(right))
        _print_resp("ack", resp)
        print("AVISO: volume e fire-and-forget (nao ha GET confiavel para confirmar)")
        return 0
    finally:
        await dev.disconnect()


async def cmd_music(args) -> int:
    dev = await _connect(args)
    try:
        resp = await dev.music_control(MUSIC_ACTIONS[args.action])
        _print_resp("ack", resp)
        return 0
    finally:
        await dev.disconnect()


async def cmd_ldac(args) -> int:
    enabled = args.mode == "on"
    dev = await _connect(args)
    try:
        pkt = Packet(op_code=OpCode.CUSTOM, params=bytes([0x23, 0x01, 0x01 if enabled else 0x00]))
        dev.guard.require_confirm(pkt, args.confirm)
        resp = await dev.set_ldac(enabled)
        _print_resp("ack", resp)
        print("LDAC enviado — o fone reinicia (~8-12 s). Reconecte e releia com `qcy state`.")
        await dev.disconnect()
        return 0
    except Exception:
        await dev.disconnect()
        raise


async def cmd_multipoint(args) -> int:
    enabled = args.mode == "on"
    dev = await _connect(args)
    try:
        pkt = Packet(op_code=OpCode.CUSTOM, params=bytes([0x24, 0x01, 0x01 if enabled else 0x00]))
        dev.guard.require_confirm(pkt, args.confirm)
        resp = await dev.set_multipoint(enabled)
        _print_resp("ack", resp)
        print("ATENCAO: multipoint pode reiniciar o fone. Quarentena aplicada.")
        await dev.disconnect()
        return 0
    except Exception:
        await dev.disconnect()
        raise


async def cmd_custom(args) -> int:
    raw = " ".join(args.bytes).replace(",", " ")
    try:
        params = bytes(int(x, 16) for x in raw.split())
    except ValueError as exc:
        raise SystemExit(f"bytes hex invalidos: {exc}")
    if not params:
        raise SystemExit("informe ao menos um byte")
    dev = await _connect(args)
    try:
        pkt = Packet(op_code=OpCode.CUSTOM, params=params)
        kind, name = classify_packet(pkt)
        dev.guard.require_confirm(pkt, args.confirm)
        resp = await dev.send(pkt)
        _print_resp(f"custom {kind}{'/' + name if name else ''}", resp)
        return 0
    finally:
        await dev.disconnect()


def _run(cmd: list[str]) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception as exc:  # pragma: no cover
        return f"(erro: {exc})"


def cmd_doctor(args) -> int:
    """Diagnostico somente-leitura do host Linux (nao conecta no fone)."""
    print(f"qcy {__version__} — doctor (read-only)\n")
    print("kernel:", _run(["uname", "-r"]))
    for path in ("/sys/module/btusb/version",):
        try:
            print(f"{path}:", open(path).read().strip())
        except OSError as exc:
            print(f"{path}: (indisponivel: {exc})")
    print("modinfo btusb:", _run(["sh", "-c", "modinfo -n btusb 2>/dev/null || true"]))
    try:
        print("force_scofix:", open("/sys/module/btusb/parameters/force_scofix").read().strip())
    except OSError:
        pass
    for conf in ("/etc/modprobe.d/btusb-barrot-qcy.conf",):
        try:
            print(conf + ":", " | ".join(
                l.strip() for l in open(conf) if l.strip().startswith("options")
            ))
        except OSError as exc:
            print(f"{conf}: (ausente: {exc})")
    wp_conf = os.path.expanduser("~/.config/wireplumber/wireplumber.conf.d/51-qcy-h3s-bt.conf")
    try:
        msbc = [l.strip() for l in open(wp_conf) if "enable-msbc" in l or "autoswitch" in l]
        print("wireplumber:", "; ".join(msbc) or "(sem linhas relevantes)")
    except OSError:
        print("wireplumber: config 51-qcy-h3s-bt.conf ausente")
    print("qcy-volume-sync:", _run(["systemctl", "--user", "is-active", "qcy-volume-sync"]))
    print("default sink:", _run(["pactl", "get-default-sink"]))
    print("default source:", _run(["pactl", "get-default-source"]))
    print("bt info:")
    info = _run(["bluetoothctl", "info"])
    for line in info.splitlines():
        if any(k in line for k in ("Name:", "Connected:", "Paired:", "Battery Percentage")):
            print("  " + line.strip())
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="qcy", description="QCY H3S control (BLE RCSP) — Linux/Windows")
    parser.add_argument("--address", help="endereco BLE/GATT do fone (ou QCY_H3_BLE_ADDRESS)")
    parser.add_argument("--read-only", action="store_true", help="bloqueia qualquer escrita")
    parser.add_argument("--confirm", help="token de confirmacao para comando destrutivo (ex.: SET_LDAC)")
    parser.add_argument("--json", action="store_true", help="saida JSON (state)")
    parser.add_argument("--version", action="version", version=f"qcy {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("scan", help="lista dispositivos BLE QCY")
    sub.add_parser("state", help="le tudo que o firmware responde (somente leitura)")
    sub.add_parser("battery", help="le a bateria (somente leitura)")

    p = sub.add_parser("anc", help="define o modo ANC (0..7 ou off/trans/low/medium/high/max/ultra/adaptive)")
    p.add_argument("mode")

    p = sub.add_parser("game", help="game mode (on/off/status)")
    p.add_argument("mode", choices=["on", "off", "status"])

    p = sub.add_parser("eq", help="equalizador (get ou set)")
    p.add_argument("eq_cmd", choices=["get", "set"])
    p.add_argument("values", nargs="*", help="10 valores em centesimos de dB (-1200..1200)")
    p.add_argument("--preset", type=int, default=0, help="0=custom..6=Classic")
    # ajuda com nomes de preset
    p.epilog = "presets: " + ", ".join(f"{i}={n}" for i, n in enumerate(EQ_PRESET_NAMES))

    p = sub.add_parser("volume", help="volume L/R (0..100)")
    p.add_argument("left", type=int)
    p.add_argument("right", type=int, nargs="?")

    p = sub.add_parser("music", help="controle de musica no celular pareado")
    p.add_argument("action", choices=list(MUSIC_ACTIONS))

    p = sub.add_parser("ldac", help="DESTRUTIVO: LDAC on/off (requer --confirm SET_LDAC)")
    p.add_argument("mode", choices=["on", "off"])

    p = sub.add_parser("multipoint", help="DESTRUTIVO: multipoint on/off (requer --confirm SET_MULTIPOINT)")
    p.add_argument("mode", choices=["on", "off"])

    p = sub.add_parser("custom", help="envia params brutos no opCode CUSTOM (0xFF); destrutivos exigem --confirm")
    p.add_argument("bytes", nargs="+")

    sub.add_parser("doctor", help="diagnostico do host Linux (nao conecta no fone)")
    return parser


COMMANDS = {
    "scan": cmd_scan,
    "state": cmd_state,
    "battery": cmd_battery,
    "anc": cmd_anc,
    "game": cmd_game,
    "eq": cmd_eq,
    "volume": cmd_volume,
    "music": cmd_music,
    "ldac": cmd_ldac,
    "multipoint": cmd_multipoint,
    "custom": cmd_custom,
}


async def _amain(args) -> int:
    if args.command == "doctor":
        return cmd_doctor(args)
    return await COMMANDS[args.command](args)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return asyncio.run(_amain(args))
    except KeyboardInterrupt:
        return 130
    except Exception as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())