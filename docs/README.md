# Central de documentação

Documentação organizada para usuários da beta e para quem está investigando o
protocolo BLE.

## Para usuários

- [Instalação e primeiros passos](../README.md#baixar-e-começar)
- [Compatibilidade: QCY H3 e H3S](COMPATIBILIDADE.md)
- [Perguntas frequentes e solução de problemas](FAQ.md)
- [Como testar e relatar resultados da beta](TESTES-BETA.md)
- [Baixar release](https://github.com/Deivisan/qcy-h3s-windows/releases)

## Para desenvolvimento e engenharia reversa

- [O que o firmware responde](PROTOCOLO-LEITURAS.md)
- [BLE e conexão no Windows](BLUETOOTH-WINDOWS.md)
- [Mapeamento dos botões físicos](BOTOES.md)
- [Cortes de áudio no A2DP: o que foi medido](AUDIO-CORTES.md)
- [Codecs no Windows: LDAC pago, AAC grátis e o driver que zerou o som](CODECS-WINDOWS.md)
- [Qualidade máxima: a escada do AAC de 160k ao lossless](QUALIDADE-MAXIMA.md)
- [Travamento: LED vermelho fixo e botões mortos](FALHA-TRAVAMENTO.md)
- [Post-mortem: fone travado após comandos BLE (01-02/11)](POST-MORTEM-02-11.md)
- [Estudo: QCY H3S — firmware, protocolo e lições](ESTUDO-QCY-H3S.md)
- [Auditoria de comandos destrutivos](COMANDOS-DESTRUTIVOS.md)
- [Servidor MCP opcional e endereço BLE](MCP-SERVER.md)
- [Monitor de cortes no A2DP](../tools/monitor_a2dp.ps1) (`pwsh -File tools/monitor_a2dp.ps1 -Minutes 10`)
- [Triagem de áudio mudo](../tools/audio_doctor.py) (`python tools\audio_doctor.py`)
- [Formato do endpoint: rate e bits](../tools/audio_format.py) (`python tools\audio_format.py`)
- [Aprimoramentos de áudio do Windows](../tools/audio_enhancements.py) (`python tools\audio_enhancements.py --off`)
- [Código e testes](../tests/)

## Capturas de tela

As imagens em [`images/`](images/) são prévias da interface. As capturas do
painel usam estado visual demonstrativo, não uma conexão BLE ativa. O endereço
da captura de busca é fictício/mascarado.
