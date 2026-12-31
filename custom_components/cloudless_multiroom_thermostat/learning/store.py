"""File storage for the learning features (blocking: call from an executor).

*.jsonl files are append-only: one JSON object per line, never rewritten, so
an interrupted write can at most lose the line being written. State files
are small and written atomically (temp file + rename).
"""

from __future__ import annotations

import contextlib
import glob
import gzip
import json
import logging
import os
import tempfile
import time
from collections.abc import Mapping
from typing import Any

_LOGGER = logging.getLogger(__name__)

# The field every record in a file needs; the models stop on a record without it
_RECORD_KEYS = {
    "episodes.jsonl": "start",
    "nights.jsonl": "start",
    "heatup.jsonl": "start",
    "hold.jsonl": "start",
    "curve.jsonl": "start",
    "gas_days.jsonl": "date",
}
# Unreadable lines already warned about, per file: these files are read every few minutes
_bad_lines: dict[str, int] = {}


def _ends_without_newline(path: str) -> bool:
    """True when path has content and its last byte is not a newline (a torn line)."""
    try:
        with open(path, "rb") as f:
            f.seek(0, os.SEEK_END)
            if f.tell() == 0:
                return False
            f.seek(-1, os.SEEK_END)
            return f.read(1) != b"\n"
    except FileNotFoundError:
        return False


def append_episode(path: str, episode: Mapping[str, object]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    line = json.dumps(episode, sort_keys=True) + "\n"
    if _ends_without_newline(path):
        # A crash left a half-written line: end it, so this record starts on its own line
        line = "\n" + line
    with open(path, "a", encoding="utf-8") as f:
        f.write(line)
        f.flush()
        os.fsync(f.fileno())


def _record(line: bytes, key: str | None) -> dict[str, Any] | None:
    """The record on one line, or None when it can't be used."""
    try:
        record = json.loads(line.decode("utf-8"))
    except ValueError:  # not UTF-8, not JSON, or torn by a crash
        return None
    if not isinstance(record, dict) or (key is not None and not isinstance(record.get(key), str)):
        return None
    return record


def _split_lines(path: str) -> tuple[list[dict[str, Any]], list[bytes]]:
    """The records in path, and the lines that can't be used (as they are)."""
    key = _RECORD_KEYS.get(os.path.basename(path))
    records: list[dict[str, Any]] = []
    bad: list[bytes] = []
    try:
        with open(path, "rb") as f:
            for line in f:
                if not line.strip():
                    continue
                if (record := _record(line, key)) is None:
                    bad.append(line.rstrip(b"\r\n"))
                else:
                    records.append(record)
    except FileNotFoundError:
        pass
    return records, bad


def read_episodes(path: str, last_n: int | None = None) -> list[Any]:
    """All records in path, or the last last_n. Unusable lines are skipped one by one.

    The whole file is parsed either way, so there is no saving in a cap: a
    year of warm-ups is a few thousand lines (about 700 bytes each), parsed
    in tens of milliseconds, and the progress check needs that history.
    """
    records, bad = _split_lines(path)
    if len(bad) > _bad_lines.get(path, 0):
        _LOGGER.warning("Skipping %d unreadable line(s) in %s", len(bad), path)
    _bad_lines[path] = len(bad)
    return records if last_n is None else records[-last_n:]


def rewrite_episodes(path: str, episodes: list[Any]) -> None:
    """Replace a .jsonl file with episodes, atomically (for a one-time recalculation after an update).

    Lines that can't be read are kept, after the records.
    """
    directory = os.path.dirname(path)
    os.makedirs(directory, exist_ok=True)
    _records, bad = _split_lines(path)
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=os.path.basename(path), suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            for episode in episodes:
                f.write(json.dumps(episode, sort_keys=True).encode() + b"\n")
            f.writelines(line + b"\n" for line in bad)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def samples_path(directory: str, start: str) -> str:
    """samples/<YYYY-MM>/<start>.json.gz for the episode that started at start (ISO time)."""
    name = start.replace(":", "")  # no colons: they are not allowed in Windows file names
    return os.path.join(directory, "samples", start[:7], f"{name}.json.gz")


def write_samples(directory: str, start: str, record: dict[str, Any]) -> None:
    """The minute samples of one episode, gzipped, one file per episode.

    One file each, written atomically, so a crash can only lose the episode
    being written. A file already there (a restart finishing the same
    episode twice) is replaced.
    """
    path = samples_path(directory, start)
    folder = os.path.dirname(path)
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=os.path.basename(path), suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as f:
            f.write(json.dumps(record, sort_keys=True, separators=(",", ":")).encode())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def read_samples(directory: str, start: str) -> dict[str, Any] | None:
    """What write_samples stored for the episode that started at start, or None."""
    path = samples_path(directory, start)
    if not os.path.exists(path):
        return None
    try:
        with gzip.open(path, "rt", encoding="utf-8") as f:
            samples: dict[str, Any] | None = json.load(f)
            return samples
    except OSError, ValueError, EOFError:
        _LOGGER.warning("Unreadable samples file %s", path)
        return None


def remove_file(path: str) -> None:
    """Remove a file that is no longer used, if it is there."""
    with contextlib.suppress(FileNotFoundError):
        os.remove(path)


def write_state(path: str, state: dict[str, Any]) -> None:
    directory = os.path.dirname(path)
    os.makedirs(directory, exist_ok=True)
    # Unique temp name: two writers can never share (and rename away) one file
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=os.path.basename(path), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, sort_keys=True)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def read_state(path: str) -> dict[str, Any]:
    """The state in path, or {} when it is missing or its content is wrong.

    A file with wrong content (not JSON, or not an object) is moved aside, so
    the feature starts over instead of failing on every read. A file that
    can't be read right now raises OSError and stays where it is: the caller
    must not write over it.
    """
    try:
        with open(path, encoding="utf-8") as f:
            state = json.load(f)
    except FileNotFoundError:
        return {}
    except ValueError as err:
        move_aside(path, str(err))
        return {}
    if isinstance(state, dict):
        return state
    move_aside(path, f"holds a {type(state).__name__}, not an object")
    return {}


def move_aside(path: str, reason: str) -> None:
    """Rename a state file with wrong content to <path>.corrupt-<time>, so it can be looked at."""
    aside = f"{path}.corrupt-{time.strftime('%Y%m%d-%H%M%S')}"
    try:
        os.replace(path, aside)
    except OSError:
        aside = "(could not be moved aside)"
    _LOGGER.warning("Unreadable %s (%s), starting over; old file: %s", path, reason, aside)


def moved_aside_since(directory: str, since: float) -> list[str]:
    """Names of files move_aside renamed at or after since (epoch seconds)."""
    names = []
    for path in sorted(glob.glob(os.path.join(directory, "*.corrupt-*"))):
        stamp = path.rsplit(".corrupt-", 1)[1]
        try:
            moved = time.mktime(time.strptime(stamp, "%Y%m%d-%H%M%S"))
        except ValueError:
            continue
        if moved >= int(since):  # the stamp has whole seconds
            names.append(os.path.basename(path))
    return names
