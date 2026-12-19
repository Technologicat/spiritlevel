"""The `spiritlevel` command end to end, on a throwaway git repository."""

import subprocess

import pytest

from spiritlevel.cli import main
from spiritlevel.links import NotInGitWorkTree, check_project, check_repo


@pytest.fixture
def repo(tmp_path):
    """A git repository with one good document, one broken one and one untracked broken one."""
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "README.md").write_text("- [Alpha](#alpha)\n\n# Alpha\n\n## Beta\n\nSee [the guide](doc/guide.md).\n")
    (tmp_path / "doc").mkdir()
    (tmp_path / "doc" / "guide.md").write_text("# Guide\n\nSee [the old notes](notes.md).\n")
    (tmp_path / "scratch.md").write_text("[nothing](nowhere.md)\n")
    subprocess.run(["git", "-C", str(tmp_path), "add", "README.md", "doc/guide.md"], check=True)
    return tmp_path


def test_check_repo_reports_the_broken_tracked_document_only(repo):
    """Untracked scratch is out of scope; an incomplete TOC is not a fault unless asked for."""
    results, n_checked = check_repo(repo)
    assert n_checked == 2
    assert results == {"doc/guide.md": ["link points at a file that does not exist: notes.md"]}


def test_complete_toc_and_exclude_take_effect(repo):
    results, _ = check_repo(repo, complete_toc=["README.md"], exclude=["doc/*"])
    assert results == {"README.md": ["heading missing from TOC: beta"]}


def test_the_command_reads_its_settings_from_pyproject(repo, monkeypatch, capsys):
    monkeypatch.chdir(repo)
    assert main(["links"]) == 1, "the fixture has a broken link, so this cannot test the settings"
    (repo / "pyproject.toml").write_text('[tool.spiritlevel.links]\nexclude = ["doc/*"]\n')
    assert main(["links"]) == 0
    assert "OK: links and tables of contents agree across 1 document." in capsys.readouterr().out


def test_the_command_takes_paths_relative_to_the_current_directory(repo, monkeypatch):
    monkeypatch.chdir(repo / "doc")
    assert main(["links", "guide.md"]) == 1
    assert main(["links", "--root", str(repo), str(repo / "README.md")]) == 0


def test_the_command_checks_the_documents_own_repository(repo, tmp_path_factory, monkeypatch):
    """Named documents are checked in the repository they are in, wherever the command is run from."""
    elsewhere = tmp_path_factory.mktemp("elsewhere")
    subprocess.run(["git", "init", "-q", str(elsewhere)], check=True)
    monkeypatch.chdir(elsewhere)
    assert main(["links", str(repo / "README.md")]) == 0
    assert main(["links", str(repo / "doc" / "guide.md")]) == 1


def test_documents_outside_the_repository_are_an_error_rather_than_a_traceback(repo, tmp_path_factory):
    other = tmp_path_factory.mktemp("other")
    subprocess.run(["git", "init", "-q", str(other)], check=True)
    (other / "NOTES.md").write_text("# Notes\n")
    with pytest.raises(SystemExit) as exit_info:
        main(["links", str(repo / "README.md"), str(other / "NOTES.md")])
    assert "not in the repository" in str(exit_info.value.code)
    with pytest.raises(SystemExit) as exit_info:
        main(["links", "--root", str(repo), str(other / "NOTES.md")])
    assert "not in the repository" in str(exit_info.value.code)


def test_the_command_accepts_a_pathlib_root(repo):
    """Any function taking a path accepts both `str` and `pathlib.Path`."""
    assert check_repo(str(repo))[0] == check_repo(repo)[0]


def test_a_root_outside_git_is_an_error_rather_than_a_traceback(tmp_path):
    """An unpacked sdist has no git, and so no list of tracked documents."""
    (tmp_path / "README.md").write_text("# Hello\n")
    with pytest.raises(ValueError, match="not in a git work tree"):
        check_repo(tmp_path)
    with pytest.raises(SystemExit) as exit_info:
        main(["links", "--root", str(tmp_path)])
    assert "not in a git work tree" in str(exit_info.value.code)
    assert check_repo(tmp_path, paths=["README.md"]) == ({}, 1), "named documents need no git"


def test_check_project_applies_the_settings_in_pyproject(repo):
    """What a project's own test calls: the same answer as the command, settings included."""
    results, n_checked = check_project(repo)
    assert results == {"doc/guide.md": ["link points at a file that does not exist: notes.md"]}, (
        "the fixture's broken link must show without settings, or this cannot test them")
    (repo / "pyproject.toml").write_text('[tool.spiritlevel.links]\ncomplete-toc = ["README.md"]\nexclude = ["doc/*"]\n')
    results, n_checked = check_project(repo)
    assert (results, n_checked) == ({"README.md": ["heading missing from TOC: beta"]}, 1)


def test_check_project_outside_git_raises_what_a_test_can_skip_on(tmp_path):
    (tmp_path / "README.md").write_text("# Hello\n")
    with pytest.raises(NotInGitWorkTree):
        check_project(tmp_path)
    assert issubclass(NotInGitWorkTree, ValueError)
    assert check_project(tmp_path, paths=["README.md"]) == ({}, 1)
