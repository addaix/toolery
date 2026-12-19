"""Tests for the rules harvester and the BM25 backend."""

import os

from toolery import Card, bm25_search, catalog, rule_search, rules

CORE = """---
name: temporal-reasoning
description: reason about dates and times
---
# Temporal reasoning

## Rules

- TR-1: A date outside the trip's start and end is an error.
- **TR-2** Opening hours bound every visit.

| Check | Why |
|---|---|
| hours plausible | no museum at 2 a.m. |

```python
not_a_rule = 1
```
"""

CLIENT = """---
name: acme-temporal-reasoning
description: Acme's additions to temporal-reasoning
metadata: {specialises: temporal-reasoning}
---
Load temporal-reasoning first; this adds to and overrides it.

## Overrides

- Overrides TR-2: Acme's guided tours may start at 7 a.m.
"""


def _tree(tmp_path):
    for name, text in (("temporal-reasoning", CORE), ("acme-temporal-reasoning", CLIENT)):
        d = tmp_path / name
        d.mkdir()
        (d / "SKILL.md").write_text(text)
    return tmp_path


def test_rules_units_ids_lines_and_layers(tmp_path):
    cards = {c.id: c for c in rules(_tree(tmp_path), layer="core")}
    tr1 = cards["core/temporal-reasoning:TR-1"]
    assert tr1.extra["line"] == 9 and tr1.extra["heading"] == "Temporal reasoning > Rules"
    assert tr1.source_uri.endswith("SKILL.md:9") and tr1.extra["layer"] == "core"
    assert "core/temporal-reasoning:TR-2" in cards  # bold ID
    assert any("museum" in c.description for c in cards.values())  # table body row
    assert not any("not_a_rule" in c.description for c in cards.values())  # code fence
    assert not any(c.description.startswith("Check") for c in cards.values())  # header row
    over = [c for c in cards.values() if c.extra.get("overrides")]
    assert [(c.name, c.extra["overrides"], c.extra["specialises"]) for c in over] == [
        ("acme-temporal-reasoning", ("TR-2",), "temporal-reasoning")
    ]


def test_rules_from_a_single_file(tmp_path):
    f = tmp_path / "CLAUDE.md"
    f.write_text("# Writing\n\n- Never hard-wrap prose in Markdown.\n")
    (card,) = rules(f)
    assert card.id == f"{tmp_path.name}/CLAUDE.md:L3" and card.extra["line"] == 3


def test_bm25_finds_the_short_rule_and_abstains_on_nothing(tmp_path):
    cat = catalog(rules(_tree(tmp_path)), search_backend=rule_search)
    (top, _), *_ = cat.search("do we have a rule about opening hours?")
    assert top.extra.get("rule_id") == "TR-2" or top.extra.get("overrides") == "TR-2"
    assert cat.search("kubernetes autoscaling") == []
    assert bm25_search("", [Card("a", "rule", "x", "y")]) == []


def test_two_roots_and_repeated_ids_lose_no_card(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    for root in (a, b):
        (root / "CLAUDE.md").parent.mkdir(parents=True)
        (root / "CLAUDE.md").write_text("- TR-1: one.\n\n| ID | rule |\n|---|---|\n| TR-1: again | x |\n")
    cards = [*rules(a / "CLAUDE.md", layer="core"), *rules(b / "CLAUDE.md", layer="acme")]
    assert len(catalog(cards)) == len(cards) == 4
    assert {c.id for c in cards} >= {"core/a/CLAUDE.md:TR-1", "core/a/CLAUDE.md:TR-1#2", "acme/b/CLAUDE.md:TR-1"}


def test_symlinked_skill_folders_are_followed_bins_skipped(tmp_path):
    real = tmp_path / "repo" / "dates"
    real.mkdir(parents=True)
    (real / "SKILL.md").write_text("---\nname: dates\n---\n- Check dates.\n")
    home = tmp_path / "home"
    (home / ".trash" / "old").mkdir(parents=True)
    (home / ".trash" / "old" / "SKILL.md").write_text("---\nname: old\n---\n- Gone.\n")
    os.symlink(real, home / "dates")
    (home / ".claude" / "skills" / "maps").mkdir(parents=True)  # a project's hidden skills folder is walked
    (home / ".claude" / "skills" / "maps" / "SKILL.md").write_text("---\nname: maps\n---\n- Check maps.\n")
    assert sorted(c.name for c in rules(home)) == ["dates", "maps"]
    from toolery import skills

    assert sorted(c.name for c in skills(home)) == ["dates", "maps"]


def test_fences_ids_overrides_and_offsets():
    import tempfile
    from pathlib import Path

    f = Path(tempfile.mkdtemp()) / "x.md"
    f.write_text(
        "---\n# Title\n\nIntro.\n\n---\n\n"            # leading break, not frontmatter
        "````markdown\n```python\nx = 1\n```\n````\n\n"  # nested fences
        "- UTF-8 everywhere.\n"                              # not a rule ID
        "- Overrides `TR-4` and TR-5: later starts.\n"
        "<!-- a comment -->\n\n> - Quoted rule.\n"
    )
    cards = list(rules(f))
    texts = [c.description for c in cards]
    assert "x = 1" not in " ".join(texts) and "---" not in texts
    assert [(c.extra["line"], c.description) for c in cards][:2] == [(4, "Intro."), (14, "UTF-8 everywhere.")]
    assert "rule_id" not in cards[1].extra
    assert cards[2].extra["overrides"] == ("TR-4", "TR-5")
    assert cards[-1].description == "Quoted rule."


def test_rule_search_reads_the_rule_not_the_owner_name():
    a = Card("a", "rule", "markdown-style", "Prefer short sentences.", tags=("Markdown style",))
    b = Card("b", "rule", "writing", "Never hard-wrap Markdown prose.")
    assert [c.id for c, _ in rule_search("markdown", [a, b])] == ["b"]


def test_a_skill_md_inside_a_skill_is_not_a_skill(tmp_path):
    from toolery import skills

    outer = tmp_path / "triage"
    (outer / "references" / "fixture" / "fake").mkdir(parents=True)
    (outer / "SKILL.md").write_text("---\nname: triage\n---\n- Real rule.\n")
    (outer / "references" / "fixture" / "fake" / "SKILL.md").write_text("---\nname: fake\n---\n- Fixture rule.\n")
    assert {c.name for c in rules(tmp_path)} == {"triage"}
    assert [c.name for c in skills(tmp_path)] == ["triage"]
