# tools/android — ferramentas para o laboratório no celular (branch `android-test`)

Rodam **offline** no celular (Termux) ou no PC; nenhuma fala com o fone por
Bluetooth nem escreve no dispositivo.

- `qcy-btsnoop-extract.sh <bugreport.zip|btsnoop_hci.log> [outdir]`: extrai o
  `btsnoop_hci.log` do bugreport do Android (sem root) e roda o analyzer.
- `qcy-btsnoop-analyze.py <btsnoop_hci.log> [--show-discovery] [--json]`:
  decodifica HCI/LE (advertising, conexão), ATT/GATT (services/reads/writes/
  notifications) e frames **RCSP** (`FE DC BA ... EF`, opcodes e CUSTOM
  `0x17` ANC, `0x22` EQ, `0x23` LDAC, `0x24` multipoint, `0x30` versão, OTA
  `E1..E8`), além de bytes crus (possível auth `RcspAuth`).

Passo a passo completo (ativar HCI snoop, nRF Connect, QCY Audio, privacidade,
como voltar para o PC): **`docs/ANDROID-LAB.md`**.

Testes sem hardware:
```bash
python3 -m unittest discover -s tests -v
```