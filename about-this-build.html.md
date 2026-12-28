# About this build

This documentation was built on **2026-12-28 16:09 UTC** from commit e07c040 on branch main, for **toolery 0.0.16** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.16) is behind the latest release on PyPI (0.0.17): `pip install toolery` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | e07c040e2bce437640841c23fac7c668c33c9f19 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/addaix/toolery        |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | addaix/toolery                                                                |
| Run          | 52333158692                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | e07c040e2bce437640841c23fac7c668c33c9f19 (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.36  |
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

Latest release: 0.0.17, newer than the documented version (0.0.16).

## Reproduce

```bash
git clone https://github.com/addaix/toolery && cd toolery
git checkout e07c040e2bce437640841c23fac7c668c33c9f19
pip install "epythet==0.2.36"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
