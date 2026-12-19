"""Phase 01 结构与配置测试：真实执行，不依赖网络。"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]


def test_required_layout():
    for rel in ["README.md", "LICENSE", ".gitignore", ".env.example", "THIRD_PARTY_NOTICES.md",
                "backend/requirements.txt", "backend/pyproject.toml", "frontend/package.json",
                "docs/architecture.md", "docs/data-sources.md", "docs/backtesting.md",
                "docs/deployment.md", "docs/api.md", "docs/development-log.md", "data/.gitkeep"]:
        assert (ROOT / rel).exists(), f"缺少 {rel}"


def test_requirements_are_pinned():
    lines = [l.strip() for l in (ROOT / "backend/requirements.txt").read_text().splitlines()
             if l.strip() and not l.startswith("#")]
    assert lines
    for line in lines:
        assert re.match(r"^[a-z0-9_.-]+==\d", line), f"未锁定版本: {line}"


def test_no_secrets_in_tracked_config():
    env = (ROOT / ".env.example").read_text()
    assert not re.search(r"(gh[pousr]_|github_pat_)[A-Za-z0-9_]{20,}", env)
    assert not re.search(r"HITHINK_API_KEY=\S+", env)
    text = "\n".join(p.read_text() for p in ROOT.rglob("*.md") if ".git" not in str(p))
    assert not re.search(r"(gh[pousr]_|github_pat_)[A-Za-z0-9_]{20,}", text)


def test_gitignore_protects_data_and_env():
    gi = (ROOT / ".gitignore").read_text()
    for token in ["*.duckdb", "*.parquet", ".env", "node_modules/", "dist/"]:
        assert token in gi, f".gitignore 缺少 {token}"
