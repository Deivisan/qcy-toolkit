# Post-mortem: fone H3S travado após sessão de comandos BLE (01-02/11/2026)

Documento de revisão de código e lições aprendidas. Criado para que, quando este
projeto for lançado para outros usuários, os mesmos erros não se repitam.

## 1. O que aconteceu

Durante uma sessão intensiva de comandos BLE (via MCP e scripts Python), o fone
QCY H3S entrou em estado de firmware corrompido:

- LED vermelho fixo, fone incomunicável.
- Às vezes ligava sem prompt de voz.
- Botão ANC funcionava de forma intermitente.
- O `factory_reset` via BLE (cmd 0x03) **não funcionou** — o comando retornou
  "Factory reset enviado" mas o fone não resetou.
- O reset de **hardware** (Volume+ + Volume- por 10 s) foi o que efetivamente
  recuperou o fone.

A causa provável: **escritas persistentes em NVRAM enviadas em sequência rápida**
sem cooldown, sem verificação de leitura e sem rollback.

## 2. Comandos que escrevem em NVRAM (R1/R2/R3)

| Comando | Tier | Persiste? | Pode reiniciar? | Cooldown no MCP? |
|---------|------|-----------|-----------------|------------------|
| `set_ldac` | R3 | sim | **sim** | 12 s ✅ |
| `factory_reset` | R3 | sim (apaga tudo) | **sim** | 15 s ✅ |
| `clear_pair` | R3 | sim (apaga pareamento) | **sim** | 12 s ✅ |
| `reset_default` | R3 | sim | **sim** | 8 s ✅ |
| `set_eq` | R1 | sim | não | **nenhum** ❌ |
| `set_anc_mode` / `set_mode` | R1 | sim | não | **nenhum** ❌ |
| `set_volume` | R1 | sim | não | **nenhum** ❌ |
| `set_sleep_mode` | R1 | sim | não | **nenhum** ❌ |
| `set_spatial_sound` | R1 | sim | não | **nenhum** ❌ |
| `set_spatial_audio` | R1 | sim | sim (possível) | **nenhum** ❌ |
| `set_game_mode` | R1 | sim | não | **nenhum** ❌ |
| `set_touch_tone` | R1 | sim | não | **nenhum** ❌ |
| `set_touch_tone_volume` | R1 | sim | não | **nenhum** ❌ |
| `set_multipoint` | R1 | sim | **sim** | **nenhum** ❌ |
| `set_button_func` (remap) | R1 | sim | não | **nenhum** ❌ |
| `set_wear_config` | R1 | sim | não | **nenhum** ❌ |
| `set_music_mode` | R1 | sim | não | **nenhum** ❌ |
| `set_wind_noise` | R1 | sim | não | **nenhum** ❌ |
| `sync_time` | R1 | sim | não | **nenhum** ❌ |
| `set_volume` (via `_int_setter`) | R1 | sim | não | **nenhum** ❌ |

**Problema:** apenas 4 comandos (R3) têm cooldown. Os outros ~16 comandos de escrita
podem ser enviados em sequência sem nenhum delay. O firmware do H3S não foi projetado
para receber 5-6 escritas em NVRAM em poucos segundos.

## 3. Problemas de código identificados

### 3.1. Sem cooldown entre escritas R1

O `_lock` serializa chamadas, mas não adiciona delay entre elas. Um agente pode
enviar `set_eq` → `set_anc_mode` → `set_sleep_mode` → `set_spatial_sound` em
menos de 1 segundo. O firmware pode não conseguir processar a segunda escrita
antes de terminar de gravar a primeira.

**Localização:** `mcp_server.py`, função `call_tool()`, linhas 412-436.

**Correção proposta:** adicionar cooldown mínimo (ex: 1-2 s) entre *qualquer* par
de escritas, e cooldown maior (3-5 s) após comandos que persistem em NVRAM.

### 3.2. Sem verificação de leitura (fire-and-forget)

A maioria dos handlers retorna "OK" sem verificar se o firmware aceitou o comando.
O `_DEAD` comment no código reconhece isso: "SET funciona como fire-and-forget,
mas não há como confirmar o estado."

Exemplos:
- `h_set_anc_mode`: envia `set_mode` e retorna "ANC -> 3" sem ler de volta.
- `h_set_eq`: envia `set_eq` e retorna "EQ set" sem ler de volta.
- `h_set_volume`: envia e retorna "Volume L=x R=y" sem ler de volta.

**Correção proposta:** para comandos críticos (ANC, EQ, volume, sleep mode),
adicionar read-back após a escrita e comparar. Se não bater, retornar aviso.

### 3.3. Dois caminhos para ANC (`set_anc_mode` vs `set_mode`)

Em `h3s_device.py` existem dois métodos:
- `set_anc_mode(mode)` → envia `bytes([0x17, 0x03, 0x01, 0x01, mode & 0xFF])`
- `set_mode(mode_bytes)` → envia bytes crus

O MCP usa `set_mode(ANCMode.ALL[idx])` que envia a constante de 5 bytes.
Mas `set_anc_mode` envia um payload diferente (com `mode & 0xFF`).

