"""Harvesters: turn a source of raw assets into normalized :class:`~toolery.base.Card` s.

A *harvester* is any iterable of ``Card`` s. Built-in harvesters cover the most
common corpora:

- :func:`folder` — any tree of markdown/text documents (the general case).
- :func:`skills` — Claude Agent Skills (``SKILL.md`` with YAML frontmatter).

New asset kinds (agent specs, MCP tool schemas, packages) are added by writing
another generator that yields ``Card`` s — nothing else in the stack changes.
"""

from __future__ import annotations

import os
import re
import warnings
from collections.abc import Iterator, Mapping
from pathlib import Path

from .base import Card

_FM_KEY = re.compile(r"^([A-Za-z0-9_-]+)\s*:(.*)$")
_FOLD = {">", ">-", "|", "|-", ""}


def _parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Split ``---`` YAML frontmatter from a document body (minimal, dep-free).

    Handles simple ``key: value`` and folded (``key: >``) scalars — enough for
    the ``name``/``description`` an asset card needs.

    >>> meta, body = _parse_frontmatter('---\\nname: foo\\ndescription: does foo\\n---\\nBody')
    >>> meta['name'], meta['description'], body.strip()
    ('foo', 'does foo', 'Body')
    """
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    block, body = text[3:end], text[end + 4 :]
    meta: dict[str, str] = {}
    key: str | None = None
    buf: list[str] = []
    for line in block.splitlines():
        m = _FM_KEY.match(line)
        if m and not line[0].isspace():
            if key is not None:
                meta[key] = " ".join(buf).strip()
            key, raw = m.group(1).strip(), m.group(2).strip()
            buf = [] if raw in _FOLD else [raw.strip("'\"")]
        elif key is not None and line.strip():
            buf.append(line.strip())
    if key is not None:
        meta[key] = " ".join(buf).strip()
    return meta, body


def _title_and_blurb(text: str, *, fallback: str) -> tuple[str, str]:
    """Derive a name and a short description from a markdown/text document."""
    meta, body = _parse_frontmatter(text)
    name = meta.get("name")
    desc = meta.get("description")
    lines = body.splitlines()
    if not name:
        for line in lines:
            if line.startswith("#"):
                name = line.lstrip("#").strip()
                break
        name = name or next((l.strip() for l in lines if l.strip()), fallback)
    if not desc:
        para: list[str] = []
        for line in lines:
            if line.startswith("#") or not line.strip():
                if para:
                    break
                continue
            para.append(line.strip())
            if sum(map(len, para)) > 240:
                break
        desc = " ".join(para)[:400]
    return name or fallback, desc or ""


def folder(root, *, kind: str = "doc", pattern: str = "**/*.md") -> Iterator[Card]:
    """Harvest markdown/text documents under ``root`` into cards.

    The card ``id`` is the path relative to ``root``; ``name`` and ``description``
    are read from frontmatter when present, else derived from the first heading
    and paragraph. ``pattern`` is a :meth:`pathlib.Path.glob` pattern (recursive
    by default via ``**``).
    """
    root = Path(root).expanduser()
    for path in sorted(root.glob(pattern)):
        if not path.is_file():
            continue
        try:
            text = path.read_text(errors="ignore")
        except OSError:
            continue
        name, desc = _title_and_blurb(text, fallback=path.stem)
        yield Card(
            id=str(path.relative_to(root)),
            kind=kind,
            name=name,
            description=desc,
            source_uri=str(path),
            content_ref=str(path),
        )


def skills(root, *, kind: str = "skill") -> Iterator[Card]:
    """Harvest Claude Agent Skills (``SKILL.md`` files) under ``root`` into cards.

    Symlinked skill folders are followed (skill homes are mostly symlinks into their repos)
    and bins, version control and environments (:data:`SKIP_DIRS`) skipped.
    """
    root = Path(root).expanduser()
    for skill_md in _walk(root, "SKILL.md"):
        try:
            meta, _ = _parse_frontmatter(skill_md.read_text(errors="ignore"))
        except OSError:
            continue
        name = meta.get("name") or skill_md.parent.name
        tools = meta.get("allowed-tools", "")
        tags = tuple(t.strip() for t in tools.split(",") if t.strip())
        yield Card(
            id=name,
            kind=kind,
            name=name,
            description=meta.get("description", ""),
            tags=tags,
            source_uri=str(skill_md),
            content_ref=str(skill_md),
            extra={k: v for k, v in meta.items() if k not in {"name", "description"}},
        )


def agents(root, *, kind="agent"):
    """Harvest Claude Code subagent specs (``.claude/agents/*.md``) under ``root``.

    Agent specs declare a YAML-frontmatter ``name``; ``.md`` files without one are
    skipped. Pass a project root (finds ``**/agents/*.md``) or an ``agents`` dir directly.
    """
    root = Path(root).expanduser()
    paths = set(root.glob("*.md")) if root.name == "agents" else set()
    paths |= set(root.glob("**/agents/*.md"))
    for path in sorted(paths):
        try:
            meta, _ = _parse_frontmatter(path.read_text(errors="ignore"))
        except OSError:
            continue
        name = meta.get("name")
        if not name:
            continue
        tags = tuple(t.strip() for t in meta.get("tools", "").split(",") if t.strip())
        yield Card(
            id=name,
            kind=kind,
            name=name,
            description=meta.get("description", ""),
            tags=tags,
            source_uri=str(path),
            content_ref=str(path),
            extra={k: v for k, v in meta.items() if k not in {"name", "description"}},
        )


_PROJECT_SECTION = re.compile(r"(?ms)^\[project\]\s*(.*?)(?=^\[|\Z)")


def _project_meta(pyproject: Path) -> tuple[str, str]:
    """``(name, description)`` from a ``pyproject.toml`` (tomllib, else regex + README)."""
    try:
        text = pyproject.read_text(errors="ignore")
    except OSError:
        return "", ""
    name = desc = ""
    try:
        import tomllib

        proj = tomllib.loads(text).get("project", {})
        name, desc = proj.get("name") or "", proj.get("description") or ""
    except Exception:
        pass
    if not name:  # py3.10 has no tomllib, or a non-PEP621 layout
        section = _PROJECT_SECTION.search(text)
        scope = section.group(1) if section else text

        def scalar(key):
            m = re.search(rf'(?m)^{key}\s*=\s*["\']([^"\']*)["\']', scope)
            return m.group(1) if m else ""

        name, desc = scalar("name"), scalar("description")
    if name and not desc:  # fall back to the README's first paragraph
        readme = pyproject.parent / "README.md"
        if readme.is_file():
            _, desc = _title_and_blurb(readme.read_text(errors="ignore"), fallback=name)
    return name, desc


def packages(root, *, kind="package"):
    """Harvest Python packages (dirs with a ``pyproject.toml``) under ``root``.

    Scans ``root/pyproject.toml`` and ``root/*/pyproject.toml`` (the common
    folder-of-packages layout); name/description come from the ``[project]`` table.
    """
    root = Path(root).expanduser()
    seen: set[str] = set()
    pyprojects = sorted({*root.glob("pyproject.toml"), *root.glob("*/pyproject.toml")})
    for pyproject in pyprojects:
        name, desc = _project_meta(pyproject)
        if not name or name in seen:
            continue
        seen.add(name)
        yield Card(
            id=name,
            kind=kind,
            name=name,
            description=desc,
            source_uri=str(pyproject.parent),
            content_ref=str(pyproject),
        )


def mcp(source, *, kind="mcp"):
    """Harvest configured MCP servers from an MCP config (``.mcp.json`` or similar).

    ``source`` may be the config file itself or a directory containing a ``.mcp.json``.
    """
    import json

    path = Path(source).expanduser()
    if path.is_dir():
        for candidate in (".mcp.json", ".cursor/mcp.json", "mcp.json"):
            if (path / candidate).is_file():
                path = path / candidate
                break
    try:
        data = json.loads(path.read_text(errors="ignore"))
    except (OSError, ValueError):
        return
    servers = data.get("mcpServers") or data.get("servers") or {}
    for name, spec in servers.items():
        if isinstance(spec, dict):
            endpoint = spec.get("command") or spec.get("url") or ""
            args = " ".join(spec.get("args", []) or [])
            desc = (spec.get("description") or f"{endpoint} {args}").strip()
        else:
            desc = str(spec)
        yield Card(
            id=name,
            kind=kind,
            name=name,
            description=desc,
            source_uri=str(path),
            content_ref=str(path),
        )


# --- rules: the units of guidance *inside* instruction files --------------------------

_ID = r"[A-Z][A-Z0-9]{0,7}(?:-[A-Z][A-Z0-9]{0,7})*-\d{1,3}[a-z]?"
# A rule ID leads its unit and is set off: "TR-3:", "**TR-3**", "TR-3 —", "`TR-3`" (never "UTF-8 everywhere").
_RULE_ID = re.compile(rf"^(?:\*\*|`)?({_ID})(?:\*\*|`)?(?:\s*[:.—–]|\s+-\s|\*\*|`)")
# A line that opens with a bold ID opens a rule, list marker or not, as `skill layer-render` reads one.
_BOLD_ID_LINE = re.compile(rf"^\*\*{_ID}\*\*")
_OVERRIDES = re.compile(
    rf"\b[Oo]verrides\s*:?\s*((?:[`*]*{_ID}[`*]*(?:\s*(?:,|and|&)\s*)?)+)"
)
_ID_IN = re.compile(_ID)
_LIST_ITEM = re.compile(r"^(\s*)(?:[-*+]|\d+[.)])\s+")
_TABLE_SEP = re.compile(r"^\s*\|?\s*:?-{2,}")
_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
_THEMATIC = re.compile(r"^\s*([-*_=])(\s*\1){2,}\s*$")
_FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
_SPECIALISES = re.compile(r"\bspeciali[sz]es\s*:\s*\[?\s*-?\s*['\"]?([A-Za-z0-9_.:-]+)")


def _rule_units(
    body: str, *, first_line: int = 1
) -> Iterator[tuple[int, list[str], str]]:
    """Split a markdown body into ``(line_number, heading_path, text)`` guidance units.

    A unit is a list item (with its continuation lines), a paragraph, or a table body
    row; a line opening with a bold rule ID (``**TR-3**``) starts one of its own. Not units:
    fenced code (closed only by a fence of the same character, at least as long), headings
    (they become the path of the units under them), table header and separator rows,
    thematic breaks, HTML comments. A blockquote's ``>`` is dropped.

    >>> body = "# A\\n\\nIntro line.\\n\\n## B\\n\\n- one\\n  more\\n- two\\n\\n```\\ncode\\n```\\n---\\n"
    >>> [(n, h, t) for n, h, t in _rule_units(body)]
    [(3, ['A'], 'Intro line.'), (7, ['A', 'B'], 'one more'), (9, ['A', 'B'], 'two')]
    """
    headings: list[tuple[int, str]] = []
    unit: list[str] = []
    start = 0
    fence: str | None = None
    in_comment = False
    table_rows_seen = 0

    def flush():
        nonlocal unit
        text = " ".join(s.strip() for s in unit).strip()
        unit = []
        return (start, [h for _, h in headings], text) if text else None

    for offset, raw in enumerate(body.split("\n")):
        n = first_line + offset
        line = raw.rstrip("\r")
        if fence is None and (m := _FENCE.match(line)):
            if u := flush():
                yield u
            fence = m.group(1)
            continue
        if fence is not None:
            m = _FENCE.match(line)
            if (
                m
                and m.group(1)[0] == fence[0]
                and len(m.group(1)) >= len(fence)
                and not line.strip()[len(m.group(1)) :].strip()
            ):
                fence = None
            continue
        stripped = line.strip()
        if in_comment or stripped.startswith("<!--"):
            in_comment = "-->" not in stripped
            continue
        while stripped.startswith(">"):
            stripped = stripped[1:].strip()
            line = stripped
        if m := _HEADING.match(stripped):
            if u := flush():
                yield u
            level = len(m.group(1))
            headings = [(lv, h) for lv, h in headings if lv < level]
            headings.append((level, m.group(2).strip().strip("#").strip()))
            table_rows_seen = 0
            continue
        if not stripped or _THEMATIC.match(stripped):
            if u := flush():
                yield u
            table_rows_seen = 0
            continue
        if stripped.startswith("|"):
            if u := flush():
                yield u
            table_rows_seen += 1
            if table_rows_seen == 1 or _TABLE_SEP.match(stripped):
                continue  # header row, separator row
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            yield (n, [h for _, h in headings], " | ".join(c for c in cells if c))
            continue
        if m := _LIST_ITEM.match(line):
            if u := flush():
                yield u
            start, unit = n, [line[m.end() :]]
            continue
        if _BOLD_ID_LINE.match(stripped) and (u := flush()):
            yield u
        if not unit:
            start = n
        unit.append(stripped)
    if u := flush():
        yield u


SKIP_DIRS = frozenset(
    {".git", ".trash", ".Trash", ".venv", "venv", "node_modules", "__pycache__", ".tox",
     ".mypy_cache", ".pytest_cache", ".ruff_cache", "worktrees", ".worktrees"}
)  # fmt: skip
"""Folders never walked: version control, bins, environments, caches, worktree copies."""


def _walk(root: Path, pattern: str, *, skip=SKIP_DIRS) -> Iterator[Path]:
    """Files under ``root`` whose name matches ``pattern``'s last part, following symlinked
    folders (skill homes are mostly symlinks), skipping ``skip`` folders, each real file once.
    For ``SKILL.md`` it stops below a folder that holds one: a ``SKILL.md`` inside a skill
    (an example, a test fixture) is not a skill, as Claude Code agrees."""
    import fnmatch

    name_glob = pattern.rsplit("/", 1)[-1]
    seen_dirs: set[str] = set()
    seen_files: set[str] = set()
    for dirpath, dirnames, filenames in os.walk(root, followlinks=True):
        real = os.path.realpath(dirpath)
        if real in seen_dirs:
            dirnames[:] = []
            continue
        seen_dirs.add(real)
        dirnames[:] = sorted(d for d in dirnames if d not in skip)
        if name_glob == "SKILL.md" and "SKILL.md" in filenames:
            dirnames[
                :
            ] = []  # a skill's own folders (references, examples, fixtures) hold no skills
        for f in sorted(filenames):
            if fnmatch.fnmatch(f, name_glob):
                path = Path(dirpath) / f
                rp = os.path.realpath(path)
                if rp not in seen_files:
                    seen_files.add(rp)
                    yield path


def _owner_of(path: Path, meta: Mapping) -> str:
    """The name a rule's owner goes by: the skill's ``name``, else its folder; for any other
    file, its parent folder and name (``proj/CLAUDE.md``), so two ``CLAUDE.md`` differ."""
    if meta.get("name"):
        return meta["name"].strip("'\"")
    if path.name == "SKILL.md":
        return path.parent.name
    return f"{path.parent.name}/{path.name}" if path.parent.name else path.name


OVERLAY_FILE = "overlay.yaml"
"""The source of a rendered specialisation, beside its ``SKILL.md`` (``skill layer-render``)."""


def _load_overlay_items(path: Path) -> list[Mapping]:
    """The active items of the overlay at ``path``; ``[]``, with a warning, when it cannot
    be read (no PyYAML, not YAML), since the rules themselves are still good."""
    try:
        import yaml
    except ImportError:
        warnings.warn(
            f"{path} not read, so its rules carry no override provenance: "
            "pip install 'toolery[overlay]'",
            stacklevel=2,
        )
        return []
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, RecursionError, yaml.YAMLError) as e:
        warnings.warn(f"{path} not read: {e}", stacklevel=2)
        return []
    items = data.get("items") if isinstance(data, Mapping) else None
    return [
        item
        for item in (items if isinstance(items, list) else [])
        if isinstance(item, Mapping)
        and item.get("status", "active") == "active"
        and isinstance(item.get("text"), str)
    ]


def _find_item(item: Mapping, texts: list[str]) -> range | None:
    """Which of a rendered body's units (their ``texts``) an overlay item wrote: the one run
    of units that reads as the item's own text does; ``None`` when there is no such run (the
    overlay changed since the render) or more than one (no telling which).

    An override anchored by a quote may stand inside a longer unit: then the one unit that
    holds its text.

    >>> texts = ["**TR-1** a", "**TR-4** Day first.", "**X-1** Weeks start on Saturday."]
    >>> _find_item({"kind": "override", "rule": "TR-4", "text": "**TR-4** Day\\nfirst."}, texts)
    range(1, 2)
    >>> _find_item({"id": "X-1", "kind": "add", "text": "Weeks start on Saturday."}, texts)
    range(2, 3)
    """
    text = item["text"].strip()
    if item.get("kind") == "add":  # written as a list item led by its bold id
        lead = f"**{item.get('id')}**"
        text = text if text.startswith(lead) else f"{lead} {text}"
    wrote = [unit for _, _, unit in _rule_units(text)]
    if not wrote:
        return None
    n = len(wrote)
    runs = [i for i in range(len(texts) - n + 1) if texts[i : i + n] == wrote]
    if not runs and n == 1 and item.get("kind") == "override" and not item.get("rule"):
        runs = [i for i, t in enumerate(texts) if wrote[0] in t]
    return range(runs[0], runs[0] + n) if len(runs) == 1 else None


def _overlay_provenance(path: Path, texts: list[str]) -> dict[int, dict]:
    """``{index of a unit: what the overlay at path says about it}``: ``overlay_item`` (its
    id), ``overrides`` (the core rule it replaces) and the item's ``reason`` and ``origin``."""
    found: dict[int, dict] = {}
    for item in _load_overlay_items(path):
        if item.get("kind") not in ("add", "override"):
            continue  # a removal leaves no unit
        says = {
            key: str(item[field])
            for key, field in (
                ("overlay_item", "id"),
                ("reason", "reason"),
                ("origin", "origin"),
            )
            if item.get(field) not in (None, "")
        }
        if item["kind"] == "override" and isinstance(item.get("rule"), str):
            says["overrides"] = (item["rule"],)
        for i in _find_item(item, texts) or ():
            found[i] = says
    return found


