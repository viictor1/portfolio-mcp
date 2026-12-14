import json
import os
from pathlib import Path

import httpx
from mcp.server import MCPServer

mcp = MCPServer("portfolio")

PORTFOLIO_FILE = Path(__file__).resolve().parent / "portfolio.json"
EXAMPLE_FILE = Path(__file__).resolve().parent / "portfolio.example.json"
BRAPI_TOKEN = os.environ.get("BRAPI_TOKEN")
BRAPI_URL = "https://brapi.dev/api/v2/stocks/quote"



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
        raise RuntimeError("BRAPI_TOKEN is not set. Get a free token at brapi.dev")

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
        "Then suggest whether anything needs rebalancing."
        "Note that the returns do not include dividends."
    )


if __name__ == "__main__":
    mcp.run()   