# Documentação — QCY H3S (repo único)

Índice curado. Documentos antigos de set/nov/2026 têm banners quando o estado
mudou; o estado atual é **`ESTADO-ATUAL.md`**.

## Comece por aqui

- [Estado atual da máquina e do fone](ESTADO-ATUAL.md)
- [Instalação e uso (Linux/Windows)](INSTALL.md)
- [Chip JL7018F6 — é genérico? (pesquisa 24/12/2026)](CHIP-JL7018F.md)
- [Comandos destrutivos e auditoria de risco](COMANDOS-DESTRUTIVOS.md)
- [Roadmap / TODO](ROADMAP.md)
- [Servidor MCP](MCP-SERVER.md)

## Protocolo / engenharia reversa (H3S via RCSP/BLE)

- [O que o firmware responde (13 de 99 IDs)](PROTOCOLO-LEITURAS.md)
- [Estudo: firmware, protocolo e lições](ESTUDO-QCY-H3S.md)
- [Mapa dos botões físicos](BOTOES.md)
- [Pesquisa APK QCY Audio](PESQUISA_QCY_AUDIO_APK.md)
- [Revisão Linux 16/12 — compatibilidade/diagnóstico](REVISAO-LINUX-H3S-2026-12-16.md)
- [Revisão 16/12 — travamento e migração](REVISAO-TRAVAMENTO-LINUX-2026-12-16.md)
- [Histórico do protocolo QCY legado (APK 4.0.7)](../analysis/QCY-H3S-PROTOCOL-COMPLETO.md)
- [Quicky — protocolo genérico QCY (legado A001 + JL A002)](../analysis/QUICKY_PROTOCOL.md)
- [REA no binário SPP antigo](../analysis/RE-QCY-SPP-RAW.md)

## Firmware

- [Firmware JL7018 — viabilidade/limites](FIRMWARE-JL7018.md)
- [Plataforma JieLi AC701N/BR28 — arquitetura, formatos, OTA/auth, SDK e caminhos (24/12/2026)](FIRMWARE-JIELI-PLATAFORMA.md)
- [USB-C, firmware e debug — UBOOT/USB_KEY, log, kernel reescrevível? (24/12/2026)](USB-DEBUG-FIRMWARE.md)
- [Formatos binários JieLi (JLFS, UFW, chipkey, UBOOT)](FIRMWARE-FORMATOS.md)
- [Relatório de pesquisa de firmware](FIRMWARE-RESEARCH-REPORT.md)

## Travamento / LED vermelho

- [FALHA-TRAVAMENTO — LED vermelho, botões mortos, LED intermitente (24/12)](FALHA-TRAVAMENTO.md)
- [Post-mortem 01-02/11 — comandos BLE e lockup](POST-MORTEM-02-11.md)

## Linux — áudio, microfone, kernel

- [KERNEL-BTUSB-BARROT — altsetting/BTUSB do dongle](KERNEL-BTUSB-BARROT.md)
- [TENTATIVAS-SEM-SUCESSO — o que não repetir](TENTATIVAS-SEM-SUCESSO.md)
- [Linha do tempo das tentativas](ATEMPTAS-LINHA-DO-TEMPO.md)
- [Checklist pós-reboot](POST-REBOOT.md)
- [Plano do patch kernel (histórico)](KERNEL-BARROT-PATCH-PLAN.md)
- [qcy-fix.md (histórico jun/2026)](qcy-fix.md)
- [Incidente de freeze 12/06/2026](../analysis/2026-06-12-freeze-incident.md)
- [Mic — setup final (OpenWhispr/BrowserOS)](MIC-SETUP-FINAL.md)
- [Mic — qualidade](MIC-QUALITY.md)
- [Relatório Bluetooth 14/06 (histórico)](QCY-H3S-BLUETOOTH-ISSUE-REPORT.md)
- [Captura profunda via Android chroot](ANDROID_CHROOT_DEEP_CAPTURE.md)

## Windows — app e áudio

- [App Windows (README original)](WINDOWS-APP-README.md)
- [Compatibilidade H3/H3S](COMPATIBILIDADE.md)
- [FAQ](FAQ.md)
- [Testes beta](TESTES-BETA.md)
- [Bluetooth no Windows](BLUETOOTH-WINDOWS.md)
- [Codecs no Windows (LDAC pago/AAC)](CODECS-WINDOWS.md)
- [Qualidade máxima — escada de codecs](QUALIDADE-MAXIMA.md)
- [Cortes de áudio A2DP](AUDIO-CORTES.md)
- [Windows LDAC (histórico — driver removido)](WINDOWS-LDAC.md)
- [Próxima sessão (histórico)](PROXIMA-SESSAO.md)
- [Changelog do app Windows](CHANGELOG-WINDOWS.md)
- [Release notes 0.1.0](RELEASE_NOTES_v0.1.0-beta.md) · [0.1.1](RELEASE_NOTES_v0.1.1-beta.md)