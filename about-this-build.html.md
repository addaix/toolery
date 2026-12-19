# About this build

This documentation was built on **2026-12-19 12:02 UTC** from commit 5c9216c on branch main, for **toolery 0.0.13** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 5c9216c0109d09a73c3ebef38cb1590ed1b829ad |
| Branch              | main                                     |
| Tags at this commit | 0.0.13                                   |
| Working tree        | clean                                    |
| Remote              | https://github.com/addaix/toolery        |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | addaix/toolery                                                                |
| Run          | 50484745377                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | fa7a731ae4c9b777b9b8d89209736f68ffa0ef2c (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.26  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                           |
|---------------|---------------------------|
| theme         | auto (Sphinx theme furo)  |
| accent        | #645a00                   |
| api_generator | autosummary               |
| ignore        | tests/, scrap/, examples/ |
| agent_outputs | true                      |
| aggregates    | md                        |
| ai_artifacts  | true                      |

## Package on PyPI

Latest release: 0.0.13, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/addaix/toolery && cd toolery
git checkout 5c9216c0109d09a73c3ebef38cb1590ed1b829ad
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
