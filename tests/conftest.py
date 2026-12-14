import json
from pathlib import Path

import pytest
from openpyxl import Workbook

from portfolio_mcp import server

TRADES_HEADER = (
    "Código de Negociação", "Período (Inicial)", "Período (Final)", "Instituição",
    "Quantidade (Compra)", "Quantidade (Venda)", "Quantidade (Líquida)",
    "Preço Médio (Compra)", "Preço Médio (Venda)",
)
STOCKS_HEADER = (
    "Produto", "Instituição", "Conta", "Código de Negociação", "CNPJ da Empresa",
    "Código ISIN / Distribuição", "Tipo", "Escriturador", "Quantidade",
    "Quantidade Disponível", "Quantidade Indisponível", "Motivo",
    "Preço de Fechamento", "Valor Atualizado",
)
FIXED_INCOME_HEADER = (
    "Produto", "Instituição", "Emissor", "Código", "Indexador", "Tipo de regime",
    "Data de Emissão", "Vencimento", "Quantidade",
)

EXAMPLE_HOLDINGS = [
    {"ticker": "BBAS3", "quantity": 100, "avg_price": 14.50},
    {"ticker": "PETR4", "quantity": 50, "avg_price": 38.00},
]


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
def isolated_server(tmp_path, monkeypatch):
    """Point the server at a temp folder so tests never touch real holdings or need a token."""
    example = tmp_path / "portfolio.example.json"
    example.write_text(json.dumps(EXAMPLE_HOLDINGS), encoding="utf-8")
    imports = tmp_path / "imports"
    imports.mkdir()

    monkeypatch.setattr(server, "PORTFOLIO_FILE", tmp_path / "portfolio.json")
    monkeypatch.setattr(server, "EXAMPLE_FILE", example)
    monkeypatch.setattr(server, "IMPORTS_DIR", imports)
    monkeypatch.setattr(server, "BRAPI_TOKEN", None)
    return tmp_path


def trade(ticker: str, net: int, avg_price: float) -> tuple:
    return (ticker, "04/08/2025", "26/10/2026", "CORRETORA", max(net, 0), 0, net, avg_price, 0)


def position(ticker: str, quantity: int) -> tuple:
    return ("ACAO - EMPRESA", "CORRETORA", "123", ticker, "00.000.000/0001-00",
            "BR0000000000", "ON", "BANCO", quantity, quantity, "-", "-", 10.0, quantity * 10.0)


def write_trades(path: Path, rows: list[tuple]) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "Negociação - Resumo"
    ws.append(TRADES_HEADER)
    for row in rows:
        ws.append(row)
    wb.save(path)
    return path


def write_positions(path: Path, sheets: dict[str, list[tuple]]) -> Path:
    """Mimic the B3 position statement: one sheet per asset class, each ending in a totals row."""
    wb = Workbook()
    wb.remove(wb.active)
    for title, rows in sheets.items():
        ws = wb.create_sheet(title)
        ws.append(STOCKS_HEADER)
        for row in rows:
            ws.append(row)
        ws.append(("",) * 13 + (sum(r[-1] for r in rows),))
    fixed_income = wb.create_sheet("Renda Fixa")
    fixed_income.append(FIXED_INCOME_HEADER)
    fixed_income.append(("CDB - BANCO", "CORRETORA", "BANCO", "CDB123", "DI", "-", "01/01/2025", "01/01/2030", 1))
    wb.save(path)
    return path


# PETR4 bought partly as fractional (PETR4F), VALE3 fully sold, MGLU3 had a 10:1 reverse split
# and OIBR3's fractions were auctioned off, so the last two only show up right with the position statement.
SAMPLE_TRADES = [
    trade("PETR4", 100, 30.0),
    trade("PETR4F", 5, 32.0),
    trade("VALE3", 0, 60.0),
    trade("BOVA11", 10, 100.0),
    trade("MGLU3", 100, 10.0),
    trade("OIBR3", 3, 1.0),
]
SAMPLE_POSITIONS = {
    "Acoes": [position("PETR4", 105), position("MGLU3", 10)],
    "ETF": [position("BOVA11", 10)],
}


@pytest.fixture
def trades_file(isolated_server):
    return write_trades(isolated_server / "imports" / "negociacao-resumo-2026-12-14-18-41-28.xlsx", SAMPLE_TRADES)


@pytest.fixture
def positions_file(isolated_server):
    return write_positions(isolated_server / "imports" / "posicao-2026-12-14-18-38-43.xlsx", SAMPLE_POSITIONS)
