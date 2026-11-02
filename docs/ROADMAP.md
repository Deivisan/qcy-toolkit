# Roadmap: QCY H3S Controller — O que falta fazer

> Consolidado de `POST-MORTEM-02-11.md`, `ESTUDO-QCY-H3S.md`, `COMANDOS-DESTRUTIVOS.md`,
> `PROXIMA-SESSAO.md` e `CODECS-WINDOWS.md`. Última atualização: 02/11/2026.

---

## Legenda de prioridade

| Símbolo | Significado |
|---------|-------------|
| 🔴 | **Bloqueante** — impede uso seguro |
| 🟠 | **Alta** — afeta estabilidade do fone |
| 🟡 | **Média** — melhoria de qualidade/UX |
| 🟢 | **Baixa** — nice-to-have |
| 🔵 | **Pesquisa** — precisa de estudo/investigação |

---

## Fase 0 — Segurança do firmware (BLOQUEANTE)

> Nada mais deve ser implementado até esses itens estarem resolvidos.
> O fone já travou uma vez por escritas em NVRAM em sequência rápida.

### 🔴 R0-1: Cooldown entre TODAS as escritas R1

- **O que:** adicionar delay mínimo (1-2 s) entre qualquer par de escritas no MCP
- **Onde:** `mcp_server.py`, função `call_tool()`, dentro do `_lock`
- **Por quê:** o firmware grava em NVRAM e precisa de tempo. Sem delay, 5-6 escritas em 1s corrompem o estado
- **Aceite:** enviar 3 writes em sequência não corrompe o fone
- **Depende de:** nada
- **Status:** não implementado

### 🔴 R0-2: Read-back verification para comandos críticos

- **O que:** após `set_anc_mode`, `set_eq`, `set_volume`, `set_sleep_mode`, etc., chamar o `get_` correspondente e comparar
- **Onde:** `mcp_server.py`, handlers `h_set_*`
- **Por quê:** H3S responde `status=0` para comandos que ignora. "OK" ≠ "aplicado"
- **Aceite:** se o firmware ignorar o comando, o handler retorna aviso
- **Depende de:** R0-1 (cooldown antes do read-back)
- **Status:** não implementado

### 🔴 R0-3: Rate limiting no `_lock`

- **O que:** adicionar rate limit mínimo (500 ms) entre comandos no `_lock`
- **Onde:** `mcp_server.py`, função `call_tool()`
- **Por quê:** LLM pode chamar tools em loop sem limite
- **Aceite:** 100 chamadas em 1 segundo resultam em apenas ~2 executadas
- **Depende de:** nada
- **Status:** não implementado

### 🔴 R0-4: Modo read-only (`QCY_READ_ONLY=1`)

- **O que:** variável de ambiente que bloqueia todas as escritas
- **Onde:** `mcp_server.py`, início de `call_tool()`
- **Por quê:** permite exploração segura sem risco de corrupção
- **Aceite:** com `QCY_READ_ONLY=1`, qualquer write retorna "bloqueado: modo read-only"
- **Depende de:** nada
- **Status:** não implementado

### 🔴 R0-5: Reclassificar `set_multipoint` e `set_spatial_audio` como DESTRUCTIVE

- **O que:** mudar risk de WRITE para DESTRUCTIVE (exige `confirm=`)
- **Onde:** `mcp_server.py`, registro TOOLS
- **Por quê:** `set_multipoint` documenta "Pode reiniciar o fone" mas é WRITE
- **Aceite:** chamar sem `confirm=` retorna "REFUSED"
- **Depende de:** nada
- **Status:** não implementado

### 🔴 R0-6: Corrigir `_connect` para reconectar se cliente morto

- **O que:** se `_device` existe mas a conexão caiu, tentar reconectar
- **Onde:** `mcp_server.py`, função `_connect()`
- **Por quê:** após set_ldac reiniciar o fone, `_device` fica stale
- **Aceite:** após set_ldac, o próximo comando reconecta automaticamente
- **Depende de:** R0-1 (cooldown após set_ldac)
- **Status:** não implementado

---

## Fase 1 — Correção de bugs confirmados

> Bugs identificados na revisão de código. Baixo risco, alto impacto.

### 🟠 B-1: Corrigir `set_anc_mode` (payload incorreto)

- **Bug:** envia `bytes([0x17, 0x03, 0x01, 0x01, mode & 0xFF])` — mode=0x01 é inválido
- **Correto:** `bytes([0x17, 0x03, <mode>, <subScene>, <noiseValue>])`
- **Onde:** `h3s_device.py`, método `set_anc_mode()`
- **Impacto:** ANC não muda quando chamado via device method (MCP usa `set_mode` que é correto)
- **Aceite:** `set_anc_mode(3)` muda o ANC para médio e read-back confirma
- **Depende de:** R0-2 (read-back para confirmar)
- **Status:** não implementado

