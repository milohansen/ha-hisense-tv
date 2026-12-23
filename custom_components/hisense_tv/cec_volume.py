"""Read the audio receiver's volume from the TV's HDMI-CEC message history.

A receiver connected over ARC reports its volume to the TV as a 0-100 number.
This module has no Home Assistant imports so it can be tested on its own.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

# Prints only the newest volume report the TV received.
CEC_VOLUME_COMMAND = (
    "dumpsys hdmi_control 2>/dev/null | grep 'Report Audio Status' | tail -n 1"
)

# "[R] ... 50:7A:16": received from the audio system (5) by the TV (0).
_REPORT_RE = re.compile(r"\[R\].*\b50:7A:([0-9A-F]{2})\b", re.IGNORECASE)

_MUTE_BIT = 0x80
_VOLUME_MASK = 0x7F
_MAX_CEC_VOLUME = 100


@dataclass(frozen=True)
class ReceiverVolume:
    """A volume report from the receiver."""

    cec_level: int
    muted: bool

    @property
    def display_level(self) -> int:
        """Return the number shown on the receiver's own display.

        Fitted to readings from a Sony STR-DH590. Other receivers may use a
        different scale; cec_level is the unconverted value.
        """
        if self.cec_level == 0:
            return 0
        return math.ceil((self.cec_level + 0.42) / 1.358)


def parse_receiver_volume(output: str) -> ReceiverVolume | None:
    """Return the newest valid volume report in the output, or None."""
    for value in reversed(_REPORT_RE.findall(output)):
        raw = int(value, 16)
        level = raw & _VOLUME_MASK
        if level <= _MAX_CEC_VOLUME:
            return ReceiverVolume(cec_level=level, muted=bool(raw & _MUTE_BIT))
    return None
