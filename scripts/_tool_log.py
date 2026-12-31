"""Session-scoped JSONL tool-call log for the engine's literature scripts.

What it does (plain language): records every attempted search.py and fulltext.py
call as one UTF-8 JSON line in SESSION/tool-log.jsonl, using an OS file lock and
O_APPEND so parallel Librarians cannot corrupt each other's records. Never reads
or writes any global log or other session, and raises ToolLogError on any write
problem so log failures are always visible.
"""
import datetime as dt
import json
import os
import sys
import threading
import time

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None

try:
    import msvcrt
except ImportError:  # POSIX
    msvcrt = None

SCHEMA_VERSION = 1
LOG_FILENAME = "tool-log.jsonl"
EXIT_LOG_FAILED = 4
SESSION_MARKERS = ("status.md", "brief.md", "seals.json", "decisions.md", LOG_FILENAME)

_THREAD_LOCK = threading.Lock()


class ToolLogError(Exception):
    """Raised when the session tool log cannot be validated or written."""


def utc_now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _is_within(parent_real, child_real):
    try:
        return os.path.commonpath([parent_real, child_real]) == parent_real
    except ValueError:  # different drives on Windows
        return False


def validate_session(session_path):
    """Validate an explicit --session path and return its normalized absolute path."""
    if not session_path or not str(session_path).strip():
        raise ToolLogError("session path is empty")
    norm = os.path.abspath(str(session_path))
    if not os.path.isdir(norm):
        raise ToolLogError(f"session folder does not exist or is not a directory: {session_path}")
    return norm


def infer_session_from_out(out_dir):
    """Safely infer a session folder from fulltext.py's --out path, or return None.

    Accepts only the engine's usual layouts:
      <session>/papers
      <session>/papers/<single-subdir>  (e.g. for, against, independent, mine)

    Requires <session> to exist, hold at least one RIE session marker file, and
    have no symlink along the existing --out prefix that escapes <session>.
    """
    if not out_dir or not str(out_dir).strip():
        return None
    norm = os.path.normpath(os.path.abspath(str(out_dir)))
    parent, leaf = os.path.split(norm)
    if not leaf or leaf in (".", ".."):
        return None
    if leaf == "papers":
        candidate = parent
    elif os.path.basename(parent) == "papers":
        candidate = os.path.dirname(parent)
    else:
        return None
    if not candidate or not os.path.isdir(candidate):
        return None
    if not any(os.path.isfile(os.path.join(candidate, m)) for m in SESSION_MARKERS):
        return None
    real_cand = os.path.realpath(candidate)
    # Refuse inference if papers/ or the target directory is a symlink escaping the session.
    papers_dir = os.path.join(candidate, "papers")
    for check_path in (papers_dir, norm):
        if os.path.lexists(check_path):
            if not _is_within(real_cand, os.path.realpath(check_path)):
                return None
    return candidate


def resolve_session(session_arg=None, out_dir=None):
    """Return (session_dir, source) where source is 'arg', 'inferred', or None."""
    if session_arg is not None:
        return validate_session(session_arg), "arg"
    if out_dir is not None:
        inferred = infer_session_from_out(out_dir)
        if inferred is not None:
            return inferred, "inferred"
    return None, None


def session_rel_path(session_dir, path):
    """Return POSIX-style relative path when path lies inside session_dir, else None."""
    if not session_dir or not path:
        return None
    real_sess = os.path.realpath(session_dir)
    abs_target = os.path.abspath(path)
    # Resolve the deepest existing ancestor so non-existent target files still check symlinks cleanly.
    probe = abs_target
    tail = []
    while not os.path.exists(probe):
        parent, name = os.path.split(probe)
        if parent == probe:
            break
        tail.append(name)
        probe = parent
    real_target = os.path.join(os.path.realpath(probe), *reversed(tail)) if tail else os.path.realpath(probe)
    if not _is_within(real_sess, real_target):
        return None
    rel = os.path.relpath(real_target, real_sess)
    return rel.replace(os.sep, "/")


