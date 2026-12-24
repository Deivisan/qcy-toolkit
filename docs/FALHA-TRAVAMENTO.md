# Travamento do H3S: LED vermelho fixo e botões mortos

Medido no QCY H3S real deste projeto, firmware `30 03 00 01 08`, em 30/10/2026.
Complementa [BOTOES.md](BOTOES.md) e [COMANDOS-DESTRUTIVOS.md](COMANDOS-DESTRUTIVOS.md).

## Sintoma

- LED vermelho fixo **sem** cabo de carga conectado.
- Botões físicos de volume (e às vezes o ANC) não respondem.
- O fone continua pareado/anunciando, mas não obedece ao controle.
- Destrava ao conectar e desconectar o USB-C, ou com reinício forçado.

## O que o fabricante diz

Manual oficial (QCY H3/H3S):

| LED | Estado |
|---|---|
| Branco piscando a cada 10 s | conectado |
| **Vermelho fixo** | **carregando** |
| Branco fixo | carga completa |
| Vermelho e branco alternando | modo de pareamento |

Ou seja: vermelho fixo é o estado de **carga**. Se ele aparece sem carregador,
o gerenciador de energia do firmware ficou preso nesse estado - e o mesmo
controlador que trata os botões parou de atender.

Documentação de terceiros descreve o mesmo quadro como "controlador travado":

> Se o LED vermelho não apagar depois de carregar, o controlador pode estar
> congelado. Conecte ao carregador; se em 5 min não mudar para branco, faça um
> reinício forçado segurando o botão de energia por 10 s.

## Recuperação, em ordem

1. **Reinício forçado**: segure o botão multifunção por 10 s.
2. **Ciclo de carga**: conecte o USB-C por alguns segundos e desconecte.
3. **Redefinição de fábrica** (oficial): fone ligado, segure **VOL+ e VOL- por
   10 s** até o LED piscar vermelho 3 vezes. Apaga o pareamento.
4. Se nada disso funcionar e o LED não sair do vermelho com o carregador
   conectado: é proteção de bateria, deixe carregando com fonte de 5 V.

## Foi o aplicativo que corrompeu o fone?

Evidência coletada nesta unidade depois do episódio, tudo por leitura:

| Item | Valor lido | Interpretação |
|---|---|---|
| Mapa de botões (`GET_ADV_INFO` tipo 2) | idêntico ao de fábrica (ver BOTOES.md) | não houve remapeamento |
| EQ (`0x22`) | 10 bandas em `0` | padrão |
| Áudio espacial (`0x2D`) | `2d 01 00` (off) | não está em 360° |
| Modo de música (`0x2E`) | `2e 01 00` (Music) | padrão |
| Game mode (ADV tipo 5) | `01` (normal) | off |
| LDAC (`0x23`) | `23 01 00` | off |
| Bateria (ADV tipo 0) | `64 00 00` (100%) | não é bateria fraca |
| Versão (`0x30`) | `30 03 00 01 08` | firmware inalterado |

Nenhuma configuração persistida pelo aplicativo explica um LED vermelho fixo.
O LED do H3S **não é controlável** por aqui: `0x12`, `0x35` e `0x36` dão timeout
na leitura, então não existe caminho para "acender o vermelho" e confirmar.

O que **pode** ter contribuído, e continua sendo hipótese:

- `set_ldac` reinicia o fone de verdade (medido). Comando enviado durante o
  reinício deixa o firmware em estado atravessado.
- `0x24` (multiponto) lido como `01` = **ligado**. O próprio código avisa que
  esse comando pode reiniciar o fone.
- Duas conexões BLE concorrentes (processo órfão do `mcp_server.py`) já foram
  observadas neste projeto.

Nada disso grava estado permanente que sobreviva a um ciclo de energia - e o
fone voltou sozinho depois do ciclo de USB. Por isso a conclusão é **travamento
transitório do firmware**, não corrupção.

## Regra prática para os testes

- Não empilhe comandos em cima de um reinício (`set_ldac`, `0x24`).
- Um cliente BLE por vez.
- Se o fone parar de responder, **não** conclua "brick": tente o ciclo de USB
  antes de qualquer reset de fábrica, porque o reset apaga o pareamento.

## 01/11/2026 — "fone mudo" que não era o fone

Episódio novo, mesma cara de travamento: microfone funcionando, Chrome com
sessão ativa, **nada** saindo no ouvido, botões reclamando e "às vezes parece
apagado". Nada disso era o firmware.

O que a medição mostrou antes de qualquer comando no fone:

| Camada | Leitura | Conclusão |
|---|---|---|
| Sessão do Chrome | rota no endpoint do fone, volume 1.0, mute 0 | player ok |
| Endpoint A2DP | pico 0.32 com o YouTube tocando | Windows entregando |
| Driver `AltA2DP\...\Current` | `Codec=2`, `Bitrate=158625`, `Opened=1`, `Error=0` | "tudo verde" |
| Saída audível | nenhuma | o problema estava **abaixo** do Windows |

