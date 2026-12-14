import json
import os
from pathlib import Path

import httpx
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from portfolio_mcp.b3 import parse_b3_trades

mcp = MCPServer("portfolio")

PORTFOLIO_FILE = Path(__file__).resolve().parent / "portfolio.json"
EXAMPLE_FILE = Path(__file__).resolve().parent / "portfolio.example.json"
BRAPI_TOKEN = os.environ.get("BRAPI_TOKEN")
BRAPI_URL = "https://brapi.dev/api/v2/stocks/quote"
IMPORTS_DIR = Path(__file__).resolve().parents[2] / "imports"

def load_holdings() -> list[dict]:
    path = PORTFOLIO_FILE if PORTFOLIO_FILE.exists() else EXAMPLE_FILE
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


@mcp.tool()
def ping() -> str:
    """Check if the server is alive."""
    return "pong"


@mcp.tool()
def get_portfolio() -> list[dict]:
    """Return the current portfolio holdings."""
    return load_holdings()

@mcp.tool()
def get_quote(ticker: str) -> dict:
    """Return the current quote for a given stock ticker."""
    return fetch_quote(ticker)
    

def fetch_quote(ticker: str) -> dict:
    if not BRAPI_TOKEN:
        raise ToolError("BRAPI_TOKEN is not set. Get a free token at brapi.dev")

    response = httpx.get(
                            BRAPI_URL,
                            params={"symbols": ticker},
                            headers={"Authorization": f"Bearer {BRAPI_TOKEN}"},
                            timeout=10
                        )
    response.raise_for_status()
    data = response.json()
    quote = data["results"][0]["data"]
    return {
        "ticker": ticker,
        "price": quote["regularMarketPrice"]
    }

@mcp.tool()
def portfolio_summary() -> dict:
    """Return a summary of the user's portfolio with current prices from B3.

    For each position: ticker, quantity, avg_price, current price, amount invested,
    current value, profit in BRL, return % and allocation % of the portfolio.
    Also returns portfolio totals and overall return %.
    Use this when the user asks how their portfolio is doing, their returns or allocation.
    """
    holdings = load_holdings()

    total_invested = 0
    total_current = 0
    positions = []

    for h in holdings:
        price = fetch_quote(h["ticker"])["price"]
        invested = h["quantity"] * h["avg_price"]
        current = h["quantity"] * price
        profit = current - invested

        total_invested += invested
        total_current += current

        positions.append({
            "ticker": h["ticker"],
            "quantity": h["quantity"],
            "avg_price": h["avg_price"],
            "price": price,
            "invested": round(invested, 2),
            "current": round(current, 2),
            "profit": round(profit, 2),
            "return_percent": round(profit / invested * 100, 2) if invested else 0,
        })

    for p in positions:
        p["allocation_percent"] = round(p["current"] / total_current * 100, 2) if total_current else 0

    total_profit = total_current - total_invested
    return {
        "positions": positions,
        "total_invested": round(total_invested, 2),
        "total_current": round(total_current, 2),
        "total_profit": round(total_profit, 2),
        "total_return_percent": round(total_profit / total_invested * 100, 2) if total_invested else 0,
    }

@mcp.resource("portfolio://holdings")
def holdings() -> str:
    """Current portfolio holdings as JSON."""
    return json.dumps(load_holdings(), indent=2, ensure_ascii=False)

@mcp.prompt()
def review_portfolio() -> str:
    """Review the portfolio against current prices."""
    return (
        "Use the portfolio_summary tool to get the P&L and allocation. "
        "Point out the holdings with the largest weight and the ones that fell the most. "
        "Then suggest whether anything needs rebalancing. "
        "Note that the returns do not include dividends."
    )


def save_holdings(holdings: list[dict]) -> None:
    if PORTFOLIO_FILE.exists():
        PORTFOLIO_FILE.replace(PORTFOLIO_FILE.with_suffix(".json.bak"))
    with open(PORTFOLIO_FILE, "w", encoding="utf-8") as f:
        json.dump(holdings, f, indent=2, ensure_ascii=False)


def latest_import(pattern: str) -> Path | None:
    files = sorted(IMPORTS_DIR.glob(pattern))
    return files[-1] if files else None


@mcp.tool()
def import_b3_trades(path: str | None = None) -> dict:
    """Import holdings from B3 Excel files in the project's imports/ folder into portfolio.json.

    Uses the most recent negociacao-resumo-*.xlsx for average prices. If a posicao-*.xlsx
    is also there, quantities come from it, which fixes splits and reverse splits and drops
    stocks no longer in custody. The previous portfolio.json is kept as portfolio.json.bak.
    """
    trades = Path(path).expanduser() if path else latest_import("negociacao-resumo-*.xlsx")
    if not trades:
        raise ToolError(f"No 'negociacao-resumo-*.xlsx' found in {IMPORTS_DIR}")

    positions = latest_import("posicao-*.xlsx")
    holdings = parse_b3_trades(trades, positions)
    save_holdings(holdings)
    return {
        "trades_file": str(trades),
        "positions_file": str(positions) if positions else None,
        "imported": len(holdings),
        "holdings": holdings,
    }


if __name__ == "__main__":
    mcp.run()   