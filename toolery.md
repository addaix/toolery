> built 2026-12-28 16:09 UTC from e07c040 (main) · toolery 0.0.16. Details: build_info.json

# index.html.md

# toolery

A searchable, self-maintaining catalog over any corpus of tools, skills, agents, and components.

> **For humans:** you have better things to do than read a README. Point your coding agent at
> toolery’s skill — `gh skill install thorwhalen/toolery toolery` — and say  *“catalog my stuff
> and find me X.”* It takes it from there.

> **For agents, engineers, and control freaks:** welcome, the rest of this README is yours —
> and there’s an [`AGENTS.md`](AGENTS.md) with the canonical brief + module map.

Point `toolery` at a collection of heterogeneous assets — Claude skills, agent specs,
MCP tools, docs, or packages — and get **one** searchable catalog: ask  *“what do I
already have for X?”* and get a ranked answer, not fifty schemas.

```default
pip install toolery
```

## Quick start

Search a folder of notes/docs from the command line:

```bash
toolery search "dedupe a csv" ~/my/notes
```

Or from Python — the simplest thing that works, with zero configuration:

```python
import toolery

cat = toolery.catalog("~/my/notes")  # harvest a folder of markdown
for card, score in cat.search("parse pdf"):
    print(score, card.name, card.source_uri)
```

Out of the box the search is a fast, dependency-free lexical scorer, so nothing to
install, no models, no API keys.

## Any corpus, any asset kind

A catalog is built from **sources**. A source is a folder, a built-in *harvester*, or
bare cards:

```python
import toolery

cat = toolery.catalog(
    toolery.skills("~/.claude/skills"),  # Claude Agent Skills (SKILL.md)
    toolery.agents("~/.claude"),  # subagent specs (.claude/agents/*.md)
    toolery.packages("~/my/projects"),  # Python packages (pyproject.toml)
    toolery.mcp("~/my/project"),  # configured MCP servers (.mcp.json)
    "~/my/notes",  # a folder of docs
    [toolery.Card("grep", "tool", "grep", "search text with patterns")],
)
cat.search("find text in files")
cat.by_kind("skill")
cat.kinds  # {'skill': 42, 'agent': 9, 'package': 210, ...}
```

Built-in harvesters: `folder`, `skills`, `agents`, `packages`, `mcp` — each just a
generator of `Card`s, so adding a new asset kind is one small function. The CLI mirrors
them: `toolery skills|agents|packages <root>` (add `--query` to search).

Everything is projected onto one uniform record, the `Card`
(`id, kind, name, description, tags, source_uri, content_ref`). Supporting a new
asset kind (agent specs, MCP tool schemas, packages) is just another generator that
yields `Card`s — nothing else changes.

## Bring your own search

