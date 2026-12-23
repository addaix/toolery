# About this build

This documentation was built on **2026-12-23 17:45 UTC** from commit 830e002 on branch main, for **toolery 0.0.14** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 830e0023b296a59172d174e91c92cadfde958c08 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/addaix/toolery        |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | addaix/toolery                                                                |
| Run          | 51397407142                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 830e0023b296a59172d174e91c92cadfde958c08 (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.32  |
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

Latest release: 0.0.14, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/addaix/toolery && cd toolery
git checkout 830e0023b296a59172d174e91c92cadfde958c08
pip install "epythet==0.2.32"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
