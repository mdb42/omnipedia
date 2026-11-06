# omnipedia.tech

Personal site (Flask) hosted on Azure App Service as `Omniverse`.

## Deploys

- **Every push to `main` deploys to production** via `.github/workflows/main_omniverse.yml`.
  Work on a branch; open a PR to run the build + smoke test without deploying.
- The smoke test imports the app and requests `/`, `/academics`, and every course page in
  `COURSES`. Add other new public pages to it.
- `tools/` is excluded from the deploy artifact.

## Layout

- `app/` — the hosted site. No database; pages are Jinja templates extending `base.html`
  (KaTeX math and highlight.js are loaded globally).
  - Course pages: register in `COURSES` (`app/routes.py`), add
    `templates/academics/<slug>.html` extending `academics/_course.html`.
    `eng-684.html` follows the ENG 684 portfolio rubric; `<p class="placeholder">` marks unfilled text.
- `tools/` — local-only development tooling, never deployed.
  - `tools/vault/` — scripts that maintain the Obsidian vault. Vault locations live in
    `tools/vault/vault_paths.py`; update it if the vault is reorganized.
- `wiki-vault/` — local Obsidian vault (gitignored, ~12 GB). Reference material and drafts
  for content authoring; nothing in it is published directly. The user reorganizes it freely.
  Academics page drafts: `wiki-vault/_projects/4. ENG 684 Portfolio Webpage/Academics.md`.
- `requirements.txt` is production only (pinned). `requirements-dev.txt` adds local tooling deps.

## History

The tag `archive/sql-wiki` marks the last state with the Azure SQL-backed `/wiki`
(models, API, seed/migration scripts). Its articles were exported to
`wiki-vault/_notes/Omnipedia DB Export/`.
