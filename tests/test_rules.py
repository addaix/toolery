"""Tests for the rules harvester and the BM25 backend."""

import json
import os
import sys
import warnings

import pytest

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


def test_a_line_opening_with_a_bold_id_is_a_rule_of_its_own(tmp_path):
    f = tmp_path / "x.md"
    f.write_text("- **TR-1** One,\n  see **TR-9**.\n**TR-2** Two\n  more.\nA line, **TR-3** in it.\n")
    assert [(c.extra["rule_id"], c.extra["line"]) for c in rules(f)] == [("TR-1", 1), ("TR-2", 3)]


def test_a_wrapped_line_that_starts_with_an_id_is_still_its_units(tmp_path):
    f = tmp_path / "x.md"
    wrapped = "- **TR-1** Follow the rule of\n  **TR-2** here.\n"
    quoted = "".join(f"> {line}\n" for line in wrapped.splitlines())
    f.write_text(f"{wrapped}\n{quoted}\nKeypoints in the\n**COCO-17** layout.\n")
    assert [c.description for c in rules(f)] == [
        "**TR-1** Follow the rule of **TR-2** here.",
        "**TR-1** Follow the rule of **TR-2** here.",
        "Keypoints in the **COCO-17** layout.",
    ]


# --- a rendered specialisation: what its overlay.yaml says of its rules ----------------

RENDERED = """---
name: acme-dates
description: Dates for Acme.
metadata:
  specialises: dates-core
  core-commit: abc1234
---
<!-- GENERATED by skill layer; sha256=0. Do not edit: change overlay.yaml. -->

> Follow it as one skill.

## Rules

- **DC-1** Trips are half-open intervals.
- **DC-2** Acme trips without a year
  are next year's; say so.
- Ask before you book, or call the desk.

## Added by acme-dates

- **ACME-1** A fiscal week starts on Saturday.
"""

OVERLAY = """
name: acme-dates
description: Dates for Acme.
core: ../dates-core
items:
  - {id: ACME-1, kind: add, text: A fiscal week starts on Saturday., reason: reporting}
  - id: ACME-2
    kind: override
    rule: DC-2
    text: |
      **DC-2** Acme trips without a year
        are next year's; say so.
    reason: "Acme plans\\n ahead"
    origin: 2026-10-01
  - {id: ACME-3, kind: override, anchor: {quote: call us}, text: call the desk, reason: a desk}
  - {id: ACME-4, kind: remove, rule: DC-7, reason: not here}
  - {id: ACME-5, kind: override, rule: DC-1, text: Trips are closed intervals., reason: x}
  - {id: ACME-6, kind: override, rule: DC-1, status: retired, reason: old,
     text: "**DC-1** Trips are half-open intervals."}
"""


def _rendered(tmp_path, overlay=OVERLAY, text=RENDERED):
    d = tmp_path / "acme-dates"
    d.mkdir()
    (d / "SKILL.md").write_text(text)
    (d / "overlay.yaml").write_text(overlay)
    return d


def _said(cards):
    keys = ("overlay_item", "overrides", "reason", "origin")
    return {
        c.extra.get("rule_id") or c.description: {k: c.extra[k] for k in keys if k in c.extra}
        for c in cards
    }


def test_a_rendered_specialisation_says_what_it_overrides(tmp_path):
    said = _said(rules(_rendered(tmp_path)))
    assert said["DC-2"] == {
        "overlay_item": "ACME-2",
        "overrides": ("DC-2",),
        "reason": "Acme plans\n ahead",
        "origin": "2026-10-01",
    }
    assert said["ACME-1"] == {"overlay_item": "ACME-1", "reason": "reporting"}
    # anchored by a quote: it stands inside a longer unit, and names no core rule
    assert said["Ask before you book, or call the desk."] == {
        "overlay_item": "ACME-3",
        "reason": "a desk",
    }
    # ACME-5 was changed since the render, ACME-6 is retired: the core's rule stays the core's
    assert said["DC-1"] == {}


def test_overlays_can_be_left_unread(tmp_path):
    cards = list(rules(_rendered(tmp_path), overlays=False))
    assert not any("overlay_item" in c.extra or "overrides" in c.extra for c in cards)


def test_an_overlay_yaml_that_is_no_specialisations_is_not_read(tmp_path):
    text = RENDERED.replace("  specialises: dates-core\n", "")
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        cards = list(rules(_rendered(tmp_path, "][ not yaml", text)))
    assert cards and not any("overlay_item" in c.extra for c in cards)


@pytest.mark.parametrize("bad", ["][ not yaml", "items: [{id: X, origin: 2026-13-45}]"])
def test_a_broken_overlay_warns_and_loses_no_rule(tmp_path, bad):
    d = _rendered(tmp_path, bad)
    with pytest.warns(UserWarning, match="overlay.yaml cannot be read"):
        cards = list(rules(d))
    assert len(cards) == len(list(rules(d, overlays=False)))


