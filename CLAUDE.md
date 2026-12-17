# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.
Fleet-wide conventions live in the global `~/.claude/CLAUDE.md`; this file holds only what's specific
to spiritlevel.

## What is spiritlevel

Shared tooling for the fleet: checks that a repository's docs and code still agree with each other. **It
is the home for every such small tool**, so that each one does not get a repository of its own. A new
tool is a module in `spiritlevel/` plus a subcommand in `cli.py`, configured in its own table,
`[tool.spiritlevel.<tool>]`.

So far there is one tool, `links` (`spiritlevel/links.py`). Candidates to move in, each currently a
script in Raven's `scripts/`: the `TODO_DEFERRED.md` structure check, the `__all__` check, and the
`python -m` usage-path check.

**Every check must be offline and deterministic.** Projects run these as blocking CI steps, and a check
that can fail for reasons unrelated to the commit gets ignored. That is why external links are not
checked, and why a link resolving outside the repository is a fault even where it resolves.

## Naming

The name is the carpenter's instrument that shows whether work is level, plumb and true; the README's
*Etymology* section has the rest. Release titles come from the same workshop (square, plumb, true, scribe
line, mortise and tenon) and pun on what the release did: 0.1.0 *Plumb*, 0.2.0 *Try square*, the release
that added the function a project's test calls in a `try`. Headings follow chandra's shape,
`## 0.2.0 — Try square — 2026-12-17`.

## Build and development

PDM with `pdm-backend`, Python 3.10+. It is a library with a CLI, so it **commits `pdm.lock`**.

```bash
pdm install
pdm run pytest tests
pdm run spiritlevel links       # the repository's own docs
```

No runtime dependencies beyond `tomli` on 3.10, and it should stay that way: projects install it into
their dev environments, alongside everything else they use.

**The Python floor moves with mcpyrate, unpythonic and pyan.** All four keep 3.10 until they drop it
together, since a project whose CI still runs 3.10 cannot install a dev dependency that refuses it.

## Testing

Every test feeds the checker a document broken on purpose; a test of the accept case needs a control
showing the same fixture can produce a reject. Real-data runs over the fleet's repositories are the
other half: a rule that changes no result anywhere in the fleet has to justify itself on correctness
alone.
