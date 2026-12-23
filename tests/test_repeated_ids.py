"""Assets that share an id are all kept, and one asset stays one card."""

import time
from pathlib import Path

import pytest

from toolery import Card, catalog, packages, skills
from toolery.harvest import agents, folder


def _skill(root, name="toolery", description="a skill"):
    path = root / name / "SKILL.md"
    path.parent.mkdir(parents=True)
    path.write_text(f"---\nname: {name}\ndescription: {description}\n---\n")
    return root


def _doc(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def test_a_skill_and_a_package_of_one_name_are_both_kept(tmp_path):
    _skill(tmp_path / "skills")
    _doc(tmp_path / "pkgs/t/pyproject.toml", '[project]\nname = "toolery"\n')
    cat = catalog(skills(tmp_path / "skills"), packages(tmp_path / "pkgs"))
    assert [(c.id, c.kind) for c in cat] == [("toolery", "skill"), ("toolery#2", "package")]
    assert len({c.id for c in cat.cards}) == len(cat) == 2


def test_two_folders_with_a_readme_keep_both(tmp_path):
    for name in ("one", "two", "three"):
        _doc(tmp_path / name / "README.md", f"# {name}\n\nAbout {name}.\n")
    cat = catalog(*(tmp_path / n for n in ("one", "two", "three")))
    assert [c.id for c in cat] == ["README.md", "README.md#2", "README.md#3"]
    assert [c.name for c, _ in cat.search("three")] == ["three"]


def test_the_same_file_harvested_twice_is_one_card(tmp_path):
    root = _skill(tmp_path / "skills")
    (tmp_path / "home").symlink_to(root)
    first, linked = list(skills(root)), list(skills(tmp_path / "home"))
    assert first[0].source_uri != linked[0].source_uri
    cat = catalog(first, root / "toolery", first, linked)
    assert sorted((c.id, c.kind) for c in cat) == [("SKILL.md", "doc"), ("toolery", "skill")]


def test_a_later_card_of_the_same_asset_replaces_the_former():
    old, new = (Card("x", "tool", "x", d, source_uri="u/x") for d in ("old", "new"))
    other = Card("x", "tool", "x", "other", source_uri="u/y")
    cat = catalog([old, other, new])
    assert [(c.id, c.description) for c in cat] == [("x", "new"), ("x#2", "other")]
    again = catalog([old, other, new, Card("x", "tool", "x", "other 2", source_uri="u/y")])
    assert [(c.id, c.description) for c in again] == [("x", "new"), ("x#2", "other 2")]


def test_a_suffix_never_takes_another_card_s_id():
    cards = [Card(i, k, i) for i, k in [("x", "a"), ("x#2", "a"), ("x", "b"), ("x#2", "b")]]
    cat = catalog(cards)
    assert len(cat) == 4 and len({c.id for c in cat}) == 4
    assert [c.id for c in cat][:2] == ["x", "x#2"]


def test_a_catalog_of_a_catalog_is_unchanged(tmp_path):
    for name in ("one", "two"):
        _doc(tmp_path / name / "README.md", f"# {name}\n")
    cat = catalog(tmp_path / "one", tmp_path / "two")
    assert catalog(cat).cards == cat.cards


def test_adding_what_a_catalog_holds_changes_nothing(tmp_path):
    for name in ("one", "two"):
        _doc(tmp_path / name / "README.md", f"# {name}\n")
    one, two = tmp_path / "one", tmp_path / "two"
    cat = catalog(one, two)
    for _ in range(3):
        cat = catalog(cat, two, one)
        assert [(c.id, c.name) for c in cat] == [("README.md", "one"), ("README.md#2", "two")]


def test_many_cards_of_one_id_take_no_time():
    cards = [Card("x", "doc", "x", source_uri=f"/s/{i}") for i in range(3000)]
    start = time.perf_counter()
    assert len(catalog(cards)) == 3000
    assert time.perf_counter() - start < 5


@pytest.mark.parametrize("skipped", ["node_modules", ".venv", "worktrees", ".git"])
def test_documents_and_agents_in_environments_are_left_out(tmp_path, skipped):
    _doc(tmp_path / "docs/guide.md", "# Guide\n")
    _doc(tmp_path / skipped / "x/README.md", "# Not mine\n")
    agent = "---\nname: reviewer\ndescription: {}\n---\n"
    _doc(tmp_path / ".claude/agents/reviewer.md", agent.format("real"))
    _doc(tmp_path / skipped / "c/.claude/agents/reviewer.md", agent.format("copy"))
    assert [c.description for c in agents(tmp_path)] == ["real"]
    ids = {Path(c.id) for c in folder(tmp_path)}  # an id uses the system's separator
    assert Path("docs/guide.md") in ids and not any(skipped in i.parts for i in ids)


def test_a_skipped_folder_is_read_when_asked_for(tmp_path):
    _doc(tmp_path / "worktrees/a/README.md", "# A\n")
    ids = [Path(c.id) for c in folder(tmp_path / "worktrees")]
    assert ids == [Path("a/README.md")]
    named = folder(tmp_path, pattern="worktrees/**/*.md")
    assert [Path(c.id) for c in named] == [Path("worktrees/a/README.md")]
