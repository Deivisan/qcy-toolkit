# BLE no Windows: conexão já conhecida e estado do fone

> **Atualização de 01/11/2026:** as medições de codec/bitrate deste documento
> foram feitas com o **Alternative A2DP Driver 1.8.3.1** (Luculent), que foi
> **removido** da máquina. O trial expirou e o sintoma foi áudio mudo com
> `Opened=1`, `Error=0` e bitrate normal — ver
> [CODECS-WINDOWS.md](CODECS-WINDOWS.md). Hoje o A2DP é o driver da Microsoft
> (SBC/AAC); as chaves `AltA2DP\Parameters\Devices\Current` são históricas.


## O problema reproduzido

O H3S já foi conectado com sucesso a um endereço BLE previamente identificado,
mesmo quando o `BleakScanner.discover()` não encontrava anúncio do fone. Com o
endereço em forma de `str`, o Bleak/WinRT inicia uma descoberta implícita antes
de conectar e retorna `BleakDeviceNotFoundError` se o headset está conhecido,
mas não está anunciando.

O endereço clássico exibido pelo Windows pode ser diferente e não deve ser
usado como endereço GATT BLE. Endereços identificadores foram omitidos desta
documentação pública.

## Caminho aplicado

1. Se o app já tem um link BLE ativo, o diálogo de scan mostra esse link em
   primeiro lugar e não inicia outra descoberta.
2. Para dispositivos recebidos pelo scan, preservar o `BLEDevice` do Bleak e
   passá-lo ao `BleakClient` (evita uma segunda descoberta implícita).
3. Após uma conexão bem-sucedida, guardar localmente o último endereço BLE usado.
   Em buscas futuras, oferecer esse endereço como fallback e construir um
   `BLEDevice` WinRT para resolver o cache sem depender de novo anúncio.
4. A tentativa de conexão, e não a presença no scan ou o pareamento clássico,
   determina se o link GATT está realmente disponível.

O endereço salvo fica nas configurações locais do aplicativo no perfil Windows
do usuário; não é enviado para servidor algum. Uma instalação nova não contém
MAC de headset embutido.

O callback de desconexão do Bleak recebe o cliente que caiu. O worker associa
esse callback à instância que abriu a conexão; callback atrasado de uma conexão
antiga não pode apagar uma conexão nova.

## Verificação feita

Em 30/10/2026, com o H3S fora do scan BLE:

- conectar pelo endereço salvo como `str`: `BleakDeviceNotFoundError`;
- conectar com `BLEDevice` WinRT construído a partir do endereço salvo: sucesso;
- handshake RCSP: sucesso;
- leitura ANC: `0`;
- leitura de modo de áudio `0x2E`: `0`;
- leitura de bateria: `90%`;
- desconexão explícita: cliente desconectado.

## Qual codec está tocando de verdade (30/10/2026)

O flag de LDAC no fone e o codec negociado pelo Windows são coisas separadas, e
as duas precisam ser lidas:

| Fonte | Leitura | Significado |
|---|---|---|
| RCSP `GET 0x23` | `23 01 00` (duas leituras) | LDAC **desligado** no fone |
| RCSP `GET 0x24` | `24 01 01` (duas leituras) | multiponto **ligado** |
| `HKLM\...\Services\AltA2DP\Parameters\Devices\Capability\<mac>` | `Codec=3`, `Ldac*` todos `0` | o driver vê **SBC+AAC**; LDAC nem é oferecido |
| `...\Devices\Current\<mac>` | `Codec=2`, `Bitrate=159000`, `Opened=1`, `Error=0`, `ScoActive=0` | tocando **AAC ~159 kbps**, sem erro, microfone fechado |

### O AAC já está no teto do próprio fone

O `Capability` do dispositivo oferece `AacBitrate=158720` e `AacPeakBitrate=160500`;
o `Current` negocia `AacBitrate=158720` e transmite `159000`. **Não há para onde
subir em AAC** - o limite é do firmware do fone, não do driver.

Amostragem de 90 s com áudio tocando (`Current` lido a cada 5 s):

```
21:32:14 codec=2 bitrate=159000 opened=1 err=0 sco=0
21:32:19 codec=2 bitrate=158625 opened=1 err=0 sco=0
...  (oscila só entre 158625 e 159000, sempre opened=1, err=0)
21:33:40 codec=2 bitrate=159000 opened=1 err=0 sco=0
```

Nenhuma queda de stream e nenhum erro nesse intervalo. Ou seja: corte
intermitente nesse cenário **não** vem de bitrate alto - 159 kbps é baixo para
A2DP e o stream estava estável.

### O que sobra para melhorar

| Caminho | Ganho | Custo |
|---|---|---|
| LDAC (`0x23=1`) | 330/660/990 kbps | fone reinicia, A2DP cai, e o fabricante do dongle BARROT declara limite de <200 kbps |
| AAC em 48 kHz em vez de 44,1 kHz | elimina o reamostramento (o Windows mixa em 48 kHz/16 bits) | depende do driver honrar `Next\AacSamplingFrequency`; exige reconectar |
| Trocar o dongle | resolve o teto de banda | hardware |

Consequência prática: com `0x23=0` o LDAC não entra no A2DP, então não existe
motivo para o driver ficar preso em `Error=1`. Se algum dia ligarem LDAC, o fone
reinicia e o A2DP cai - é o cenário descrito em
[COMANDOS-DESTRUTIVOS.md](COMANDOS-DESTRUTIVOS.md).

Atenção ao MAC: a chave do driver usa o endereço **clássico**, que não é o mesmo
endereço GATT BLE usado pelo app (nesta unidade os dois diferem).

## Limites de feedback

O firmware H3S pode ecoar comandos ANC inválidos em `GET 0x17`; esse eco não é
prova de aplicação. O app não deve afirmar que o modo foi confirmado apenas
porque recebeu o eco. A troca de cena `0x2E` tem read-back e pode ser confirmada;
Game Mode tem read-back por `GET_ADV_INFO`. A fala/aviso audível é gerada pelo
firmware do fone, não pelo app, e pode não ocorrer em todos os estados/volumes.
