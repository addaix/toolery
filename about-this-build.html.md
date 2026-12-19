# About this build

This documentation was built on **2026-12-19 11:49 UTC** from commit fdb291b on branch main, for **toolery 0.0.11** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | fdb291b60fe8ed8b96c6d003570690d31fcbfa7a |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/addaix/toolery        |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | addaix/toolery                                                                |
| Run          | 50483531869                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | fdb291b60fe8ed8b96c6d003570690d31fcbfa7a (in the history of the built commit) |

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

Latest release: 0.0.11, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/addaix/toolery && cd toolery
git checkout fdb291b60fe8ed8b96c6d003570690d31fcbfa7a
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
