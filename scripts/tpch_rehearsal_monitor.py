"""Observe the approved isolated rehearsal with an independent connection."""

from contextlib import closing
import ctypes as c
from ctypes import wintypes as w
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import subprocess
import sys
from time import monotonic, sleep

if __package__:
    from . import tpch_sf10_construction as rehearsal
else:
    import tpch_sf10_construction as rehearsal

o = rehearsal.original
POST_SECONDS = 60
INTERVAL = 5


def filesystem_bytes(path, pattern):
    try:
        if not path.exists():
            return None
        return sum(item.stat().st_size for item in path.glob(pattern) if item.is_file())
    except OSError:
        return None


def working_sets(pid):
    # Include Python descendants so the virtualenv redirector is not mistaken for the worker.
    class Entry(c.Structure):
        _fields_ = [("size", w.DWORD), ("usage", w.DWORD), ("pid", w.DWORD),
                    ("heap", c.c_size_t), ("module", w.DWORD), ("threads", w.DWORD),
                    ("parent", w.DWORD), ("priority", w.LONG), ("flags", w.DWORD),
                    ("image", w.WCHAR * 260)]

    kernel = c.windll.kernel32
    kernel.CreateToolhelp32Snapshot.restype = w.HANDLE
    snap = kernel.CreateToolhelp32Snapshot(2, 0)
    if snap in (None, c.c_void_p(-1).value):
        return None
    processes = []
    try:
        entry = Entry()
        entry.size = c.sizeof(entry)
        ok = kernel.Process32FirstW(c.c_void_p(snap), c.byref(entry))
        while ok:
            processes.append((entry.pid, entry.parent, entry.image))
            ok = kernel.Process32NextW(c.c_void_p(snap), c.byref(entry))
    finally:
        kernel.CloseHandle(c.c_void_p(snap))
    ids = {pid}
    for _ in range(3):
        ids.update(number for number, parent, _ in processes if parent in ids)
    result = []
    kernel.OpenProcess.restype = c.c_void_p
    for number, _, image in processes:
        if number not in ids and image.lower() != "mysqld.exe":
            continue
        handle = kernel.OpenProcess(0x0400 | 0x0010, False, number)
        size = None
        if handle:
            try:
                counters = rehearsal.capacity.ProcessMemory()
                counters.length = c.sizeof(counters)
                if c.windll.psapi.GetProcessMemoryInfo(c.c_void_p(handle), c.byref(counters), counters.length):
                    size = counters.working_set
            finally:
                kernel.CloseHandle(c.c_void_p(handle))
        result.append({"pid": number, "image": image, "working_set_bytes": size})
    return result


def sample(cur, datadir, tempdir, *, pid, target=rehearsal.REHEARSAL):
    result = {"utc": datetime.now(timezone.utc).isoformat(),
              "disk_free_bytes": shutil.disk_usage(rehearsal.plan.ROOT).free,
              "available_memory_bytes": rehearsal.capacity.host_memory(),
              "sampled_processes": working_sets(pid) if pid else None,
              "undo_files_bytes": filesystem_bytes(datadir, "undo_*"),
              "innodb_temp_bytes": filesystem_bytes(datadir, "ibtmp*"),
              "mysql_temp_files_bytes": filesystem_bytes(tempdir, "#sql*")}
    cur.execute("SHOW GLOBAL STATUS WHERE Variable_name IN "
                "('Innodb_os_log_written','Innodb_history_list_length','Created_tmp_disk_tables')")
    result["global_status"] = dict(cur.fetchall())
    cur.execute("SELECT TABLE_NAME,DATA_LENGTH,INDEX_LENGTH,DATA_FREE FROM information_schema.TABLES "
                "WHERE TABLE_SCHEMA=%s AND TABLE_TYPE='BASE TABLE' ORDER BY TABLE_NAME", (target,))
    result["rehearsal_allocations"] = cur.fetchall()
    cur.execute("SELECT ID,COMMAND,TIME,STATE FROM performance_schema.processlist WHERE DB=%s",
                (target,))
    result["visible_rehearsal_sessions"] = cur.fetchall()
    cur.execute("SELECT IS_FREE_LOCK(%s)", (f"{target}:m5",))
    (result["lock_free"],) = cur.fetchone()
    return result


def command(flags):
    if flags == ["--admin-confirmed-empty"]:
        operation, target = "rehearse", rehearsal.REHEARSAL
    elif flags == ["--late", "--admin-confirmed-empty"]:
        operation, target = "rehearse-late", rehearsal.LATE_REHEARSAL
    else:
        raise ValueError("Use [--late] --admin-confirmed-empty after manual provisioning and authorization.")
    rehearsal.require_operation(operation, "s1", target, "1", True)
    return target, [sys.executable, "scripts/tpch_sf10_construction.py", operation, "--scale-factor", "1",
            "--stage", "s1", "--schema", target, "--approved-live-phase", "--admin-confirmed-empty"]


def main():
    try:
        target, args = command(sys.argv[1:])
    except ValueError as error:
        raise SystemExit(str(error)) from error
    root = rehearsal.plan.ROOT
    root.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    destination = root / f"{stamp}-rehearsal-independent.jsonl"
    with closing(o.mysql.connector.connect(**o.connection_config())) as connection, \
         closing(connection.cursor(buffered=True)) as cursor, destination.open("x", encoding="utf-8", buffering=1) as log:
        connection.autocommit = True
        cursor.execute("SET SESSION information_schema_stats_expiry=0")
        cursor.execute("SELECT @@datadir,@@tmpdir")
        data, temp = map(Path, cursor.fetchone())
        first = sample(cursor, data, temp, pid=None, target=target)
        log.write(json.dumps({"phase": "before_launch", **first}, default=o.canonical) + "\n")
        print(f"Independent monitor: {destination}", flush=True)
        child = subprocess.Popen(args)
        completed = None
        while True:
            status = child.poll()
            if status is not None and completed is None:
                completed = monotonic()
            try:
                evidence = sample(cursor, data, temp, pid=child.pid, target=target)
            except (OSError, o.mysql.connector.Error) as error:
                evidence = {"utc": datetime.now(timezone.utc).isoformat(), "monitor_error": o.error_summary(error)}
            log.write(json.dumps({"phase": "active" if status is None else "post_rollback",
                                  "child_exit": status, **evidence}, default=o.canonical) + "\n")
            if completed is not None and monotonic() - completed >= POST_SECONDS:
                return status
            sleep(INTERVAL)


if __name__ == "__main__":
    raise SystemExit(main())