### 🟠 B-2: Unificar `set_anc_mode` vs `set_mode`

- **O que:** remover `set_anc_mode` (legado, bugado) ou documentar como legado
- **Onde:** `h3s_device.py`
- **Por quê:** dois caminhos para a mesma operação, um bugado
- **Aceite:** apenas um método canônico para ANC
- **Depende de:** B-1
- **Status:** não implementado

### 🟠 B-3: Documentar `factory_reset` via BLE como não confiável

- **O que:** adicionar aviso no docstring e no MCP que factory_reset via BLE pode não funcionar
- **Onde:** `h3s_device.py`, `mcp_server.py`, `COMANDOS-DESTRUTIVOS.md`
- **Por quê:** confirmado empiricamente que retornou OK mas não resetou
- **Aceite:** docstring diz "não confiável — use reset de hardware como fallback"
- **Depende de:** nada
- **Status:** não implementado

### 🟠 B-4: Corrigir docstring de `set_anc_mode`

- **O que:** docstring diz "mode=0 (low), 1 (medium), 2 (high)" — errado, são 8 modos
- **Onde:** `h3s_device.py`, método `set_anc_mode()`
- **Aceite:** docstring lista os 8 modos corretamente
- **Depende de:** B-1
- **Status:** não implementado

---

## Fase 2 — Firmware real (pesquisa)

> Sem firmware real, estamos voando às cegas. Precisamos obter e analisar.

### 🔵 F-1: Sniffar OTA do app QCY

- **O que:** usar mitmproxy ou nRF Connect para capturar o tráfego BLE durante um update de firmware
- **Como:** conectar fone ao app QCY Audio, iniciar update, capturar pacotes
- **Objetivo:** obter o arquivo .ufw do H3S e as URLs do servidor QCY
- **Aceite:** arquivo .ufw salvo localmente
- **Depende de:** fone funcionando + app QCY instalado
- **Status:** não iniciado

### 🔵 F-2: Dump via hardware (JTAG/USB-ISP)

- **O que:** se sniffing não funcionar, tentar dump via JTAG ou USB-ISP
- **Como:** identificar pontos de teste na PCB (JL7018F6 tem SWD)
- **Objetivo:** dump completo da flash (8/16 Mbit)
- **Aceite:** arquivo binário da flash salvo
- **Depende de:** hardware de debug (ST-Link ou similar)
- **Status:** não iniciado

### 🔵 F-3: Analisar estrutura do UFW

- **O que:** usar ferramentas (ufw-repack, Ghidra) para analisar o firmware
- **Objetivo:** entender quais campos de NVRAM correspondem a quais settings
- **Aceite:** mapeamento de pelo menos ANC, EQ, volume, sleep mode em NVRAM
- **Depende de:** F-1 ou F-2
- **Status:** não iniciado

### 🔵 F-4: Varredura sistemática de cmd IDs

- **O que:** testar todos os cmd IDs 0x01-0x63 no H3S com read-back
- **Objetivo:** documentar quais respondem, quais são fire-and-forget, quais são ignorados
- **Aceite:** tabela completa de cmd IDs com comportamento observado
- **Depende de:** R0-2 (read-back para confirmar)
- **Status:** parcialmente feito (13 de 99 respondem, documentado em PROTOCOLO-LEITURAS.md)

---

## Fase 3 — Melhorias de qualidade/UX

> Melhorias que não afetam estabilidade do fone.

### 🟡 Q-1: Implementar autenticação RCSP

- **O que:** handshake de autenticação (challenge/response) antes de comandos
- **Onde:** `h3s_device.py`, método `connect()`
- **Por quê:** pode melhorar confiabilidade dos comandos
- **Aceite:** autenticação completa antes de enviar comandos
- **Depende de:** F-3 (entender se auth afeta confiabilidade)
- **Status:** não implementado

### 🟡 Q-2: Implementar cooldown em todas as escritas R1

- **O que:** delay mínimo (1-2 s) entre qualquer par de escritas
- **Onde:** `mcp_server.py`, `_lock`
- **Aceite:** 5 writes em sequência não corrompem o fone
- **Depende de:** R0-1 (já planejado, mas precisa de teste em hardware)
- **Status:** não implementado

### 🟡 Q-3: Implementar read-back para comandos críticos

- **O que:** após set_anc_mode, set_eq, set_volume, etc., ler de volta e comparar
- **Onde:** `mcp_server.py`, handlers `h_set_*`
- **Aceite:** se firmware ignorar, handler retorna aviso
- **Depende de:** R0-2 (já planejado)
- **Status:** não implementado

