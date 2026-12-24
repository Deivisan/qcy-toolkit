#!/usr/bin/env python3
"""Enumera serviços/characteristics GATT do QCY H3S via BLE — SOMENTE LEITURA.

Nunca escreve, nunca faz handshake RCSP: só conexão ATT para discovery e, no
máximo, leitura de Device Name (0x2a00). Serve para descobrir se o fone expõe
serviços de OTA/RCSP (ex.: 0000a002, AE00) antes de qualquer teste maior.

Uso:
    python3 tools/linux/qcy-gatt-enum.py [--address AA:BB:CC:DD:EE:FF] [--name "QCY H3S"]
"""
from __future__ import annotations

import argparse
import asyncio
import os
import sys

from bleak import BleakClient, BleakScanner

KNOWN = {
    "0000a002-0000-1000-8000-00805f9b34fb": "servico RCSP/controle (validado no H3S)",
    "0000ae00-0000-1000-8000-00805f9b34fb": "servico AE00 (RCSP/OTA JieLi)",
    "0000fd00-0000-1000-8000-00805f9b34fb": "servico FD00 (Qix/OTA app — visto em AC707N)",
    "00002a00-0000-1000-8000-00805f9b34fb": "Device Name",
    "00002a19-0000-1000-8000-00805f9b34fb": "Battery Level",
    "00002a01-0000-1000-8000-00805f9b34fb": "Appearance",
}


async def pick_device(args) -> tuple[str, str]:
    if args.address:
        return args.address, "<endereco informado>"
    print(f"scan BLE {args.scan_timeout:.0f}s procurando {args.name!r}...")
    devs = await BleakScanner.discover(timeout=args.scan_timeout)
    alvo = args.name.lower()
    matches = []
    for d in devs:
        nm = getattr(d, "name", None) or ""
        if alvo in nm.lower() or "qcy" in nm.lower():
            matches.append(d)
    if not matches:
        raise SystemExit(
            f"nenhum dispositivo com nome contendo {args.name!r}; "
            f"vistos: {len(devs)}. Fone em chamada/desligado pode não anunciar BLE."
        )
    if len(matches) > 1:
        print("AVISO: mais de um QCY visto:", [(m.address, m.name) for m in matches])
        if not args.allow_multiple:
            raise SystemExit("use --address para escolher; nada foi conectado")
    d = matches[0]
    return d.address, getattr(d, "name", "?")


async def main() -> int:
    ap = argparse.ArgumentParser(description="GATT discovery read-only (QCY H3S)")
    ap.add_argument("--address", default=os.environ.get("QCY_H3_BLE_ADDRESS", ""))
    ap.add_argument("--name", default="QCY H3S")
    ap.add_argument("--scan-timeout", type=float, default=8.0)
    ap.add_argument("--allow-multiple", action="store_true")
    ap.add_argument("--connect-timeout", type=float, default=15.0)
    args = ap.parse_args()

    addr, name = await pick_device(args)
    print(f"conectando em {addr} ({name}) — somente leitura")
    client = BleakClient(addr, timeout=args.connect_timeout)
    try:
        await client.connect()
        print("conectado; enumerando GATT...")
        services = sorted(client.services, key=lambda s: str(s.uuid))
        for svc in services:
            su = str(svc.uuid).lower()
            tag = f"  <- {KNOWN[su]}" if su in KNOWN else ""
            print(f"SVC {su} {getattr(svc, 'description', '') or ''}{tag}")
            for ch in sorted(svc.characteristics, key=lambda c: str(c.uuid)):
                cu = str(ch.uuid).lower()
                ctag = f"  <- {KNOWN[cu]}" if cu in KNOWN else ""
                print(f"    CH {cu} {ch.properties}{ctag}")
        # leitura opcional e inofensiva do nome GATT
        devname_uuid = "00002a00-0000-1000-8000-00805f9b34fb"
        for svc in services:
            for ch in svc.characteristics:
                if str(ch.uuid).lower() == devname_uuid and "read" in ch.properties:
                    try:
                        raw = await client.read_gatt_char(ch.uuid)
                        print("GATT Device Name:", bytes(raw).decode("utf-8", "replace"))
                    except Exception as exc:  # noqa: BLE001
                        print("falha ao ler Device Name:", type(exc).__name__, exc)
        return 0
    finally:
        try:
            if client.is_connected:
                await client.disconnect()
                print("desconectado")
        except Exception as exc:  # noqa: BLE001
            print("erro ao desconectar:", type(exc).__name__, exc, file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
