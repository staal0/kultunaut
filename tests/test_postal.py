"""Tests for postal code / town resolution (no Home Assistant needed)."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

import pytest

_spec = importlib.util.spec_from_file_location(
    "kultunaut_postal",
    Path(__file__).parent.parent / "custom_components/kultunaut/postal.py",
)
postal = importlib.util.module_from_spec(_spec)
sys.modules["kultunaut_postal"] = postal
_spec.loader.exec_module(postal)


@pytest.mark.parametrize(
    ("text", "towns", "unknown"),
    [
        ("", [], []),
        (None, [], []),
        ("9400", ["Nørresundby"], []),
        ("9400, 9000", ["Nørresundby", "Aalborg"], []),
        ("nørresundby; HALS", ["Nørresundby", "Hals"], []),
        ("9400 Nørresundby", ["Nørresundby"], []),
        ("9230, 9982", ["Svenstrup J", "Ålbæk"], []),
        ("9400, Nørresundby, 9400", ["Nørresundby"], []),
        ("9220\n9210", ["Aalborg Øst", "Aalborg SØ"], []),
        ("Dyssegård", ["Dyssegård "], []),
        ("9400, 1234, Atlantis", ["Nørresundby"], ["1234", "Atlantis"]),
        (["Hals", "9000"], ["Hals", "Aalborg"], []),
    ],
)
def test_resolve_locations(text, towns, unknown) -> None:
    assert postal.resolve_locations(text) == (towns, unknown)


def test_all_codes_map_to_known_towns() -> None:
    assert set(postal.POSTAL_CODES.values()) <= postal.TOWNS
    # Every Nordjylland postal district resolves.
    for code in (
        "9000",
        "9200",
        "9210",
        "9220",
        "9230",
        "9240",
        "9260",
        "9270",
        "9280",
        "9310",
        "9370",
        "9380",
        "9400",
        "9430",
        "9440",
        "9480",
        "9500",
        "9530",
        "9600",
        "9640",
        "9700",
        "9800",
        "9850",
        "9900",
        "9940",
        "9990",
        "7700",
        "7900",
    ):
        assert code in postal.POSTAL_CODES, code
