"""
Single source of truth for where things live in the library vault (vault-library/).

If you reorganize the vault, update the paths here; every script in
tools/vault/ imports from this module.
"""
from pathlib import Path

REPO_ROOT     = Path(__file__).resolve().parents[2]
VAULT         = REPO_ROOT / "vault-library"

ANTHROPIC_DIR = VAULT / "anthropic"
RESEARCH_DIR  = ANTHROPIC_DIR / "Research"
