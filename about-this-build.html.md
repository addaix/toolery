# About this build

This documentation was built on **2026-12-22 08:57 UTC** from commit 776577f on branch main, for **toolery 0.0.13** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.13) is behind the latest release on PyPI (0.0.14): `pip install toolery` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 776577fa4c17af050c197d6d7876ec7474e7c8bb |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/addaix/toolery        |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | addaix/toolery                                                                |
| Run          | 51015888414                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 776577fa4c17af050c197d6d7876ec7474e7c8bb (in the history of the built commit) |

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

Latest release: 0.0.14, newer than the documented version (0.0.13).

## Reproduce

```bash
git clone https://github.com/addaix/toolery && cd toolery
git checkout 776577fa4c17af050c197d6d7876ec7474e7c8bb
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
