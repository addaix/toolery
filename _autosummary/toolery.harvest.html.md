# toolery.harvest

Harvesters: turn a source of raw assets into normalized [`Card`](toolery.base.html.md#toolery.base.Card) s.

A *harvester* is any iterable of `Card` s. Built-in harvesters cover the most
common corpora:

- [`folder()`](#toolery.harvest.folder) — any tree of markdown/text documents (the general case).
- [`skills()`](#toolery.harvest.skills) — Claude Agent Skills (`SKILL.md` with YAML frontmatter).

New asset kinds (agent specs, MCP tool schemas, packages) are added by writing
another generator that yields `Card` s — nothing else in the stack changes.

### Module Attributes

| [`SKIP_DIRS`](#toolery.harvest.SKIP_DIRS)    | version control, bins, environments, caches, worktree copies.                          |
|---------------------------------------------------------------|----------------------------------------------------------------------------------------|
| [`OVERLAY_FILE`](#toolery.harvest.OVERLAY_FILE) | The source of a rendered specialisation, beside its `SKILL.md` (`skill layer-render`). |

### Functions

| [`agents`](#toolery.harvest.agents)(root, \*[, kind])                          | Harvest Claude Code subagent specs (`.claude/agents/*.md`) under `root`.                      |
|----------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------|
| [`folder`](#toolery.harvest.folder)(root, \*[, kind, pattern])                 | Harvest markdown/text documents under `root` into cards.                                      |
| [`mcp`](#toolery.harvest.mcp)(source, \*[, kind])                           | Harvest configured MCP servers from an MCP config (`.mcp.json` or similar).                   |
| [`packages`](#toolery.harvest.packages)(root, \*[, kind])                        | Harvest Python packages (dirs with a `pyproject.toml`) under `root`.                          |
| [`rules`](#toolery.harvest.rules)(root, \*[, kind, pattern, layer, overlays]) | Harvest the *rules* inside instruction files: one card per list item, paragraph or table row. |
| [`skills`](#toolery.harvest.skills)(root, \*[, kind])                          | Harvest Claude Agent Skills (`SKILL.md` files) under `root` into cards.                       |

### toolery.harvest.OVERLAY_FILE *= 'overlay.yaml'*

The source of a rendered specialisation, beside its `SKILL.md` (`skill layer-render`).

### toolery.harvest.SKIP_DIRS *= frozenset({'.Trash', '.git', '.mypy_cache', '.pytest_cache', '.ruff_cache', '.tox', '.trash', '.venv', '.worktrees', '_\_pycache_\_', 'node_modules', 'venv', 'worktrees'})*

version control, bins, environments, caches, worktree copies.

* **Type:**
  Folders never walked

### toolery.harvest.agents(root, `*`, kind='agent')

Harvest Claude Code subagent specs (`.claude/agents/*.md`) under `root`.

Agent specs declare a YAML-frontmatter `name`; `.md` files without one are
skipped, and so are the folders in [`SKIP_DIRS`](#toolery.harvest.SKIP_DIRS). Pass a project root (finds
`**/agents/*.md`) or an `agents` dir directly.

### toolery.harvest.folder(root, `*`, kind='doc', pattern='\*\*/\*.md')

Harvest markdown/text documents under `root` into cards.

The card `id` is the path relative to `root`; `name` and `description`
are read from frontmatter when present, else derived from the first heading
and paragraph. `pattern` is a [`pathlib.Path.glob()`](https://docs.python.org/3/library/pathlib.html#pathlib.Path.glob) pattern (recursive
by default via `**`). Folders in [`SKIP_DIRS`](#toolery.harvest.SKIP_DIRS) (environments, version control,
worktree copies…) are left out, unless `pattern` names one.

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Card`](toolery.base.html.md#toolery.base.Card)]

### toolery.harvest.mcp(source, `*`, kind='mcp')

Harvest configured MCP servers from an MCP config (`.mcp.json` or similar).

`source` may be the config file itself or a directory containing a `.mcp.json`.
A server without a `description` is described by its command and package, or by
its host; its arguments, address and environment are left out. When neither can be
told with certainty, the description is empty.

### toolery.harvest.packages(root, `*`, kind='package')

Harvest Python packages (dirs with a `pyproject.toml`) under `root`.

Scans `root/pyproject.toml` and `root/*/pyproject.toml` (the common
folder-of-packages layout); name/description come from the `[project]` table.

### toolery.harvest.rules(root, `*`, kind='rule', pattern='\*\*/SKILL.md', layer=None, overlays=True)

Harvest the *rules* inside instruction files: one card per list item, paragraph or table row.

Where [`skills()`](#toolery.harvest.skills) answers “which skill is about X?” from descriptions, this answers
“do we have a rule about X, and where?” from the bodies. `root` is a folder (files
whose name matches `pattern`’s last part, by default every `SKILL.md` below it,
following symlinked folders and skipping [`SKIP_DIRS`](#toolery.harvest.SKIP_DIRS)) or one file (a `CLAUDE.md`, an
`AGENTS.md`). Each card’s `name` is the owner (the skill’s `name`, else its folder;
`parent/file` for other files), its `description` the rule’s text (search rules with
[`toolery.search.rule_search`](toolery.search.html.md#toolery.search.rule_search), which reads only that), its `tags` the heading
path, and its `extra` holds `owner`, `path`, `line`, `heading`, and when
present `rule_id` (a leading, set-off stable ID: `TR-3:`, `**TR-3**`),
`overrides` (a tuple of the core rule IDs an `Overrides TR-3: ...` line replaces),
`specialises` (the core skill named in the frontmatter’s `metadata`) and `layer`
(the caller’s label for this root, e.g. `core` or a client’s name).

A *rendered* specialisation (`skill layer-render`) has its overrides already applied, so
its text no longer says what it replaces. With `overlays` (the default) the
`overlay.yaml` beside such a `SKILL.md` is read, and each unit one of its items wrote
gets that item’s `overrides` (the core rule ID, for an override by rule), `reason`,
`origin` and `overlay_item` (its id). An item whose text is not in the `SKILL.md`
(changed since the render), or is there twice, marks nothing. Needs PyYAML
(`toolery[overlay]`); without it, or when an overlay cannot be read, a warning says so
and the rules come without this.

Card ids are unique within one call: `[layer/]owner:TR-3` for a rule with an ID (a
repeated ID gets `#2`), else `[layer/]owner:L<line>`, which is positional and moves
when the file above it changes.

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Card`](toolery.base.html.md#toolery.base.Card)]

### toolery.harvest.skills(root, `*`, kind='skill')

Harvest Claude Agent Skills (`SKILL.md` files) under `root` into cards.

Symlinked skill folders are followed (skill homes are mostly symlinks into their repos)
and bins, version control and environments ([`SKIP_DIRS`](#toolery.harvest.SKIP_DIRS)) skipped.

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Card`](toolery.base.html.md#toolery.base.Card)]
