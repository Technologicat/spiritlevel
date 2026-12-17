"""Read a project's `spiritlevel` settings from its `pyproject.toml`.

Each tool has its own table, `[tool.spiritlevel.<tool>]`, so a project can configure one tool without
knowing about the others. A missing file or table means the defaults.
"""

__all__ = ["load_settings"]

import pathlib

try:
    import tomllib
except ImportError:  # Python 3.10
    import tomli as tomllib


def load_settings(root, tool):
    """The `[tool.spiritlevel.<tool>]` table of `root`'s `pyproject.toml`, or `{}` if there is none.

    Keys are returned as written, hyphens and all (`complete-toc`).
    """
    pyproject = pathlib.Path(root) / "pyproject.toml"
    if not pyproject.is_file():
        return {}
    with open(pyproject, "rb") as f:
        data = tomllib.load(f)
    return data.get("tool", {}).get("spiritlevel", {}).get(tool, {})
