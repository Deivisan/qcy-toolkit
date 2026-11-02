"""Liga/desliga os "aprimoramentos de audio" (APO/FX) de um endpoint.

Por que existe: o toggle de Configuracoes > Som > <dispositivo> > "Aprimoramentos
de audio" grava `PKEY_AudioEndpoint_Disable_SysFx` em
`HKLM\\...\\MMDevices\\Audio\\Render\\{guid}\\Properties`, uma chave protegida
(TrustedInstaller). Escrever direto no registro da "acesso negado" mesmo como
admin. O caminho que funciona e a API de propriedades do MMDevice: ela passa
pelo servico de audio, que tem permissao.

Uso:
    python tools/audio_enhancements.py            # mostra o estado
    python tools/audio_enhancements.py --off      # desliga os efeitos
    python tools/audio_enhancements.py --on       # volta ao padrao do Windows
    python tools/audio_enhancements.py --endpoint QCY --off

Requer: pycaw, comtypes.
"""
import argparse
import sys
import warnings

warnings.filterwarnings("ignore")

from comtypes.automation import VT_UI4  # noqa: E402
from pycaw.api.mmdeviceapi.depend.structures import (  # noqa: E402
    PROPERTYKEY,
    PROPVARIANT,
)
from pycaw.pycaw import AudioUtilities  # noqa: E402

PKEY_AUDIOENDPOINT_DISABLE_SYSFX = PROPERTYKEY()
PKEY_AUDIOENDPOINT_DISABLE_SYSFX.fmtid = __import__("comtypes").GUID(
    "{1da5d803-d492-4edd-8c23-e0c0ffee7f0e}"
)
PKEY_AUDIOENDPOINT_DISABLE_SYSFX.pid = 5

STGM_READWRITE = 0x00000002


def propvar_ui4(value: int) -> PROPVARIANT:
    pv = PROPVARIANT()
    pv.vt = VT_UI4
    pv.union.lVal = value
    return pv


def pick(needle: str, only_active: bool = True):
    for d in AudioUtilities.GetAllDevices():
        name = getattr(d, "FriendlyName", "") or ""
        if needle.lower() not in name.lower():
            continue
        if only_active and str(getattr(d, "state", "")).split(".")[-1] != "Active":
            continue
        return d
    return None


def read_state(store) -> int | None:
    try:
        pv = store.GetValue(PKEY_AUDIOENDPOINT_DISABLE_SYSFX)
        return int(pv.union.lVal)
    except Exception:  # noqa: BLE001
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--endpoint", default="QCY")
    ap.add_argument("--off", action="store_true", help="desliga os efeitos")
    ap.add_argument("--on", action="store_true", help="volta ao padrao (efeitos ligados)")
    args = ap.parse_args()

    dev = pick(args.endpoint)
    if dev is None:
        print(f"nenhum endpoint ATIVO com '{args.endpoint}' no nome")
        return 1

    print(f"endpoint: {dev.FriendlyName}  {dev.id}")
    store = dev._dev.OpenPropertyStore(STGM_READWRITE)
    if store is None:
        print("nao foi possivel abrir o PropertyStore (permissao?)")
        return 1

    antes = read_state(store)
    print(f"Disable_SysFx atual: {antes if antes is not None else '(nao definido = padrao)'}")

    novo = 1 if args.off else 0 if args.on else None
    if novo is None:
        return 0

    store.SetValue(PKEY_AUDIOENDPOINT_DISABLE_SYSFX, propvar_ui4(novo))
    store.Commit()

    depois = read_state(store)
    print(f"Disable_SysFx depois: {depois}")
    if depois != novo:
        print("ATENCAO: o valor nao mudou; o servico de audio pode precisar reiniciar.")
        return 2
    print("ok. O efeito vale no proximo stream (reconecte o fone ou reabra o player).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
