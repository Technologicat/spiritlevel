"""The `spiritlevel` command: one subcommand per tool."""

__all__ = ["main"]

import argparse
import pathlib
import subprocess
import sys

from . import links
from .config import load_settings


def _git_root(start):
    """The top of the git work tree containing `start`, or `None` outside one."""
    result = subprocess.run(["git", "-C", str(start), "rev-parse", "--show-toplevel"],
                            capture_output=True, text=True)
    return pathlib.Path(result.stdout.strip()) if result.returncode == 0 else None


def _resolve_root(maybe_root):
    if maybe_root is not None:
        return pathlib.Path(maybe_root).resolve()
    root = _git_root(pathlib.Path.cwd())
    if root is None:
        sys.exit("spiritlevel: not inside a git repository; pass --root")
    return root


def _run_links(args):
    root = _resolve_root(args.root)
    settings = load_settings(root, "links")
    # Paths on the command line are relative to the current directory, like any other command's.
    maybe_paths = None
    if args.paths:
        maybe_paths = [pathlib.Path(p).resolve().relative_to(root) for p in args.paths]
    try:
        results, n_checked = links.check_repo(root, paths=maybe_paths,
                                              complete_toc=settings.get("complete-toc", ()),
                                              exclude=settings.get("exclude", ()))
    except ValueError as err:
        sys.exit(f"spiritlevel: {err}")
    for rel, problems in results.items():
        print(f"{rel}: {len(problems)} problem{'s' if len(problems) != 1 else ''}:", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
    if results:
        print(f"\n{len(results)} of {n_checked} documents have links that do not resolve.", file=sys.stderr)
        return 1
    print(f"OK: links and tables of contents agree across {n_checked} document{'s' if n_checked != 1 else ''}.")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="spiritlevel",
                                     description="Checks that a repository's docs still agree with it.")
    subparsers = parser.add_subparsers(dest="tool", required=True)

    p = subparsers.add_parser("links", help="check that Markdown links and tables of contents resolve",
                              description=links.__doc__.split("\n\n")[0])
    p.add_argument("paths", nargs="*", help="documents to check (default: every tracked .md file)")
    p.add_argument("--root", help="the repository root (default: the git work tree around the current directory)")
    p.set_defaults(run=_run_links)

    args = parser.parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
