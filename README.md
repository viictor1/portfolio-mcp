# portfolio-mcp

An [MCP](https://modelcontextprotocol.io) server that lets Claude read your B3 stock portfolio and calculate how it's doing, using current quotes from [brapi.dev](https://brapi.dev).

Ask Claude things like *"how's my portfolio doing?"* and it answers with your invested amount, current value, profit, return and allocation per position.

## What it exposes

### Tools

| Tool | What it does |
|---|---|
| `ping` | Health check, returns `pong`. |
| `get_portfolio` | Returns your holdings with ticker, quantity and average price. |
| `get_quote` | Returns the current price for a ticker, like `BBAS3`. |
| `portfolio_summary` | Fetches current prices for every holding and returns invested amount, current value, profit in BRL, return and allocation per position, plus portfolio totals. |
| `import_b3_trades` | Imports holdings from B3 Excel files into `portfolio.json`. Uses the trading summary and, if present, the position statement. |

### Resources

| URI | What it does |
|---|---|
| `portfolio://holdings` | Your holdings as JSON. Attach it in Claude Code with `@portfolio:portfolio://holdings`. |

### Prompts

| Prompt | What it does |
|---|---|
| `review_portfolio` | Reviews P&L and allocation, points out the largest and worst positions and suggests rebalancing. Run it with `/mcp__portfolio__review_portfolio`. |

## Requirements

- Python 3.14+
- [uv](https://docs.astral.sh/uv/)
- A free API token from [brapi.dev](https://brapi.dev/dashboard)
- [Claude Code](https://claude.com/claude-code) or any other MCP client

## Installation

```bash
git clone https://github.com/viictor1/portfolio-mcp.git
cd portfolio-mcp
uv sync
```

### Register the server in Claude Code

```bash
claude mcp add portfolio \
  -e BRAPI_TOKEN=your_token_here \
  -- uv run --directory /absolute/path/to/portfolio-mcp mcp run src/portfolio_mcp/server.py
```

The token is stored only in Claude Code's MCP config and passed to the server as an environment variable. It is never written to the repo.

Without a token the server still starts, and `ping`, `get_portfolio` and the `portfolio://holdings` resource keep working. Only `get_quote` and `portfolio_summary` return an error.

Check that it's connected with `/mcp` inside Claude Code.

## Adding your holdings

There are two ways. Either way, your real positions live in `portfolio.json`, which is git-ignored. If it doesn't exist, the server falls back to `portfolio.example.json`.

### Write them by hand

```bash
cp src/portfolio_mcp/portfolio.example.json src/portfolio_mcp/portfolio.json
```

```json
[
  {"ticker": "BBAS3", "quantity": 100, "avg_price": 14.50},
  {"ticker": "PETR4", "quantity": 50, "avg_price": 38.00}
]
```

### Import them from B3

1. In B3's Área do Investidor, go to **Extratos → Negociação**, filter from your first purchase to today and download it as Excel.
2. Go to **Minha carteira → Posição** and download it as Excel too. This one is optional, but recommended.
3. Put both files in the `imports/` folder.
4. Ask Claude to *"import my portfolio from B3"*.

The `import_b3_trades` tool uses the most recent file of each type in `imports/`. It reads the total cost of each stock from the trading summary and merges fractional market trades, so `PETR4F` becomes `PETR4`. Stocks you fully sold are dropped. The result goes to `portfolio.json`, and the previous file is kept as `portfolio.json.bak`. Everything in `imports/` is git-ignored.

**Why the position statement helps.** The trading summary only has trades, not corporate events. With the position statement, quantities come from it instead. The average price is then the total cost divided by the current quantity. This fixes stocks affected by splits, reverse splits or bonus shares. It also drops stocks that left your custody without a sale, like fractions sold in a B3 auction after a reverse split.

**Limitations.**

- Without the position statement, corporate events are not applied, so check the imported holdings by hand.
- B3 history starts in November 2019. A stock bought before that has no trades in the summary, so its cost is unknown and it is left out.
- Only the most recent file of each type is used. Download the trading summary for the whole period at once instead of splitting it into several files.

## Tests

```bash
uv run pytest
```

The tests use synthetic B3 spreadsheets and fake quotes, so they don't need a token or network access.

## Example

**1. Import your holdings from B3**

> **You:** import my portfolio from B3
>
> **Claude:** Imported 3 holdings into `portfolio.json`, using `imports/negociacao-resumo-2026-12-14.xlsx` for costs and `imports/posicao-2026-12-14.xlsx` for quantities.
>
> | Ticker | Qty | Avg price |
> |---|---|---|
> | BBAS3 | 100 | R$ 14.50 |
> | PETR4 | 50 | R$ 38.00 |
> | SAPR4 | 200 | R$ 6.20 |

**2. Check how it's doing**

> **You:** how's my portfolio doing?
>
> **Claude:** You're up **R$ 203.50**, or 4.43%. You invested R$ 4,590.00 and it's worth R$ 4,793.50 now.
>
> | Ticker | Qty | Avg price | Current | P/L | Return | Allocation |
> |---|---|---|---|---|---|---|
> | BBAS3 | 100 | R$ 14.50 | R$ 15.30 | +R$ 80.00 | +5.52% | 31.92% |
> | PETR4 | 50 | R$ 38.00 | R$ 39.79 | +R$ 89.50 | +4.71% | 41.50% |
> | SAPR4 | 200 | R$ 6.20 | R$ 6.37 | +R$ 34.00 | +2.74% | 26.58% |

**3. Ask for a review**

> **You:** /mcp__portfolio__review_portfolio
>
> **Claude:** PETR4 is your largest position at 41.50% of the portfolio. SAPR4 has the weakest return at +2.74%, though nothing is in the red. With only three stocks, the portfolio is concentrated. Consider using new contributions to add other sectors instead of selling. Note that these returns do not include dividends.

Other things to try:

- *"what's the price of PETR4?"*
- *"which position is weighing my portfolio down?"*
- *"what's my allocation per stock?"*