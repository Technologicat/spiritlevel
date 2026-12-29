# spiritlevel

Check that a repository's docs and code still agree with each other

![100% Python](https://img.shields.io/github/languages/top/Technologicat/spiritlevel) ![supported language versions](https://img.shields.io/pypi/pyversions/spiritlevel) ![supported implementations](https://img.shields.io/pypi/implementation/spiritlevel) ![CI status](https://img.shields.io/github/actions/workflow/status/Technologicat/spiritlevel/ci.yml?branch=main) [![codecov](https://codecov.io/gh/Technologicat/spiritlevel/branch/main/graph/badge.svg)](https://codecov.io/gh/Technologicat/spiritlevel)  
![version on PyPI](https://img.shields.io/pypi/v/spiritlevel) ![PyPI package format](https://img.shields.io/pypi/format/spiritlevel)  
![license: BSD 2-Clause](https://img.shields.io/pypi/l/spiritlevel) ![open issues](https://img.shields.io/github/issues/Technologicat/spiritlevel) [![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen)](http://makeapullrequest.com/)

Docs rot in ways that pass every import, lint and test: a link to a file that has since moved, a table of contents that no longer matches the headings, a usage line naming a module that was renamed. Nothing complains until a reader follows one. `spiritlevel` checks for these, offline and deterministically, so it can run in CI as a blocking step without ever failing for reasons unrelated to the commit.

Each check is a subcommand. So far there is one:

- `spiritlevel links` — Markdown links and tables of contents resolve.

We use [semantic versioning](https://semver.org/).

For my stance on AI contributions, see the [collaboration guidelines](https://github.com/Technologicat/substrate-independent/blob/main/collaboration.md).

## Install

```bash
pip install spiritlevel
```

or, in a PDM project, add `spiritlevel` to the dev dependency group. It needs Python 3.10 or later, and on 3.10 also `tomli`, which it installs.

## `spiritlevel links`

Inside a Git work tree, omit file paths to check every tracked Markdown file. To check specific files, name them relative to your current directory:

```bash
spiritlevel links              # every tracked .md file
spiritlevel links README.md    # just these
```

Outside a Git work tree, such as in an unpacked sdist, pass `--root` and name the files to check. From the directory containing `README.md`, run:

```bash
spiritlevel links --root . README.md
```

It reports:

- **An anchor link to a heading that does not exist**, `[see below](#some-section)`.
- **A table of contents that disagrees with the headings**: an entry pointing at no heading, entries out of order, and, for the documents you name in `complete-toc`, a heading missing from the list.
- **A link to a file that does not exist**, `[config](config.py)`, resolved from the linking document. With an anchor into a Markdown file, `[x](guide.md#setup)`, that heading must exist too.
- **A link that leaves the repository**, `[x](../other-project/notes.md)`. It works on a machine where the other project happens to be checked out alongside, and nowhere else; on GitHub it is broken.

Code is not prose: fenced blocks, indented code blocks and inline code spans are skipped. External links (`https://...`) are not checked, since that needs the network.

The exit status is 0 when everything resolves and 1 otherwise, so it can gate CI as it is.

Anchors follow GitHub's rules. A link matches its heading regardless of case. And the surprising one: punctuation is dropped *before* spaces become hyphens, so `## Install & run` is `#install--run`, with two hyphens.

### Configuration

In the project's `pyproject.toml`:

```toml
[tool.spiritlevel.links]
complete-toc = ["README.md"]      # documents whose TOC must list every heading
exclude = ["briefs/*"]            # glob patterns of documents not to check
```

Both are optional. Paths are relative to the repository root.

### From Python

The way to run it from a project's test suite, which is where a regression gets caught:

```python
import pathlib

import pytest
from spiritlevel.links import NotInGitWorkTree, check_project

ROOT = pathlib.Path(__file__).resolve().parent.parent

def test_docs_links_resolve():
    try:
        results, n_checked = check_project(ROOT)
    except NotInGitWorkTree:
        pytest.skip("the documents to check are the ones git tracks")
    assert results == {}, results       # {relative_path: [problem, ...]}
```

`check_project` checks the project as `spiritlevel links` would, with the settings from its `pyproject.toml`. Outside a git work tree it raises `NotInGitWorkTree`, a `ValueError`; a test that may also run from an unpacked sdist should skip there, as above. `check_repo` is the same without reading `pyproject.toml`, taking `complete_toc` and `exclude` as arguments.

## Development

```bash
git clone https://github.com/Technologicat/spiritlevel.git
cd spiritlevel
pdm install
pdm run pytest tests
```

## Etymology

A [spirit level](https://en.wikipedia.org/wiki/Spirit_level) is the carpenter's instrument that shows whether work is level, plumb and true. This one shows whether a repository's docs still agree with its code. Releases are named from the same workshop, starting with 0.1.0 *Plumb*.

The first candidate was `trueup`, since to *true up* is to bring work back to square. To anyone who uses Unix, though, it reads as `/bin/true`, so the name went to the instrument instead.

## License

[BSD 2-Clause](LICENSE.md).
