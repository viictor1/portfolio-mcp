import json

import httpx
import pytest
from mcp import Client

from portfolio_mcp import server
from tests.conftest import EXAMPLE_HOLDINGS, SAMPLE_TRADES, trade, write_trades

pytestmark = pytest.mark.anyio


async def call(name: str, arguments: dict | None = None):
    async with Client(server.mcp) as client:
        return await client.call_tool(name, arguments or {})


def payload(result):
    """Tools typed as a bare dict return their JSON as text, without structured content."""
    return json.loads(result.content[0].text)


async def test_ping():
    result = await call("ping")
    assert not result.is_error
    assert result.content[0].text == "pong"


async def test_get_portfolio_falls_back_to_example():
    result = await call("get_portfolio")
    assert result.structured_content["result"] == EXAMPLE_HOLDINGS


async def test_get_portfolio_prefers_portfolio_json(isolated_server):
    mine = [{"ticker": "ITSA4", "quantity": 10, "avg_price": 9.5}]
    (isolated_server / "portfolio.json").write_text(json.dumps(mine), encoding="utf-8")
    result = await call("get_portfolio")
    assert result.structured_content["result"] == mine


async def test_holdings_resource():
    async with Client(server.mcp) as client:
        result = await client.read_resource("portfolio://holdings")
    assert json.loads(result.contents[0].text) == EXAMPLE_HOLDINGS


async def test_review_portfolio_prompt():
    async with Client(server.mcp) as client:
        result = await client.get_prompt("review_portfolio")
    assert "portfolio_summary" in result.messages[0].content.text


@pytest.mark.parametrize("tool, arguments", [
    ("get_quote", {"ticker": "PETR4"}),
    ("portfolio_summary", {}),
])
async def test_quotes_without_token_explain_why(tool, arguments):
    result = await call(tool, arguments)
    assert result.is_error
    assert "BRAPI_TOKEN" in result.content[0].text


def test_fetch_quote_calls_brapi(monkeypatch):
    requests = []

    def fake_get(url, params, headers, timeout):
        requests.append((url, params, headers))
        body = {"results": [{"data": {"regularMarketPrice": 31.25}}]}
        return httpx.Response(200, json=body, request=httpx.Request("GET", url))

    monkeypatch.setattr(server, "BRAPI_TOKEN", "secret")
    monkeypatch.setattr(server.httpx, "get", fake_get)

    assert server.fetch_quote("PETR4") == {"ticker": "PETR4", "price": 31.25}
    assert requests == [(server.BRAPI_URL, {"symbols": "PETR4"}, {"Authorization": "Bearer secret"})]


async def test_portfolio_summary(monkeypatch):
    prices = {"BBAS3": 20.0, "PETR4": 30.0}
    monkeypatch.setattr(server, "fetch_quote", lambda ticker: {"ticker": ticker, "price": prices[ticker]})

    result = await call("portfolio_summary")
    summary = payload(result)

    assert summary["positions"] == [
        {"ticker": "BBAS3", "quantity": 100, "avg_price": 14.5, "price": 20.0, "invested": 1450.0,
         "current": 2000.0, "profit": 550.0, "return_percent": 37.93, "allocation_percent": 57.14},
        {"ticker": "PETR4", "quantity": 50, "avg_price": 38.0, "price": 30.0, "invested": 1900.0,
         "current": 1500.0, "profit": -400.0, "return_percent": -21.05, "allocation_percent": 42.86},
    ]
    assert summary["total_invested"] == 3350.0
    assert summary["total_current"] == 3500.0
    assert summary["total_profit"] == 150.0
    assert summary["total_return_percent"] == 4.48


async def test_import_without_files_explains_why():
    result = await call("import_b3_trades")
    assert result.is_error
    assert "negociacao-resumo" in result.content[0].text


async def test_import_uses_latest_files_and_keeps_backup(isolated_server, trades_file, positions_file):
    write_trades(isolated_server / "imports" / "negociacao-resumo-2026-01-01-00-00-00.xlsx", [trade("OLD3", 1, 1.0)])
    portfolio = isolated_server / "portfolio.json"
    portfolio.write_text(json.dumps(EXAMPLE_HOLDINGS), encoding="utf-8")

    result = await call("import_b3_trades")

    assert not result.is_error
    assert payload(result)["trades_file"] == str(trades_file)
    assert payload(result)["positions_file"] == str(positions_file)
    assert [h["ticker"] for h in json.loads(portfolio.read_text())] == ["BOVA11", "MGLU3", "PETR4"]
    assert json.loads((isolated_server / "portfolio.json.bak").read_text()) == EXAMPLE_HOLDINGS


async def test_import_explicit_path(isolated_server):
    source = write_trades(isolated_server / "elsewhere.xlsx", SAMPLE_TRADES)
    result = await call("import_b3_trades", {"path": str(source)})
    data = payload(result)
    assert data["imported"] == 4
    assert data["positions_file"] is None
