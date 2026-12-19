"""Tests for the rules harvester and the BM25 backend."""

from toolery import Card, bm25_search, catalog, rules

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
    tr1 = cards["temporal-reasoning:TR-1"]
    assert tr1.extra["line"] == 9 and tr1.extra["heading"] == "Temporal reasoning > Rules"
    assert tr1.source_uri.endswith("SKILL.md:9") and tr1.extra["layer"] == "core"
    assert "temporal-reasoning:TR-2" in cards  # bold ID
    assert any("museum" in c.description for c in cards.values())  # table body row
    assert not any("not_a_rule" in c.description for c in cards.values())  # code fence
    assert not any(c.description.startswith("Check") for c in cards.values())  # header row
    over = [c for c in cards.values() if c.extra.get("overrides")]
    assert [(c.name, c.extra["overrides"], c.extra["specialises"]) for c in over] == [
        ("acme-temporal-reasoning", "TR-2", "temporal-reasoning")
    ]


def test_rules_from_a_single_file(tmp_path):
    f = tmp_path / "CLAUDE.md"
    f.write_text("# Writing\n\n- Never hard-wrap prose in Markdown.\n")
    (card,) = rules(f)
    assert card.id == "CLAUDE.md:L3" and card.name == "CLAUDE.md"


def test_bm25_finds_the_short_rule_and_abstains_on_nothing(tmp_path):
    cat = catalog(rules(_tree(tmp_path)), search_backend=bm25_search)
    (top, _), *_ = cat.search("do we have a rule about opening hours?")
    assert top.extra.get("rule_id") == "TR-2" or top.extra.get("overrides") == "TR-2"
    assert cat.search("kubernetes autoscaling") == []
    assert bm25_search("", [Card("a", "rule", "x", "y")]) == []
