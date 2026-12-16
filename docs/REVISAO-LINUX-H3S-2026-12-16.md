# QCY H3S no Linux: análise do travamento e plano de migração

**16/12/2026 · Base [f1f946f](https://github.com/Deivisan/qcy-h3s-windows/tree/f1f946fc5bda5f614ba331bb3463f36a903bdbc5).** Revisão com o fone desconectado. O commit deste relatório não instala nem altera o controlador. O código de diagnóstico está separado, numa cópia local.

## Decisão

Manter o controle proprietário **desligado** até separar um possível travamento do fone de uma falha do aplicativo. Reproduzi situações nas quais o software perde uma resposta, aceita uma mensagem errada ou mostra sucesso sem resposta. Isso explica por que um comando pode *parecer* aplicado. Não prova por que o LED muda, nem que o programa danificou a memória do fone.

O [suporte oficial do H3S](https://support.qcy.com/support-center-h3s) associa três piscadas vermelhas ao fim de uma **restauração deliberada**. Não dá para interpretar qualquer sequência de piscadas espontâneas como reset. A FAQ não confirma que o sintoma descrito seja NVRAM corrompida.

## Evidência e limites

| Fonte | O que registra | Limite |
|---|---|---|
| [Mapa de botões](BOTOES.md) | Leitura de 15 triplas para a revisão observada. O botão ANC não foi identificado no mapa. | Um mapa lido em outubro não garante o estado de hoje. |
| [Falha de outubro](FALHA-TRAVAMENTO.md) | LED **fixo** sem cabo, comandos intermitentes, melhora após ciclo de alimentação. Leitura posterior do mapa e de vários ajustes sem desvio evidente. | A hipótese de travamento transitório é plausível, não conclusiva. O áudio mudo por driver no Windows é outro incidente. |
| [Pós-incidente de novembro](POST-MORTEM-02-11.md) | Sessão com várias escritas, estado anômalo e relato de recuperação. | Atribui o problema a gravações persistentes, mas não apresenta integridade da memória antes/depois nem nexo causal. |
| Relato atual | Vermelho **intermitente**, comandos às vezes ignorados, melhora temporária com o carregador. | Falta cadência, se havia cabo e carga, e comportamento com todos os clientes fechados. Não é automaticamente a mesma falha. |

## Achados no código original

1. **P0 · O retorno não equivale a efeito.** [send, linhas 210–247](../h3s_device.py#L210-L247) envia fragmentos GATT sem resposta ATT e só depois inicia a espera RCSP. O timeout vira `None`. [Handlers MCP](../mcp_server.py#L165-L218) descartam esse resultado em vez de exigir a confirmação correspondente. Com um dispositivo fictício que retorna `None`, o handler de volume devolveu os valores solicitados como se a operação tivesse dado certo. A [documentação do Bleak](https://bleak.readthedocs.io/en/latest/api/client.html) distingue enfileirar uma escrita de aguardar uma resposta. Nem um ACK comprova aplicação persistente ou efeito acústico.
2. **P0 · Identidade e concorrência.** [Conexão MCP](../mcp_server.py#L62-L104) pode voltar à busca após falha no alvo configurado; [varredura](../h3s_device.py#L976-L1042) aceita marcadores amplos e até atribui nome de H3S a um anúncio sem nome. Endereço do áudio clássico não é endereço GATT. O serviço de controle e suas duas características são candidatos históricos desta unidade, não identificação de produto por si. O lock da GUI e o do MCP operam em processos distintos. [Quarentena](../mcp_server.py#L394-L438) só se aplica após o handler destrutivo completar; não cobre exceção, outros processos ou toda escrita. Não há evidência de um intervalo mágico seguro.
3. **P0 · Correlação e limpeza.** [Notificações](../h3s_device.py#L182-L208) removem a pendência pela sequência, sem exigir tipo de resposta ou operação. Com a mesma sequência, um comando recebido resolveu a espera errada. Uma exceção simulada no envio deixou uma pendência viva. Como o prazo só envolve a espera posterior, uma escrita bloqueada não é coberta. Após falha ambígua, interromper o fluxo, invalidar a sessão e nunca repetir automaticamente.
4. **P1 · Reassemblagem.** O cabeçalho dividido em dois fragmentos produziu zero mensagens no original. [Packet.decode](../rcsp.py#L55-L99) acessou posição inexistente diante de corpo curto. [parse_tlv](../rcsp.py#L167-L183) preserva o prefixo de uma lista incompleta. No [mapa de teclas](../h3s_device.py#L896-L915), o laço ignora restos e o [remapeamento](../h3s_device.py#L712-L731) regrava a lista toda. Não aceitar leitura parcial, duplicada ou sem a ação solicitada. A regra das 15 entradas vale apenas para o mapa conhecido.
5. **P1 · Semântica dos controles.** [ANC](../h3s_device.py#L261-L276) tem nível legado 0–2 e índice de interface 0–7; não são intercambiáveis. No EQ, preencher bandas ausentes com zero inventa um estado. A [GUI](../main_window.py#L466-L475) aplica um preset ao selecioná-lo. O [worker](../ble_worker.py#L200-L273) já faz algumas releituras, o que o MCP não replica; um eco ainda não comprova o som efetivo. A nova prévia separa escolha e ação.
6. **P1 · Linux não é apenas trocar a política de asyncio.** [app.py](../app.py#L95-L106) e [ble_worker.py](../ble_worker.py#L41-L48) chamam uma política do Windows. WinRT, diagnóstico de endpoint/registro, formato, efeitos e o empacotamento Windows não são o backend de áudio do Linux. A [outra base Linux](https://github.com/Deivisan/qcy-toolkit/tree/c02d21060b2aa7dbfe151111438eb02f4469d3fb) segue SPP/RFCOMM: não reutilizar automaticamente seus índices, identificadores ou frames em RCSP/GATT.

## O que a cópia local resolve

| Área | Entrega | Ainda não validado |
|---|---|---|
| Inicialização | `python3 app.py preflight` no Linux entra antes de Qt e Bleak. Painel GTK4 opcional, com saída em terminal sem tela. | Pacote instalável e aplicação original no Windows. |
| Estado | Só mediante opção explícita, consulta propriedades já expostas pelo BlueZ, com endereço do host e nome exato, sem descoberta. Verifica novamente a conexão; desconhecido é diferente de desligado. | Nomes efetivos, perfil, bateria e endpoints desta unidade. Um nome compatível não autentica hardware. |
| Interface | Em `ui --demo`, ANC, jogo e dez bandas são prévias locais, não alteram som nem persistem. | Comandos reais, microfone, codecs, volume e feedback físico. |
| Transporte | Reassemblagem limitada, validação de corpo, operação, tipo, sequência e status. Prazo inclui os fragmentos; erro e cancelamento limpam a espera. Mapas incompletos não são reutilizados. | Todos os testes de transporte foram simulados. O limite de tamanho é do decodificador de controle, não uma especificação do firmware. |
| MCP | No Linux, somente pré-checagem e consultas de host. Sem conexão do fabricante nem chamadas de alteração. Leituras reais exigem habilitação e alvo explícitos. | Teste com SDK simulado, não uma sessão MCP instalada. O caminho Windows original de interface não foi certificado. |

### Verificação reproduzível na cópia local

```sh
python3 -B app.py preflight
python3 -B app.py status --demo
python3 -B app.py ui --demo
python3 -B -m unittest discover -s tests
```

**30 testes Python passaram**, entre eles os 12 do diagnóstico de host compartilhado. Conferi abertura, atualização e fechamento do painel com GTK4 em tela virtual e a opção textual sem tela. O ambiente de teste tinha rede isolada, checkouts somente leitura e nenhum barramento do host ou dispositivo físico montado. O rastreamento não mostrou socket Bluetooth, acesso a dispositivos de áudio, USB ou entrada nem execução dos utilitários de controle. Não houve compilação, instalação, reprodução de áudio, gravação ou conexão com o fone.

## Triagem para a unidade física, se voltar a ocorrer

1. Não reabrir o controlador legado nem iniciar recuperações automáticas. Anotar padrão e intervalo do LED, cabo conectado ou não, nível informado pelo app oficial se disponível, som e resposta dos botões físicos. Não acelerar a investigação repetindo comandos.
2. Distinguir: **botões e LED anormais mesmo sem aplicativo ou computador** dão prioridade à avaliação da unidade e da alimentação; **botões normais e falha só no PC** pedem primeiro conferência do perfil, saída e conexão. Uma falha de microfone/HFP não demonstra que o controlador do LED travou.
3. Para comparação futura, usar apenas controles físicos normais ou o aplicativo oficial, um cliente por vez. Não forçar conexão, redefinição ou atualização com a unidade instável. Se houver aquecimento anormal, deformação ou odor, interromper uso e carga. Se persistir, [suporte da QCY](https://support.qcy.com/support-center-h3s). A restauração de fábrica da FAQ altera configurações e pode exigir novo pareamento; não é pré-requisito nem foi executada.
4. Só considerar paridade de controle após documentação específica ou amostras autorizadas e consistentes de identificação e resposta, sem teste por tentativa e erro. Exigir um único proprietário da sessão, recusa de filas durante falha, validação da leitura independente, distinção entre solicitado/entregue/confirmado/desconhecido e nenhuma repetição automática de escrita.

Referências de integração: [BlueZ Device1](https://github.com/bluez/bluez/blob/master/doc/org.bluez.Device.rst), [Battery1](https://bluez.readthedocs.io/en/latest/battery-api/), [WirePlumber](https://pipewire.pages.freedesktop.org/wireplumber/daemon/configuration/bluetooth.html).
