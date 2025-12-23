#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Backfill 'incident_id' into tickets ledgers by querying ServiceNow em_alert -> incident.
Adds support for:
- TICKETS_EXTRA_PATHS: colon-separated JSON/JSONL ledgers (e.g., data/open_tickets_cache.json:data/cockpit.json)
- TICKETS_INDEX_PATH: a JSON or JSONL file to update alongside (e.g., data/tickets_index.json)
- TICKETS_CLOSED_PATH: a JSONL closed tickets ledger (e.g., data/tickets_closed.jsonl)
Keeps original behavior:
- Query em_alert by message_key with variants (exact -> ENDSWITH -> LIKE; newest first)
- Read incident.display_value (INC number) and write `incident_id`
- Timestamped backups and dry-run

NEW:
- --watch mode (default on) to loop forever: keep processing until all entries are updated, then
  idle and wait for new entries; retries pending ones on the next cycle.
- --interval, --idle-interval for pacing
- Option A (this file): --no-backups flag and BACKUPS env to disable creating .bak files

Environment / CLI:
 SN_INSTANCE (required), SN_USER (required), SN_PASS (required)
 SN_VERIFY_SSL default 'true' (true/false/1/0)
 SN_TABLE_TIMEOUT default 10
 TICKETS_OPEN_PATH default 'tickets_open.json'
 TICKETS_EXTRA_PATHS optional, colon-separated
 TICKETS_INDEX_PATH optional
 TICKETS_CLOSED_PATH optional

CLI overrides env:
 --instance, --user, --pass, --file, --extra, --index, --closed,
 --verify-ssl, --timeout, --limit, --dry-run
 NEW: --watch/--no-watch, --interval, --idle-interval
 NEW: --backups/--no-backups (env BACKUPS=1/0)
