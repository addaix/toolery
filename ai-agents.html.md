# For AI agents

`toolery` ships artifacts for coding agents alongside its code. This page lists
them, says where each lives in the repository, and points at the
machine-readable copies of this documentation.

## Skills

Skills are folders holding a `SKILL.md` (the [Agent Skills](https://agentskills.io) format): a description that tells an agent when to use it and a body with the procedure. Install one into your agent with `gh skill` (any host: `--agent claude-code`, `copilot`, `cursor`, `codex`, `gemini`), or use the copy bundled in the wheel.

### `toolery`

Use the toolery package to build a searchable catalog over a corpus of heterogeneous assets — Claude skills, subagent specs, MCP tools, docs, and Python packages — and find what you already have. Trigger when the user says “what do I have for X”, “find my skill/agent/tool/package for …”, “search my ecosystem / notes / packages”, “catalog my assets”, “which of my tools does …”, “give my agent one search tool (MCP)”, or wants lexical / semantic / federated search over a folder or their whole project ecosystem. Covers the catalog() / mine / discover / serve workflows, the lexical vs ir-semantic vs federated backends, and the ~/.config/toolery/sources.toml ecosystem preset.

```bash
gh skill install addaix/toolery toolery --agent claude-code
```

Source: [`toolery/data/skills/toolery`](https://github.com/addaix/toolery/tree/HEAD/toolery/data/skills/toolery) (bundled with the pip package).

### `toolery-dev`

Develop, extend, and maintain the toolery package (a searchable catalog over heterogeneous assets, built on the ir retrieval substrate). Use when contributing to toolery — adding a harvester (new asset kind), adding a search backend, working on the ir or MCP integrations, running its tests, or cutting a release. Covers the Card / Catalog / search_backend architecture, the harvest -> catalog -> search flow, the pluggable-backend seam, the optional-dependency (ir, py2mcp) lazy-import + importorskip test pattern, and the wads auto-publish-on-merge release flow.

```bash
gh skill install addaix/toolery toolery-dev --agent claude-code
```

Source: [`toolery/data/skills/toolery-dev`](https://github.com/addaix/toolery/tree/HEAD/toolery/data/skills/toolery-dev) (bundled with the pip package).

The bundled skills are also on disk after `pip install toolery`, under the package’s `data/skills/` directory; link them into an agent without network access with `skill link-skills <that directory>`.

## Instruction files

Files agents read before working in this repository.

- [`CLAUDE.md`](https://github.com/addaix/toolery/tree/HEAD/CLAUDE.md): read by Claude Code
- [`AGENTS.md`](https://github.com/addaix/toolery/tree/HEAD/AGENTS.md): read by Codex, Copilot, Cursor and other agents

## Machine-readable documentation

This site publishes the same documentation in forms that fit an agent’s context window:

- [`llms.txt`](https://addaix.github.io/toolery/llms.txt): an index of every page with a one-line description ([llms.txt](https://llmstxt.org) format)
- [`toolery.md`](https://addaix.github.io/toolery/toolery.md): the whole documentation as one Markdown file
- `<page>.html.md`: a rendered Markdown twin of every page, advertised from each page’s `<head>` with `<link rel="alternate" type="text/markdown">`
- [`objects.inv`](https://addaix.github.io/toolery/objects.inv): the Sphinx inventory: a symbol-to-URL index (`sphobjinv convert plain objects.inv -`)
