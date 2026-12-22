"""Check that a repository's Markdown links still resolve.

Four kinds of rot, all of which pass every import, lint and test, and surface only when a reader clicks:

- **An anchor link to a heading that no longer exists**, `[see below](#some-section)`, after the heading
  was renamed.
- **A table of contents that has drifted from the headings.** Adding a heading prompts nobody to update the
  list. Whether a TOC must list *every* heading is per-document (`complete_toc`), since many READMEs index
  their top-level sections and stop.
- **A link to a file that no longer exists**, `[config](config.py)`, after the file was moved or renamed.
  With an anchor into a Markdown file, the heading must exist there too.
- **A link that leaves the repository**, `[glossary](../../other-project/glossary.md)`. It resolves on a
  machine where the other project is checked out alongside, and nowhere else: on GitHub it is broken.

Code is not prose: fenced blocks, indented blocks and inline code spans are skipped, so a document
*explaining* link syntax, or a code sample with `f(x)[0](y)` in it, is not reported.

**The anchor rule is GitHub's, and its one surprising case is worth knowing**: punctuation is dropped
*before* spaces become hyphens, so `Install & run` yields `install--run` with two hyphens, the removed `&`
having left its surrounding spaces behind. A slug function that collapses whitespace instead reports
working links as broken.

External links (`https://...`) are not checked. That needs the network, and a check that can fail for
reasons unrelated to the commit is one people learn to ignore.
"""

__all__ = ["slugify", "heading_anchors", "toc_anchors", "prose_lines",
           "dangling_links", "toc_problems", "TOC_COMPLETENESS_PREFIX",
           "file_links", "cross_file_problems",
           "check_file", "NotInGitWorkTree", "tracked_markdown", "check_repo",
           "check_project"]

import fnmatch
import pathlib
import re
import subprocess
from urllib.parse import unquote

from .config import load_settings

# A list item that is nothing but a link to an anchor in this same document.
TOC_ENTRY = re.compile(r"^\s*- \[.*\]\(#([^)]+)\)\s*$")
ANCHOR_LINK = re.compile(r"\[[^\]]*\]\(#([^)]+)\)")
# A link to another file, with or without a heading: `[text](../papers/README.md#what-it-repairs)`,
# `[text](config.py)`. Group 2 is empty when there is no `#anchor`.
FILE_LINK = re.compile(r"\[[^\]]*\]\(([^)#\s]+)(?:#([^)\s]+))?\)")
# An inline code span. A whole link inside one is being *quoted*, not made.
INLINE_CODE = re.compile(r"`[^`]*`")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*$")
FENCE = re.compile(r"^\s*(```|~~~)")
LIST_ITEM = re.compile(r"^\s*([-*+]|\d+[.)])\s")


def slugify(title):
    """GitHub's heading-anchor rule: lowercase, drop punctuation, spaces to hyphens.

    A link in the heading contributes its text and not its target, GitHub anchoring from what the heading
    *renders* as.
    """
    title = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", title)
    return re.sub(r"[^\w\s-]", "", title.strip().lower()).replace(" ", "-")


def heading_anchors(lines):
    """Every heading's anchor, in document order, with GitHub's duplicate suffixes.

    Lines inside fenced code blocks are skipped: shell examples are full of ``# comment`` lines that would
    otherwise read as top-level headings. An indented block needs no such care, since a heading must start
    in the first column.
    """
    anchors = []
    counts = {}
    in_fence = False
    for line in lines:
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = HEADING.match(line)
        if not match:
            continue
        base = slugify(match.group(2))
        seen = counts.get(base, 0)
        counts[base] = seen + 1
        anchors.append(base if seen == 0 else f"{base}-{seen}")
    return anchors


def toc_anchors(lines):
    """The targets listed in the table of contents.

    The TOC is the first run of consecutive link-only list items, so an anchor link written anywhere else
    in the document is not mistaken for one.
    """
    block = []
    for line in lines:
        match = TOC_ENTRY.match(line)
        if match:
            block.append(match.group(1))
        elif block:
            break
    return block


