# toolery.search

Search backends for toolery.

A *search backend* is any callable `(query, cards, *, limit) -> [(card, score), ...]`.
The default, [`lexical_search()`](#toolery.search.lexical_search), is a zero-dependency token-overlap scorer so
that `toolery` works out of the box with no models, services, or API keys. A
semantic backend built on the `ir` retrieval substrate plugs into the same seam
(see the `search_backend` argument of [`toolery.catalog.Catalog`](toolery.html.md#toolery.Catalog)).

### Module Attributes

| [`STOPWORDS`](#toolery.search.STOPWORDS)                                          | in "do we have a rule about X?" only X matters.                                     |
|-----------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------|
| [`rule_search`](#toolery.search.rule_search)(query, cards, \*[, limit, k1, b, ...]) | Rank `cards` by Okapi BM25 over their text, with document frequencies from `cards`. |

### Functions

| [`bm25_search`](#toolery.search.bm25_search)(query, cards, \*[, limit, k1, b, ...])   | Rank `cards` by Okapi BM25 over their text, with document frequencies from `cards`.   |
|-------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------|
| [`lexical_search`](#toolery.search.lexical_search)(query, cards, \*[, limit])            | Rank `cards` against `query` by token overlap, with name/phrase boosts.               |
| [`subject_tokens`](#toolery.search.subject_tokens)(text, \*[, stopwords])                | The stemmed tokens of `text` that carry a subject (cached per text).                  |

### Classes

| [`SearchBackend`](#toolery.search.SearchBackend)(\*args, \*\*kwargs)   | Callable protocol every search backend satisfies.   |
|--------------------------------------------------------------------------------------|-----------------------------------------------------|

### toolery.search.STOPWORDS *= frozenset({'a', 'about', 'an', 'and', 'any', 'are', 'as', 'at', 'be', 'but', 'by', 'can', 'do', 'does', 'for', 'from', 'has', 'have', 'how', 'i', 'if', 'in', 'into', 'is', 'it', 'its', 'me', 'my', 'no', 'not', 'of', 'on', 'or', 'our', 'rule', 'rules', 'so', 'than', 'that', 'the', 'their', 'them', 'then', 'there', "there's", 'these', 'they', 'this', 'to', 'was', 'we', 'were', 'what', 'when', 'where', 'which', 'who', 'why', 'will', 'with', 'you', 'your'})*

in “do we have a rule about X?” only X matters.

* **Type:**
  Words that carry no subject. “rule” is one of them

### *class* toolery.search.SearchBackend(\*args, \*\*kwargs)

Bases: [`Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol)

Callable protocol every search backend satisfies.

### toolery.search.bm25_search(query, cards, \*, limit=10, k1=1.2, b=0.75, tokenize=<function subject_tokens>, text=<function <lambda>>)

Rank `cards` by Okapi BM25 over their text, with document frequencies from `cards`.

Use it over many short, similar cards (the rules of [`toolery.harvest.rules()`](toolery.harvest.html.md#toolery.harvest.rules),
chunks, lines), where [`lexical_search()`](#toolery.search.lexical_search)’s plain overlap ranks a long card that
repeats common words above the one short line that is about the query. Stopwords,
including “rule”, are dropped and tokens lightly stemmed (`tokenize` is the seam);
`text` picks what of a card is read ([`rule_search`](#toolery.search.rule_search) reads only the rule).
Only cards that share a query token are returned. Document frequencies are computed
from `cards` on each call (tokens are cached): about 0.1 s for 3,000 cards.

```pycon
>>> cards = [
...     Card('a', 'rule', 'md', 'Never hard-wrap prose in Markdown files.'),
...     Card('b', 'rule', 'md', 'Use headings in Markdown files and keep Markdown tidy.'),
...     Card('c', 'rule', 'git', 'Never force-push to main.'),
... ]
>>> [c.id for c, _ in bm25_search('do we have a rule about wrapping markdown?', cards)]
['a', 'b']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Card`](toolery.base.html.md#toolery.base.Card), [`float`](https://docs.python.org/3/builtins/functions.html#float)]]

### toolery.search.lexical_search(query, cards, `*`, limit=10)

Rank `cards` against `query` by token overlap, with name/phrase boosts.

Precision-favoring: a card is only returned if it shares a query token or
contains the whole query as a substring — so an empty or irrelevant query
yields nothing rather than noise.

```pycon
>>> cards = [
...     Card('a', 'skill', 'CSV deduper', 'removes duplicate rows from csv'),
...     Card('b', 'skill', 'PDF reader', 'extract text from pdf files'),
... ]
>>> [(c.name, round(s, 2)) for c, s in lexical_search('dedupe csv', cards)]
[('CSV deduper', 0.75)]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Card`](toolery.base.html.md#toolery.base.Card), [`float`](https://docs.python.org/3/builtins/functions.html#float)]]

### toolery.search.rule_search(query, cards, \*, limit=10, k1=1.2, b=0.75, tokenize=<function subject_tokens>, text=<function <lambda>>)

BM25 over a rule card’s own text, not its owner’s name or headings, which every rule of a
skill shares (a `search_backend` for [`toolery.harvest.rules()`](toolery.harvest.html.md#toolery.harvest.rules) cards).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Card`](toolery.base.html.md#toolery.base.Card), [`float`](https://docs.python.org/3/builtins/functions.html#float)]]

### toolery.search.subject_tokens(text, `*`, stopwords=frozenset({'a', 'about', 'an', 'and', 'any', 'are', 'as', 'at', 'be', 'but', 'by', 'can', 'do', 'does', 'for', 'from', 'has', 'have', 'how', 'i', 'if', 'in', 'into', 'is', 'it', 'its', 'me', 'my', 'no', 'not', 'of', 'on', 'or', 'our', 'rule', 'rules', 'so', 'than', 'that', 'the', 'their', 'them', 'then', 'there', "there's", 'these', 'they', 'this', 'to', 'was', 'we', 'were', 'what', 'when', 'where', 'which', 'who', 'why', 'will', 'with', 'you', 'your'}))

The stemmed tokens of `text` that carry a subject (cached per text).

```pycon
>>> subject_tokens('Do we have a rule about hard-wrapping Markdown?')
['hard', 'wrap', 'markdown']
>>> subject_tokens('Réservation à l’hôtel')
['reservation', 'l', 'hotel']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
