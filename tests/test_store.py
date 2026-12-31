"""The learning files on disk: torn lines, unreadable files and failed writes."""

from __future__ import annotations

import gzip
import os
import time
from unittest.mock import patch

import pytest

from custom_components.cloudless_multiroom_thermostat.learning import store


def test_episodes_skip_empty_and_torn_lines(tmp_path) -> None:
    path = str(tmp_path / "records.jsonl")
    store.append_episode(path, {"n": 1})
    with open(path, "a", encoding="utf-8") as f:
        f.write("\n{not json\n")
    store.append_episode(path, {"n": 2})
    assert store.read_episodes(path) == [{"n": 1}, {"n": 2}]
    assert store.read_episodes(path, last_n=1) == [{"n": 2}]


def test_append_after_torn_line_starts_a_new_line(tmp_path) -> None:
    path = str(tmp_path / "records.jsonl")
    store.append_episode(path, {"n": 1})
    with open(path, "a", encoding="utf-8") as f:
        f.write('{"n": 2, "tor')  # a crash in the middle of a write, no newline
    store.append_episode(path, {"n": 3})
    assert store.read_episodes(path) == [{"n": 1}, {"n": 3}]


def test_samples_round_trip_and_unreadable(tmp_path, caplog) -> None:
    d = str(tmp_path)
    start = "2026-12-01T06:00:00+00:00"
    assert store.read_samples(d, start) is None
    store.write_samples(d, start, {"t": [1, 2]})
    assert store.read_samples(d, start) == {"t": [1, 2]}
    with open(store.samples_path(d, start), "wb") as f:
        f.write(b"not gzip")
    assert store.read_samples(d, start) is None
    assert "Unreadable samples file" in caplog.text


def test_a_failed_write_leaves_no_temp_file(tmp_path) -> None:
    d = str(tmp_path)
    with patch.object(store.os, "replace", side_effect=OSError("disk full")), pytest.raises(OSError, match="disk full"):
        store.write_samples(d, "2026-12-01T06:00:00+00:00", {"t": 1})
    with patch.object(store.os, "replace", side_effect=OSError("disk full")), pytest.raises(OSError, match="disk full"):
        store.write_state(str(tmp_path / "state.json"), {"a": 1})
    leftovers = [name for _root, _dirs, files in os.walk(d) for name in files if name.endswith(".tmp")]
    assert leftovers == []


def test_unreadable_state_is_moved_aside(tmp_path, caplog) -> None:
    path = str(tmp_path / "state.json")
    with open(path, "w", encoding="utf-8") as f:
        f.write("[1, 2]")
    since = time.time() - 1
    assert store.read_state(path) == {}
    assert "holds a list, not an object" in caplog.text
    assert len(store.moved_aside_since(str(tmp_path), since)) == 1
    # A stamp that isn't a time is ignored
    open(f"{path}.corrupt-garbage", "w").close()
    assert len(store.moved_aside_since(str(tmp_path), since)) == 1
    # Can't be moved aside: still starts over
    with open(path, "w", encoding="utf-8") as f:
        f.write("{broken")
    with patch.object(store.os, "replace", side_effect=OSError("read only")):
        assert store.read_state(path) == {}
    assert "(could not be moved aside)" in caplog.text


def test_remove_file_that_is_not_there(tmp_path) -> None:
    store.remove_file(str(tmp_path / "missing"))
    with gzip.open(tmp_path / "x.gz", "wt") as f:
        f.write("x")
    store.remove_file(str(tmp_path / "x.gz"))
    assert not (tmp_path / "x.gz").exists()


def test_rewrite_episodes_replaces_the_file_and_leaves_no_temp_file(tmp_path) -> None:
    path = str(tmp_path / "records.jsonl")
    store.append_episode(path, {"n": 1})
    store.rewrite_episodes(path, [{"n": 2}, {"n": 3}])
    assert store.read_episodes(path) == [{"n": 2}, {"n": 3}]
    assert os.listdir(tmp_path) == ["records.jsonl"]


def test_failed_rewrite_keeps_the_old_file(tmp_path) -> None:
    path = str(tmp_path / "records.jsonl")
    store.append_episode(path, {"n": 1})
    replace = "custom_components.cloudless_multiroom_thermostat.learning.store.os.replace"
    with patch(replace, side_effect=OSError("disk full")), pytest.raises(OSError, match="disk full"):
        store.rewrite_episodes(path, [{"n": 2}])
    assert store.read_episodes(path) == [{"n": 1}]
    assert os.listdir(tmp_path) == ["records.jsonl"]


def test_bad_lines_are_skipped_one_by_one_and_counted(tmp_path, caplog) -> None:
    path = tmp_path / "episodes.jsonl"
    good = b'{"start": "2026-12-01T06:00:00+00:00"}\n'
    path.write_bytes(good + b"\xff\xfe\n[1]\n5\n{}\n" + good)
    assert len(store.read_episodes(str(path))) == 2
    assert "Skipping 4 unreadable line(s)" in caplog.text
    caplog.clear()
    store.read_episodes(str(path))  # no new bad line, no new warning
    assert not caplog.text


def test_gas_days_need_a_date(tmp_path) -> None:
    path = tmp_path / "gas_days.jsonl"
    path.write_text('{"start": "x"}\n{"date": "2026-12-01"}\n', encoding="utf-8")
    assert store.read_episodes(str(path)) == [{"date": "2026-12-01"}]


def test_rewrite_keeps_the_lines_it_cannot_read(tmp_path) -> None:
    path = tmp_path / "curve.jsonl"
    path.write_bytes(b'{"start": "a"}\n\xff\n')
    store.rewrite_episodes(str(path), [{"start": "b"}])
    assert path.read_bytes() == b'{"start": "b"}\n\xff\n'


def test_a_read_error_leaves_the_state_file(tmp_path) -> None:
    path = tmp_path / "state.json"
    store.write_state(str(path), {"a": 1})
    with patch("builtins.open", side_effect=PermissionError("busy")), pytest.raises(OSError, match="busy"):
        store.read_state(str(path))
    assert store.read_state(str(path)) == {"a": 1}
    assert os.listdir(tmp_path) == ["state.json"]
    path.write_bytes(b"\xff")
    assert store.read_state(str(path)) == {}
    assert not path.exists()