def prose_lines(lines):
    """The lines that are prose rather than code, with inline code spans removed.

    Skips fenced blocks (```` ``` ```` or ``~~~``), and indented code blocks: a run of lines indented by
    four or more spaces that follows a blank line, outside a list. Inside a list the same indentation is
    an item's continuation, which is prose.
    """
    out = []
    in_fence = False
    in_indented = False
    in_list = False
    previous_blank = True
    for line in lines:
        if FENCE.match(line):
            in_fence = not in_fence
            previous_blank = False
            continue
        if in_fence:
            continue
        blank = not line.strip()
        indented = line.startswith("    ") or line.startswith("\t")
        if blank:
            previous_blank = True
            continue
        if in_indented and indented:
            continue
        in_indented = False
        if indented and previous_blank and not in_list:
            in_indented = True
            previous_blank = False
            continue
        if LIST_ITEM.match(line):
            in_list = True
        elif not indented:
            in_list = False
        previous_blank = False
        out.append(INLINE_CODE.sub("", line))
    return out


def dangling_links(lines):
    """Anchor links in the prose that point at no heading of the same document.

    Matched case-insensitively, as GitHub does: `#A` lands on the heading `# A`, anchored `a`.
    """
    headings = set(heading_anchors(lines))
    return [a for line in prose_lines(lines) for a in ANCHOR_LINK.findall(line) if a.lower() not in headings]


TOC_COMPLETENESS_PREFIX = "heading missing from TOC: "


def toc_problems(lines, *, require_complete=True):
    """Every way the table of contents can disagree with the headings.

    `require_complete` selects whether a heading absent from the TOC counts.
    """
    headings = heading_anchors(lines)
    toc = toc_anchors(lines)
    toc_folded = [a.lower() for a in toc]  # heading anchors are lowercase; GitHub matches a link's case-insensitively
    problems = []
    if not toc:
        problems.append("no table of contents found")
    problems += [f"TOC entry points at no heading: {a}" for a in toc if a.lower() not in headings]
    if require_complete:
        problems += [f"{TOC_COMPLETENESS_PREFIX}{a}" for a in headings if a not in toc_folded]
    if toc_folded != [a for a in headings if a in toc_folded]:
        problems.append("TOC is not in document order")
    return problems


def file_links(lines):
    """`(target, maybe_anchor)` for every link to another file in the prose.

    `maybe_anchor` is `None` for a link to the file as a whole. External links are dropped:
    `https://example.com/page#section` has the shape and names no file we could read.
    """
    found = []
    for line in prose_lines(lines):
        for target, anchor in FILE_LINK.findall(line):
            if "://" in target or target.startswith("mailto:"):
                continue
            found.append((target, anchor or None))
    return found


def cross_file_problems(path, lines, *, root):
    """Links from the document at `path` to other files that land nowhere, as lines ready to print.

    Every target must exist inside `root`, the repository; a directory counts, since GitHub renders a link
    to one as its listing. An anchor is checked only in a Markdown target: in a `.py` it is a line number
    or a fragment GitHub invents, and neither is a heading.
    """
    path = pathlib.Path(path)
    root = pathlib.Path(root).resolve()
    problems = []
    for target, maybe_anchor in file_links(lines):
        # Decode the path after separating its fragment, so `%23` stays part of the filename.
        try:
            decoded = unquote(target, errors="strict")
        except UnicodeDecodeError:
            decoded = None
        if decoded is None or "\0" in decoded:
            problems.append(f"link has an invalid URL-encoded path: {target}")
            continue
        resolved = (path.parent / decoded).resolve()
        if not resolved.is_relative_to(root):
            problems.append(f"link points outside the repository: {target}")
            continue
        if not resolved.exists():
            shown = target if maybe_anchor is None else f"{target}#{maybe_anchor}"
            problems.append(f"link points at a file that does not exist: {shown}")
            continue
        if maybe_anchor is None or not resolved.is_file() or resolved.suffix.lower() != ".md":
            continue
        headings = set(heading_anchors(resolved.read_text(encoding="utf-8").splitlines()))
        if maybe_anchor.lower() not in headings:
            problems.append(f"link points at no heading in {target}: #{maybe_anchor}")
    return problems


