import re
from pathlib import Path

from openpyxl import load_workbook

TICKER = "Código de Negociação"
NET_QUANTITY = "Quantidade (Líquida)"
AVG_BUY_PRICE = "Preço Médio (Compra)"
QUANTITY = "Quantidade"

FRACTIONAL_SUFFIX = re.compile(r"(\d)F$")


def read_rows(sheet) -> list[dict]:
    rows = sheet.iter_rows(values_only=True)
    header = next(rows)
    return [dict(zip(header, row)) for row in rows]


def normalize_ticker(ticker: str) -> str:
    return FRACTIONAL_SUFFIX.sub(r"\1", ticker.strip())


def aggregate_trades(rows: list[dict]) -> dict[str, dict]:
    totals = {}
    for row in rows:
        ticker = row.get(TICKER)
        quantity = row.get(NET_QUANTITY) or 0
        if not ticker or quantity <= 0:
            continue

        entry = totals.setdefault(normalize_ticker(str(ticker)), {"quantity": 0, "cost": 0.0})
        entry["quantity"] += quantity
        entry["cost"] += quantity * (row.get(AVG_BUY_PRICE) or 0)
    return totals


def read_positions(path: Path) -> dict[str, int]:
    positions = {}
    for sheet in load_workbook(path).worksheets:
        for row in read_rows(sheet):
            ticker = row.get(TICKER)
            quantity = row.get(QUANTITY)
            if not ticker or not isinstance(quantity, (int, float)):
                continue
            ticker = normalize_ticker(str(ticker))
            positions[ticker] = positions.get(ticker, 0) + int(quantity)
    return positions


def apply_positions(totals: dict[str, dict], positions: dict[str, int]) -> dict[str, dict]:
    return {
        ticker: {"quantity": positions[ticker], "cost": t["cost"]}
        for ticker, t in totals.items()
        if positions.get(ticker, 0) > 0
    }


def to_holdings(totals: dict[str, dict]) -> list[dict]:
    return [
        {
            "ticker": ticker,
            "quantity": t["quantity"],
            "avg_price": round(t["cost"] / t["quantity"], 2),
        }
        for ticker, t in sorted(totals.items())
    ]


def parse_b3_trades(trades_path: Path, positions_path: Path | None = None) -> list[dict]:
    totals = aggregate_trades(read_rows(load_workbook(trades_path).active))
    if positions_path:
        totals = apply_positions(totals, read_positions(positions_path))
    return to_holdings(totals)