@pytest.mark.parametrize("odd", ["", "- a\n", "items: {a: 1}\n", "items: [a, {kind: add}]\n"])
def test_an_overlay_of_another_shape_marks_nothing(tmp_path, odd):
    assert not any("overlay_item" in c.extra for c in rules(_rendered(tmp_path, odd)))


def test_without_pyyaml_the_rules_still_come(tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "yaml", None)
    for folder in ("a", "b"):
        (tmp_path / folder).mkdir()
        _rendered(tmp_path / folder)
    with pytest.warns(UserWarning, match=r"toolery\[overlay\]") as said:
        assert len(list(rules(tmp_path))) == 2 * len(list(rules(tmp_path / "a", overlays=False)))
    assert len(said) == 1  # not once per specialisation


def test_the_cli_names_the_overridden_rule(tmp_path, capsys):
    from toolery.cli import rules as cli_rules

    cli_rules("trips without a year", str(_rendered(tmp_path)))
    assert "overrides DC-2 of dates-core: Acme plans ahead" in capsys.readouterr().out


def test_what_skill_itself_renders_is_read(tmp_path):
    """The format as its writer has it, not as this file remembers it."""
    layer = pytest.importorskip("skill.layer")
    core = tmp_path / "dates-core"
    core.mkdir()
    (core / "SKILL.md").write_text(
        "---\nname: dates-core\ndescription: Dates.\n---\n\n## Rules\n\n"
        "- **DC-1** Trips are half-open intervals.\n- **DC-2** Never guess a year.\n"
        "- **DC-7** Prefer ISO 8601.\n- Ask before you book, or call us.\n"
    )
    overlay = OVERLAY.replace("text: Trips are closed intervals.", "text: Half-open.")
    d = _rendered(tmp_path, overlay)
    (d / "SKILL.md").unlink()
    assert layer.render_skill(d)["status"] == "rendered"
    said = _said(rules(d))
    assert said["DC-2"]["overrides"] == ("DC-2",)
    assert said["Half-open."]["overrides"] == ("DC-1",)
    assert said["ACME-1"]["overlay_item"] == "ACME-1"
    assert said["Ask before you book, or call the desk."]["overlay_item"] == "ACME-3"


def _marks(tmp_path, core, items):
    """Render ``core`` with ``items`` through skill itself; ``{unit's text: its overlay item}``."""
    layer = pytest.importorskip("skill.layer")
    (tmp_path / "core").mkdir()
    (tmp_path / "core" / "SKILL.md").write_text(f"---\nname: core\ndescription: d\n---\n\n{core}")
    d = tmp_path / "spec"
    d.mkdir()
    overlay = {"name": "spec", "description": "d", "core": "../core", "items": items}
    (d / "overlay.yaml").write_text(json.dumps(overlay))
    assert layer.render_skill(d)["status"] == "rendered"
    return {c.description: c.extra["overlay_item"] for c in rules(d) if "overlay_item" in c.extra}


def _swap(id, quote, text):
    return {"id": id, "kind": "override", "anchor": {"quote": quote}, "text": text, "reason": id}


def test_a_replaced_quote_marks_the_rule_it_stands_in_and_no_twin(tmp_path):
    core = "- For hotels: call us. Then log it.\n- Ask the desk.\n"
    assert _marks(tmp_path, core, [_swap("A-1", "call us.", "Ask the desk.")]) == {}  # there twice


def test_a_replaced_quote_in_code_or_a_heading_marks_no_rule(tmp_path):
    core = "## Days\n\n```\nMDY\n```\n\n- Write dates as D-M-Y.\n- Count the days.\n"
    items = [_swap("A-1", "MDY", "DMY"), _swap("A-2", "Days", "Nights")]
    assert _marks(tmp_path, core, items) == {}


def test_a_replaced_table_row_and_a_mid_line_quote_are_marked(tmp_path):
    core = "| when | do |\n|---|---|\n| late | call |\n\n- One, call us, two.\n"
    items = [_swap("A-1", "| late | call |", "| late | write |"), _swap("A-2", "call us", "call the desk")]
    assert _marks(tmp_path, core, items) == {"late | write": "A-1", "One, call the desk, two.": "A-2"}


def _by_rule(id, rule, text):
    return {"id": id, "kind": "override", "rule": rule, "text": text, "reason": id}


