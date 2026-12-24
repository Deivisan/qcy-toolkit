"""QCY H3S control core (JieLi RCSP over BLE).

Núcleo único do repositório: funciona em Linux (BlueZ/Bleak) e Windows
(WinRT/Bleak). Ver README.md e AGENTS.md.
"""
from .rcsp import (
    AdvType,
    OpCode,
    Packet,
    TYPE_COMMAND,
    TYPE_RESPONSE,
    parse_tlv,
)
from .device import (
    ANCMode,
    EQ_BAND_DEFAULTS,
    EQ_BAND_LABELS,
    EQ_BANDS_FREQS,
    EQ_PRESET_IDS,
    EQ_PRESET_NAMES,
    EQ_PRESET_OFFSETS,
    EQ_PRESETS,
    H3SDevice,
    NOTIFY_UUID,
    QCY_SERVICE_UUID,
    SERVICE_UUID,
    WRITE_UUID,
    scan,
    scan_including_paired,
)
from .safety import (
    ConfirmationRequired,
    ReadOnlyError,
    SafetyError,
    WriteGuard,
    classify_packet,
    confirm_token,
)

__all__ = [
    "AdvType", "OpCode", "Packet", "parse_tlv", "TYPE_COMMAND", "TYPE_RESPONSE",
    "H3SDevice", "ANCMode", "EQ_BANDS_FREQS", "EQ_BAND_LABELS", "EQ_BAND_DEFAULTS",
    "EQ_PRESETS", "EQ_PRESET_NAMES", "EQ_PRESET_IDS", "EQ_PRESET_OFFSETS",
    "SERVICE_UUID", "WRITE_UUID", "NOTIFY_UUID", "QCY_SERVICE_UUID",
    "scan", "scan_including_paired",
    "WriteGuard", "SafetyError", "ReadOnlyError", "ConfirmationRequired",
    "classify_packet", "confirm_token",
]
__version__ = "0.2.0"
