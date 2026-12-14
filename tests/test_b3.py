import pytest

from portfolio_mcp.b3 import normalize_ticker, parse_b3_trades


@pytest.mark.parametrize("raw, expected", [
    ("PETR4F", "PETR4"),
    ("TAEE11F", "TAEE11"),
    (" PETR4 ", "PETR4"),
    ("BOVA11", "BOVA11"),
])
def test_normalize_ticker(raw, expected):
    assert normalize_ticker(raw) == expected


def test_trades_only(trades_file):
    assert parse_b3_trades(trades_file) == [
        {"ticker": "BOVA11", "quantity": 10, "avg_price": 100.0},
        {"ticker": "MGLU3", "quantity": 100, "avg_price": 10.0},
        {"ticker": "OIBR3", "quantity": 3, "avg_price": 1.0},
        {"ticker": "PETR4", "quantity": 105, "avg_price": 30.1},
    ]


def test_positions_fix_quantities_and_drop_missing(trades_file, positions_file):
    assert parse_b3_trades(trades_file, positions_file) == [
        {"ticker": "BOVA11", "quantity": 10, "avg_price": 100.0},
        {"ticker": "MGLU3", "quantity": 10, "avg_price": 100.0},
        {"ticker": "PETR4", "quantity": 105, "avg_price": 30.1},
    ]
