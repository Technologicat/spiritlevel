"""Checks that a repository's docs and code still agree with each other.

Each tool is a module, and a subcommand of the `spiritlevel` command:

- `spiritlevel.links` — Markdown links and tables of contents resolve.
"""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("spiritlevel")
except PackageNotFoundError:  # running from a source tree that was never installed
    __version__ = "0.0.0+unknown"