### 🟡 Q-4: Adicionar aviso no app/GUI antes de enviar comandos persistentes

- **O que:** popup de confirmação no app desktop antes de enviar writes em NVRAM
- **Onde:** `main_window.py`
- **Por quê:** usuário deve saber que está escrevendo em NVRAM
- **Aceite:** popup aparece antes de set_ldac, set_eq, set_anc_mode, etc.
- **Depende de:** nada
- **Status:** não implementado

### 🟡 Q-5: Testar sequência de múltiplas escritas em hardware real

- **O que:** enviar 5-6 writes em sequência com cooldown e verificar estabilidade
- **Como:** script de teste automatizado
- **Aceite:** fone não trava após 10 iterações
- **Depende de:** R0-1, R0-3, Q-2
- **Status:** não implementado

---

## Fase 4 — Qualidade de áudio (já documentado)

> Ver `docs/QUALIDADE-MAXIMA.md` para detalhes completos.

### 🟢 A-1: Testar cabo USB-C (24-bit/96 kHz)

- **O que:** plugar cabo USB-C de dados, verificar formato, subir para 24-bit
- **Como:** `python tools\audio_format.py --list` e `--bits 24`
- **Aceite:** endpoint USB ativo em 24-bit/96 kHz
- **Status:** aguardando teste do usuário

### 🟢 A-2: Decidir sobre dongle UB500 (~R$ 65)

- **O que:** comprar TP-Link UB500 para A2DPWB (LDAC 990 / AAC 256)
- **Aceite:** decisão do usuário
- **Status:** aguardando decisão

### 🟢 A-3: Testar A/B de 44,1 vs 48 kHz

- **O que:** `python tools\audio_format.py --rate 44100` e comparar
- **Aceite:** usuário decide se há diferença audível
- **Status:** aguardando teste

---

## Fase 5 — Infraestrutura

### 🟢 I-1: Remover pacote residual `oem25.inf` (alta2dp.inf)

- **O que:** `pnputil /delete-driver oem25.inf /uninstall /force`
- **Requer:** admin + confirmação
- **Aceite:** `pnputil /enum-drivers` não mostra alta2dp.inf
- **Status:** aguardando confirmação do usuário

### 🟢 I-2: Push dos commits (já feito)

- **Status:** ✅ 6 commits pushados, repo privado

---

## Dependências entre itens

```
R0-1 (cooldown) ──┬── R0-2 (read-back) ──┬── Q-2 (cooldown R1)
                  │                      │
                  │                      ├── Q-3 (read-back críticos)
                  │                      │
                  │                      └── Q-5 (teste múltiplas escritas)
                  │
                  └── R0-3 (rate limit)
                  └── R0-4 (read-only)
                  └── R0-6 (reconectar)

B-1 (corrigir set_anc_mode) ──┬── B-2 (unificar)
                              │
                              └── B-4 (corrigir docstring)

F-1 (sniffar OTA) ──┬── F-3 (analisar UFW)
                    │
                    └── Q-1 (autenticação RCSP)

F-2 (dump hardware) ── F-3 (analisar UFW)

F-3 (analisar UFW) ──┬── Q-1 (autenticação)
                     │
                     └── F-4 (varredura cmd IDs)
```

---

## Resumo por fase

| Fase | Itens | Prioridade | Status |
|------|-------|------------|--------|
| 0 — Segurança | 6 itens | 🔴 Bloqueante | Nenhum implementado |
| 1 — Bugs | 4 itens | 🟠 Alta | Nenhum implementado |
| 2 — Firmware | 4 itens | 🔵 Pesquisa | 1 parcial (F-4) |
| 3 — Qualidade/UX | 5 itens | 🟡 Média | Nenhum implementado |
| 4 — Áudio | 3 itens | 🟢 Baixa | Aguardando usuário |
| 5 — Infra | 2 itens | 🟢 Baixa | 1 concluído (I-2) |

**Total: 24 itens pendentes.**

---

## Notas

- Este documento consolida itens de `POST-MORTEM-02-11.md`, `ESTUDO-QCY-H3S.md`,
  `COMANDOS-DESTRUTIVOS.md`, `PROXIMA-SESSAO.md` e `CODECS-WINDOWS.md`.
- Nenhum item foi implementado ainda. Todos precisam de teste em hardware real.
- O fone voltou a funcionar após reset de hardware (Volume+ + Volume- por 10s).
- O repo está privado e sincronizado.
- O app está em modo USB (cabo) por enquanto — mais estável que BT para o usuário.