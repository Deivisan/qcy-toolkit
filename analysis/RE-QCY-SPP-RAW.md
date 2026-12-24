# REA no sender SPP antigo — o que o binário realmente fazia

**24/12/2026.** O fonte `scripts/qcy-spp-raw.c` nunca foi versionado (estava
no `.gitignore`) e o README dizia que o binário era reconstruível com
`gcc -o bin/qcy-spp-raw scripts/qcy-spp-raw.c -lbluetooth` — **o fonte não
existe em nenhum clone**. Ele foi recriado em
`legacy/bun-spp/qcy-spp-raw.recovered.c` por decompilação com **REA/Ghidra 12.2**.

## Binário analisado

| Item | Valor |
|---|---|
| Caminho atual | `legacy/bun-spp/qcy-spp-raw` |
| Formato | ELF 64-bit PIE, x86-64, não stripped, 1.6 KB |
| SHA-256 | `ba1a3f619c9e4f3aaac94aef94c66de2fa082a8b42d0c218640cdd4510cce615` |
| Main | `0x1011a0` (Ghidra/GNU symbol `main`) |

## Comportamento observado (decompilação REA/Ghidra)

1. Lê `argv[1]` como `cmd_hex` e até 16 parâmetros hex.
2. Monta **framing QCY LEGADO**:
   `0xFF  <body_len>  <cmd>  <param_count>  [params...]`
   Ex.: `0c 01` → `FF 03 0C 01 01` (5 bytes).
3. Abre `socket(AF_BLUETOOTH, SOCK_STREAM, BTPROTO_RFCOMM)`.
4. Conecta ao **MAC hardcoded `84:AC:60:05:55:2C`** (MAC pessoal do Deivi
   embutido no binário!), **canal RFCOMM 1**.
5. `write()` do pacote, `shutdown(SHUT_WR)`, `usleep(120000)`, `close()`.
   **Não lê nenhum byte de resposta** — não existe RX, não espera ACK, não
   interpreta nada. "Conectado e enviado" == sucesso para o binário.

## Por que isso confirma que o caminho SPP antigo era experimental

- O framing `0xFF` e os cmd IDs (`0x0C`, `0x08`, `0x09`...) são o **protocolo
  QCY legado** (o do app antigo / Quicky: serviço BLE `0000a001`, chars
  `1001`/`1002`, ver `analysis/QUICKY_PROTOCOL.md`). No H3S o controle
  validado é outro stack: **JieLi RCSP** (`FE DC BA ... EF`, serviço BLE
  `0000a002`, chars `00000001`/`00000002`).
- O H3S até expõe SPP/RFCOMM no perfil clássico, então o `connect()` podia
  funcionar — mas mandar um frame QCY-legado num canal que (se) fala RCSP
  (ou em um canal sem resposta) não prova efeito. Como o binário **nunca lia
  resposta** e nenhum teste auditivo foi feito, os "comandos validados" do
  README/AGENTS antigos eram **declaração sem evidência**. O próprio commit
  `ea90265` (16/12) já tinha rebaixado isso para experimental.
- Além disso, o `bin/qcy-ctl` tinha bugs de mapa: aliases numéricos colidiam
  (`1)`, `3)` inalcançáveis por causa de `on|1|anc` e `out|3`), e `music next`
  enviava `04 03` (prev no protocolo) e `prev` enviava `04 04` (next) —
  invertido em relação ao APK (`1=play,2=pause,3=prev,4=next`).

## Conclusão

O núcleo antigo (SPP `0xFF`) foi **arquivado** em `legacy/bun-spp/`. O caminho
suportado agora é `qcy_h3s/` (RCSP/BLE, validado no Windows e com o mesmo
protocolo no Linux). Se algum dia quiserem testar SPP com RCSP de verdade,
tem que montar frame `FE DC BA` e ler a resposta — não reaproveitar o legado.