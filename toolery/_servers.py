"""What an MCP server is, in a few words, read from its entry in an MCP config.

A catalog is shown to agents and may be indexed on disk, while the entry of a server can
hold values that are only for the server. So nothing is copied and then cleaned: a
description is built from the parts that are recognised (the name of the command, the
package that a known runner runs, or the host of the address), and is empty when none is.
These parts are shown as they are: a secret in the name of a host would be too.
"""

from __future__ import annotations

import ipaddress
import re
import shlex
from typing import NamedTuple
from urllib.parse import urlsplit


class _Runner(NamedTuple):
    """How a command that runs a package says which one."""

    package: str  # what the name of a package looks like
    subcommands: frozenset[str] = frozenset()  # one of them comes first, if any
    named_by: frozenset[str] = frozenset()  # options whose value is the package
    flags: frozenset[str] = frozenset()  # options without a value
    valued: frozenset[str] = frozenset()  # options with a value of another kind
    positional: bool = True  # the first word that is no option is the package


_NPM_NAME = r"(@[a-z0-9~][\w.~-]*/)?[a-z0-9~][\w.~-]*(@[\w.^~-]+)?"
_PYPI_NAME = r"[a-z0-9][\w.-]*(\[[\w,.-]+\])?((==|@)[\w.+!-]+)?"
_IMAGE_NAME = (
    r"[a-z0-9][\w.-]*(:\d+/[\w.-]+)?(/[\w.-]+)*(:[\w.-]+)?(@sha256:[0-9a-f]+)?"
)
_NODE = {
    "package": _NPM_NAME,
    "named_by": frozenset({"-p", "--package"}),
    "flags": frozenset({"-y", "--yes", "-q", "--quiet"}),
}
_PYTHON = _Runner(
    r"[a-z_][\w.]*",
    named_by=frozenset({"-m"}),
    flags=frozenset({"-u", "-I", "-B", "-E", "-s"}),
    positional=False,
)
_CONTAINER = _Runner(
    _IMAGE_NAME,
    subcommands=frozenset({"run"}),
    flags=frozenset({"-i", "-t", "-it", "--interactive", "--tty", "--init", "--rm"}),
    valued=frozenset(
        {"-e", "--env", "--env-file", "-v", "--volume", "--mount", "--name"}
        | {"--network", "-p", "--publish", "-u", "--user", "-w", "--workdir"}
    ),
)
_RUNNERS = {
    "npx": _Runner(**_NODE),
    "bunx": _Runner(**_NODE),
    "pnpx": _Runner(**_NODE),
    "npm": _Runner(**_NODE, subcommands=frozenset({"exec", "x"})),
    "pnpm": _Runner(**_NODE, subcommands=frozenset({"dlx"})),
    "yarn": _Runner(**_NODE, subcommands=frozenset({"dlx"})),
    "uvx": _Runner(
        _PYPI_NAME,
        named_by=frozenset({"--from"}),
        flags=frozenset({"-q", "--quiet"}),
    ),
    "pipx": _Runner(
        _PYPI_NAME,
        subcommands=frozenset({"run"}),
        named_by=frozenset({"--spec"}),
        flags=frozenset({"-q", "--quiet"}),
    ),
    "python": _PYTHON,
    "python3": _PYTHON,
    "docker": _CONTAINER,
    "podman": _CONTAINER,
}
_PROGRAM = re.compile(r"\w[\w.+-]*")
#: How a path starts, unlike an address without its scheme ("example.com/...").
_ROOT = re.compile(
    r"(~|\.\.?|[a-z]:|\$\w+|\$\{\w+\}|%\w+%)?[/\\](?![/\\])", re.IGNORECASE
)
_HOST = re.compile(r"[a-z0-9]([a-z0-9.-]*[a-z0-9])?")


