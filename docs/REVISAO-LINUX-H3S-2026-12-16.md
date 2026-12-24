# QCY Toolkit no Linux: compatibilidade, diagnóstico e critérios de aceite

**16/12/2026 · Base [c02d210](https://github.com/Deivisan/qcy-toolkit/tree/c02d21060b2aa7dbfe151111438eb02f4469d3fb)**

**Conclusão:** separar áudio do sistema, controle proprietário e eventos de teclas. Estar conectado pelo Bluetooth não demonstra que um comando foi entregue, que o efeito foi aplicado ou que o microfone funciona. O diagnóstico pode ser útil mesmo sem suporte comprovado ao controle proprietário.

Este commit contém somente o relatório. A implementação de diagnóstico citada abaixo foi testada em cópia isolada; não está instalada nem substitui os comandos desta branch.

## O que a base realmente oferece

| Camada | Evidência no commit | Decisão |
|---|---|---|
| Áudio do host | [Configuração do WirePlumber](config/wireplumber/51-qcy-h3s-bt.conf) e [guia do microfone](docs/MIC-SETUP-FINAL.md) descrevem A2DP para reprodução e HFP para conversação em uma configuração específica. | Conferir o perfil realmente ativo e os endpoints presentes. Não generalizar peculiaridades do adaptador a outros kernels. |
| Controle proprietário | O [README](README.md) apresenta SPP como funcional; o [histórico técnico](AGENTS.md) questiona a confirmação. O [wrapper](bin/qcy-ctl) chama um emissor nativo. | Tratar como experimental. Sucesso local ou conexão Bluetooth não comprovam interpretação de uma mensagem pelo H3S. Não alternar automaticamente SPP, BLE e USB. |
| Distribuição | O artefato nativo versionado é ELF x86-64. A fonte indicada para reconstrução não integra essa árvore, e a camada importada por [ble-qcy.ts](src/lib/ble-qcy.ts) também não está versionada. | Um clone limpo não reproduz a cadeia de controle descrita. Não depender do executável para mostrar ajuda, estado ou bateria. |
| Interface | O [CLI principal](src/index.ts) tem ações ainda demonstrativas e o caminho registrado para a GUI em [package.json](package.json) não existe neste commit. | Não anunciar daemon ou interface como prontos até validar os caminhos de entrada. |
| Eventos | [evtest](src/cli/evtest.ts) simula eventos. A versão [real](src/cli/evtest-real.ts) usa operação de escrita no caminho de leitura e mistura estrutura de 24 bytes com posições de 16. | Eventos simulados devem vir identificados. Validar ABI, tipo e código com fixtures antes de considerar suporte físico. |

## Prioridades de manutenção

1. **Conexão e bateria.** [status.ts](src/cli/status.ts#L102-L125) considera conectado quando a consulta devolve texto. Um aparelho conhecido pode continuar na lista mesmo desligado. [ble-qcy.ts](src/lib/ble-qcy.ts#L85-L99) converte ausência de leitura em 0% e duplica o percentual em dois lados. Consultar [Device1.Connected](https://github.com/bluez/bluez/blob/master/doc/org.bluez.Device.rst) e tratar [Battery1.Percentage](https://bluez.readthedocs.io/en/latest/battery-api/) ausente como desconhecido. Para este headset, apresentar somente o dado efetivamente disponível.
2. **Roteamento.** Evitar nomes de placas, microfones, adaptadores ou eventos fixos. Preferir saída JSON do host e correspondência exata da placa. Não confundir monitor de saída com microfone. Não usar ausência de informação como permissão para alternar perfil. A captura real de voz é outro teste e exige consentimento.
3. **Sem efeitos colaterais no diagnóstico.** Consulta de status não deve ligar rádio, mudar confiança ou pareamento, ativar captura, alterar ganho, definir a fonte padrão nem reiniciar a pilha de áudio. Separar recuperação de observação. O [perfil](src/cli/profile.ts) e as rotinas de recuperação são intervenções, não pré-checagens.
4. **Mapa de ações.** No wrapper, os valores numéricos de ANC têm colisões com os aliases; a ordem de próxima/anterior diverge entre os caminhos de música. Não basta trocar os números: falta comprovar a semântica do transporte. Preferir nomes inequívocos. Para teclas do host usar a [tabela Linux](https://github.com/torvalds/linux/blob/master/include/uapi/linux/input-event-codes.h) e a [ABI de input](https://www.kernel.org/doc/html/latest/input/input.html).
5. **Transporte e erros.** Uma notificação de corpo vazio passou pelo parser antigo na simulação. Validar tamanho mínimo e exato e distinguir recepção parcial, dados extras e ausência de resposta. Limitar esperas; não repetir automaticamente ações cujo efeito seja desconhecido.
6. **Perfis e automação.** Padronizar a origem dos ajustes: o exemplo de configuração em código e o perfil ativo documentado não concordam sobre mSBC. Verificar capacidade e compatibilidade antes de cogitar mudanças. A [documentação do WirePlumber](https://pipewire.pages.freedesktop.org/wireplumber/daemon/configuration/bluetooth.html) separa propriedades do monitor e regras de dispositivos. Permissões de [udev](https://www.freedesktop.org/software/systemd/man/latest/udev.html) não são necessárias para testes de eventos sintéticos.

## Resultado do protótipo Linux isolado

- **Sem fone:** pré-checagem local, simulação com identificação explícita, painel GTK4 com alternativa textual, validação local de ações sem envio, decodificação de fixtures de teclas e recusa de operações ativas nas entradas revisadas.
- **Host, apenas com opção explícita:** consultar nome e conexão já conhecidos pelo BlueZ, bateria quando disponível e metadados do servidor de áudio local. Se o vínculo cair durante a amostra, descartar leituras dependentes. Usar um alvo configurado, nunca escolher o primeiro dispositivo encontrado. O nome é um filtro de consistência, não prova de identidade.
- **Não certificado:** controle real de ANC, EQ, jogo, volume, mudanças de perfil, microfone, teclas físicas, firmware, codecs, versão ou recuperação. Não houve pareamento, descoberta, gravação, instalação ou troca de driver.

### Testes

**12 testes Python + 6 testes Bun passaram** na cópia isolada. Cobriram alvo inválido, modelo divergente, bateria ausente versus zero, desconexão durante a leitura, perfis e fontes inesperados, timeout sem repetição, eventos sintéticos de 16/24 bytes, parser, consistência das entradas Bash e Bun, recusa de operações ativas e execução sem dependência do emissor. O painel foi aberto, atualizado e fechado em tela virtual. A suíte rodou sem acesso à rede do host, ao barramento de sistema e aos dispositivos físicos.

### Antes de promover uma versão para uso real

1. Com autorização e estado estável, comparar o que o host já mostra e o que o diagnóstico relata, sem iniciar conexão. Ausência de endpoint não equivale a falha física.
2. Separar reprodução, entrada de voz e controle do produto. Um cartão anunciado não atesta som útil, e um perfil não determina sozinho o codec negociado.
3. Se os controles físicos falharem mesmo sem o software, priorizar [suporte oficial do modelo H3S](https://support.qcy.com/support-center-h3s) em vez de insistir em rotinas de reparo.
4. Só considerar controle proprietário após evidência específica de compatibilidade e respostas verificáveis. Não anunciar sucesso com base em um envio sem confirmação.

Referências adicionais: [busctl](https://www.freedesktop.org/software/systemd/man/latest/busctl.html), [pactl](https://github.com/pulseaudio/pulseaudio/blob/master/man/pactl.1.xml.in).
