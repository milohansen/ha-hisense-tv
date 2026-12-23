"""Read the audio receiver's volume and power from the TV's HDMI-CEC history.

A receiver connected over ARC reports its volume to the TV as a 0-100 number.
This module has no Home Assistant imports so it can be tested on its own.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import datetime

# Prints the messages the TV received that show the receiver's volume or power,
# oldest first.
CEC_COMMAND = "dumpsys hdmi_control 2>/dev/null | grep -E ' 5[0F]:(72|7A|84|90|C0)'"

# "[R] ... 50:7A:16": received from the audio system (5) by the TV (0).
_REPORT_RE = re.compile(r"\[R\].*\b50:7A:([0-9A-F]{2})\b", re.IGNORECASE)

# Any message from the audio system to the TV (50) or to every device (5F).
_MESSAGE_RE = re.compile(
    r"\[R\] time=(\S+ \S+) message=<[^>]*> (?:50|5F):([0-9A-F]{2})(?::([0-9A-F]{2}))?",
    re.IGNORECASE,
)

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


def parse_receiver_power(output: str) -> bool | None:
    """Return whether the newest message shows the receiver on, or None.

    The receiver sends one last volume report as it switches off, so a report
    within a second of an off message doesn't count as on.
    """
    is_on: bool | None = None
    off_at: datetime | None = None
    for stamp, opcode, operand in _MESSAGE_RE.findall(output):
        try:
            time = datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
        message = (opcode.upper(), operand)
        if message in (("90", "01"), ("72", "00")):
            is_on, off_at = False, time
        elif (
            message in (("90", "00"), ("72", "01"))
            or message[0] in ("84", "C0")
            or (
                message[0] == "7A"
                and (off_at is None or abs((time - off_at).total_seconds()) > 1)
            )
        ):
            is_on = True
    return is_on
