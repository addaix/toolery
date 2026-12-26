"""Search backends for toolery.

A *search backend* is any callable ``(query, cards, *, limit) -> [(card, score), ...]``.
The default, :func:`keyword_search`, ranks by the words that carry a subject and has
no dependencies, so ``toolery`` works out of the box with no models, services, or API
keys. A semantic backend built on the ``ir`` retrieval substrate plugs into the same seam
(see the ``search_backend`` argument of :class:`toolery.catalog.Catalog`).
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from functools import lru_cache, partial
from typing import Protocol, runtime_checkable

from .base import Card

_WORD = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> list[str]:
    """Lowercase alphanumeric tokens of ``text``.

    >>> _tokens('CSV-deduper, v2!')
    ['csv', 'deduper', 'v2']
    """
    return _WORD.findall(text.lower())


@runtime_checkable
class SearchBackend(Protocol):
    """Callable protocol every search backend satisfies."""

    def __call__(
        self, query: str, cards: Sequence[Card], *, limit: int
    ) -> list[tuple[Card, float]]: ...


def lexical_search(
    query: str, cards: Iterable[Card], *, limit: int = 10
) -> list[tuple[Card, float]]:
    """Rank ``cards`` against ``query`` by token overlap, with name/phrase boosts.

    Precision-favoring: a card is only returned if it shares a query token or
    contains the whole query as a substring — so an empty or irrelevant query
    yields nothing rather than noise.

    >>> cards = [
    ...     Card('a', 'skill', 'CSV deduper', 'removes duplicate rows from csv'),
    ...     Card('b', 'skill', 'PDF reader', 'extract text from pdf files'),
    ... ]
    >>> [(c.name, round(s, 2)) for c, s in lexical_search('dedupe csv', cards)]
    [('CSV deduper', 0.75)]
    """
    q = set(_tokens(query))
    if not q:
        return []
    q_lower = query.lower().strip()
    scored: list[tuple[Card, float]] = []
    for card in cards:
        toks = set(_tokens(card.text))
        overlap = len(q & toks)
        phrase = bool(q_lower) and q_lower in card.text.lower()
        if not overlap and not phrase:
            continue
        score = overlap / len(q)
        if phrase:
            score += 0.5
        if q & set(_tokens(card.name)):
            score += 0.25
        scored.append((card, score))
    scored.sort(key=lambda cs: (cs[1], cs[0].name), reverse=True)
    return scored[:limit]


# --- BM25: for many small, similar cards (rules, lines, chunks) ------------------------

STOPWORDS = frozenset(
    "a an and are as at be but by can do does for from has have how i if in into is it its"
    " me my no not of on or our so than that the their them then there these they this to"
    " was we were what when where which who why will with you your about any there's".split()
)
"""Words that carry no subject."""

RULE_STOPWORDS = STOPWORDS | {"rule", "rules"}
"""The same among rules: in "do we have a rule about X?" only X matters."""


def _stem(token: str) -> str:
    """A deliberately crude suffix stripper, so "wrapped", "wraps" and "wrapping" meet.

    >>> [_stem(t) for t in ['wrapped', 'wraps', 'wrapping', 'dates', 'dated', 'route', 'routing', 'bus', 'class']]
    ['wrap', 'wrap', 'wrap', 'dat', 'dat', 'rout', 'rout', 'bus', 'clas']
    """
    t = token
    if len(t) > 5 and t.endswith("ing"):
        t = t[:-3]
    elif len(t) > 4 and t.endswith("ed"):
        t = t[:-2]
    elif (
        len(t) > 4 and t.endswith("es") and t[:-2].endswith(("s", "x", "z", "ch", "sh"))
    ):
        t = t[:-2]
    elif len(t) > 3 and t.endswith("s") and not t.endswith(("ss", "us", "is")):
        t = t[:-1]
    if len(t) > 3 and t[-1] == t[-2]:
        t = t[:-1]
    if len(t) > 3 and t.endswith("e"):
        t = t[:-1]
    return t


def _fold(text: str) -> str:
    """Lowercase, accents dropped, so French or German rules tokenize whole.

    >>> _fold("Réservation à l'hôtel")
    "reservation a l'hotel"
    """
    import unicodedata

    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


@lru_cache(maxsize=65536)
def _subject_tokens(text: str, stopwords: frozenset) -> tuple[str, ...]:
    return tuple(_stem(t) for t in _WORD.findall(_fold(text)) if t not in stopwords)


def subject_tokens(text: str, *, stopwords: frozenset = RULE_STOPWORDS) -> list[str]:
    """The stemmed tokens of ``text`` that carry a subject (cached per text).

    >>> subject_tokens('Do we have a rule about hard-wrapping Markdown?')
    ['hard', 'wrap', 'markdown']
    >>> subject_tokens('Réservation à l’hôtel')
    ['reservation', 'l', 'hotel']
    """
    return list(_subject_tokens(text, stopwords))


def bm25_search(
    query: str,
    cards: Iterable[Card],
    *,
    limit: int = 10,
    k1: float = 1.2,
    b: float = 0.75,
    tokenize=partial(subject_tokens, stopwords=STOPWORDS),
    text=lambda card: card.text,
) -> list[tuple[Card, float]]:
    """Rank ``cards`` by Okapi BM25 over their text, with document frequencies from ``cards``.

    Use it over many short, similar cards (the rules of :func:`toolery.harvest.rules`,
    chunks, lines), where :func:`lexical_search`'s plain overlap ranks a long card that
    repeats common words above the one short line that is about the query. Stopwords
    are dropped and tokens lightly stemmed (``tokenize`` is the seam);
    ``text`` picks what of a card is read (:data:`rule_search` reads only the rule).
    Only cards that share a query token are returned. Document frequencies are computed
    from ``cards`` on each call (tokens are cached): about 0.1 s for 3,000 cards.

    >>> cards = [
    ...     Card('a', 'rule', 'md', 'Never hard-wrap prose in Markdown files.'),
    ...     Card('b', 'rule', 'md', 'Use headings in Markdown files and keep Markdown tidy.'),
    ...     Card('c', 'rule', 'git', 'Never force-push to main.'),
    ... ]
    >>> [c.id for c, _ in bm25_search('do we have a rule about wrapping markdown?', cards)]
    ['a', 'b']
    """
    import math

    cards = list(cards)
    q = list(dict.fromkeys(tokenize(query)))
    if not q or not cards:
        return []
    docs = [tokenize(text(c)) for c in cards]
    n = len(docs)
    avgdl = sum(map(len, docs)) / n or 1.0
    df: dict[str, int] = {}
    for toks in docs:
        for t in set(toks):
            df[t] = df.get(t, 0) + 1
    idf = {t: math.log(1 + (n - df.get(t, 0) + 0.5) / (df.get(t, 0) + 0.5)) for t in q}
    scored: list[tuple[Card, float]] = []
    for card, toks in zip(cards, docs):
        tf: dict[str, int] = {}
        for t in toks:
            if t in idf:
                tf[t] = tf.get(t, 0) + 1
        if not tf:
            continue
        norm = k1 * (1 - b + b * len(toks) / avgdl)
        score = sum(idf[t] * f * (k1 + 1) / (f + norm) for t, f in tf.items())
        scored.append((card, score))
    scored.sort(key=lambda cs: (-cs[1], cs[0].id))
    return scored[:limit]


rule_search = partial(
    bm25_search,
    tokenize=subject_tokens,
    text=lambda card: card.description,
)
"""BM25 over a rule card's own text, not its owner's name or headings, which every rule of a
skill shares (a ``search_backend`` for :func:`toolery.harvest.rules` cards). The word "rule"
in a query is no subject here."""


_NAME_WEIGHT = 3  # how many mentions in the text the name of a card is worth


def keyword_search(
    query: str, cards: Iterable[Card], *, limit: int = 10
) -> list[tuple[Card, float]]:
    """Rank ``cards`` by the subject words they share with ``query`` (the default backend).

    :func:`bm25_search`, so common words count for nothing and "parses pdfs" finds
    "parse a pdf"; the name of a card weighs as much as three mentions. When no card shares a word, the cards
    that contain the query as it is written: part of a word, or a script that has no
    spaces between words. A query of common words only finds a card of that very name.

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
    """
    cards = list(cards)
    found = bm25_search(
        query,
        cards,
        limit=limit,
        text=lambda card: f"{card.name}\n" * (_NAME_WEIGHT - 1) + card.text,
    )
    if found:
        return found
    written = " ".join(_fold(query).split())
    if set(re.findall(r"\w+", written)) - STOPWORDS:
        hits = [c for c in cards if written in " ".join(_fold(c.text).split())]
    else:
        hits = [c for c in cards if written and written == _fold(c.name).strip()]
    return [(card, 0.5) for card in sorted(hits, key=lambda card: card.id)][:limit]
