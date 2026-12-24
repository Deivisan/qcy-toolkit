"""Monitor de mudez no audio: separa problema da FONTE do problema do ENDPOINT.

Por que existe: o driver Alternative A2DP nao expoe contador de falha de radio.
`Opened`, `Error` e `Bitrate` podem ficar perfeitos enquanto o fone engasga.

O script mede dois medidores de pico ao mesmo tempo:

* **endpoint A2DP** (`IAudioMeterInformation` do dispositivo) - o que o Windows
  entrega ao driver do fone;
* **sessao de origem** (ex.: chrome.exe) - o que o player entrega ao Windows.

Assim cada buraco de silencio ganha um veredito:

| endpoint | sessao | veredito |
|---|---|---|
| 0 | 0 | `FONTE`: o player/pagina parou de produzir audio |
| 0 | >0 | `ENDPOINT`: o Windows tinha audio e ele morreu no driver/radio |
| >0 | - | sem buraco |

Requer: pycaw, comtypes (ferramenta de dev, nao e dependencia do app).

Uso:
    python tools/monitor_audio_gaps.py --minutes 10 --session chrome.exe
    python tools/monitor_audio_gaps.py --minutes 10 --endpoint QCY --log gaps.log
"""
import argparse
import time
import warnings
from ctypes import POINTER, c_float
from datetime import datetime, timedelta

warnings.filterwarnings("ignore")

from comtypes import COMMETHOD, CLSCTX_ALL, GUID, HRESULT, IUnknown  # noqa: E402
from pycaw.pycaw import AudioUtilities  # noqa: E402

SAMPLE_S = 0.05
GAP_MIN_S = 0.15          # silencio menor que isso e ruido de medicao
GAP_MAX_S = 8.0           # acima disso provavelmente e pausa do usuario
PEAK_FLOOR = 0.01         # abaixo disso consideramos silencio no endpoint
AUDIBLE = 0.15            # acima disso a origem estava realmente produzindo som


class IAudioMeterInformation(IUnknown):
    _iid_ = GUID("{C02216F6-8C67-4B5B-9D00-D008E73E0064}")
    _methods_ = [
        COMMETHOD([], HRESULT, "GetPeakValue", (["out"], POINTER(c_float), "pfPeak")),
    ]


def _is_active(dev) -> bool:
    try:
        return str(dev.state).split(".")[-1] == "Active"
    except Exception:
        return False


def pick_endpoint(needle: str, prefer: str = "ouvido", only_active: bool = True):
    """Retorna (AudioDevice, label). Prefere o endpoint A2DP ao HFP.

    Só considera endpoints **ativos** por padrão. O MMDevices mantém o mesmo
    nome em endpoints mortos: depois de remover o Alternative A2DP Driver
    sobraram dois "Fones de ouvido (QCY H3S)", um deles `NotPresent`. Medir o
    morto devolve 0 para sempre e o veredito vira `FONTE` falso.
    """
    candidates = []
    for d in AudioUtilities.GetAllDevices():
        try:
            name = d.FriendlyName or ""
        except Exception:
            continue
        if needle.lower() not in name.lower():
            continue
        if only_active and not _is_active(d):
            continue
        candidates.append((d, name))
    for d, name in candidates:
        if prefer.lower() in name.lower():
            return d, name
    return (candidates[0] if candidates else (None, ""))


def session_meter(proc_name: str):
    """Medidor de pico da sessao de audio do processo, ou None."""
    for s in AudioUtilities.GetAllSessions():
        p = s.Process
        if p is None:
            continue
        try:
            if p.name().lower() != proc_name.lower():
                continue
        except Exception:
            continue
        try:
            return s._ctl.QueryInterface(IAudioMeterInformation)
        except Exception:
            return None
    return None