`catalog(...)` and `Catalog(...)` accept a `search_backend` — any callable
`(query, cards, *, limit) -> [(card, score), ...]`. The default,
`toolery.keyword_search`, needs no dependencies: BM25 over the words that carry a subject,
so “which of my tools parses pdfs?” finds “parse a pdf”. A semantic backend built on the
[`ir`](https://github.com/thorwhalen/ir) retrieval substrate drops into the same seam,
so you can start lexical and upgrade to embeddings without changing your calling code.

```python
from toolery import Catalog, keyword_search, IrBackend

cat = Catalog(cards, search_backend=keyword_search)  # zero-dependency default
cat = Catalog(
    cards, search_backend=IrBackend()
)  # embeddings — pip install 'toolery[ir]'
```

`IrBackend` embeds each card and answers by vector similarity, rebuilding only when the
cards change. Pass `embedder="light"` for a hermetic, no-download hashing embedder, or the
default MiniLM for real semantic matching. From the CLI: add `--semantic` to `toolery search`.

For a **multi-kind** catalog, `IrFederatedBackend` builds one `ir` corpus per kind and searches
them together via `ir.discover([...])` — per-kind abstention floors + Reciprocal Rank Fusion, so
skills, packages, and docs (whose similarity scores live on different scales) compare fairly:

```python
from toolery import Catalog, IrFederatedBackend

cat = Catalog(mixed_kind_cards, search_backend=IrFederatedBackend())
```

The CLI exposes it as `toolery discover "<query>" <root> --kinds skill,agent,doc,package`.

## Catalog your whole ecosystem

`toolery.contrib` builds a catalog over your usual asset locations in one call:

```python
from toolery import contrib

cat = contrib.everything(
    package_roots=["~/proj/mine"]
)  # + your ~/.claude skills & agents
cat.search("thing I half-remember writing")
```

Keep your locations in `~/.config/toolery/sources.toml` and search them all from the CLI:

```toml
[claude]
roots = ["~/.claude", "~/work/project"]
[packages]
roots = ["~/proj/mine", "~/proj/theirs"]
[harvesters]
refs = ["mymod:my_cards"]   # "module:function" -> your own Card/dict source (e.g. a private index)
```

```bash
toolery mine "which of my tools parses pdfs?"              # lexical
toolery mine "which of my tools parses pdfs?" --semantic   # ir federated (toolery[ir])
```

For a large corpus, warm a persistent on-disk index once (incremental via ir’s ledger, so
only changed assets are re-embedded) and reuse it across runs:

```bash
toolery index                                   # build/refresh the on-disk index
toolery mine "…" --semantic --persist           # reuse it — fast
```

Your paths and any private-source `refs` live in that local file — nothing personal is baked
into the package.

## Give an agent one search tool (MCP)

Instead of exposing a schema per asset, serve your whole catalog as a single MCP `search`
tool (needs `pip install 'toolery[mcp]'`):

```bash
toolery serve            # stdio MCP server over your ~/.config/toolery/sources.toml
toolery serve --http     # or Streamable HTTP
```

Point your agent host’s MCP config at that command and the agent gets **one** `search`
tool over everything — the “one search tool, not fifty schemas” idea, made concrete. In
Python:

```python
from toolery import make_server, contrib

make_server(contrib.everything(package_roots=["~/proj"])).run(transport="stdio")
```

## Skills (this package is AI-enabled)

toolery ships agent skills — install into any agent host with
[`gh skill`](https://github.com/github/gh-skill):

```bash
gh skill install thorwhalen/toolery toolery        # consumer: drive toolery to find your assets
gh skill install thorwhalen/toolery toolery-dev    # developer: extend & maintain toolery
```

They also ride along inside the wheel (`toolery/data/skills/`) and mirror to `.claude/skills/`
for Claude Code. Canonical agent instructions live in [`AGENTS.md`](AGENTS.md) (`CLAUDE.md` is
a thin shim over it).

## Status

Early (`0.x`). In place: the `Card`/catalog model; harvesters for folders, skills,
agents, packages, and MCP servers; a zero-dependency lexical backend; an optional
`ir`-backed **semantic** backend (`toolery[ir]`), plus federated multi-kind discovery
(`IrFederatedBackend` / `toolery discover`); a `contrib` ecosystem preset (`toolery mine`);
persistent incremental indexing (`toolery index` / `--persist`); MCP exposure as a single
`search` tool (`toolery serve`); and the CLI. Also integrated into `opsward` (`opsward find`).
Next: progressive-disclosure loading.


# api.html.md

# API reference

| [`toolery`](_autosummary/toolery.html.md#module-toolery)   | toolery — a searchable catalog over any corpus of tools, skills, agents, and components.   |
|---------------------------------------------------------------------------|--------------------------------------------------------------------------------------------|


# _autosummary/toolery.html.md

# toolery

toolery — a searchable catalog over any corpus of tools, skills, agents, and components.

Point `toolery` at a collection of heterogeneous assets — Claude skills, agent
specs, MCP tools, docs, or packages — and get one searchable catalog: ask  *“what do
I already have for X?”* and get a ranked answer, not fifty schemas.

Everything is projected onto a uniform [`Card`](_autosummary/toolery.html.md#toolery.Card); a pluggable `search_backend`
answers queries (the default is a zero-dependency keyword search, so it works out of
the box; a semantic backend built on the `ir` retrieval substrate drops into the
same seam).

```pycon
>>> import toolery
>>> cat = toolery.catalog([
...     toolery.Card('a', 'tool', 'csvdedupe', 'remove duplicate rows from a csv'),
...     toolery.Card('b', 'tool', 'pdfread', 'extract text from pdf files'),
... ])
>>> [c.name for c, score in cat.search('deduplicate csv rows')]
['csvdedupe']
```

### Functions

| [`catalog`](_autosummary/toolery.html.md#toolery.catalog)(\*sources[, search_backend])               | Build a [`Catalog`](_autosummary/toolery.html.md#toolery.Catalog) from one or more sources.    |
|-----------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------|
| [`folder`](_autosummary/toolery.html.md#toolery.folder)(root, \*[, kind, pattern])                  | Harvest markdown/text documents under `root` into cards.                                      |
| [`skills`](_autosummary/toolery.html.md#toolery.skills)(root, \*[, kind])                           | Harvest Claude Agent Skills (`SKILL.md` files) under `root` into cards.                       |
| [`rules`](_autosummary/toolery.html.md#toolery.rules)(root, \*[, kind, pattern, layer, overlays])  | Harvest the *rules* inside instruction files: one card per list item, paragraph or table row. |
| [`agents`](_autosummary/toolery.html.md#toolery.agents)(root, \*[, kind])                           | Harvest Claude Code subagent specs (`.claude/agents/*.md`) under `root`.                      |
| [`packages`](_autosummary/toolery.html.md#toolery.packages)(root, \*[, kind])                         | Harvest Python packages (dirs with a `pyproject.toml`) under `root`.                          |
| [`mcp`](_autosummary/toolery.html.md#toolery.mcp)(source, \*[, kind])                            | Harvest configured MCP servers from an MCP config (`.mcp.json` or similar).                   |
| [`keyword_search`](_autosummary/toolery.html.md#toolery.keyword_search)(query, cards, \*[, limit])          | Rank `cards` by the subject words they share with `query` (the default backend).              |
| [`lexical_search`](_autosummary/toolery.html.md#toolery.lexical_search)(query, cards, \*[, limit])          | Rank `cards` against `query` by token overlap, with name/phrase boosts.                       |
| [`bm25_search`](_autosummary/toolery.html.md#toolery.bm25_search)(query, cards, \*[, limit, k1, b, ...]) | Rank `cards` by Okapi BM25 over their text, with document frequencies from `cards`.           |
| [`rule_search`](_autosummary/toolery.html.md#toolery.rule_search)(query, cards, \*[, limit, k1, b, ...]) | Rank `cards` by Okapi BM25 over their text, with document frequencies from `cards`.           |
| [`make_server`](_autosummary/toolery.html.md#toolery.make_server)(catalog, \*[, name])                   | Build (but don't run) an MCP server exposing `catalog`'s search as one tool.                  |
| [`search_tool`](_autosummary/toolery.html.md#toolery.search_tool)(catalog)                               | Return a `search(query, limit=10)` function (an MCP-shaped tool) bound to `catalog`.          |

### Classes

| [`Card`](_autosummary/toolery.html.md#toolery.Card)(id, kind, name[, description, tags, ...])   | A normalized record for one catalogued asset.                                                      |
|---------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------|
| [`Catalog`](_autosummary/toolery.html.md#toolery.Catalog)([cards, search_backend])                 | A searchable catalog of [`Card`](_autosummary/toolery.base.html.md#toolery.base.Card) s. |
| [`SearchBackend`](_autosummary/toolery.html.md#toolery.SearchBackend)(\*args, \*\*kwargs)                | Callable protocol every search backend satisfies.                                                  |
| [`IrBackend`](_autosummary/toolery.html.md#toolery.IrBackend)(\*[, name, embedder, mode, ...])       | Semantic search backend delegating to the `ir` retrieval substrate.                                |
| [`IrFederatedBackend`](_autosummary/toolery.html.md#toolery.IrFederatedBackend)(\*[, name, embedder, ...])    | Federated semantic backend: one `ir` corpus **per card kind**, searched together.                  |

### *class* toolery.Card(id, kind, name, description='', tags=(), source_uri=None, content_ref=None, extra=<factory>)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A normalized record for one catalogued asset.

The card is the *cheap* unit of discovery: small, uniform, and searchable.
The full asset (a file, a package, a tool schema) is referenced by
`content_ref`/`source_uri` and loaded on demand.

```pycon
>>> c = Card(id='x', kind='skill', name='CSV deduper',
...          description='remove duplicate rows from a csv', tags=('data',))
>>> c.text
'CSV deduper\nremove duplicate rows from a csv\ndata'
>>> c.kind
'skill'
```

#### *property* text *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

The searchable text surface of the card (name, description, tags).

#### to_dict()

A plain-dict view of the card (JSON-friendly, `extra` flattened out).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### *class* toolery.Catalog(cards=(), \*, search_backend=<function keyword_search>)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A searchable catalog of [`Card`](_autosummary/toolery.base.html.md#toolery.base.Card) s.

```pycon
>>> cat = Catalog([
...     Card('a', 'skill', 'CSV deduper', 'removes duplicate rows from csv'),
...     Card('b', 'skill', 'PDF reader', 'extract text from pdf files'),
... ])
>>> len(cat)
2
>>> [c.name for c, _ in cat.search('deduplicate a csv')]
['CSV deduper']
>>> [c.name for c in cat.by_kind('skill')]
['CSV deduper', 'PDF reader']
```

Assets that share an id are all kept: a repeated id gets `#2`.

#### by_kind(kind)

All cards of a given `kind`.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Card`](_autosummary/toolery.base.html.md#toolery.base.Card)]

#### *property* cards *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[Card](_autosummary/toolery.base.html.md#toolery.base.Card)]*

All cards in the catalog.

#### *property* kinds *: [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [int](https://docs.python.org/3/builtins/functions.html#int)]*

Mapping of `kind` to the number of cards of that kind.

#### search(query, `*`, limit=10)

Ranked `(card, score)` results for `query` via the search backend.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Card`](_autosummary/toolery.base.html.md#toolery.base.Card), [`float`](https://docs.python.org/3/builtins/functions.html#float)]]

### *class* toolery.IrBackend(`*`, name='toolery', embedder='default', mode='dense', persist=False, min_score=0.0)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Semantic search backend delegating to the `ir` retrieval substrate.

Satisfies the `(query, cards, *, limit) -> [(card, score), ...]` search-backend
contract, so it is a drop-in for [`toolery.Catalog`](_autosummary/toolery.html.md#toolery.Catalog)’s `search_backend`. The
`ir` corpus is built lazily on first search and cached, and rebuilt only when the
cards change. Only hits above `min_score` are returned (precision-favoring).

Args (keyword-only):
: name: corpus name handed to `ir`.
  embedder: `"default"` (MiniLM) for real semantics, `"light"` for a
  <br/>
  > hermetic pure-numpy hashing embedder (no download/network).
  <br/>
  mode: `ir` retrieval mode — `"dense"`, `"lexical"`, or `"hybrid"`.
  persist: if True, use `ir`’s file-backed store (incremental across runs)
  <br/>
  > instead of the default in-memory store.
  <br/>
  min_score: drop hits at or below this similarity (default 0.0).

### *class* toolery.IrFederatedBackend(`*`, name='toolery', embedder='default', mode='dense', min_score=None, max_k=None, persist=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Federated semantic backend: one `ir` corpus **per card kind**, searched together.

Delegates to `ir.discover([...])`, which gates each per-kind corpus on its own
(raw-score) abstention floor, fuses across corpora with Reciprocal Rank Fusion, then
applies distractor-robust selection — so heterogeneous kinds (skills vs. packages vs.
docs), whose similarity scores live on different scales, compare fairly. This is the
multi-corpus discovery the catalog is designed around.

Same drop-in contract as [`IrBackend`](_autosummary/toolery.html.md#toolery.IrBackend). Args (keyword-only):
: name: prefix for the per-kind corpus names.
  embedder: `"default"` (MiniLM) or `"light"` (hermetic hashing).
  mode: `ir` mode — `"dense"` (warning-free), `"lexical"`, or `"hybrid"`.
  min_score: federated abstention floor — `None`, `"auto"`, or a
  <br/>
  > `{corpus_name: float|"auto"|None}` mapping (a bare float is invalid here).
  <br/>
  max_k: cap on committed results (defaults to the per-call `limit`).
  persist: if True, use ir’s file-backed store (incremental across runs via the
  <br/>
  > ledger) instead of the in-memory store.

### *class* toolery.SearchBackend(\*args, \*\*kwargs)

Bases: [`Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol)

Callable protocol every search backend satisfies.

### toolery.agents(root, `*`, kind='agent')

Harvest Claude Code subagent specs (`.claude/agents/*.md`) under `root`.

Agent specs declare a YAML-frontmatter `name`; `.md` files without one are
skipped, and so are the folders in `SKIP_DIRS`. Pass a project root (finds
`**/agents/*.md`) or an `agents` dir directly.

### toolery.bm25_search(query, cards, \*, limit=10, k1=1.2, b=0.75, tokenize=functools.partial(<function subject_tokens>, stopwords=frozenset({'my', 'any', 'will', "there's", 'if', 'with', 'and', 'how', 'your', 'do', 'can', 'for', 'from', 'at', 'is', 'where', 'when', 'which', 'who', 'of', 'these', 'to', 'be', 'are', 'we', 'why', 'no', 'you', 'our', 'does', 'in', 'so', 'that', 'were', 'or', 'but', 'they', 'was', 'me', 'as', 'not', 'has', 'its', 'than', 'the', 'their', 'this', 'have', 'a', 'them', 'on', 'then', 'there', 'what', 'into', 'an', 'by', 'i', 'about', 'it'})), text=<function <lambda>>)

Rank `cards` by Okapi BM25 over their text, with document frequencies from `cards`.

Use it over many short, similar cards (the rules of [`toolery.harvest.rules()`](_autosummary/toolery.harvest.html.md#toolery.harvest.rules),
chunks, lines), where [`lexical_search()`](_autosummary/toolery.html.md#toolery.lexical_search)’s plain overlap ranks a long card that
repeats common words above the one short line that is about the query. Stopwords
are dropped and tokens lightly stemmed (`tokenize` is the seam);
`text` picks what of a card is read ([`rule_search`](_autosummary/toolery.html.md#toolery.rule_search) reads only the rule).
Only cards that share a query token are returned. Document frequencies are computed
from `cards` on each call (tokens are cached): about 0.1 s for 3,000 cards.

```pycon
>>> cards = [
...     Card('a', 'rule', 'md', 'Never hard-wrap prose in Markdown files.'),
...     Card('b', 'rule', 'md', 'Use headings in Markdown files and keep Markdown tidy.'),
...     Card('c', 'rule', 'git', 'Never force-push to main.'),
... ]
>>> [c.id for c, _ in bm25_search('do we have a rule about wrapping markdown?', cards)]
['a', 'b']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Card`](_autosummary/toolery.base.html.md#toolery.base.Card), [`float`](https://docs.python.org/3/builtins/functions.html#float)]]

### toolery.catalog(\*sources, search_backend=<function keyword_search>)

Build a [`Catalog`](_autosummary/toolery.html.md#toolery.Catalog) from one or more sources.

A *source* is a folder path (harvested as markdown), a harvester iterable of
cards (e.g. [`toolery.skills()`](_autosummary/toolery.html.md#toolery.skills)), or bare [`Card`](_autosummary/toolery.base.html.md#toolery.base.Card) s.

```pycon
>>> cat = catalog([Card('x', 'tool', 'grep', 'search text with patterns')])
>>> cat.search('pattern search')[0][0].name
'grep'
```

* **Return type:**
  [`Catalog`](_autosummary/toolery.html.md#toolery.Catalog)

### toolery.folder(root, `*`, kind='doc', pattern='\*\*/\*.md')

Harvest markdown/text documents under `root` into cards.

The card `id` is the path relative to `root`; `name` and `description`
are read from frontmatter when present, else derived from the first heading
and paragraph. `pattern` is a [`pathlib.Path.glob()`](https://docs.python.org/3/library/pathlib.html#pathlib.Path.glob) pattern (recursive
by default via `**`). Folders in `SKIP_DIRS` (environments, version control,
worktree copies…) are left out, unless `pattern` names one.

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Card`](_autosummary/toolery.base.html.md#toolery.base.Card)]

### toolery.keyword_search(query, cards, `*`, limit=10)

Rank `cards` by the subject words they share with `query` (the default backend).

[`bm25_search()`](_autosummary/toolery.html.md#toolery.bm25_search), so common words count for nothing and “parses pdfs” finds
“parse a pdf”; the name of a card weighs as much as three mentions. When no card shares a word, the cards
that contain the query as it is written: part of a word, or a script that has no
spaces between words. A query of common words only finds a card of that very name.

```pycon
>>> cards = [
...     Card('a', 'tool', 'pdfread', 'parse a pdf'),
...     Card('b', 'tool', 'notes', 'which of my notes are out of date'),
... ]
>>> [c.id for c, _ in keyword_search('which of my tools parses pdfs?', cards)]
['a']
>>> [c.id for c, _ in keyword_search('pdfr', cards)]
['a']
>>> keyword_search('which of my', cards)
[]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Card`](_autosummary/toolery.base.html.md#toolery.base.Card), [`float`](https://docs.python.org/3/builtins/functions.html#float)]]

### toolery.lexical_search(query, cards, `*`, limit=10)

Rank `cards` against `query` by token overlap, with name/phrase boosts.

Precision-favoring: a card is only returned if it shares a query token or
contains the whole query as a substring — so an empty or irrelevant query
yields nothing rather than noise.

```pycon
>>> cards = [
...     Card('a', 'skill', 'CSV deduper', 'removes duplicate rows from csv'),
...     Card('b', 'skill', 'PDF reader', 'extract text from pdf files'),
... ]
>>> [(c.name, round(s, 2)) for c, s in lexical_search('dedupe csv', cards)]
[('CSV deduper', 0.75)]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Card`](_autosummary/toolery.base.html.md#toolery.base.Card), [`float`](https://docs.python.org/3/builtins/functions.html#float)]]

### toolery.make_server(catalog, `*`, name='toolery')

Build (but don’t run) an MCP server exposing `catalog`’s search as one tool.

### toolery.mcp(source, `*`, kind='mcp')

Harvest configured MCP servers from an MCP config (`.mcp.json` or similar).

`source` may be the config file itself or a directory containing a `.mcp.json`.
A server without a `description` is described by its command and package, or by
its host; its arguments, address and environment are left out. When neither can be
told with certainty, the description is empty.

### toolery.packages(root, `*`, kind='package')

Harvest Python packages (dirs with a `pyproject.toml`) under `root`.

Scans `root/pyproject.toml` and `root/*/pyproject.toml` (the common
folder-of-packages layout); name/description come from the `[project]` table.

### toolery.rule_search(query, cards, \*, limit=10, k1=1.2, b=0.75, tokenize=<function subject_tokens>, text=<function <lambda>>)

Rank `cards` by Okapi BM25 over their text, with document frequencies from `cards`.

Use it over many short, similar cards (the rules of [`toolery.harvest.rules()`](_autosummary/toolery.harvest.html.md#toolery.harvest.rules),
chunks, lines), where [`lexical_search()`](_autosummary/toolery.html.md#toolery.lexical_search)’s plain overlap ranks a long card that
repeats common words above the one short line that is about the query. Stopwords
are dropped and tokens lightly stemmed (`tokenize` is the seam);
`text` picks what of a card is read ([`rule_search`](_autosummary/toolery.html.md#toolery.rule_search) reads only the rule).
Only cards that share a query token are returned. Document frequencies are computed
from `cards` on each call (tokens are cached): about 0.1 s for 3,000 cards.

```pycon
>>> cards = [
...     Card('a', 'rule', 'md', 'Never hard-wrap prose in Markdown files.'),
...     Card('b', 'rule', 'md', 'Use headings in Markdown files and keep Markdown tidy.'),
...     Card('c', 'rule', 'git', 'Never force-push to main.'),
... ]
>>> [c.id for c, _ in bm25_search('do we have a rule about wrapping markdown?', cards)]
['a', 'b']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Card`](_autosummary/toolery.base.html.md#toolery.base.Card), [`float`](https://docs.python.org/3/builtins/functions.html#float)]]

### toolery.rules(root, `*`, kind='rule', pattern='\*\*/SKILL.md', layer=None, overlays=True)

Harvest the *rules* inside instruction files: one card per list item, paragraph or table row.

Where [`skills()`](_autosummary/toolery.html.md#toolery.skills) answers “which skill is about X?” from descriptions, this answers
“do we have a rule about X, and where?” from the bodies. `root` is a folder (files
whose name matches `pattern`’s last part, by default every `SKILL.md` below it,
following symlinked folders and skipping `SKIP_DIRS`) or one file (a `CLAUDE.md`, an
`AGENTS.md`). Each card’s `name` is the owner (the skill’s `name`, else its folder;
`parent/file` for other files), its `description` the rule’s text (search rules with
[`toolery.search.rule_search`](_autosummary/toolery.search.html.md#toolery.search.rule_search), which reads only that), its `tags` the heading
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
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Card`](_autosummary/toolery.base.html.md#toolery.base.Card)]

### toolery.search_tool(catalog)

Return a `search(query, limit=10)` function (an MCP-shaped tool) bound to `catalog`.

Its signature and docstring become the MCP tool schema and description.

### toolery.skills(root, `*`, kind='skill')

Harvest Claude Agent Skills (`SKILL.md` files) under `root` into cards.

Symlinked skill folders are followed (skill homes are mostly symlinks into their repos)
and bins, version control and environments (`SKIP_DIRS`) skipped.

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Card`](_autosummary/toolery.base.html.md#toolery.base.Card)]

### Modules

| [`contrib`](_autosummary/toolery.contrib.html.md#module-toolery.contrib)       | Convenience presets: build a catalog over your usual asset locations in one call.                                                  |
|---------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------|
| [`base`](_autosummary/toolery.base.html.md#module-toolery.base)             | Core data model for toolery: the normalized asset `Card`.                                                                          |
| [`cli`](_autosummary/toolery.cli.html.md#module-toolery.cli)               | Command-line interface for toolery (`cw` dispatch).                                                                                |
| [`harvest`](_autosummary/toolery.harvest.html.md#module-toolery.harvest)       | Harvesters: turn a source of raw assets into normalized [`Card`](_autosummary/toolery.base.html.md#toolery.base.Card) s. |
| [`ir_backend`](_autosummary/toolery.ir_backend.html.md#module-toolery.ir_backend) | An `ir`-backed semantic search backend for toolery.                                                                                |
| [`mcp_server`](_autosummary/toolery.mcp_server.html.md#module-toolery.mcp_server) | Expose a toolery catalog's search as an MCP server — one search tool for agents.                                                   |
| [`search`](_autosummary/toolery.search.html.md#module-toolery.search)         | Search backends for toolery.                                                                                                       |


# _autosummary/toolery.contrib.html.md

# toolery.contrib

Convenience presets: build a catalog over your usual asset locations in one call.

General for any user — pass roots explicitly, or keep them in a local config file. To pull
in a custom source (for example a private skill index), list a `"module:function"`
reference in the config’s `[harvesters] refs`; toolery imports it lazily. Nothing here
hardcodes a personal path, so it stays useful for everyone while you dogfood it on your own
ecosystem: your paths live in `~/.config/toolery/sources.toml` on your machine, not in code.

### Functions

| [`claude_agents`](_autosummary/toolery.contrib.html.md#toolery.contrib.claude_agents)(\*roots[, home, include_home])   | Subagent cards from each of `roots` and (by default) `~/.claude`.         |
|-------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------|
| [`claude_skills`](_autosummary/toolery.contrib.html.md#toolery.contrib.claude_skills)(\*roots[, home, include_home])   | Skill cards from each of `roots` and (by default) `~/.claude`.            |
| [`everything`](_autosummary/toolery.contrib.html.md#toolery.contrib.everything)(\*[, home, claude_roots, ...])      | One catalog over your Claude skills + subagents and your Python packages. |
| [`from_config`](_autosummary/toolery.contrib.html.md#toolery.contrib.from_config)([path, search_backend])            | Build a catalog from a TOML config of sources.                            |
| [`python_packages`](_autosummary/toolery.contrib.html.md#toolery.contrib.python_packages)(\*roots)                       | Package cards from each root (a folder containing packages).              |

### toolery.contrib.claude_agents(\*roots, home='~', include_home=True)

Subagent cards from each of `roots` and (by default) `~/.claude`.

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Card`](_autosummary/toolery.base.html.md#toolery.base.Card)]

### toolery.contrib.claude_skills(\*roots, home='~', include_home=True)

Skill cards from each of `roots` and (by default) `~/.claude`.

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Card`](_autosummary/toolery.base.html.md#toolery.base.Card)]

### toolery.contrib.everything(`*`, home='~', claude_roots=(), package_roots=(), search_backend=None)

One catalog over your Claude skills + subagents and your Python packages.

`claude_roots`/`package_roots` are extra locations to scan; `~/.claude` is
always included for Claude assets (pass `home` to relocate). Supply a
`search_backend` (e.g. `IrBackend()` / `IrFederatedBackend()`) for semantics.

* **Return type:**
  [`Catalog`](_autosummary/toolery.html.md#toolery.Catalog)

### toolery.contrib.from_config(path=None, `*`, search_backend=None)

Build a catalog from a TOML config of sources.

Schema (every section optional):

```default
[claude]
roots = ["~/.claude", "~/work/project"]
[packages]
roots = ["~/proj/mine", "~/proj/theirs"]
[harvesters]
refs = ["mymod:my_cards"]   # "module:function" -> iterable of Card or card dicts
```

Your personal paths live in this file on your machine, not in any committed code.
Reading the config needs Python 3.11+ (`tomllib`).

* **Return type:**
  [`Catalog`](_autosummary/toolery.html.md#toolery.Catalog)

### toolery.contrib.python_packages(\*roots)

Package cards from each root (a folder containing packages).

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Card`](_autosummary/toolery.base.html.md#toolery.base.Card)]


# _autosummary/toolery.base.html.md

# toolery.base

Core data model for toolery: the normalized asset `Card`.

Every asset the catalog knows about — a Claude skill, an agent spec, an MCP tool,
a research report, a package — is projected onto one uniform record, the
[`Card`](_autosummary/toolery.base.html.md#toolery.base.Card), so that a single search surface can range over all of them.

### Classes

| [`Card`](_autosummary/toolery.base.html.md#toolery.base.Card)(id, kind, name[, description, tags, ...])   | A normalized record for one catalogued asset.   |
|---------------------------------------------------------------------------------------------------|-------------------------------------------------|

### *class* toolery.base.Card(id, kind, name, description='', tags=(), source_uri=None, content_ref=None, extra=<factory>)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A normalized record for one catalogued asset.

The card is the *cheap* unit of discovery: small, uniform, and searchable.
The full asset (a file, a package, a tool schema) is referenced by
`content_ref`/`source_uri` and loaded on demand.

```pycon
>>> c = Card(id='x', kind='skill', name='CSV deduper',
...          description='remove duplicate rows from a csv', tags=('data',))
>>> c.text
'CSV deduper\nremove duplicate rows from a csv\ndata'
>>> c.kind
'skill'
```

#### *property* text *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

The searchable text surface of the card (name, description, tags).

#### to_dict()

A plain-dict view of the card (JSON-friendly, `extra` flattened out).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)


# _autosummary/toolery.cli.html.md

# toolery.cli

Command-line interface for toolery (`cw` dispatch).

Follows the SSOT pattern: functions in `_dispatch_funcs` become subcommands.

### Functions

| [`agents`](_autosummary/toolery.cli.html.md#toolery.cli.agents)(root[, query, limit])                    | List (or search) Claude Code subagent specs (.claude/agents/<br/><br/>```<br/>*<br/>```<br/><br/>.md) under ROOT.   |
|--------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------|
| [`discover`](_autosummary/toolery.cli.html.md#toolery.cli.discover)(query, root, \*[, limit, kinds, ...])  | Federated semantic search across multiple asset KINDS under ROOT (needs toolery[ir]).                               |
| [`index`](_autosummary/toolery.cli.html.md#toolery.cli.index)([config, embedder])                       | Build or refresh the on-disk semantic index for your configured sources.                                            |
| [`main`](_autosummary/toolery.cli.html.md#toolery.cli.main)()                                          | Dispatch the toolery CLI subcommands.                                                                               |
| [`mine`](_autosummary/toolery.cli.html.md#toolery.cli.mine)(query, \*[, config, limit, semantic, ...]) | Search across YOUR configured ecosystem (~/.config/toolery/sources.toml) for QUERY.                                 |
| [`packages`](_autosummary/toolery.cli.html.md#toolery.cli.packages)(root[, query, limit])                  | List (or search) Python packages (dirs with pyproject.toml) under ROOT.                                             |
| [`rules`](_autosummary/toolery.cli.html.md#toolery.cli.rules)(query, \*roots[, limit, pattern])         | Find the rules about QUERY inside the instruction files under ROOTS (SKILL.md folders, CLAUDE.md files).            |
| [`search`](_autosummary/toolery.cli.html.md#toolery.cli.search)(query, source, \*[, kind, limit, ...])   | Search a folder corpus of documents (SOURCE) for QUERY, ranked best-first.                                          |
| [`serve`](_autosummary/toolery.cli.html.md#toolery.cli.serve)([config, http, name])                     | Serve your ecosystem's search as an MCP server exposing a single `search` tool.                                     |
| [`skills`](_autosummary/toolery.cli.html.md#toolery.cli.skills)(root[, query, limit])                    | List (or, with QUERY, search) Claude Agent Skills (SKILL.md) under ROOT.                                            |

### toolery.cli.agents(root, query='', `*`, limit=10)

List (or search) Claude Code subagent specs (.claude/agents/

```
*
```

.md) under ROOT.

### toolery.cli.discover(query, root, `*`, limit=10, kinds='skill,agent,doc', embedder='default', persist=False)

Federated semantic search across multiple asset KINDS under ROOT (needs toolery[ir]).

Harvests each of KINDS (comma-separated: skill,agent,doc,package,mcp), builds one ir
corpus per kind, and searches them together with RRF fusion + abstention. Example:
`toolery discover "parse a pdf" ~/proj --kinds skill,doc,package`

### toolery.cli.index(config=None, `*`, embedder='default')

Build or refresh the on-disk semantic index for your configured sources.

Warms ir’s persistent index (incremental via the ledger) so later `toolery mine
--semantic --persist` is fast. Needs `pip install 'toolery[ir]'`.

### toolery.cli.main()

Dispatch the toolery CLI subcommands.

`cw.dispatch` *returns* the exit code (argh exited by itself), so the
`SystemExit` here is what makes `toolery no-such-command` exit 2.

### toolery.cli.mine(query, `*`, config=None, limit=10, semantic=False, persist=False)

Search across YOUR configured ecosystem (~/.config/toolery/sources.toml) for QUERY.

Configure sources once (see toolery.contrib.from_config); with –semantic, search via
the ir federated backend (needs `pip install 'toolery[ir]'`); with –persist, reuse
an on-disk index (incremental across runs — warm it first with `toolery index`).

### toolery.cli.packages(root, query='', `*`, limit=10)

List (or search) Python packages (dirs with pyproject.toml) under ROOT.

### toolery.cli.rules(query, \*roots, limit=10, pattern='\*\*/SKILL.md')

Find the rules about QUERY inside the instruction files under ROOTS (SKILL.md folders, CLAUDE.md files).

Answers “do we have a rule about X?”: one line per rule, its owner and [file:line](file:line), and the core
rule it overrides (with the reason, for a specialisation rendered from an overlay.yaml).
PATTERN picks the files in folder roots (e.g. “

```
**
```

/AGENTS.md”).

### toolery.cli.search(query, source, `*`, kind='doc', limit=10, pattern='\*\*/\*.md', semantic=False)

Search a folder corpus of documents (SOURCE) for QUERY, ranked best-first.

With –semantic, use the ir embedding backend (needs `pip install 'toolery[ir]'`).

### Example

`toolery search "dedupe csv" ~/notes`

### toolery.cli.serve(config=None, `*`, http=False, name='toolery')

Serve your ecosystem’s search as an MCP server exposing a single `search` tool.

Builds a catalog from ~/.config/toolery/sources.toml (see toolery.contrib.from_config)
and serves it over stdio (or –http). Point your agent host’s MCP config at this
command so the agent gets one search tool over everything. Needs `toolery[mcp]`.

### toolery.cli.skills(root, query='', `*`, limit=10)

List (or, with QUERY, search) Claude Agent Skills (SKILL.md) under ROOT.


# _autosummary/toolery.harvest.html.md

# toolery.harvest

Harvesters: turn a source of raw assets into normalized [`Card`](_autosummary/toolery.base.html.md#toolery.base.Card) s.

A *harvester* is any iterable of `Card` s. Built-in harvesters cover the most
common corpora:

- [`folder()`](_autosummary/toolery.harvest.html.md#toolery.harvest.folder) — any tree of markdown/text documents (the general case).
- [`skills()`](_autosummary/toolery.harvest.html.md#toolery.harvest.skills) — Claude Agent Skills (`SKILL.md` with YAML frontmatter).

New asset kinds (agent specs, MCP tool schemas, packages) are added by writing
another generator that yields `Card` s — nothing else in the stack changes.

### Module Attributes

| [`SKIP_DIRS`](_autosummary/toolery.harvest.html.md#toolery.harvest.SKIP_DIRS)    | version control, bins, environments, caches, worktree copies.                          |
|---------------------------------------------------------------|----------------------------------------------------------------------------------------|
| [`OVERLAY_FILE`](_autosummary/toolery.harvest.html.md#toolery.harvest.OVERLAY_FILE) | The source of a rendered specialisation, beside its `SKILL.md` (`skill layer-render`). |

### Functions

| [`agents`](_autosummary/toolery.harvest.html.md#toolery.harvest.agents)(root, \*[, kind])                          | Harvest Claude Code subagent specs (`.claude/agents/*.md`) under `root`.                      |
|----------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------|
| [`folder`](_autosummary/toolery.harvest.html.md#toolery.harvest.folder)(root, \*[, kind, pattern])                 | Harvest markdown/text documents under `root` into cards.                                      |
| [`mcp`](_autosummary/toolery.harvest.html.md#toolery.harvest.mcp)(source, \*[, kind])                           | Harvest configured MCP servers from an MCP config (`.mcp.json` or similar).                   |
| [`packages`](_autosummary/toolery.harvest.html.md#toolery.harvest.packages)(root, \*[, kind])                        | Harvest Python packages (dirs with a `pyproject.toml`) under `root`.                          |
| [`rules`](_autosummary/toolery.harvest.html.md#toolery.harvest.rules)(root, \*[, kind, pattern, layer, overlays]) | Harvest the *rules* inside instruction files: one card per list item, paragraph or table row. |
| [`skills`](_autosummary/toolery.harvest.html.md#toolery.harvest.skills)(root, \*[, kind])                          | Harvest Claude Agent Skills (`SKILL.md` files) under `root` into cards.                       |

### toolery.harvest.OVERLAY_FILE *= 'overlay.yaml'*

The source of a rendered specialisation, beside its `SKILL.md` (`skill layer-render`).

### toolery.harvest.SKIP_DIRS *= frozenset({'.Trash', '.git', '.mypy_cache', '.pytest_cache', '.ruff_cache', '.tox', '.trash', '.venv', '.worktrees', '_\_pycache_\_', 'node_modules', 'venv', 'worktrees'})*

version control, bins, environments, caches, worktree copies.

* **Type:**
  Folders never walked

### toolery.harvest.agents(root, `*`, kind='agent')

Harvest Claude Code subagent specs (`.claude/agents/*.md`) under `root`.

Agent specs declare a YAML-frontmatter `name`; `.md` files without one are
skipped, and so are the folders in [`SKIP_DIRS`](_autosummary/toolery.harvest.html.md#toolery.harvest.SKIP_DIRS). Pass a project root (finds
`**/agents/*.md`) or an `agents` dir directly.

### toolery.harvest.folder(root, `*`, kind='doc', pattern='\*\*/\*.md')

Harvest markdown/text documents under `root` into cards.

The card `id` is the path relative to `root`; `name` and `description`
are read from frontmatter when present, else derived from the first heading
and paragraph. `pattern` is a [`pathlib.Path.glob()`](https://docs.python.org/3/library/pathlib.html#pathlib.Path.glob) pattern (recursive
by default via `**`). Folders in [`SKIP_DIRS`](_autosummary/toolery.harvest.html.md#toolery.harvest.SKIP_DIRS) (environments, version control,
worktree copies…) are left out, unless `pattern` names one.

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Card`](_autosummary/toolery.base.html.md#toolery.base.Card)]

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

Where [`skills()`](_autosummary/toolery.harvest.html.md#toolery.harvest.skills) answers “which skill is about X?” from descriptions, this answers
“do we have a rule about X, and where?” from the bodies. `root` is a folder (files
whose name matches `pattern`’s last part, by default every `SKILL.md` below it,
following symlinked folders and skipping [`SKIP_DIRS`](_autosummary/toolery.harvest.html.md#toolery.harvest.SKIP_DIRS)) or one file (a `CLAUDE.md`, an
`AGENTS.md`). Each card’s `name` is the owner (the skill’s `name`, else its folder;
`parent/file` for other files), its `description` the rule’s text (search rules with
[`toolery.search.rule_search`](_autosummary/toolery.search.html.md#toolery.search.rule_search), which reads only that), its `tags` the heading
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
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Card`](_autosummary/toolery.base.html.md#toolery.base.Card)]

### toolery.harvest.skills(root, `*`, kind='skill')

Harvest Claude Agent Skills (`SKILL.md` files) under `root` into cards.

Symlinked skill folders are followed (skill homes are mostly symlinks into their repos)
and bins, version control and environments ([`SKIP_DIRS`](_autosummary/toolery.harvest.html.md#toolery.harvest.SKIP_DIRS)) skipped.

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Card`](_autosummary/toolery.base.html.md#toolery.base.Card)]


# _autosummary/toolery.ir_backend.html.md

# toolery.ir_backend

An `ir`-backed semantic search backend for toolery.

Optional — requires the `ir` package (`pip install 'toolery[ir]'`). It embeds each
card’s text with `ir`’s retrieval substrate and answers queries by vector similarity,
rebuilding the index only when the catalog’s cards change (content-fingerprinted).

The default embedder (a MiniLM sentence-transformer) gives real semantic matching;
`embedder="light"` uses `ir`’s pure-numpy hashing embedder — no model download, no
network — which is what the tests use.

Drop it into any [`toolery.Catalog`](_autosummary/toolery.html.md#toolery.Catalog) in place of the default lexical backend:

```default
from toolery import Catalog
from toolery.ir_backend import IrBackend

cat = Catalog(cards, search_backend=IrBackend())        # MiniLM semantics
cat = Catalog(cards, search_backend=IrBackend(embedder="light"))  # hermetic
```

### Classes

| [`IrBackend`](_autosummary/toolery.ir_backend.html.md#toolery.ir_backend.IrBackend)(\*[, name, embedder, mode, ...])    | Semantic search backend delegating to the `ir` retrieval substrate.               |
|------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------|
| [`IrFederatedBackend`](_autosummary/toolery.ir_backend.html.md#toolery.ir_backend.IrFederatedBackend)(\*[, name, embedder, ...]) | Federated semantic backend: one `ir` corpus **per card kind**, searched together. |

### *class* toolery.ir_backend.IrBackend(`*`, name='toolery', embedder='default', mode='dense', persist=False, min_score=0.0)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Semantic search backend delegating to the `ir` retrieval substrate.

Satisfies the `(query, cards, *, limit) -> [(card, score), ...]` search-backend
contract, so it is a drop-in for [`toolery.Catalog`](_autosummary/toolery.html.md#toolery.Catalog)’s `search_backend`. The
`ir` corpus is built lazily on first search and cached, and rebuilt only when the
cards change. Only hits above `min_score` are returned (precision-favoring).

Args (keyword-only):
: name: corpus name handed to `ir`.
  embedder: `"default"` (MiniLM) for real semantics, `"light"` for a
  <br/>
  > hermetic pure-numpy hashing embedder (no download/network).
  <br/>
  mode: `ir` retrieval mode — `"dense"`, `"lexical"`, or `"hybrid"`.
  persist: if True, use `ir`’s file-backed store (incremental across runs)
  <br/>
  > instead of the default in-memory store.
  <br/>
  min_score: drop hits at or below this similarity (default 0.0).

### *class* toolery.ir_backend.IrFederatedBackend(`*`, name='toolery', embedder='default', mode='dense', min_score=None, max_k=None, persist=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Federated semantic backend: one `ir` corpus **per card kind**, searched together.

Delegates to `ir.discover([...])`, which gates each per-kind corpus on its own
(raw-score) abstention floor, fuses across corpora with Reciprocal Rank Fusion, then
applies distractor-robust selection — so heterogeneous kinds (skills vs. packages vs.
docs), whose similarity scores live on different scales, compare fairly. This is the
multi-corpus discovery the catalog is designed around.

Same drop-in contract as [`IrBackend`](_autosummary/toolery.ir_backend.html.md#toolery.ir_backend.IrBackend). Args (keyword-only):
: name: prefix for the per-kind corpus names.
  embedder: `"default"` (MiniLM) or `"light"` (hermetic hashing).
  mode: `ir` mode — `"dense"` (warning-free), `"lexical"`, or `"hybrid"`.
  min_score: federated abstention floor — `None`, `"auto"`, or a
  <br/>
  > `{corpus_name: float|"auto"|None}` mapping (a bare float is invalid here).
  <br/>
  max_k: cap on committed results (defaults to the per-call `limit`).
  persist: if True, use ir’s file-backed store (incremental across runs via the
  <br/>
  > ledger) instead of the in-memory store.


# _autosummary/toolery.mcp_server.html.md

# toolery.mcp_server

Expose a toolery catalog’s search as an MCP server — one search tool for agents.

Optional — needs `pip install 'toolery[mcp]'` (py2mcp). Instead of handing an agent a
schema per asset, this gives it a single `search` tool over your whole catalog: the
“one search tool, not fifty schemas” idea made concrete. Point any MCP host at the
`toolery serve` command (see `toolery.cli`).

### Functions

| [`make_server`](_autosummary/toolery.mcp_server.html.md#toolery.mcp_server.make_server)(catalog, \*[, name])      | Build (but don't run) an MCP server exposing `catalog`'s search as one tool.         |
|----------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------|
| [`search_tool`](_autosummary/toolery.mcp_server.html.md#toolery.mcp_server.search_tool)(catalog)                  | Return a `search(query, limit=10)` function (an MCP-shaped tool) bound to `catalog`. |
| [`serve`](_autosummary/toolery.mcp_server.html.md#toolery.mcp_server.serve)(catalog, \*[, name, transport]) | Serve `catalog`'s search as an MCP server (blocks until the host disconnects).       |

### toolery.mcp_server.make_server(catalog, `*`, name='toolery')

Build (but don’t run) an MCP server exposing `catalog`’s search as one tool.

### toolery.mcp_server.search_tool(catalog)

Return a `search(query, limit=10)` function (an MCP-shaped tool) bound to `catalog`.

Its signature and docstring become the MCP tool schema and description.

### toolery.mcp_server.serve(catalog, `*`, name='toolery', transport='stdio')

Serve `catalog`’s search as an MCP server (blocks until the host disconnects).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)


# _autosummary/toolery.search.html.md

# toolery.search

Search backends for toolery.

A *search backend* is any callable `(query, cards, *, limit) -> [(card, score), ...]`.
The default, [`keyword_search()`](_autosummary/toolery.search.html.md#toolery.search.keyword_search), ranks by the words that carry a subject and has
no dependencies, so `toolery` works out of the box with no models, services, or API
keys. A semantic backend built on the `ir` retrieval substrate plugs into the same seam
(see the `search_backend` argument of [`toolery.catalog.Catalog`](_autosummary/toolery.html.md#toolery.Catalog)).

### Module Attributes

| [`STOPWORDS`](_autosummary/toolery.search.html.md#toolery.search.STOPWORDS)                                          | Words that carry no subject.                                                        |
|-----------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------|
| [`RULE_STOPWORDS`](_autosummary/toolery.search.html.md#toolery.search.RULE_STOPWORDS)                                     | in "do we have a rule about X?" only X matters.                                     |
| [`rule_search`](_autosummary/toolery.search.html.md#toolery.search.rule_search)(query, cards, \*[, limit, k1, b, ...]) | Rank `cards` by Okapi BM25 over their text, with document frequencies from `cards`. |

### Functions

| [`bm25_search`](_autosummary/toolery.search.html.md#toolery.search.bm25_search)(query, cards, \*[, limit, k1, b, ...])   | Rank `cards` by Okapi BM25 over their text, with document frequencies from `cards`.   |
|-------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------|
| [`keyword_search`](_autosummary/toolery.search.html.md#toolery.search.keyword_search)(query, cards, \*[, limit])            | Rank `cards` by the subject words they share with `query` (the default backend).      |
| [`lexical_search`](_autosummary/toolery.search.html.md#toolery.search.lexical_search)(query, cards, \*[, limit])            | Rank `cards` against `query` by token overlap, with name/phrase boosts.               |
| [`subject_tokens`](_autosummary/toolery.search.html.md#toolery.search.subject_tokens)(text, \*[, stopwords])                | The stemmed tokens of `text` that carry a subject (cached per text).                  |

### Classes

| [`SearchBackend`](_autosummary/toolery.search.html.md#toolery.search.SearchBackend)(\*args, \*\*kwargs)   | Callable protocol every search backend satisfies.   |
|--------------------------------------------------------------------------------------|-----------------------------------------------------|

### toolery.search.RULE_STOPWORDS *= frozenset({'a', 'about', 'an', 'and', 'any', 'are', 'as', 'at', 'be', 'but', 'by', 'can', 'do', 'does', 'for', 'from', 'has', 'have', 'how', 'i', 'if', 'in', 'into', 'is', 'it', 'its', 'me', 'my', 'no', 'not', 'of', 'on', 'or', 'our', 'rule', 'rules', 'so', 'than', 'that', 'the', 'their', 'them', 'then', 'there', "there's", 'these', 'they', 'this', 'to', 'was', 'we', 'were', 'what', 'when', 'where', 'which', 'who', 'why', 'will', 'with', 'you', 'your'})*

in “do we have a rule about X?” only X matters.

* **Type:**
  The same among rules

### toolery.search.STOPWORDS *= frozenset({'a', 'about', 'an', 'and', 'any', 'are', 'as', 'at', 'be', 'but', 'by', 'can', 'do', 'does', 'for', 'from', 'has', 'have', 'how', 'i', 'if', 'in', 'into', 'is', 'it', 'its', 'me', 'my', 'no', 'not', 'of', 'on', 'or', 'our', 'so', 'than', 'that', 'the', 'their', 'them', 'then', 'there', "there's", 'these', 'they', 'this', 'to', 'was', 'we', 'were', 'what', 'when', 'where', 'which', 'who', 'why', 'will', 'with', 'you', 'your'})*

Words that carry no subject.

### *class* toolery.search.SearchBackend(\*args, \*\*kwargs)

Bases: [`Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol)

Callable protocol every search backend satisfies.

### toolery.search.bm25_search(query, cards, \*, limit=10, k1=1.2, b=0.75, tokenize=functools.partial(<function subject_tokens>, stopwords=frozenset({'my', 'any', 'will', "there's", 'if', 'with', 'and', 'how', 'your', 'do', 'can', 'for', 'from', 'at', 'is', 'where', 'when', 'which', 'who', 'of', 'these', 'to', 'be', 'are', 'we', 'why', 'no', 'you', 'our', 'does', 'in', 'so', 'that', 'were', 'or', 'but', 'they', 'was', 'me', 'as', 'not', 'has', 'its', 'than', 'the', 'their', 'this', 'have', 'a', 'them', 'on', 'then', 'there', 'what', 'into', 'an', 'by', 'i', 'about', 'it'})), text=<function <lambda>>)

Rank `cards` by Okapi BM25 over their text, with document frequencies from `cards`.

Use it over many short, similar cards (the rules of [`toolery.harvest.rules()`](_autosummary/toolery.harvest.html.md#toolery.harvest.rules),
chunks, lines), where [`lexical_search()`](_autosummary/toolery.search.html.md#toolery.search.lexical_search)’s plain overlap ranks a long card that
repeats common words above the one short line that is about the query. Stopwords
are dropped and tokens lightly stemmed (`tokenize` is the seam);
`text` picks what of a card is read ([`rule_search`](_autosummary/toolery.search.html.md#toolery.search.rule_search) reads only the rule).
Only cards that share a query token are returned. Document frequencies are computed
from `cards` on each call (tokens are cached): about 0.1 s for 3,000 cards.

```pycon
>>> cards = [
...     Card('a', 'rule', 'md', 'Never hard-wrap prose in Markdown files.'),
...     Card('b', 'rule', 'md', 'Use headings in Markdown files and keep Markdown tidy.'),
...     Card('c', 'rule', 'git', 'Never force-push to main.'),
... ]
>>> [c.id for c, _ in bm25_search('do we have a rule about wrapping markdown?', cards)]
['a', 'b']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Card`](_autosummary/toolery.base.html.md#toolery.base.Card), [`float`](https://docs.python.org/3/builtins/functions.html#float)]]

### toolery.search.keyword_search(query, cards, `*`, limit=10)

Rank `cards` by the subject words they share with `query` (the default backend).

[`bm25_search()`](_autosummary/toolery.search.html.md#toolery.search.bm25_search), so common words count for nothing and “parses pdfs” finds
“parse a pdf”; the name of a card weighs as much as three mentions. When no card shares a word, the cards
that contain the query as it is written: part of a word, or a script that has no
spaces between words. A query of common words only finds a card of that very name.

```pycon
>>> cards = [
...     Card('a', 'tool', 'pdfread', 'parse a pdf'),
...     Card('b', 'tool', 'notes', 'which of my notes are out of date'),
... ]
>>> [c.id for c, _ in keyword_search('which of my tools parses pdfs?', cards)]
['a']
>>> [c.id for c, _ in keyword_search('pdfr', cards)]
['a']
>>> keyword_search('which of my', cards)
[]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Card`](_autosummary/toolery.base.html.md#toolery.base.Card), [`float`](https://docs.python.org/3/builtins/functions.html#float)]]

### toolery.search.lexical_search(query, cards, `*`, limit=10)

Rank `cards` against `query` by token overlap, with name/phrase boosts.

Precision-favoring: a card is only returned if it shares a query token or
contains the whole query as a substring — so an empty or irrelevant query
yields nothing rather than noise.

```pycon
>>> cards = [
...     Card('a', 'skill', 'CSV deduper', 'removes duplicate rows from csv'),
...     Card('b', 'skill', 'PDF reader', 'extract text from pdf files'),
... ]
>>> [(c.name, round(s, 2)) for c, s in lexical_search('dedupe csv', cards)]
[('CSV deduper', 0.75)]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Card`](_autosummary/toolery.base.html.md#toolery.base.Card), [`float`](https://docs.python.org/3/builtins/functions.html#float)]]

### toolery.search.rule_search(query, cards, \*, limit=10, k1=1.2, b=0.75, tokenize=<function subject_tokens>, text=<function <lambda>>)

BM25 over a rule card’s own text, not its owner’s name or headings, which every rule of a
skill shares (a `search_backend` for [`toolery.harvest.rules()`](_autosummary/toolery.harvest.html.md#toolery.harvest.rules) cards). The word “rule”
in a query is no subject here.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Card`](_autosummary/toolery.base.html.md#toolery.base.Card), [`float`](https://docs.python.org/3/builtins/functions.html#float)]]

### toolery.search.subject_tokens(text, `*`, stopwords=frozenset({'a', 'about', 'an', 'and', 'any', 'are', 'as', 'at', 'be', 'but', 'by', 'can', 'do', 'does', 'for', 'from', 'has', 'have', 'how', 'i', 'if', 'in', 'into', 'is', 'it', 'its', 'me', 'my', 'no', 'not', 'of', 'on', 'or', 'our', 'rule', 'rules', 'so', 'than', 'that', 'the', 'their', 'them', 'then', 'there', "there's", 'these', 'they', 'this', 'to', 'was', 'we', 'were', 'what', 'when', 'where', 'which', 'who', 'why', 'will', 'with', 'you', 'your'}))

The stemmed tokens of `text` that carry a subject (cached per text).

```pycon
>>> subject_tokens('Do we have a rule about hard-wrapping Markdown?')
['hard', 'wrap', 'markdown']
>>> subject_tokens('Réservation à l’hôtel')
['reservation', 'l', 'hotel']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]


# ai-agents.html.md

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


# about-this-build.html.md

# About this build

This documentation was built on **2026-12-28 16:09 UTC** from commit e07c040 on branch main, for **toolery 0.0.16** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.16) is behind the latest release on PyPI (0.0.17): `pip install toolery` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | e07c040e2bce437640841c23fac7c668c33c9f19 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/addaix/toolery        |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | addaix/toolery                                                                |
| Run          | 52333158692                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | e07c040e2bce437640841c23fac7c668c33c9f19 (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.36  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                           |
|---------------|---------------------------|
| theme         | auto (Sphinx theme furo)  |
| accent        | #645a00                   |
| api_generator | autosummary               |
| ignore        | tests/, scrap/, examples/ |
| agent_outputs | true                      |
| aggregates    | md                        |
| ai_artifacts  | true                      |

## Package on PyPI

Latest release: 0.0.17, newer than the documented version (0.0.16).

## Reproduce

```bash
git clone https://github.com/addaix/toolery && cd toolery
git checkout e07c040e2bce437640841c23fac7c668c33c9f19
pip install "epythet==0.2.36"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).