def server_blurb(spec) -> str:
    """The server's own description, else its command and package, or its host.

    >>> server_blurb({'command': 'npx', 'args': ['-y', '@acme/files', '--key', 'k1']})
    'npx @acme/files'
    >>> server_blurb({'command': '/opt/bin/notes-server', 'args': ['--key', 'k1']})
    'notes-server'
    >>> server_blurb({'url': 'https://mcp.example.com/k1/sse?key=k2'})
    'mcp.example.com'
    """
    if isinstance(spec, str):
        spec = {"url" if re.match(r"[\w+.-]+://", spec) else "command": spec}
    if not isinstance(spec, dict):
        return ""
    description = spec.get("description")
    if description and isinstance(description, str):
        return description
    if spec.get("command"):
        return _command_blurb(spec["command"], spec.get("args"))
    return _host(spec.get("url"))


def _host(url) -> str:
    """The host of an address, or nothing when it does not read as a plain one."""
    if not isinstance(url, str):
        return ""
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").partition("%")[0]  # an IPv6 zone is no host
    except ValueError:
        return ""
    if "@" in parts.path + parts.query + parts.fragment:
        return ""  # an unescaped "/" in the user part ends the host too early
    if _HOST.fullmatch(host):
        return host
    try:
        return str(ipaddress.ip_address(host)) if ":" in host else ""
    except ValueError:
        return ""


def _command_blurb(command, args) -> str:
    args = _words(args)
    if isinstance(command, str) and args and _program(command) in _RUNNERS:
        words = [command]  # a path, perhaps with spaces in it
    elif (
        isinstance(command, str)
        and args
        and re.match(_ROOT, command)
        and " " in command
    ):
        return ""  # not certain where the path ends
    else:
        words = _words(command)
    has_variables = bool(words) and "=" in words[0]
    while words and "=" in words[0]:
        del words[0]
    if not words:
        return ""
    name, args = _program_name(words[0]), words[1:] + args
    runner = _program(words[0])
    if (
        runner == "cmd" and args and args[0].lower() == "/c"
    ):  # Windows: "cmd /c npx ..."
        rest = args[1:]
        inner = _command_blurb(rest[0] if len(rest) == 1 else rest, None)
        return inner if inner.split(" ")[0].lower().split(".")[0] in _RUNNERS else name
    if runner in _RUNNERS:
        package = _package(_RUNNERS[runner], args)
        return f"{name} {package}" if package else name
    if has_variables or not (_ROOT.match(words[0]) or words[0] == name):
        return ""  # not certain that this word is the command
    return name


def _words(value) -> list[str]:
    """The words of a command or of its arguments; nothing when they are not certain."""
    if isinstance(value, list) and len(value) == 1 and isinstance(value[0], str):
        value = value[0]
    if isinstance(value, list):
        return [word if isinstance(word, str) else "" for word in value]
    if not isinstance(value, str) or re.search(r"\\\s", value):
        return []
    lexer = shlex.shlex(value, posix=True, punctuation_chars=False)
    lexer.whitespace_split, lexer.commenters, lexer.escape = True, "", ""
    try:
        return list(lexer)
    except ValueError:  # an open quote
        return []


def _program_name(command: str) -> str:
    """The file name of a command, if it reads as the name of a program."""
    name = re.split(r"[/\\]", command)[-1]
    return name if _PROGRAM.fullmatch(name) else ""


def _program(command: str) -> str:
    """The name to look a command up with: ``npx`` for ``C:\\\\...\\\\npx.CMD``."""
    return re.sub(r"\.(cmd|exe|bat)$", "", _program_name(command).lower())


def _package(runner: _Runner, args: list[str]) -> str:
    """The package among the arguments of a runner, if it is certain which word it is."""
    if runner.subcommands:
        if not args or args[0] not in runner.subcommands:
            return ""
        args = args[1:]
    words = iter(args)
    for word in words:
        option, has_value, value = word.partition("=")
        if word in runner.flags:
            continue
        if option in runner.valued:
            if not has_value:
                next(words, None)
            continue
        if option in runner.named_by:
            package = value if has_value else next(words, "")
        else:
            package = word if runner.positional else ""
        return package if re.fullmatch(runner.package, package, re.IGNORECASE) else ""
    return ""
