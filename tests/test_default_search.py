"""The default search ranks by subject, and MCP cards say what a server is, not how it is called."""

import json

import pytest

from toolery import Card, Catalog, rule_search, search_tool
from toolery.harvest import _server_blurb, mcp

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


@pytest.mark.parametrize(
    "query, expected", [("dfrea", ["pdf"]), ("ταξιδ", ["greek"]), ("旅行", ["cn"])]
)
def test_part_of_a_word_is_found_as_it_is_written(query, expected):
    assert _ids(query) == expected


def test_the_limit_holds():
    cards = [Card(str(i), "tool", "filesystem") for i in range(5)]
    assert len(Catalog(cards).search("filesystem", limit=2)) == 2
    assert len(Catalog(cards).search("filesys", limit=2)) == 2


def test_the_mcp_tool_uses_the_default_search():
    search = search_tool(Catalog(CARDS))
    assert [r["id"] for r in search("which of my tools parses pdfs?")] == ["pdf"]


@pytest.mark.parametrize(
    "spec, blurb",
    [
        ({"command": "npx", "args": ["-y", "@acme/files@1.2", "/data"]}, "npx @acme/files@1.2"),
        ({"command": "npx", "args": ["--registry", "VALUE", "files"]}, "npx"),
        ({"command": "npx", "args": ["-p", "files", "run-it", "VALUE"]}, "npx files"),
        ({"command": "npx -y files --key VALUE"}, "npx files"),
        ({"command": "KEY=VALUE npx files"}, "npx files"),
        ({"command": r"C:\node\npx.cmd", "args": ["files"]}, "npx.cmd files"),
        ({"command": "uvx", "args": ["--from", "git+https://VALUE@example.com/x", "x"]}, "uvx"),
        ({"command": "uvx", "args": ["--from", "files==1.0", "x"]}, "uvx files==1.0"),
        ({"command": "python", "args": ["-m", "files.server", "VALUE"]}, "python files.server"),
        ({"command": "python", "args": ["VALUE.py"]}, "python"),
        ({"command": "docker", "args": ["run", "-i", "--rm", "acme/files:2"]}, "docker acme/files:2"),
        ({"command": "docker", "args": ["run", "-e", "KEY=VALUE", "acme/files"]}, "docker"),
        ({"command": "/opt/x/notes-server", "args": ["VALUE"]}, "notes-server"),
        ({"command": "notes", "args": "VALUE"}, "notes"),
        ({"command": "notes", "args": [8080, None]}, "notes"),
        ({"command": "notes", "args": 8080}, "notes"),
        ({"command": ["npx", "-y", "files", "VALUE"]}, "npx files"),
        ({"command": "notes", "env": {"KEY": "VALUE"}}, "notes"),
        ({"url": "https://user:VALUE@mcp.example.com:8443/VALUE?key=VALUE"}, "mcp.example.com"),
        ({"url": "https://[VALUE"}, ""),
        ({"command": "x", "args": ["VALUE"], "description": "Reads files"}, "Reads files"),
        ("https://mcp.example.com/VALUE", "mcp.example.com"),
        ("notes-server --key VALUE", "notes-server"),
        (["VALUE"], ""),
        ({}, ""),
        (None, ""),
    ],
)
def test_a_server_is_described_without_its_arguments(tmp_path, spec, blurb):
    assert _server_blurb(spec) == blurb
    path = tmp_path / ".mcp.json"
    path.write_text(json.dumps({"mcpServers": {"it": spec}}))
    (card,) = mcp(path)
    assert card.description == blurb
    assert "VALUE" not in json.dumps(card.to_dict())
