# portfolio-mcp

An [MCP](https://modelcontextprotocol.io) server that lets Claude read your B3 stock portfolio and calculate how it's doing, using current quotes from [brapi.dev](https://brapi.dev).

Ask Claude things like *"how's my portfolio doing?"* and it answers with your invested amount, current value, profit, return and allocation per position.

## Tools

| Tool | What it does |
|---|---|
| `ping` | Health check, returns `pong`. |
| `get_portfolio` | Returns your holdings (ticker, quantity, average price). |
| `get_quote` | Returns the current price for a ticker, e.g. `BBAS3`. |
| `portfolio_summary` | Fetches current prices for every holding and returns invested amount, current value, profit (BRL), return % and allocation % per position, plus portfolio totals. |

## Requirements

- Python 3.14+
- [uv](https://docs.astral.sh/uv/)
- A free brapi.dev API token: <https://brapi.dev/dashboard>
- [Claude Code](https://claude.com/claude-code) (or any MCP client)

## Installation

```bash
git clone https://github.com/viictor1/portfolio-mcp.git
cd portfolio-mcp
uv sync
```

### Add your holdings

Copy the example file and fill in your own positions:

```bash
cp src/portfolio_mcp/portfolio.example.json src/portfolio_mcp/portfolio.json
```

```json
[
  {"ticker": "BBAS3", "quantity": 100, "avg_price": 14.50},
  {"ticker": "PETR4", "quantity": 50, "avg_price": 38.00}
]
```

`portfolio.json` is git-ignored, so your real positions never get committed. If it doesn't exist, the server falls back to `portfolio.example.json`.

### Register the server in Claude Code

```bash
claude mcp add portfolio \
  -e BRAPI_TOKEN=your_token_here \
  -- uv run --directory /absolute/path/to/portfolio-mcp mcp run src/portfolio_mcp/server.py
```

The token is stored only in Claude Code's MCP config and passed to the server as an environment variable. It is never written to the repo.
Without a token the server still starts, and `ping`, `get_portfolio` and the `portfolio://holdings` resource keep working. Only the quote tools (`get_quote` and `portfolio_summary`) return an error.

Check that it's connected with `/mcp` inside Claude Code.

## Example

> **You:** how's my portfolio doing?
>
> **Claude:** You're up **R$ 129 (+1.20%)**: R$ 10,770 invested, worth R$ 10,899 now.
>
> | Ticker | Qty | Avg price | Current | P/L | Return | Allocation |
> |---|---|---|---|---|---|---|
> | BBAS3 | 300 | R$ 13.85 | R$ 15.62 | +R$ 531 | +12.78% | 43% |
> | PETR4 | 150 | R$ 44.10 | R$ 41.42 | −R$ 402 | −6.08% | 57% |

Other things to try:

- *"what's the price of PETR4?"*
- *"which position is weighing my portfolio down?"*
- *"what's my allocation per stock?"*

## Resources

| URI | What it does |
|---|---|
| `portfolio://holdings` | Your holdings as JSON. Attach it in Claude Code with `@portfolio:portfolio://holdings`. |

## Prompts

| Prompt | What it does |
|---|---|
| `review_portfolio` | Reviews P&L and allocation, points out the largest and worst positions and suggests rebalancing. Run it with `/mcp__portfolio__review_portfolio`. |