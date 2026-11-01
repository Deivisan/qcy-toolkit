"""Triagem de "fone conectado e sem som" no Windows, em um comando.

Ordem do diagnóstico (cada etapa elimina uma camada):

1. **Driver alternativo** — `AltA2DP` instalado é a causa mais comum de áudio
   mudo com tudo verde. Trial expirado mantém o stream aberto e zera a saída.
2. **Endpoint** — existe endpoint ativo do fone? Qual é o padrão? O MMDevices
   guarda endpoints mortos com o mesmo nome (aconteceu ao remover o driver).
3. **Cadeia de áudio** — toca um tom e mede o pico no endpoint e na sessão de
   origem. `endpoint>0` prova que o Windows está entregando som ao driver.

Uso:
    python tools/audio_doctor.py
    python tools/audio_doctor.py --session chrome.exe --seconds 6

Requer: pycaw, comtypes (ferramenta de dev, fora do requirements do app).
"""
import argparse
import os
import subprocess
import sys
import time
import warnings

warnings.filterwarnings("ignore")

from pycaw.pycaw import AudioUtilities  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import monitor_audio_gaps as mon  # noqa: E402

A2DP_DIRVER_HINT = "alta2dp.inf"


def check_driver() -> list[str]:
    """Linhas de diagnóstico sobre o driver A2DP instalado."""
    lines = []
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Services\AltA2DP",
        ) as k:
            start = winreg.QueryValueEx(k, "Start")[0]
        lines.append(
            f"ATENCAO: servico AltA2DP existe (Start={start}). "
            "Se o audio esta mudo, remova o pacote (ver docs/CODECS-WINDOWS.md)."
        )
    except OSError:
        lines.append("ok: sem servico AltA2DP")

    try:
        out = subprocess.run(
            ["pnputil", "/enum-drivers"],
            capture_output=True,
            text=True,
            timeout=30,
            encoding="oem",
            errors="replace",
        ).stdout
        if A2DP_DIRVER_HINT in out.lower():
            import re

            inf = re.search(r"(oem\d+\.inf)", out, re.IGNORECASE)
            lines.append(
                f"ATENCAO: pacote {inf.group(1) if inf else '?'} = alta2dp.inf "
                "ainda instalado (pnputil /delete-driver <inf> /uninstall)"
            )
        else:
            lines.append("ok: pacote alta2dp.inf ausente")
    except Exception as exc:  # noqa: BLE001
        lines.append(f"? nao foi possivel listar drivers: {exc}")
    return lines


def check_endpoints(needle: str) -> list[str]:
    lines = []
    matchs = [(d, d.FriendlyName or "") for d in AudioUtilities.GetAllDevices()]
    seen = 0
    for d, name in matchs:
        if needle.lower() not in name.lower():
            continue
        seen += 1
        lines.append(f"  {mon.state_of(d):<12} {name:<40} {d.id}")
    if not seen:
        lines.append("  nenhum endpoint com esse nome (fone desligado?)")
    try:
        default = AudioUtilities.GetSpeakers()
        lines.append(f"padrao: {default.FriendlyName} ({mon.state_of(default)})")
    except Exception as exc:  # noqa: BLE001
        lines.append(f"? sem endpoint padrao: {exc}")
    return lines


def check_aac() -> str:
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Services\BthA2dp\Parameters",
        ) as k:
            try:
                val = winreg.QueryValueEx(k, "BluetoothAacEnable")[0]
            except OSError:
                return "AAC: sem override (padrao do Windows 11)"
        return f"AAC: BluetoothAacEnable={val} (0 = forcado SBC)"
    except OSError:
        return "AAC: chave BthA2dp\\Parameters ausente (padrao)"


def measure(dev, session: str, seconds: float) -> tuple[float, float]:
    meter = dev._dev.Activate(
        mon.IAudioMeterInformation._iid_, mon.CLSCTX_ALL, None
    ).QueryInterface(mon.IAudioMeterInformation)
    src = mon.session_meter(session) if session else None
    end = time.time() + seconds
    ep_peak = src_peak = 0.0
    while time.time() < end:
        try:
            ep_peak = max(ep_peak, meter.GetPeakValue())
        except Exception:  # noqa: BLE001
            pass
        if src is not None:
            try:
                src_peak = max(src_peak, src.GetPeakValue())
            except Exception:  # noqa: BLE001
                src = None
        time.sleep(0.05)
    return ep_peak, src_peak


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--endpoint", default="QCY")
    ap.add_argument("--session", default="chrome.exe")
    ap.add_argument("--seconds", type=float, default=4.0)
    args = ap.parse_args()

    print("=== 1. driver ===")
    for line in check_driver():
        print(" ", line)

    print("\n=== 2. endpoints ===")
    for line in check_endpoints(args.endpoint):
        print(line)
    print(" ", check_aac())

    print(f"\n=== 3. cadeia de audio ({args.seconds:g}s) ===")
    dev, label = mon.pick_endpoint(args.endpoint)
    if dev is None:
        print("  ERRO: nenhum endpoint ATIVO com esse nome — fone fora do ar.")
        return
    print(f"  medindo: {label}")
    ep_peak, src_peak = measure(dev, args.session, args.seconds)

    print(f"  pico no endpoint : {ep_peak:.4f}")
    if args.session:
        print(f"  pico na sessao   : {src_peak:.4f} ({args.session})")

    if ep_peak >= mon.AUDIBLE:
        print("\nVEREDITO: o Windows esta entregando audio ao driver do fone.")
        print("  Se ainda nao se ouve nada: problema no fone (firmware/volume),")
        print("  nao no PC. Ver docs/FALHA-TRAVAMENTO.md.")
    elif src_peak >= mon.AUDIBLE:
        print("\nVEREDITO: o player produz som e ele morre antes do endpoint.")
        print("  Suspeita: driver alternativo / endpoint errado.")
    else:
        print("\nVEREDITO: INDETERMINADO — nada tocando durante a medicao.")
        print("  Deixe um video/musica rodando e repita.")


if __name__ == "__main__":
    main()
