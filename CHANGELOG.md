# Changelog

All notable user-visible changes to **spiritlevel** are documented here.

This project adheres to [semantic versioning](https://semver.org/). Dates are ISO 8601 (YYYY-MM-DD).

---

## 0.2.1 (in progress)

### Fixed

- Relative links with URL-encoded filenames, such as `User%20Guide.md`, resolve to the decoded file instead of being reported missing.
- **`spiritlevel links` given documents in another repository checks them there**, rather than failing with a traceback. The repository is the one the named documents are in; the current directory decides it only when no documents are named. Documents from two repositories, or outside `--root`, are refused with a message.

---

## 0.2.0 — Try square — 2026-12-17

### Added

- **`spiritlevel.links.check_project`** checks a project as `spiritlevel links` would, settings from `pyproject.toml` and all, so a project's test suite can run the check in a few lines. Outside a git work tree it raises `NotInGitWorkTree`, which a test turns into a skip.

### Fixed

- **An anchor link written in another case, `[B](#B)` for the heading `# B`, is no longer reported.** GitHub resolves it, the heading's anchor being `b`; it is matched case-insensitively now, as on GitHub.
- **`spiritlevel links --root` on a directory outside git now says so**, rather than failing with a traceback from `git ls-files`. `check_repo` raises `NotInGitWorkTree` there, a `ValueError`; with the documents named, no git is needed.

---

## 0.1.0 — Plumb — 2026-12-17

### Added

- **`spiritlevel links`** checks that a repository's Markdown links and tables of contents resolve.
  - Anchor links to headings in the same document or another one, links to files and directories, and links that leave the repository, which work only where a sibling project happens to be checked out.
  - Tables of contents against the headings: entries pointing nowhere, entries out of order, and, for the documents named in `complete-toc`, headings missing from the list.
  - Code is skipped: fenced and indented blocks, and inline code spans.
  - Configured in `[tool.spiritlevel.links]` in `pyproject.toml`; callable from Python as `spiritlevel.links.check_repo`.
