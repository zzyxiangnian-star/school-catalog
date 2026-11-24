# school-catalog

Remote marketplace catalog for **school** (Bots, Skills, Skill Packs, and MCP Plugins).

## Summary

- **Skill Catalog Entries (`catalog.json`)**: 109 total
  - **Skill Packs**: 24 packs (269 embedded child skills)
  - **Standalone & Curated Bot Skills**: 85 skills (45 GitHub standalone + 40 Chinese-localized Bot dependency skills by `sean`)
- **MCP Plugins (`plugins.json`)**: 66 plugins (37 HTTP, 29 stdio, including 9 Chinese connectors adapted from Octop and 3 personal mail IMAP/SMTP connectors)
- **Built-in Bots (`agents.json`)**: 27 Chinese-localized Bot templates (`creatorName: "sean"`)

## Structure

- `agents.json` — Built-in / curated Bot (Assistant) definitions (`schemaVersion: 1`)
- `catalog.json` — Curated Skill and Skill Pack index (`schemaVersion: 1`, `catalogVersion: "v1"`), ordered with hero (`docx`), for-you, new, and catalog（hero 和 for-you 为人工精选，其余保持原顺序）
- `plugins.json` — Curated MCP / Plugin catalog (`schemaVersion: 1`, `catalogVersion: "v1"`)
- `skills/` — Skill bundle archives (`<slug>.zip`) and icons (`<slug>.icon.svg`)
- `THIRD_PARTY_NOTICES.md` — Third-party attributions and MIT License notices (Octop, `email-smtp-imap-mcp`, `yuque-mcp`)
