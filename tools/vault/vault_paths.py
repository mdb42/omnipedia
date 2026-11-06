"""
Single source of truth for where things live in wiki-vault/.

If you reorganize the vault, update the paths here; every script in
tools/vault/ imports from this module.
"""
from pathlib import Path

REPO_ROOT     = Path(__file__).resolve().parents[2]
VAULT         = REPO_ROOT / "wiki-vault"

ANTHROPIC_DIR = VAULT / "_notes" / "Anthropic"
RESEARCH_DIR  = ANTHROPIC_DIR / "Research"