def test_an_override_by_rule_wins_over_a_quote_in_the_same_unit():
    from toolery.harvest import _overlay_provenance

    by_rule = _by_rule("A-2", "C-1", "**C-1** Ask us, then log.")
    quote = _swap("A-1", "gone", "Ask us")
    says = _overlay_provenance([quote, by_rule], "- **C-1** Ask us, then log.\n", [(0, 0)])
    assert says[0]["overlay_item"] == "A-2" and says[0]["overrides"] == ("C-1",)


def test_an_item_added_since_the_render_marks_nothing(tmp_path):
    text = RENDERED.replace("- **DC-1** Trips", "- Or call us.\n- **DC-1** Trips")
    overlay = "items: [{id: N-1, kind: override, anchor: {quote: call us}, text: Trips, reason: r}]"
    assert not any("overlay_item" in c.extra for c in rules(_rendered(tmp_path, overlay, text)))


@pytest.mark.parametrize(
    ("item", "body", "lines"),
    [
        (_swap("A", "gone", "ask"), "- a\n- ask, then\n", range(1, 2)),
        (_swap("A", "gone", "ask"), "- ask\n- ask, then\n", None),  # there twice
        (_swap("A", "gone", "ask\n  us"), "- a\n- then ask\n  us.\n", range(1, 3)),
        (_by_rule("A", "C-1", "Ask us."), "- Ask us.\n- **C-2** b\n", range(0, 1)),
        (_by_rule("A", "C-1", "Ask us."), "- **C-1** a\n- Ask us.\n", None),  # not rendered yet
        (_by_rule("A", "C-1", "Ask us."), "- a\n- **C-2** No key? Ask us.\n", None),
        ({"id": "A", "kind": "add", "text": "Ask."}, "1. **A** Ask.\r\n", range(0, 1)),
        ({"id": "A", "kind": "add", "text": "Ask."}, "- Ask.\n", None),
    ],
)
def test_an_item_wrote_only_the_lines_its_text_stands_in(item, body, lines):
    from toolery.harvest import _lines_written

    assert _lines_written(item, body) == lines


def test_a_quote_replaced_on_a_later_line_marks_its_unit(tmp_path):
    text = RENDERED.replace("- **DC-1** Trips", "- Book it,\n  or ask a friend.\n- **DC-1** Trips")
    overlay = "items: [{id: N-1, kind: override, anchor: {quote: gone}, text: ask a friend, reason: r}]"
    marked = [c for c in rules(_rendered(tmp_path, overlay, text)) if "overlay_item" in c.extra]
    assert [c.description for c in marked] == ["Book it, or ask a friend."]


def _marks_in(tmp_path, body, item):
    """The marks in a specialisation whose rendered text is ``body``, whoever rendered it."""
    head = "---\nname: spec\ndescription: d\nmetadata:\n  specialises: core\n---\n"
    d = _rendered(tmp_path, json.dumps({"items": [item]}), f"{head}<!-- GENERATED by skill layer -->\n\n{body}")
    return {c.description: c.extra["overlay_item"] for c in rules(d) if "overlay_item" in c.extra}


@pytest.mark.parametrize(
    ("body", "text"),
    [
        ("1. **C-1** One.\nNever guess.\n", "Never guess."),
        ("Before you book:\n**C-2** Never guess.\n", "**C-2** Never guess."),
    ],
)
def test_an_override_by_rule_does_not_mark_the_core_text_it_runs_into(
    tmp_path, body, text
):
    """As skill before 0.1.46 wrote it: without the list marker of the rule."""
    assert _marks_in(tmp_path, body, _by_rule("A-1", "C-2", text)) == {}


@pytest.mark.parametrize(
    ("body", "text"),
    [
        ("1. **C-1** One.\n2. Never guess.\n", "Never guess."),
        ("Before you book:\n- **C-2** Never guess.\n", "**C-2** Never guess."),
    ],
)
def test_an_override_by_rule_that_is_a_list_item_is_marked(tmp_path, body, text):
    """As skill writes it since 0.1.46: with the list marker of the rule."""
    assert _marks_in(tmp_path, body, _by_rule("A-1", "C-2", text)) == {text: "A-1"}


@pytest.mark.parametrize(
    ("item", "body", "lines"),
    [
        # extends its quote, and is not rendered: the quote still stands elsewhere
        (
            _swap("A", "Ask the desk", "Ask the desk first"),
            "- Ask the desk.\n- For hotels: Ask the desk first, then log it.\n",
            None,
        ),
        # extends its quote, and is rendered
        (_swap("A", "call us", "call us first"), "- then call us first.\n", range(0, 1)),
        # only the start of somebody else's line
        (_by_rule("A", "C-1", "Ask us"), "- Ask us first, always.\n", None),
    ],
)
def test_a_text_that_only_looks_written_marks_nothing(item, body, lines):
    from toolery.harvest import _lines_written

    assert _lines_written(item, body) == lines
