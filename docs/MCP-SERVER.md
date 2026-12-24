# Servidor MCP (BLE RCSP) — Linux e Windows

`mcp_server.py` na raiz é a interface MCP (stdio) do núcleo `qcy_h3s`.
As regras de segurança valem para qualquer cliente:

- **um comando por vez** (lock global) e pacing no `WriteGuard` (1,5 s entre
  escritas; `QCY_WRITE_INTERVAL` ajusta);
- **`QCY_READ_ONLY=1`** recusa qualquer tool de escrita antes de conectar;
- **destrutivos** (`set_ldac`, `set_multipoint`, `set_spatial_audio`,
  `reset_default`, `clear_pair`, `factory_reset`) exigem `confirm="NOME_EM_MAIUSCULAS"`
  e aplicam quarentena + desconexão;
- **read-back** em ANC, EQ, game mode e tone volume; o resto é fire-and-forget
  e a resposta do tool diz isso;
- falha no endereço configurado **não** cai para scan de outro aparelho.

## Configuração

```powershell
$env:QCY_H3_BLE_ADDRESS = "AA:BB:CC:DD:EE:FF"   # endereço BLE/GATT (≠ MAC clássico no Windows)
python mcp_server.py
```

```bash
export QCY_H3_BLE_ADDRESS="AA:BB:CC:DD:EE:FF"
python3 mcp_server.py
```

Sem `QCY_H3_BLE_ADDRESS`, o servidor procura e exige **exatamente um** QCY
H3/H3S identificado por nome ("qcy"/"h3"/"h3s"/"kcey"). Não use o MAC clássico
do áudio como endereço GATT. No Linux, `bluetoothctl`/scan podem mostrar o
endereço LE; valide com `qcy state` quando for testar (não testado ainda no
Linux até 24/12/2026).

## Ferramentas

Leitura: `get_state`, `get_battery`, `get_mode`, `get_game_mode`, `get_eq`,
`get_ldac`, `get_multipoint`, `get_spatial_sound` (+ tools que honestamente
dizem "não suportado" porque o firmware não responde GET).

Escrita reversível: ANC (0..7), game mode, volume, balance, tone volume,
spatial sound, wear, touch tone, AI ANC, sleep/focus/privacy, adapt/env, LED,
luz, `set_button_func` (regrava o mapa completo), EQ, música, tone, sync_time.

Destrutivos: `set_ldac`, `set_multipoint`, `set_spatial_audio`,
`reset_default`, `clear_pair`, `factory_reset` (este último não confiável via
BLE — fallback VOL+ + VOL- 10 s).

Ver `docs/COMANDOS-DESTRUTIVOS.md` antes de usar.