def state_of(dev) -> str:
    try:
        return str(dev.state).split(".")[-1]
    except Exception:
        return "?"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=float, default=10.0)
    ap.add_argument("--endpoint", default="QCY")
    ap.add_argument("--session", default="", help="processo de origem, ex: chrome.exe")
    ap.add_argument("--log", default="")
    args = ap.parse_args()

    out = open(args.log, "a", encoding="utf-8") if args.log else None

    def log(msg: str) -> None:
        line = f"{datetime.now():%Y-%m-%d %H:%M:%S.%f}"[:-3] + f"  {msg}"
        print(line, flush=True)
        if out:
            out.write(line + "\n")
            out.flush()

    dev, label = pick_endpoint(args.endpoint)
    if dev is None:
        log(f"ERRO: nenhum endpoint com '{args.endpoint}' no nome")
        return
    log(f"endpoint A2DP: {label} (state={state_of(dev)})")

    hfp, hfp_label = pick_endpoint(args.endpoint, prefer="Headset")
    log(f"endpoint HFP : {hfp_label or '(nao encontrado)'}")

    try:
        meter = dev._dev.Activate(IAudioMeterInformation._iid_, CLSCTX_ALL, None)
        meter = meter.QueryInterface(IAudioMeterInformation)
    except Exception as exc:
        log(f"ERRO ao abrir medidor do endpoint: {exc}")
        return

    src = session_meter(args.session) if args.session else None
    log(f"sessao origem: {args.session or '(nao monitorada)'} -> {'ok' if src else 'ausente'}")

    end = datetime.now() + timedelta(minutes=args.minutes)
    log(f"=== monitorando pico a cada {int(SAMPLE_S * 1000)} ms por {args.minutes:g} min ===")

    gaps = []
    in_gap = False
    gap_start = 0.0
    gap_src_max = 0.0
    last_state = state_of(dev)
    last_hfp_state = state_of(hfp) if hfp else "?"
    n_samples = 0
    active_samples = 0
    heartbeat = time.time()
    src_misses = 0

    while datetime.now() < end:
        try:
            peak = meter.GetPeakValue()
        except Exception:
            peak = 0.0

        if args.session and src is None:
            src = session_meter(args.session)
            if src is not None:
                log("sessao de origem reapareceu")

        src_peak = 0.0
        if src is not None:
            try:
                src_peak = src.GetPeakValue()
            except Exception:
                src = None
                src_misses += 1

        now = time.time()
        n_samples += 1

        st = state_of(dev)
        if st != last_state:
            log(f"MUDANCA endpoint A2DP: {last_state} -> {st}")
            last_state = st
        if hfp:
            hs = state_of(hfp)
            if hs != last_hfp_state:
                log(f"MUDANCA endpoint HFP : {last_hfp_state} -> {hs}")
                last_hfp_state = hs

        if peak >= PEAK_FLOOR:
            active_samples += 1
            if in_gap:
                dur = now - gap_start
                if GAP_MIN_S <= dur <= GAP_MAX_S:
                    if not args.session:
                        verdict = "?"
                    elif gap_src_max >= AUDIBLE:
                        verdict = "ENDPOINT (windows entregou, morreu no driver/radio)"
                    elif gap_src_max < PEAK_FLOOR:
                        verdict = "FONTE (player parou de produzir)"
                    else:
                        verdict = f"INDETERMINADO (origem fraca {gap_src_max:.2f})"
                    gaps.append((gap_start, dur, verdict))
                    log(f"BURACO {dur * 1000:.0f} ms  origem={gap_src_max:.2f}  {verdict}")
                in_gap = False
        else:
            if not in_gap:
                in_gap = True
                gap_start = now
                gap_src_max = 0.0
            if src_peak > gap_src_max:
                gap_src_max = src_peak

        if now - heartbeat >= 30:
            log(f"ok pico={peak:.3f} origem={src_peak:.3f} endpoint={last_state} "
                f"hfp={last_hfp_state} buracos={len(gaps)}")
            heartbeat = now

        time.sleep(SAMPLE_S)

    log("=== fim ===")
    log(f"amostras={n_samples} com audio={active_samples} "
        f"({100.0 * active_samples / max(n_samples, 1):.1f}%)")
    log(f"buracos de silencio detectados: {len(gaps)}")
    endpoint_side = sum(1 for _, _, v in gaps if v.startswith("ENDPOINT"))
    source_side = sum(1 for _, _, v in gaps if v.startswith("FONTE"))
    undecided = sum(1 for _, _, v in gaps if v.startswith("INDETERMINADO"))
    log(f"  veredito ENDPOINT (driver/radio): {endpoint_side}")
    log(f"  veredito FONTE (player/pagina):   {source_side}")
    log(f"  veredito INDETERMINADO:           {undecided}")
    for start, dur, verdict in gaps:
        log(f"  {datetime.fromtimestamp(start):%H:%M:%S.%f}"[:-3] + f"  {dur * 1000:.0f} ms  {verdict}")
    if src_misses:
        log(f"  avisos: sessao perdida {src_misses}x")
    if out:
        out.close()


if __name__ == "__main__":
    main()
