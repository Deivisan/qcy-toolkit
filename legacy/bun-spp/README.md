# Legacy — SPP/RFCOMM + CLI Bun (arquivado em 24/12/2026)

Este diretório guarda o caminho antigo do projeto Linux, **não confiável**:

- `qcy-spp-raw` (ELF x86-64) e `qcy-ctl` (bash): mandavam frames do **protocolo
  QCY legado** (`0xFF <len> <cmd> <count>...`) por RFCOMM canal 1 para o MAC
  hardcoded `84:AC:60:05:55:2C`; **não liam resposta nenhuma**.
- `src/` + `package.json` (Bun/TS): importava `src/lib/spp/qcy-spp-exec.js`,
  arquivo que nunca foi versionado; o CLI não reproduzia de clone limpo.
- O H3S controla de verdade por **BLE RCSP/JieLi** (`0000a002`), que é o que o
  núcleo `qcy_h3s/` usa.

O binário foi decompilado via REA/Ghidra: fonte reconstruída em
`qcy-spp-raw.recovered.c` (não é o original) e análise em
`../../analysis/RE-QCY-SPP-RAW.md`. Mantido só como histórico; não usar para
controlar o fone.