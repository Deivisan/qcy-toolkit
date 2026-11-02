# Histórico de versões

## Não lançado

- `docs/CODECS-WINDOWS.md`: por que LDAC é pago no Windows, os três limites reais
  deste hardware (AAC 160k do fone, dongle BARROT <200 kbps) e as opções grátis.
- `docs/QUALIDADE-MAXIMA.md`: a escada de qualidade com bits/s, custo e
  pré-requisito de cada degrau — stock AAC, cabo USB-C 24/96, A2DPWB com dongle
  Realtek, Alternative A2DP (US$ 9,99) e Arch + PipeWire. Inclui o SDP real do
  H3S (SBC/AAC/LDAC 96 kHz) e o fato de o fone não ter jack 3,5 mm.
- `tools/audio_enhancements.py`: liga/desliga os aprimoramentos de áudio do
  endpoint (`Disable_SysFx`) pela API de propriedades do MMDevice — a chave de
  registro equivalente é protegida e recusa escrita até como admin.
- `tools/audio_format.py`: lê e troca o formato padrão do endpoint (rate/bits),
  com backup e `--restore`. Serve para o teste A/B 44,1 × 48 kHz.
- Diagnosticado o áudio mudo de 01/11/2026: **Alternative A2DP Driver 1.8.3.1 com
  trial expirado** deixa `Opened=1`, `Error=0`, bitrate normal e nenhum som.
- `tools/audio_doctor.py`: triagem em um comando (driver, endpoint, pico).
- `tools/monitor_audio_gaps.py`: `pick_endpoint` passa a ignorar endpoints
  `NotPresent` — antes media o morto e acusava `FONTE` falso.

## 0.1.1-beta — 2026-10-30

- README reorganizado para usuários e desenvolvedores, com atalhos, limitações,
  privacidade e solução de problemas.
- Capturas reais da interface adicionadas; estados de demonstração identificados
  e endereço Bluetooth mascarado.
- Documentada a compatibilidade-alvo com QCY H3 padrão e H3S, separando o modelo
  testado em hardware (H3S) do H3 padrão ainda pendente de validação física.
- Criados FAQ, roteiro de teste beta e formulário de bug.

## 0.1.0-beta — 2026-10-30

Primeira beta pública para validação em outros computadores Windows.

- Interface renovada em tema escuro grafite/verde-água, com cartões, estados de
  conexão e bateria, ícones vetoriais e feedback visual.
- Símbolo original em SVG e ícone Windows gerado do mesmo artwork.
- Ajuda integrada, atalhos de teclado e animação de entrada discreta.
- Fluxo BLE e equalizador testados no QCY H3S do projeto.
- Compatibilidade com QCY H3 padrão ainda não confirmada.
- Modos de áudio e comandos sem suporte verificado não são apresentados.

### Limitações conhecidas

- O H3S é o único modelo validado em hardware nesta versão.
- A comunicação BLE e disponibilidade de leitura dependem do adaptador,
  firmware e estado do pareamento no Windows.
- Não é um aplicativo oficial da QCY.