def _write_all(fd, payload):
    view = memoryview(payload)
    written = 0
    while written < len(payload):
        n = os.write(fd, view[written:])
        if n <= 0:
            raise OSError("short write to tool log")
        written += n


def _append_posix(log_path, payload):
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(log_path, flags, 0o666)
    locked = False
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        locked = True
        _write_all(fd, payload)
        os.fsync(fd)
    finally:
        if locked:
            try:
                fcntl.flock(fd, fcntl.LOCK_UN)
            except OSError:
                pass
        os.close(fd)


def _append_windows(log_path, payload, timeout=10.0):
    lock_path = log_path + ".lock"
    lock_fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o666)
    locked = False
    deadline = time.monotonic() + timeout
    try:
        while True:
            try:
                os.lseek(lock_fd, 0, os.SEEK_SET)
                msvcrt.locking(lock_fd, msvcrt.LK_NBLCK, 1)
                locked = True
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise ToolLogError(f"timed out waiting for lock on {LOG_FILENAME}")
                time.sleep(0.02)
        fd = os.open(log_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o666)
        try:
            _write_all(fd, payload)
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        if locked:
            try:
                os.lseek(lock_fd, 0, os.SEEK_SET)
                msvcrt.locking(lock_fd, msvcrt.LK_UNLCK, 1)
            except OSError:
                pass
        os.close(lock_fd)


def append_record(session_dir, record):
    """Append one JSON object line to SESSION/tool-log.jsonl, safely under concurrency."""
    sess = validate_session(session_dir)
    if not isinstance(record, dict):
        raise ToolLogError("log record must be a JSON object")
    log_path = os.path.join(sess, LOG_FILENAME)
    if os.path.islink(log_path):
        raise ToolLogError(f"{LOG_FILENAME} must not be a symlink")
    if os.path.isdir(log_path):
        raise ToolLogError(f"{LOG_FILENAME} is a directory, not a file")
    try:
        line = json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n"
        payload = line.encode("utf-8")
    except (TypeError, ValueError) as e:
        raise ToolLogError(f"record could not be serialized as JSON: {e}") from e
    if b"\n" in payload[:-1]:
        raise ToolLogError("serialized record contained an unescaped newline")
    try:
        with _THREAD_LOCK:
            if fcntl is not None:
                _append_posix(log_path, payload)
            elif msvcrt is not None:
                _append_windows(log_path, payload)
            else:
                fd = os.open(log_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o666)
                try:
                    _write_all(fd, payload)
                    os.fsync(fd)
                finally:
                    os.close(fd)
    except ToolLogError:
        raise
    except OSError as e:
        detail = e.strerror or str(e)
        raise ToolLogError(f"could not append to {LOG_FILENAME} ({type(e).__name__}: {detail})") from e
    return log_path


def read_records(session_dir):
    """Read all JSONL records from SESSION/tool-log.jsonl (returns [] if absent)."""
    log_path = os.path.join(validate_session(session_dir), LOG_FILENAME)
    if not os.path.exists(log_path):
        return []
    out = []
    with open(log_path, encoding="utf-8") as f:
        for lineno, raw in enumerate(f, 1):
            s = raw.strip()
            if not s:
                continue
            try:
                obj = json.loads(s)
            except json.JSONDecodeError as e:
                raise ToolLogError(f"corrupt JSON on line {lineno} of {LOG_FILENAME}: {e}") from e
            if not isinstance(obj, dict):
                raise ToolLogError(f"non-object record on line {lineno} of {LOG_FILENAME}")
            out.append(obj)
    return out


def fail_log(err):
    """Print a visible log error to stderr and exit with EXIT_LOG_FAILED."""
    sys.stderr.write(f"TOOL LOG FAILED: {err}\n")
    sys.stderr.flush()
    sys.exit(EXIT_LOG_FAILED)
