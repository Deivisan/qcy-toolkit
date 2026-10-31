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