def rules(
    root,
    *,
    kind: str = "rule",
    pattern: str = "**/SKILL.md",
    layer: str | None = None,
    overlays: bool = True,
) -> Iterator[Card]:
    """Harvest the *rules* inside instruction files: one card per list item, paragraph or table row.

    Where :func:`skills` answers "which skill is about X?" from descriptions, this answers
    "do we have a rule about X, and where?" from the bodies. ``root`` is a folder (files
    whose name matches ``pattern``'s last part, by default every ``SKILL.md`` below it,
    following symlinked folders and skipping :data:`SKIP_DIRS`) or one file (a ``CLAUDE.md``, an
    ``AGENTS.md``). Each card's ``name`` is the owner (the skill's ``name``, else its folder;
    ``parent/file`` for other files), its ``description`` the rule's text (search rules with
    :data:`toolery.search.rule_search`, which reads only that), its ``tags`` the heading
    path, and its ``extra`` holds ``owner``, ``path``, ``line``, ``heading``, and when
    present ``rule_id`` (a leading, set-off stable ID: ``TR-3:``, ``**TR-3**``),
    ``overrides`` (a tuple of the core rule IDs an ``Overrides TR-3: ...`` line replaces),
    ``specialises`` (the core skill named in the frontmatter's ``metadata``) and ``layer``
    (the caller's label for this root, e.g. ``core`` or a client's name).

    A *rendered* specialisation (``skill layer-render``) has its overrides already applied, so
    its text no longer says what it replaces. With ``overlays`` (the default) the
    ``overlay.yaml`` beside such a ``SKILL.md`` is read, and each unit one of its items wrote
    gets that item's ``overrides`` (the core rule ID, for an override by rule), ``reason``,
    ``origin`` and ``overlay_item`` (its id). An item whose text is not in the ``SKILL.md``
    (changed since the render) marks nothing. Needs PyYAML (``toolery[overlay]``); without it
    a warning says so and the rules come without this.

    Card ids are unique within one call: ``[layer/]owner:TR-3`` for a rule with an ID (a
    repeated ID gets ``#2``), else ``[layer/]owner:L<line>``, which is positional and moves
    when the file above it changes.
    """
    root = Path(root).expanduser()
    files = [root] if root.is_file() else list(_walk(root, pattern))
    seen: dict[str, int] = {}
    for path in files:
        try:
            text = path.read_text(encoding="utf-8-sig", errors="ignore")
        except OSError:
            continue
        meta, body = _parse_frontmatter(text)
        if not any(k in meta for k in ("name", "description", "metadata")):
            meta, body = {}, text  # a leading thematic break, not frontmatter
        first_line = (
            text[: len(text) - len(body)].count("\n") + 1 if body is not text else 1
        )
        owner = _owner_of(path, meta)
        prefix = f"{layer}/{owner}" if layer else owner
        common = {"owner": owner, "path": str(path)}
        if spec := _SPECIALISES.search(meta.get("metadata", "")):
            common["specialises"] = spec.group(1)
        if layer:
            common["layer"] = layer
        units = list(_rule_units(body, first_line=first_line))
        overlay = path.parent / OVERLAY_FILE
        provenance = (
            _overlay_provenance(overlay, [unit for *_, unit in units])
            if overlays
            and "specialises" in common
            and path.name == "SKILL.md"
            and overlay.is_file()
            else {}
        )
        for i, (line, heading, unit) in enumerate(units):
            extra = dict(common, line=line, heading=" > ".join(heading))
            extra |= provenance.get(i, {})
            if m := _RULE_ID.match(unit):
                extra["rule_id"] = m.group(1)
            if m := _OVERRIDES.search(unit):
                named = _ID_IN.findall(m.group(1))
                extra["overrides"] = tuple(
                    dict.fromkeys((*extra.get("overrides", ()), *named))
                )
            cid = f"{prefix}:{extra.get('rule_id') or f'L{line}'}"
            seen[cid] = seen.get(cid, 0) + 1
            if seen[cid] > 1:
                cid = f"{cid}#{seen[cid]}"
            yield Card(
                id=cid,
                kind=kind,
                name=owner,
                description=unit,
                tags=tuple(heading),
                source_uri=f"{path}:{line}",
                content_ref=str(path),
                extra=extra,
            )
