"""The fork replay must reject conflicts before changing any checkout files."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("fork_replay", Path(__file__).parents[1] / "scripts/fork-replay/apply.py")
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)


def test_replay_preserves_other_methods_and_rejects_reapplication():
    before = '    def first(self):\n        return 1\n\n'
    after = '    def first(self):\n        return 2\n\n'
    source = 'class Example:\n' + before + '    def other(self):\n        return "upstream"\n'
    changed = replay.apply_python(source, [{"before": before, "after": after}], "example.py")
    assert changed == source.replace(before, after)
    with pytest.raises(replay.ReplayError, match="matched 0 times"):
        replay.apply_python(changed, [{"before": before, "after": after}], "example.py")


def test_replay_checks_all_files_before_writing(tmp_path):
    first, second = tmp_path / "first.py", tmp_path / "second.py"
    first.write_text("x = 1\n")
    second.write_text("x = 3\n")
    manifest = {"files": [
        {"path": "first.py", "kind": "python", "operations": [{"before": "x = 1\n", "after": "x = 2\n"}]},
        {"path": "second.py", "kind": "python", "operations": [{"before": "x = 1\n", "after": "x = 2\n"}]},
    ]}
    with pytest.raises(replay.ReplayError):
        replay.apply(tmp_path, manifest)
    assert first.read_text() == "x = 1\n"
    assert second.read_text() == "x = 3\n"


def test_replay_rejects_duplicate_anchor():
    with pytest.raises(replay.ReplayError, match="matched 2 times"):
        replay.apply_python("x = 1\nx = 1\n", [{"before": "x = 1\n", "after": "x = 2\n"}], "example.py")


def test_replay_check_and_new_file(tmp_path):
    manifest = {"files": [{"path": "new.py", "kind": "file", "before": None, "after": "x = 1\n"}]}
    replay.apply(tmp_path, manifest, check=True)
    assert not (tmp_path / "new.py").exists()
    replay.apply(tmp_path, manifest)
    assert (tmp_path / "new.py").read_text() == "x = 1\n"
    with pytest.raises(replay.ReplayError):
        replay.apply(tmp_path, manifest)