Causa: **Alternative A2DP Driver 1.8.3.1 (Luculent) com trial expirado**. Ele
mantém o stream aberto, reporta bitrate e simplesmente para de passar áudio —
sem erro, sem evento, sem log. Removido o pacote (voltou o driver da Microsoft),
o som voltou na hora. Detalhes em [CODECS-WINDOWS.md](CODECS-WINDOWS.md).

Ordem de triagem que passou a valer (e que o `tools/audio_doctor.py` executa):

1. driver alternativo instalado? (`Get-Service AltA2DP`, `pnputil /enum-drivers`)
2. existe endpoint **ativo** com o nome do fone? qual é o padrão?
3. pico no endpoint durante um tom — se > 0.15, o PC está entregando;
   o problema é do fone.
4. só então ir para firmware (LED, botões, reset).

Duas correções de método que vieram desse dia:

- `play_tone` com `tone_id=1` **não foi audível** nesta unidade nem depois da
  troca de driver. Não use esse tom como prova isolada de "saída morta"; use o
  prompt de ANC (`set_anc_mode`) ou `find_earphones`.
- O firmware estava com LDAC ligado (`0x23=1`) enquanto o driver nunca ofereceu
  LDAC (`Ldac*` todos `0` em `Capability`). Foi desligado via `set_ldac(False)`,
  confirmado `0x23=0` — bandeira ligada sem codec não melhora nada e só cria
  estado inconsistente.

## 24/12/2026 — LED vermelho intermitente e "só volta no carregador"

Relato atual do Deivi: depois das sessões de engenharia reversa o H3S às vezes
apresenta **LED vermelho intermitente** e comandos ignorados; conectar no
carregador por um instante traz o fone de volta. **Nada foi tocado no fone
nessa data** (só leitura de `bluetoothctl info`: conectado, bateria 70%).

O que o manual oficial diz (QCY H3S, out/2025):

| LED | Significado oficial |
|---|---|
| vermelho piscando **a cada 10 s** | bateria baixa |
| vermelho fixo | carregando |
| branco fixo | carga completa |
| vermelho e branco alternando | modo de pareamento |
| vermelho pisca 3 vezes | fim de reset de fábrica **deliberado** (VOL+ + VOL- 10 s) |

E o suporte QCY: se não ligar depois de carregar, contatar a assistência.

O que **outros usuários** relatam (mesma linha QCY H3, Reddit
r/audiofiliabrasil): "desliga sozinho, luz vermelha constante", não reseta
pelos botões, **"colocar no carregador e tirar desbloqueia"**, e "acho que a
atualização de firmware resolveu". Ou seja: o sintoma de travar em estado de
energia/controle e destravar com ciclo de USB-C **não é exclusivo da nossa
unidade nem do nosso app** — é um defeito conhecido da linha.

Leitura honesta:

- **Provado:** o firmware às vezes fica preso (LED/energia/botões); ciclo de
  USB-C ou reset de hardware recupera; o mapa de botões e configurações
  voltaram ao padrão em episódios anteriores; não há evidência de NVRAM
  corrompida.
- **Não provado:** que a causa seja "corrupção por escritas BLE". O nó do SoC
  (JL7018F6, PMU de carga interno até 200 mA; chip genérico JL701N/AC701N)
  tem histórico de travas de firmware/watchdog documentadas pela JieLi. O
  nosso app antigo **sim** mandava rajadas sem cooldown (fator de risco real).
- **O que mudou no repo:** o `WriteGuard` (qcy_h3s/safety.py) agora impõe
  intervalo mínimo de 1,5 s entre escritas, quarentena de 8–15 s depois de
  `set_ldac`/`set_multipoint`/reset, bloqueio total em `QCY_READ_ONLY=1`, e
  read-back nos comandos críticos. Nunca empilhar comandos durante reinício.

Triage para o próximo episódio (anotar antes de mexer):

1. O LED pisca **a cada 10 s** (bateria baixa no manual) ou em outro padrão?
   Tem cabo conectado? Qual bateria o app oficial mostra?
2. Botões físicos respondem **sem** PC/app? Se não respondem nem fora do PC:
   prioridade é alimentação/firmware; ciclo USB-C e reset de hardware
   (VOL+ + VOL- 10 s) primeiro; reset de fábrica só se aceitar reparear.
3. Se botões normais e falha só no PC: conferir perfil/fonte/saída antes de
   culpar o fone.
4. Considerar atualizar o firmware pelo app oficial QCY (o relato do H3 cita
   update como solução) — **só com o fone estável e autorização**.
5. Não usar o controlador BLE antigo/MCP em loop durante o episódio.

Ver `docs/CHIP-JL7018F.md` §3 e `docs/REVISAO-TRAVAMENTO-LINUX-2026-12-16.md`.