def check_file(path, *, root, require_complete_toc=False):
    """Everything wrong with one document's links, as lines ready to print.

    A document with no table of contents is not faulted for lacking one; only a document that has one can
    have one that disagrees.
    """
    path = pathlib.Path(path)
    lines = path.read_text(encoding="utf-8").splitlines()
    problems = []
    if toc_anchors(lines):
        problems += toc_problems(lines, require_complete=require_complete_toc)
    problems += [f"link points at no heading: #{a}" for a in dangling_links(lines)]
    problems += cross_file_problems(path, lines, root=root)
    return problems


class NotInGitWorkTree(ValueError):
    """There is no list of tracked documents, because the directory is not in a git work tree."""


def tracked_markdown(root):
    """Every `.md` file git tracks under `root`, as paths relative to it. Ignored scratch is out of scope.

    Raises `NotInGitWorkTree` if `root` is not in a git work tree, such as an unpacked sdist.
    """
    result = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "*.md"],
                            capture_output=True, text=True)
    if result.returncode != 0:
        raise NotInGitWorkTree(f"{root} is not in a git work tree, so there is no list of tracked documents; "
                               f"name the documents to check instead")
    return [pathlib.PurePosixPath(name) for name in result.stdout.split("\0") if name]


def check_repo(root, *, paths=None, complete_toc=(), exclude=()):
    """Check every tracked Markdown document under `root`, or just `paths` (relative to `root`).

    `complete_toc` names the documents whose TOC must list every heading. `exclude` is a list of glob
    patterns, matched against each document's path relative to `root`, for documents not to check at all.

    Returns `{relative_path: [problem, ...]}` for the documents with problems, and the number checked.

    **Without `paths`, `root` must be in a git work tree**, since the documents are the ones git tracks;
    otherwise `NotInGitWorkTree`. Untracked files are never checked.
    """
    root = pathlib.Path(root)
    if paths is None:
        paths = tracked_markdown(root)
    # Forward slashes throughout, as git prints them, so `exclude` and `complete_toc` match on Windows too.
    relative = [pathlib.PurePosixPath(pathlib.PurePath(p).as_posix()) for p in paths]
    relative = [p for p in relative if not any(fnmatch.fnmatch(str(p), pattern) for pattern in exclude)]
    complete = {pathlib.PurePath(p).as_posix() for p in complete_toc}
    results = {}
    for rel in relative:
        problems = check_file(root / rel, root=root, require_complete_toc=str(rel) in complete)
        if problems:
            results[str(rel)] = problems
    return results, len(relative)


def check_project(root, *, paths=None):
    """Check the project at `root` as `spiritlevel links` would, settings and all.

    The settings come from `[tool.spiritlevel.links]` in `root`'s `pyproject.toml` (`complete-toc`,
    `exclude`); the documents are the ones git tracks, or `paths` (relative to `root`).

    Returns `{relative_path: [problem, ...]}` for the documents with problems, and the number checked.
    Raises `NotInGitWorkTree` without `paths` outside a git work tree, which a project's test turns into
    a skip, as in::

        try:
            results, n_checked = check_project(ROOT)
        except NotInGitWorkTree:
            pytest.skip("the documents to check are the ones git tracks")
        assert results == {}, results
    """
    settings = load_settings(root, "links")
    return check_repo(root, paths=paths,
                      complete_toc=settings.get("complete-toc", ()),
                      exclude=settings.get("exclude", ()))
