"""An MCP card names the server's command and package, or its host, and nothing else."""

import json

import pytest

from toolery._servers import server_blurb
from toolery.harvest import mcp


def _run(command, *args, **more):
    return {"command": command, "args": list(args), **more}


NAMED = [
    (_run("npx", "-y", "@acme/files@1.2", "/data"), "npx @acme/files@1.2"),
    (_run("npx", "-p", "files", "run-it", "VALUE"), "npx files"),
    (_run("npx", "--package=files", "run-it"), "npx files"),
    (_run("npx", "mcp-remote", "https://example.com/VALUE"), "npx mcp-remote"),
    (_run("npm", "exec", "files"), "npm files"),
    ({"command": "npx -y files --key VALUE"}, "npx files"),
    ("npx mcp-remote https://example.com/VALUE", "npx mcp-remote"),
    ({"command": "KEY=VALUE npx files"}, "npx files"),
    ({"command": 'KEY="Bearer VALUE" npx files'}, "npx files"),
    ({"command": ["npx", "-y", "files", "VALUE"]}, "npx files"),
    ({"command": ["npx -y files --key VALUE"]}, "npx files"),
    (_run(r"C:\Program Files\nodejs\npx.cmd", "files"), "npx.cmd files"),
    (_run("cmd", "/c", "npx", "-y", "files", "VALUE"), "npx files"),
    (_run("cmd", "/c", "npx -y files VALUE"), "npx files"),
    (_run("uvx", "files[http]==1.0", "VALUE"), "uvx files[http]==1.0"),
    (_run("uvx", "--from", "files==1.0", "x"), "uvx files==1.0"),
    (_run("python", "-u", "-m", "files.server", "VALUE"), "python files.server"),
    (_run("docker", "run", "-i", "--rm", "acme/files:2"), "docker acme/files:2"),
    (
        _run("docker", "run", "-i", "-e", "KEY=VALUE", "-e", "K", "--name", "VALUE", "ghcr.io/acme/files"),
        "docker ghcr.io/acme/files",
    ),
    (_run("docker", "run", "--env=KEY=VALUE", "h:5000/files"), "docker h:5000/files"),
    ({"command": "docker", "args": ["run", "-e", "KEY=a VALUE", "files"]}, "docker files"),
    (_run("cmd", "/C", "npx.CMD", "files"), "npx.CMD files"),
    (_run("x", "VALUE", description="Reads files "), "Reads files"),
]
COMMAND_ALONE = [
    (_run("npx", "--registry", "VALUE", "files"), "npx"),
    (_run("npx", "KEY=VALUE", "files"), "npx"),
    (_run("npx", "files:VALUE"), "npx"),
    (_run("npx", {"key": "VALUE"}, "VALUE"), "npx"),
    (_run("npm", "run", "VALUE"), "npm"),
    (_run("yarn", "VALUE"), "yarn"),
    (_run("uvx", "--from", "git+https://VALUE@example.com/x", "x"), "uvx"),
    (_run("uvx", "KEY=VALUE"), "uvx"),
    (_run("python", "VALUE.py"), "python"),
    (_run("docker", "exec", "VALUE"), "docker"),
    (_run("docker", "run", "-i", "KEY=VALUE", "x"), "docker"),
    (_run("cmd", "/c", "VALUE"), "cmd"),
    (_run("cmd", "/c", "npx.VALUE", "x"), "cmd"),
    (_run("cmd", *["/c", "cmd"] * 5000, "/c", "VALUE"), "cmd"),
    ({"command": "docker run -e AUTH=Bearer VALUE acme/files"}, "docker"),
    ({"command": "docker", "args": "run -e AUTH=Bearer VALUE files"}, "docker"),
    (_run("docker", "run -e AUTH=Bearer VALUE files"), "docker"),
    (_run("cmd", "/c", "docker run -e AUTH=Bearer VALUE files"), "docker"),
    (_run("bash", "-c", "KEY=VALUE x"), "bash"),
    (_run("/opt/x/notes-server", "VALUE"), "notes-server"),
    ({"command": "notes-server --key VALUE"}, "notes-server"),
    ({"command": "/opt/notes-server --key VALUE"}, "notes-server"),
    (_run("notes", "VALUE", description=" "), "notes"),
    ("notes-server --key VALUE", "notes-server"),
    (_run("notes", 8080, None), "notes"),
    ({"command": "notes --root /data/VALUE"}, "notes"),
    ({"command": "/opt/notes --root /VALUE"}, "notes"),
    ({"command": ["/opt/notes", "/data/VALUE"]}, "notes"),
    ({"command": "notes", "args": "VALUE"}, "notes"),
    ({"command": "notes", "args": 8080, "env": {"KEY": "VALUE"}}, "notes"),
]
HOSTS = [
    ({"url": "https://user:VALUE@mcp.example.com:8443/VALUE?key=VALUE"}, "mcp.example.com"),
    ({"url": "http://127.0.0.1:8080/VALUE"}, "127.0.0.1"),
    ({"url": "http://my_service:8080/VALUE"}, "my_service"),
    ({"url": "https://mcp.example.com/@VALUE/mcp"}, "mcp.example.com"),
    ({"url": "http://[::1]:8080/VALUE"}, "::1"),
    ({"url": "http://[fe80::1%25VALUE]/"}, "fe80::1"),
    ("https://mcp.example.com/VALUE", "mcp.example.com"),
]
NOTHING = [
    {"url": "https://mcp.example.com --token VALUE"},
    {"url": "https://mcp.example.com;VALUE"},
    {"url": "https://mcp.example.com%2FVALUE"},
    {"url": r"https://mcp.example.com\VALUE\sse"},
    {"url": "https://VALUE/abc@mcp.example.com"},
    {"url": "https://VALUE/@abc@mcp.example.com"},
    {"url": "https://VALUE/@mcp.example.com"},
    {"url": "https://VALUE#abc@mcp.example.com"},
    {"url": "https://mcp.example.com?user=VALUE@example.com"},
    {"url": "https://mcp.example.com\nVALUE"},
    {"url": "https://mcp.example.com\tVALUE"},
    "https://mcp.example.com\r\nVALUE",
    {"url": "https://VALUE.a/@mcp.example.com/x"},
    {"url": "https://VALUE.a/x/@mcp.example.com"},
    {"url": "https://VALUE.a/@x/y#z@mcp.example.com"},
    {"url": "https://[VALUE"},
    {"url": ["VALUE"]},
    "mcp.example.com/mcp/VALUE",
    {"command": "https://mcp.example.com/VALUE"},
    {"command": 'KEY="VALUE npx files'},
    {"command": r"KEY=a\ VALUE npx files"},
    {"command": "KEY= VALUE npx files"},
    {"command": "KEY=x VALUE"},
    {"command": "notes;VALUE"},
    {"command": "//VALUE"},
    {"command": r"C:\Users\VALUE Doe\bin\server.exe"},
    {"command": ["/opt/VALUE dir/server"]},
    {"command": "/opt/VALUE a dir/server"},
    _run("/opt/VALUE server", "x"),
    _run("/Applications/VALUE App.app/server"),
    _run("/Applications/My VALUE.app/server", "x"),
    {"command": ["", "VALUE"]},
    _run(" ", "VALUE"),
    _run("A=1", "VALUE"),
    _run(["A=1"], "VALUE"),
    _run(1, "VALUE"),
    _run(True, "VALUE"),
    _run({"VALUE": 1}, "VALUE"),
    _run([["VALUE"]], "VALUE"),
    {"description": {"VALUE": 1}},
    ["VALUE"],
    {},
    None,
]


@pytest.mark.parametrize(
    "spec, blurb", [*NAMED, *COMMAND_ALONE, *HOSTS, *((spec, "") for spec in NOTHING)]
)
def test_a_server_is_described_by_what_is_recognised(tmp_path, spec, blurb):
    assert server_blurb(spec) == blurb
    path = tmp_path / ".mcp.json"
    path.write_text(json.dumps({"mcpServers": {"it": spec}}))
    (card,) = mcp(path)
    assert card.description == blurb
    assert "value" not in json.dumps(card.to_dict()).lower()