"""
import os
import sys
import json
import time
import argparse
import datetime as dt
from typing import Tuple, Dict, Any, List
from urllib.parse import urlencode

from dotenv import load_dotenv
load_dotenv()

# -------------------- Global backup toggle (Option A) --------------------
ENABLE_BACKUPS = True  # will be finalized from env/CLI in main()

# -------------------- HTTP helpers (requests -> urllib fallback) --------------------
def _get_json(url: str, user: str, pwd: str, timeout: float, verify_ssl: bool) -> Dict[str, Any]:
    headers = {"Accept": "application/json"}
    # Try requests first
    try:
        import requests  # type: ignore
        resp = requests.get(url, headers=headers, auth=(user, pwd), timeout=timeout, verify=verify_ssl)
        resp.raise_for_status()
        return resp.json()
    except Exception:
        # urllib fallback
        import urllib.request, urllib.error, ssl
        req = urllib.request.Request(url, headers=headers, method="GET")
        ctx = None
        if not verify_ssl:
            ctx = ssl._create_unverified_context()
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
                body = r.read().decode("utf-8", "ignore")
                try:
                    return json.loads(body)
                except Exception:
                    return {"raw": body}
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "ignore")
            raise RuntimeError(f"HTTPError {e.code} for {url} :: {body[:400]}") from e

# -------------------- ServiceNow lookups --------------------
def _table_base(instance: str) -> str:
    instance = instance.strip().rstrip("/")
    if not instance.startswith("http"):
        instance = "https://" + instance
    return f"{instance}/api/now/table"

def _alert_query_variants(alarm_id: str) -> List[str]:
    """
    Your instance often embeds the external alarm ID in message_key (e.g., '<hash>_<alarmId>').
    Try exact equality, then ENDSWITH, then LIKE (newest first).
    """
    return [
        f"message_key={alarm_id}^ORDERBYDESCsys_updated_on",
        f"message_keyENDSWITH{alarm_id}^ORDERBYDESCsys_updated_on",
        f"message_keyLIKE{alarm_id}^ORDERBYDESCsys_updated_on",
    ]

def find_incident_for_alarm(
    instance: str,
    user: str,
    pwd: str,
    alarm_id: str,
    timeout: float = 10.0,
    verify_ssl: bool = True
) -> Tuple[str, str]:
    """
    Returns (incident_sys_id, incident_number) for a given alarm_id, or ("","") if none.
    """
    if not alarm_id:
        return "", ""
    base = _table_base(instance)
    for query in _alert_query_variants(alarm_id):
        params = {
            "sysparm_query": query,
            "sysparm_fields": "number,incident,message_key,sys_updated_on",
            "sysparm_display_value": "all",
            "sysparm_limit": "1",
        }
        url = f"{base}/em_alert?{urlencode(params)}"
        data = _get_json(url, user, pwd, timeout, verify_ssl) or {}
        rows = data.get("result") or []
        if not rows:
            continue
        inc = (rows[0] or {}).get("incident")
        if isinstance(inc, dict):
            inc_num = (inc.get("display_value") or "").strip()  # e.g., INC0090260
            # sys_id may be in 'value', or only present inside the 'link'
            inc_sys = (inc.get("value") or "").strip()
            if not inc_sys:
                link = inc.get("link") or ""
                if link:
                    inc_sys = link.rstrip("/").split("/")[-1]
            if inc_num:
                return inc_sys, inc_num
    return "", ""

# -------------------- File update helpers --------------------
def _backup_file(path: str) -> None:
    """Create a timestamped backup unless backups are disabled."""
    if not ENABLE_BACKUPS:
        return  # Option A: no backups requested
    ts = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup = f"{path}.bak.{ts}"
    try:
        with open(path, "rb") as src, open(backup, "wb") as dst:
            dst.write(src.read())
        print(f"[backup] {backup}")
    except Exception as e:
        print(f"[warn] backup failed for {path}: {e}")

def _update_json_object_like(obj: Dict[str, Any], alarm_id: str, incident_number: str) -> bool:
    """
    Mutates obj in-place where a nested dict has alarm_id == target; sets/updates 'incident_id'.
    Returns True if any write occurred.
    Handles structures:
    - dict keyed by arbitrary keys -> dict objects with fields
    - array of dict objects (when caller passes a list)
    """
    changed = False
    for key, val in list(obj.items()):
        if isinstance(val, dict):
            if val.get("alarm_id") == alarm_id:
                if val.get("incident_id") != incident_number:
                    val["incident_id"] = incident_number
                    changed = True
        # If a nested list lives under a key, try to update its items too
        if isinstance(val, list):
            if _update_json_array_like(val, alarm_id, incident_number):
                changed = True
    return changed

def _update_json_array_like(arr: List[Any], alarm_id: str, incident_number: str) -> bool:
    changed = False
    for i, item in enumerate(arr):
        if isinstance(item, dict):
            if item.get("alarm_id") == alarm_id:
                if item.get("incident_id") != incident_number:
                    item["incident_id"] = incident_number
                    changed = True
    return changed

def update_json_file_generic(path: str, alarm_id: str, incident_number: str) -> bool:
    """
    Update JSON file if it's:
    - dict of objects
    - array of objects
    Fallback to legacy text if not JSON.
    Returns True if a write occurred.
    """
    if not os.path.exists(path):
        return False
    try:
        raw = open(path, "r", encoding="utf-8").read()
    except Exception:
        return False
    try:
        data = json.loads(raw)
    except Exception:
        # Legacy fallback: space-delimited line format
        return update_legacy_file_with_incident(path, alarm_id, incident_number)
    changed = False
    if isinstance(data, dict):
        changed = _update_json_object_like(data, alarm_id, incident_number)
    elif isinstance(data, list):
        changed = _update_json_array_like(data, alarm_id, incident_number)
    else:
        # Unsupported JSON shape
        return False
    if changed:
        _backup_file(path)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    return changed

def update_jsonl_file(path: str, alarm_id: str, incident_number: str) -> bool:
    """
    Update JSONL: replace or append `incident_id` where an object has matching alarm_id.
    Writes atomically (temp + replace). Returns True if any line changed.
    """
    if not os.path.exists(path):
        return False
    changed = False
    lines_out: List[str] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                lines_out.append(line)
                continue
            try:
                obj = json.loads(line)
            except Exception:
                # If non-JSON line, pass-through
                lines_out.append(line)
                continue
            if isinstance(obj, dict) and obj.get("alarm_id") == alarm_id:
                if obj.get("incident_id") != incident_number:
                    obj["incident_id"] = incident_number
                    changed = True
                lines_out.append(json.dumps(obj, ensure_ascii=False))
            else:
                lines_out.append(line.rstrip("\n"))
    if changed:
        _backup_file(path)
        tmp = f"{path}.tmp"
        with open(tmp, "w", encoding="utf-8") as w:
            w.write("\n".join(lines_out) + ("\n" if lines_out else ""))
        os.replace(tmp, path)
    return changed

def update_legacy_file_with_incident(path: str, alarm_id: str, incident_number: str) -> bool:
    """
    Legacy space-delimited line format fallback:
    - Find the line that contains 'alarm_id <alarm_id>'.
    - Append or replace 'incident_id <INC#>'.
    Returns True if a write occurred.
    """
    try:
        txt = open(path, "r", encoding="utf-8").read()
    except Exception:
        return False
    import re
    lines = txt.splitlines()
    out, wrote = [], False
    pat = re.compile(rf"(\balarm_id\s+{re.escape(alarm_id)}\b)")
    for ln in lines:
        if pat.search(ln):
            if re.search(r"\bincident_id\s+\S+\b", ln):
                ln = re.sub(r"(\bincident_id\s+)\S+\b", rf"\1{incident_number}", ln)
            else:
                ln = ln.rstrip("\n") + f" incident_id {incident_number}"
            wrote = True
        out.append(ln)
    if wrote:
        _backup_file(path)
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(out) + ("\n" if out else ""))
    return wrote

def update_any_ticket_file(path: str, alarm_id: str, incident_number: str) -> bool:
    """
    Dispatch to appropriate updater based on extension/contents.
    """
    ext = os.path.splitext(path)[1].lower()
    if ext == ".jsonl":
        return update_jsonl_file(path, alarm_id, incident_number)
    # Default JSON/legacy path
    return update_json_file_generic(path, alarm_id, incident_number)

# -------------------- Backfill driver --------------------
def _load_open_ledger(path: str) -> Dict[str, Any]:
    if not os.path.exists(path):
        raise FileNotFoundError(f"file not found: {path}")
    try:
        ledger = json.load(open(path, "r", encoding="utf-8"))
    except Exception as e:
        raise ValueError(f"tickets_open is not valid JSON: {e}")
    if not isinstance(ledger, dict):
        raise ValueError("tickets_open must be a JSON object keyed by ticket id (TT-...).")
    return ledger

def _todo_list(ledger: Dict[str, Any]) -> List[Tuple[str, Dict[str, Any]]]:
    return [
        (tt, obj)
        for tt, obj in ledger.items()
        if isinstance(obj, dict) and not obj.get("incident_id") and obj.get("alarm_id")
    ]

def backfill(
    instance: str,
    user: str,
    pwd: str,
    tickets_path: str,
    extra_paths: List[str],
    index_path: str = "",
    closed_path: str = "",
    verify_ssl: bool = True,
    timeout: float = 10.0,
    limit: int = 0,
    dry_run: bool = False
) -> Tuple[int, int]:
    """
    Returns (updated_count, remaining_without_incident_after_run)
    """
    try:
        ledger = _load_open_ledger(tickets_path)
    except Exception as e:
        print(f"[error] {e}")
        sys.exit(1)

    items = list(ledger.items())
    total = len(items)
    todo = _todo_list(ledger)
    if limit > 0:
        todo = todo[:limit]
    print(f"[info] tickets: {total}, to backfill: {len(todo)}, dry_run={dry_run}")
    base = _table_base(instance)
    print(f"[info] ServiceNow: {base}")

    updated_count = 0
    for idx, (tt_id, obj) in enumerate(todo, 1):
        alarm_id = (obj.get("alarm_id") or "").strip()
        if not alarm_id:
            continue
        print(f"[{idx}/{len(todo)}] {tt_id} alarm_id={alarm_id} -> lookup em_alert...")
        try:
            inc_sys, inc_num = find_incident_for_alarm(instance, user, pwd, alarm_id, timeout=timeout, verify_ssl=verify_ssl)
        except Exception as e:
            print(f" [warn] lookup failed: {e}")
            continue
        if not inc_num:
            print(" [skip] no incident found (yet)")
            continue
        print(f" [hit] incident: {inc_num} (sys_id={inc_sys or 'n/a'})")
        if dry_run:
            print(" [dry-run] would write incident_id into:")
            print(f"  - {tickets_path}")
            for p in extra_paths:
                print(f"  - {p}")
            if index_path:
                print(f"  - {index_path}")
            if closed_path:
                print(f"  - {closed_path}")
            continue

        # Primary file (dict JSON)
        if update_json_file_generic(tickets_path, alarm_id, inc_num):
            updated_count += 1
            print(f" [write] updated {tickets_path}")
        else:
            print(f" [note] nothing written to {tickets_path} (maybe already set or shape not matched)")

        # Extra JSON/JSONL files
        for extra in extra_paths:
            if not extra:
                continue
            if not os.path.exists(extra):
                print(f" [skip] extra file not found: {extra}")
                continue
            if update_any_ticket_file(extra, alarm_id, inc_num):
                print(f" [write] updated {extra}")
            else:
                print(f" [note] nothing written to {extra}")

        # Index (optional)
        if index_path:
            if os.path.exists(index_path):
                if update_any_ticket_file(index_path, alarm_id, inc_num):
                    print(f" [write] updated {index_path}")
                else:
                    print(f" [note] nothing written to {index_path}")
            else:
                print(f" [skip] index file not found: {index_path}")

        # Closed JSONL (optional)
        if closed_path:
            if os.path.exists(closed_path):
                if update_jsonl_file(closed_path, alarm_id, inc_num):
                    print(f" [write] updated {closed_path}")
                else:
                    print(f" [note] nothing written to {closed_path}")
            else:
                print(f" [skip] closed file not found: {closed_path}")

        # Be polite to the API
        time.sleep(0.1)

    # Recompute remaining after writes
    try:
        new_ledger = _load_open_ledger(tickets_path)
        remaining = len(_todo_list(new_ledger))
    except Exception:
        remaining = 0  # If file vanished/invalid, don't block the loop
    print(f"[done] updated {updated_count} ticket(s) with incident_id; remaining without incident: {remaining}")
    return updated_count, remaining

# -------------------- CLI / Watch loop --------------------
def _as_bool(v: str, default: bool = True) -> bool:
    if v is None:
        return default
    return str(v).strip().lower() in {"1", "true", "yes", "on"}

def watch_loop(
    instance: str,
    user: str,
    password: str,
    tickets_path: str,
    extra_paths: List[str],
    index_path: str,
    closed_path: str,
    verify_ssl: bool,
    timeout: float,
    limit: int,
    dry_run: bool,
    interval: float,
    idle_interval: float,
):
    print(f"[watch] starting… interval={interval}s idle_interval={idle_interval}s (Ctrl+C to stop)")
    last_mtime = os.path.getmtime(tickets_path) if os.path.exists(tickets_path) else 0.0
    try:
        while True:
            updated, remaining = backfill(
                instance=instance,
                user=user,
                pwd=password,
                tickets_path=tickets_path,
                extra_paths=extra_paths,
                index_path=index_path,
                closed_path=closed_path,
                verify_ssl=verify_ssl,
                timeout=timeout,
                limit=limit,
                dry_run=dry_run,
            )
            if remaining == 0:
                # Idle until the open tickets file changes (likely new entries), then run again
                while True:
                    time.sleep(idle_interval)
                    try:
                        m = os.path.getmtime(tickets_path) if os.path.exists(tickets_path) else 0.0
                    except Exception:
                        m = 0.0
                    if m != last_mtime:
                        last_mtime = m
                        print("[watch] detected file change -> re-running")
                        break
            else:
                # There is still pending work (either ServiceNow not linked yet or new entries)
                time.sleep(interval)
    except KeyboardInterrupt:
        print("\n[watch] interrupted; exiting.")

def main():
    env_instance = os.getenv("SN_INSTANCE", "")
    env_user = os.getenv("SN_USER", "")
    env_pass = os.getenv("SN_PASS", "")
    env_verify = os.getenv("SN_VERIFY_SSL", "true")
    env_timeout = float(os.getenv("SN_TABLE_TIMEOUT", "10"))
    env_file = os.getenv("TICKETS_OPEN_PATH", "tickets_open.json")
    env_extra = os.getenv("TICKETS_EXTRA_PATHS", "")
    env_index = os.getenv("TICKETS_INDEX_PATH", "")
    env_closed = os.getenv("TICKETS_CLOSED_PATH", "")

    ap = argparse.ArgumentParser(description="Backfill incident_id into tickets ledgers from ServiceNow em_alert -> incident")
    ap.add_argument("--instance", default=env_instance, help="ServiceNow instance host or URL (e.g., example.service-now.com)")
    ap.add_argument("--user", default=env_user, help="ServiceNow username (or SN_USER env)")
    ap.add_argument("--pass", dest="password", default=env_pass, help="ServiceNow password (or SN_PASS env)")
    ap.add_argument("--file", default=env_file, help="Path to tickets_open.json (default from TICKETS_OPEN_PATH)")
    ap.add_argument("--extra", default=env_extra, help="Colon-separated extra ledgers to update (JSON or JSONL) (default from TICKETS_EXTRA_PATHS)")
    ap.add_argument("--index", default=env_index, help="Path to tickets_index (JSON or JSONL) (default from TICKETS_INDEX_PATH)")
    ap.add_argument("--closed", default=env_closed, help="Path to tickets_closed JSONL (default from TICKETS_CLOSED_PATH)")
    ap.add_argument("--verify-ssl", default=env_verify, help="true/false (default from SN_VERIFY_SSL)")
    ap.add_argument("--timeout", type=float, default=env_timeout, help="Table API timeout seconds (default from SN_TABLE_TIMEOUT)")
    ap.add_argument("--limit", type=int, default=0, help="Limit number of tickets to process (0 = all)")
    ap.add_argument("--dry-run", action="store_true", help="Don't write files; only show what would change")

    # Watch controls
    ap.add_argument("--watch", dest="watch", action="store_true", default=True, help="Run forever, polling and waiting for new entries (default ON)")
    ap.add_argument("--no-watch", dest="watch", action="store_false", help="Run once and exit")
    ap.add_argument("--interval", type=float, default=15.0, help="Seconds between cycles when there is pending work (default 15)")
    ap.add_argument("--idle-interval", type=float, default=5.0, help="Seconds between checks when idle & waiting for new entries (default 5)")

    # Option A: backup controls
    ap.add_argument("--backups", dest="backups", action="store_true", default=True, help="Enable file backups (default ON)")
    ap.add_argument("--no-backups", dest="backups", action="store_false", help="Disable file backups (no .bak files)")

    args = ap.parse_args()
    if not args.instance or not args.user or not args.password:
        print("[error] --instance, --user, and --pass (or SN_* env vars) are required")
        sys.exit(2)

    extra_paths = [p for p in args.extra.split(":") if p.strip()] if args.extra else []

    # Finalize backup toggle: env BACKUPS has priority if set; otherwise use CLI flag
    global ENABLE_BACKUPS
    env_backups = os.getenv("BACKUPS")
    if env_backups is not None:
        ENABLE_BACKUPS = str(env_backups).strip().lower() in {"1", "true", "yes", "on"}
    else:
        ENABLE_BACKUPS = bool(args.backups)

    if args.watch:
        watch_loop(
            instance=args.instance,
            user=args.user,
            password=args.password,
            tickets_path=args.file,
            extra_paths=extra_paths,
            index_path=args.index,
            closed_path=args.closed,
            verify_ssl=_as_bool(args.verify_ssl, True),
            timeout=args.timeout,
            limit=args.limit,
            dry_run=args.dry_run,
            interval=args.interval,
            idle_interval=args.idle_interval,
        )
    else:
        backfill(
            instance=args.instance,
            user=args.user,
            pwd=args.password,
            tickets_path=args.file,
            extra_paths=extra_paths,
            index_path=args.index,
            closed_path=args.closed,
            verify_ssl=_as_bool(args.verify_ssl, True),
            timeout=args.timeout,
            limit=args.limit,
            dry_run=args.dry_run,
        )

if __name__ == "__main__":
    main()
