/* qcy-spp-raw.recovered.c
 *
 * RECONSTRUÇÃO (REA/Ghidra) do binário bin/qcy-spp-raw que existia em
 * qcy-toolkit (sha256 ba1a3f619c9e4f3aaac94aef94c66de2fa082a8b42d0c218640cdd4510cce615).
 * NÃO é o fonte original — este arquivo nunca foi versionado. Foi gerado
 * decompilando o ELF x86-64 preservado em legacy/bun-spp/qcy-spp-raw.
 *
 * Comportamento observado no binário:
 *   - monta o framing QCY LEGADO: 0xFF <body_len> <cmd> <param_count> [params...]
 *   - NÃO lê resposta nenhuma (shutdown/close logo após write)
 *   - MAC hardcoded: 84:AC:60:05:55:2C, canal RFCOMM 1
 *   - máx. 16 parâmetros
 *
 * Por isso ele é considerado legado/não confiável: o H3S usa RCSP/JieLi
 * (FE DC BA ... EF, serviço BLE 0000a002) — ver analysis/RE-QCY-SPP-RAW.md.
 */
#include <bluetooth/bluetooth.h>
#include <bluetooth/rfcomm.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

#define QCY_MAC "84:AC:60:05:55:2C"
#define QCY_CHANNEL 1

int main(int argc, char **argv) {
    unsigned char packet[64];
    unsigned char params[16];
    size_t nparams = 0;
    int fd;
    struct sockaddr_rc addr = {0};

    if (argc < 2) {
        fprintf(stderr, "Usage: %s <cmd_hex> [param_hex ...]\n", argv[0]);
        fprintf(stderr, "  e.g. %s 0C 01\n", argv[0]);
        return 1;
    }

    unsigned long cmd = strtoul(argv[1], NULL, 16);
    if (argc > 2) {
        for (int i = 2; i < argc && nparams < sizeof(params); i++)
            params[nparams++] = (unsigned char)strtoul(argv[i], NULL, 16);
    }

    packet[0] = 0xFF;                     /* SOF do protocolo QCY legado */
    packet[1] = (unsigned char)(nparams + 2); /* cmd + param_count + params */
    packet[2] = (unsigned char)cmd;
    packet[3] = (unsigned char)nparams;
    memcpy(packet + 4, params, nparams);
    size_t len = nparams + 4;

    printf("[QCY-SPP] Packet: ");
    for (size_t i = 0; i < len; i++) printf("%02X ", packet[i]);
    printf("(len=%zu)\n", len);

    fd = socket(AF_BLUETOOTH, SOCK_STREAM, BTPROTO_RFCOMM);
    if (fd < 0) { perror("socket(AF_BLUETOOTH, RFCOMM)"); return 1; }

    addr.rc_family = AF_BLUETOOTH;
    addr.rc_channel = QCY_CHANNEL;
    str2ba(QCY_MAC, &addr.rc_bdaddr);
    printf("[QCY-SPP] Connecting to %s channel %d ...\n", QCY_MAC, QCY_CHANNEL);

    if (connect(fd, (struct sockaddr *)&addr, sizeof(addr)) < 0) {
        perror("connect RFCOMM");
        fprintf(stderr, "Hint: ensure Bluetooth is connected (cable removed), "
                        "and the Serial Port profile is available.\n");
        close(fd);
        return 1;
    }

    puts("[QCY-SPP] Connected. Sending...");
    ssize_t n = write(fd, packet, len); /* sem leitura de resposta! */
    if (n < 0) { perror("write"); close(fd); return 1; }
    shutdown(fd, SHUT_WR);
    usleep(120000);
    close(fd);
    printf("[QCY-SPP] Sent %zd bytes\n", n);
    return 0;
}