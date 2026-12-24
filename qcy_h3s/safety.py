"""Safety rails for RCSP writes on the QCY H3S.

The H3S firmware locks up (LED vermelho, botões mortos, recupera só com ciclo
de USB-C ou reset de hardware) quando recebe várias escritas persistentes em
sequência rápida, quando um comando cai no meio de um reinício (set_ldac,
set_multipoint) ou quando há mais de um cliente BLE. Ver docs/FALHA-TRAVAMENTO.md
e docs/POST-MORTEM-02-11.md.

Todo caminho de escrita (CLI, MCP, GUI) passa por H3SDevice.send(), que usa um
WriteGuard. O guard:
  * bloqueia qualquer escrita quando QCY_READ_ONLY=1;
  * impõe um intervalo mínimo entre escritas (padrão 1.5 s);
  * aplica quarentena depois de comando destrutivo (o fone reinicia);
  * classifica o risco do pacote para MCP/CLI exigirem confirmação.

Não é uma garantia de firmware: é a contenção que faltava em outubro/2026.
"""
from __future__ import annotations

import asyncio
import os
import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from .rcsp import Packet


class SafetyError(RuntimeError):
    """Base for guard refusals."""


class ReadOnlyError(SafetyError):
    """Raised when a write is attempted while QCY_READ_ONLY is active."""


class ConfirmationRequired(SafetyError):
    """Raised when a destructive command lacks its explicit confirmation token."""


# OpCodes que são leitura pura (não mudam estado).
READ_OPS = {
    2,    # GET_TARGET_FEATURE_MAP
    3,    # GET_TARGET_INFO
    7,    # GET_SYS_INFO
    193,  # GET_ADV_INFO
}
OP_CUSTOM = 255
OP_NOTIFY_COMMUNICATION_WAY = 11  # handshake pós-conexão; não é escrita NVRAM
OP_SET_ADV_INFO = 192

#: Comandos CUSTOM (0xFF) destrutivos / que reiniciam o fone.
DESTRUCTIVE_CUSTOM = {
    0x01: "reset_default",
    0x02: "clear_pair",
    0x03: "factory_reset",
    0x23: "set_ldac",
    0x24: "set_multipoint",
    0x5B: "set_spatial_audio",  # reclassificado como destrutivo na auditoria
}

#: Quarentena padrão (segundos) depois de cada destrutivo.
DEFAULT_COOLDOWN = {
    "set_ldac": 12.0,
    "set_multipoint": 12.0,
    "factory_reset": 15.0,
    "clear_pair": 12.0,
    "reset_default": 8.0,
    "set_spatial_audio": 8.0,
}

DEFAULT_WRITE_INTERVAL = 1.5


def confirm_token(name: str) -> str:
    """Token que MCP/CLI exigem para confirmar um comando destrutivo."""
    return name.upper()


def classify_packet(pkt: "Packet") -> tuple[str, str | None]:
    """Return ('read' | 'write' | 'destructive', destructive_name|None)."""
    op = pkt.op_code
    params = pkt.params or b""
    if op in READ_OPS or op == OP_NOTIFY_COMMUNICATION_WAY:
        return ("read", None)
    if op == OP_CUSTOM:
        # Leitura custom: 0xFE 0x01 <cmd>
        if len(params) >= 2 and params[0] == 0xFE and params[1] == 0x01:
            return ("read", None)
        if params:
            name = DESTRUCTIVE_CUSTOM.get(params[0])
            if name is not None:
                return ("destructive", name)
        return ("write", None)
    if op == OP_SET_ADV_INFO:
        return ("write", None)
    return ("write", None)


def env_read_only() -> bool:
    return os.environ.get("QCY_READ_ONLY", "").strip().lower() in {"1", "true", "yes", "on"}


@dataclass
class WriteGuard:
    """Serializa e espaça escritas; bloqueia em modo read-only."""

    read_only: bool = False
    min_write_interval: float = DEFAULT_WRITE_INTERVAL
    cooldowns: dict[str, float] = field(default_factory=lambda: dict(DEFAULT_COOLDOWN))
    clock: object = time.monotonic
    _last_write: float | None = None
    _blocked_until: float = 0.0

    @classmethod
    def from_env(cls) -> "WriteGuard":
        interval_raw = os.environ.get("QCY_WRITE_INTERVAL", "").strip()
        try:
            interval = float(interval_raw) if interval_raw else DEFAULT_WRITE_INTERVAL
        except ValueError:
            interval = DEFAULT_WRITE_INTERVAL
        return cls(read_only=env_read_only(), min_write_interval=max(0.0, interval))

    def _now(self) -> float:
        return float(self.clock())

    async def before_send(self, pkt: "Packet") -> tuple[str, str | None]:
        """Classify and pace. Raises ReadOnlyError/safety errors before any bytes."""
        kind, name = classify_packet(pkt)
        if kind == "read":
            return kind, name
        if self.read_only:
            raise ReadOnlyError(
                "modo read-only ativo (QCY_READ_ONLY=1): escrita bloqueada"
            )
        now = self._now()
        wait = max(0.0, self._blocked_until - now)
        if wait > 0:
            await asyncio.sleep(wait)
            now = self._now()
        if self._last_write is not None:
            gap = self.min_write_interval - (now - self._last_write)
            if gap > 0:
                await asyncio.sleep(gap)
        self._last_write = self._now()
        return kind, name

    def after_send(self, pkt: "Packet") -> None:
        """Apply quarantine after a destructive write attempt (even if ambiguous)."""
        kind, name = classify_packet(pkt)
        if kind == "destructive" and name:
            self._blocked_until = self._now() + self.cooldowns.get(name, 10.0)

    def require_confirm(self, pkt: "Packet", given: str | None) -> None:
        """Enforce the confirmation token on destructive packets."""
        kind, name = classify_packet(pkt)
        if kind != "destructive" or not name:
            return
        expected = confirm_token(name)
        if not given or str(given).strip().upper() != expected:
            raise ConfirmationRequired(
                f"comando destrutivo '{name}' exige confirmação {expected!r} "
                f"(recebido {given!r}) — ver docs/COMANDOS-DESTRUTIVOS.md"
            )
