"""The default search ranks by the words that carry a subject."""

import pytest

from toolery import Card, Catalog, bm25_search, rule_search, search_tool

CARDS = [
    Card("pdf", "tool", "pdfread", "parse a pdf into text"),
    Card("notes", "tool", "notes", "a list of my notes, which of them are done"),
    Card("lint", "skill", "linter", "checks the style of a rule file"),
    Card("greek", "doc", "Οδηγός", "Οδηγός ταξιδιού για την Αθήνα"),
    Card("cn", "doc", "指南", "雅典旅行指南"),
]


def _ids(query, **kw):
    return [card.id for card, _ in Catalog(CARDS).search(query, **kw)]


def test_common_words_do_not_match_and_word_endings_do_not_matter():
    assert _ids("which of my tools parses pdfs?") == ["pdf"]


@pytest.mark.parametrize("query", ["", "  ", "?", "which of my", "quantum tunneling"])
def test_a_query_about_nothing_in_the_catalog_returns_nothing(query):
    assert _ids(query) == []


def test_the_word_rule_is_a_subject_except_among_rules():
    assert _ids("rule") == ["lint"]
    rules = [Card("r", "rule", "md", "Every rule has an id.")]
    assert rule_search("rule", rules) == []
    assert len(bm25_search("rule", rules)) == 1


@pytest.mark.parametrize(
    "query, expected", [("dfrea", ["pdf"]), ("ταξιδ", ["greek"]), ("αθηνα", ["greek"]), ("旅行", ["cn"])]
)
def test_part_of_a_word_is_found_as_it_is_written(query, expected):
    assert _ids(query) == expected


def test_subject_tokens_leaves_out_the_word_rule_unless_told():
    from toolery.search import STOPWORDS, subject_tokens

    assert subject_tokens("a rule about rules and penguins") == ["penguin"]
    assert subject_tokens("a rule", stopwords=STOPWORDS) == ["rul"]


def test_a_card_named_by_a_common_word_is_found_by_its_name():
    cards = [Card("b", "tool", "do"), Card("a", "tool", "other", "what to do")]
    assert [c.id for c, _ in Catalog(cards).search("Do")] == ["b"]


def test_the_name_of_a_card_counts_more_than_its_text():
    cards = [
        Card("a", "tool", "tables", "csv csv files"),
        Card("b", "tool", "csv", "reads and writes tables of every kind, with headers or not"),
    ]
    assert [c.id for c, _ in Catalog(cards).search("csv")] == ["b", "a"]


def test_cards_found_as_written_come_in_the_order_of_their_ids():
    cards = [Card(i, "tool", "filesystem") for i in "cab"]
    assert [c.id for c, _ in Catalog(cards).search("filesys")] == ["a", "b", "c"]


def test_catalog_and_the_command_line_use_the_same_search(tmp_path, capsys):
    from toolery import catalog
    from toolery.cli import search

    assert [c.id for c, _ in catalog(CARDS).search("which of my tools parses pdfs?")] == ["pdf"]
    (tmp_path / "pdf.md").write_text("# pdfread\n\nparse a pdf into text\n")
    (tmp_path / "notes.md").write_text("# notes\n\nwhich of my notes are done\n")
    search("which of my tools parses pdfs?", str(tmp_path))
    shown = capsys.readouterr().out
    assert "pdfread" in shown and "notes.md" not in shown


def test_the_limit_holds():
    cards = [Card(str(i), "tool", "filesystem") for i in range(5)]
    assert len(Catalog(cards).search("filesystem", limit=2)) == 2
    assert len(Catalog(cards).search("filesys", limit=2)) == 2


def test_the_mcp_tool_uses_the_default_search():
    search = search_tool(Catalog(CARDS))
    assert [r["id"] for r in search("which of my tools parses pdfs?")] == ["pdf"]