Isso é confuso e pode levar a comportamento inconsistente. Um deve ser o
canônico; o outro deve ser removido ou documentado como legado.

### 3.4. `set_ldac` classificado como DESTRUCTIVE mas `set_multipoint` não

`set_multipoint` documenta "Pode reiniciar o fone" mas é classificado como WRITE.
Isso significa que um agente pode chamá-lo sem confirmação explícita, e sem
cooldown. Se reiniciar o fone no meio de uma sequência, os comandos seguintes
falham silenciosamente.

**Correção proposta:** reclassificar `set_multipoint` e `set_spatial_audio` como
DESTRUCTIVE (ou pelo menos adicionar cooldown).

### 3.5. `_connect` pode reusar cliente morto

Se a conexão cai (ex: após set_ldac reiniciar o fone), `_device` ainda referencia
o cliente antigo. O `_connect()` verifica `is_connected` mas não tenta
reconectar se a conexão caiu durante uma operação.

**Correção proposta:** adicionar try/except no `_connect()` que tenta reconectar
se o cliente existente falhar.

### 3.6. `factory_reset` via BLE não funcionou

O comando retornou "Factory reset enviado" mas o fone não resetou. Possíveis causas:
- O firmware ignora o comando em certos estados.
- O comando precisa de um delay ou de um estado específico antes de ser enviado.
- O `notify_communication_way` precisa ser reenviado após o reset.

**Correção proposta:** documentar que `factory_reset` via BLE é não confiável e
que o reset de hardware (Volume+ + Volume- por 10 s) é o fallback garantido.

### 3.7. Sem modo read-only

Não existe forma de restringir o MCP a apenas leituras. Um agente (ou LLM)
pode freely escrever no fone sem nenhuma salvaguarda além da classificação de risco.

**Correção proposta:** adicionar variável de ambiente `QCY_READ_ONLY=1` que
bloqueia todas as escritas.

### 3.8. Sem rate limiting

O `_lock` serializa mas não limita a frequência. Um loop pode enviar 100 comandos
por segundo. O firmware não foi projetado para isso.

**Correção proposta:** adicionar rate limit mínimo (ex: 500 ms entre comandos)
no `_lock`.

### 3.9. `set_eq` sem validação de sucesso

O handler `h_set_eq` envia os offsets e retorna "EQ set" sem verificar se o
firmware aceitou. Se o firmware ignorar (como fez com ANC), o usuário não sabe.

**Correção proposta:** após `set_eq`, chamar `get_eq()` e comparar. Se não bater,
retornar aviso.

### 3.10. Sem rollback/transação

Se uma sequência de escritas falha no meio, não há como voltar ao estado anterior.
O usuário fica com configuração parcialmente aplicada.

**Correção proposta:** para operações multi-step, salvar o estado antes e oferecer
rollback em caso de falha.

## 4. Lições para o lançamento

1. **Nunca envie múltiplas escritas em sequência rápida.** O firmware do H3S
   grava em NVRAM e precisa de tempo entre escritas. Mínimo 1-2 s entre R1.

2. **Sempre verifique a leitura após escrever.** O H3S responde `status=0` para
   comandos que ignora. "OK" não significa "aplicado".

3. **Classifique corretamente o risco.** Se um comando pode reiniciar o fone ou
   mudar estado crítico, é R3, não R1. `set_multipoint` e `set_spatial_audio`
   precisam de reclassificação.

4. **O factory_reset via BLE não é confiável.** O reset de hardware (botões) é
   o fallback garantido. Documente isso claramente para usuários.

5. **Adicione cooldown a TODAS as escritas, não só às destrutivas.** O firmware
   precisa de tempo para gravar em NVRAM.

6. **Implemente modo read-only** para que usuários possam explorar sem risco.

7. **Rate limiting é obrigatório** quando um LLM pode chamar tools em loop.

8. **Teste em hardware real** antes de liberar para outros. O que funcionou em
   simulação pode não funcionar no fone.

9. **Documente quais comandos são fire-and-forget** e quais têm confirmação real.

10. **Nunca confie no "OK" do firmware.** Sempre leia de volta.

## 5. Ações recomendadas (para implementação futura)

- [ ] Adicionar cooldown mínimo (1 s) entre todas as escritas no MCP
- [ ] Adicionar read-back verification para set_anc_mode, set_eq, set_volume, etc.
- [ ] Reclassificar set_multipoint e set_spatial_audio como DESTRUCTIVE
- [ ] Implementar modo read-only (QCY_READ_ONLY=1)
- [ ] Adicionar rate limiting (500 ms) no _lock
- [ ] Corrigir _connect para reconectar se o cliente estiver morto
- [ ] Documentar que factory_reset via BLE é não confiável
- [ ] Remover ou documentar set_anc_mode (legado) vs set_mode (canônico)
- [ ] Adicionar aviso no app/GUI antes de enviar comandos persistentes
- [ ] Testar sequência de múltiplas escritas em hardware real antes do lançamento
