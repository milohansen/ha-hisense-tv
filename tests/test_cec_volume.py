"""Tests for the receiver volume parser."""

import importlib.util
import sys
from pathlib import Path

import pytest

# Loaded by path because the package itself imports Home Assistant.
_PATH = Path(__file__).parents[1] / "custom_components" / "hisense_tv" / "cec_volume.py"
_spec = importlib.util.spec_from_file_location("cec_volume", _PATH)
cec_volume = importlib.util.module_from_spec(_spec)
sys.modules["cec_volume"] = cec_volume
_spec.loader.exec_module(cec_volume)


def _report(raw, direction="R", header="50"):
    return (
        f"    [{direction}] time=2026-01-01 12:00:00 "
        f"message=<Report Audio Status> {header}:7A:{raw:02X}"
    )


@pytest.mark.parametrize(
    ("tv", "receiver"),
    [(0, 0), (5, 4), (18, 14), (19, 15), (21, 16), (22, 17), (47, 35), (79, 59), (81, 60)],
)
def test_converts_to_receiver_display(tv, receiver):
    volume = cec_volume.parse_receiver_volume(_report(tv))
    assert volume.cec_level == tv
    assert volume.display_level == receiver


def test_uses_newest_report():
    volume = cec_volume.parse_receiver_volume(_report(0x18) + "\n" + _report(0x16) + "\n")
    assert volume.cec_level == 22


def test_mute_bit_is_separate_from_level():
    volume = cec_volume.parse_receiver_volume(_report(0x96))
    assert volume.muted
    assert volume.cec_level == 22


@pytest.mark.parametrize(
    "output",
    ["", _report(0x7F), _report(22, direction="S"), _report(22, header="40")],
)
def test_ignores_missing_unknown_and_unrelated_reports(output):
    assert cec_volume.parse_receiver_volume(output) is None
