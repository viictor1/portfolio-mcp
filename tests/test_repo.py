"""What a fresh clone gets: personal data stays out of git, the example and imports/ folder come along."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

pytestmark = pytest.mark.skipif(
    shutil.which("git") is None or not (ROOT / ".git").exists(), reason="needs a git checkout"
)


def is_ignored(path: str) -> bool:
    return subprocess.run(["git", "check-ignore", "-q", "--no-index", path], cwd=ROOT).returncode == 0


@pytest.mark.parametrize("path", [
    "src/portfolio_mcp/portfolio.json",
    "src/portfolio_mcp/portfolio.json.bak",
    "imports/negociacao-resumo-2026-12-14-18-41-28.xlsx",
    "imports/posicao-2026-12-14-18-38-43.xlsx",
    ".env",
])
def test_personal_files_are_ignored(path):
    assert is_ignored(path)


@pytest.mark.parametrize("path", [
    "imports/.gitkeep",
    "src/portfolio_mcp/portfolio.example.json",
    "src/portfolio_mcp/b3.py",
])
def test_shipped_files_are_not_ignored(path):
    assert (ROOT / path).exists()
    assert not is_ignored(path)


def test_no_personal_files_tracked():
    tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    assert not [f for f in tracked if f.endswith((".xlsx", ".bak")) or f.endswith("/portfolio.json")]


def test_example_portfolio_is_valid():
    holdings = json.loads((ROOT / "src/portfolio_mcp/portfolio.example.json").read_text(encoding="utf-8"))
    assert holdings
    assert all(set(h) == {"ticker", "quantity", "avg_price"} for h in holdings)
