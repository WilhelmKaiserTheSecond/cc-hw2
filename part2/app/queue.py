from __future__ import annotations

import os
import tempfile
from pathlib import Path


def _lock_path(path: Path) -> Path:
    return path.with_suffix(path.suffix + ".lock")


def join(path: str | Path, name: str) -> int:
    if "\n" in name:
        raise ValueError("name must not contain a newline")
    stripped = name.strip()
    if not stripped or len(stripped) > 40:
        raise ValueError("name must be 1-40 characters after stripping")

    path = Path(path)
    lock_path = _lock_path(path)
    lock_path.touch(exist_ok=True)

    import fcntl

    with open(lock_path, "r+") as lock_file:
        fcntl.flock(lock_file, fcntl.LOCK_EX)
        try:
            if path.exists():
                with open(path, "r", encoding="utf-8") as f:
                    lines = f.readlines()
            else:
                lines = []

            lines.append(stripped + "\n")

            dir_name = str(path.parent)
            fd, tmp_path = tempfile.mkstemp(dir=dir_name)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
                    tmp_file.writelines(lines)
                os.replace(tmp_path, path)
            except Exception:
                os.unlink(tmp_path)
                raise

            return len(lines)
        finally:
            fcntl.flock(lock_file, fcntl.LOCK_UN)


def take(path: str | Path) -> str:
    path = Path(path)
    lock_path = _lock_path(path)
    lock_path.touch(exist_ok=True)

    import fcntl

    with open(lock_path, "r+") as lock_file:
        fcntl.flock(lock_file, fcntl.LOCK_EX)
        try:
            if not path.exists():
                raise LookupError("queue file does not exist")
            with open(path, "r", encoding="utf-8") as f:
                lines = f.readlines()
            if not lines:
                raise LookupError("queue is empty")
            first = lines[0].rstrip("\n")
            rest = lines[1:]

            dir_name = str(path.parent)
            fd, tmp_path = tempfile.mkstemp(dir=dir_name)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
                    tmp_file.writelines(rest)
                os.replace(tmp_path, path)
            except Exception:
                os.unlink(tmp_path)
                raise

            return first
        finally:
            fcntl.flock(lock_file, fcntl.LOCK_UN)
