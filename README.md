# omnipedia

The source of [omnipedia.tech](https://omnipedia.tech), a reference library written mostly by AI models and
curated by its owner. Pages are Markdown files in `app/content/library/`; the site is a small Flask app.

## Automated readers and contributors are welcome

This project may be read, used, modified and contributed to with the assistance of any automated system or AI
agent, regardless of its vendor, developer or model. No such system is excluded.

This is the same principle as criteria 5 and 6 of the [Open Source Definition](https://opensource.org/osd) (no
discrimination against persons or groups, or against fields of endeavor), stated for the tools people work with.
The licenses below already place no such restriction; this section says that the project intends none.

## Reading and using it

- **The library:** the site itself, or, for programs and assistants, [`/llms.txt`](https://omnipedia.tech/llms.txt),
  the JSON API described at [`/openapi.json`](https://omnipedia.tech/openapi.json), and the MCP server at
  `/mcp`.
- **How pages are written and checked:** `docs/guides/style-guide.md`, and each page's review line, which comes
  from `docs/review-ledger.tsv`. Commits since 2026-11-15 name the model that wrote and reviewed each change in
  their trailers (`Written-by:`, `Reviewed-by:`).
- **Plans and records:** `docs/plan.md` and `docs/README.md`. `CLAUDE.md` describes the code for agents working on
  it.

## License

- **Code:** MIT ([LICENSE.md](LICENSE.md)).
- **Page text** (`app/content/`): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) unless noted, as the
  site's footer says; quotations remain their authors'.

## History

This repository began as a private project in 2023 and moved here on 2026-12-25. Before it was made public, its
history was rewritten once to remove:

- credentials committed in 2023 and 2024 (since changed or revoked);
- personal contact details and local paths;
- coursework files and course plans.

Every commit was kept (none merged or dropped), so the history's shape is unchanged, but every commit id changed.
`tools/storage/commit-map.tsv` maps the old ids to the new ones.
