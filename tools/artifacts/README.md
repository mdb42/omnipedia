# Parked: the Artifacts section

Interactive pages made with Claude, parked on 2026-11-10 until they get a dedicated full-screen
presentation (the site owner's decision: two entries in the article column were a distraction
before deadlines). Nothing here is deployed.

- `static/`: the standalone pages (solar-neighborhood.html; solar-system.html, the Heliocenter
  model bundled from wiki-vault/solar-system-model.jsx with React 18.3.1 and three.js r128).
- `content/`: their description pages (what each shows, data, limits, how it was made).
- `index.html`: the listing template.

To restore the section as it was, see git history: PRs #61 (section) and #77 (Heliocenter) on
omniverse-web, and the commit that parked it. The `{{artifact: file.html | Caption}}` shortcode
is still supported by app/wiki.py.
