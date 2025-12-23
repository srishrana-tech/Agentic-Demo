#!/usr/bin/env python3
"""
degrade_latency.py

- Degrades ONLY Latency_ms for a healthy node in data/ran_network_performance.csv
- On actual write (not --dry-run), appends ONE alarm row to data/ran_network_alarms.csv with:
    Severity   = "Critical"
    Alarm_Type = "Latency Breached"
    Description= "Simulated alarm for latency breach"
- Matches the alarms CSV header you provided:
    Timestamp,Alarm_ID,Severity,Network_Element,Site_ID,Alarm_Type,Description,Status,IP_Address,ClearTimeStamp,TTStatus

Examples:
  python3 degrade_latency.py -i
  python3 degrade_latency.py --node eNodeB_475 --delta-ms 10
  python3 degrade_latency.py --node eNodeB_475 --new-latency 95
  python3 degrade_latency.py --node eNodeB_475 --delta-ms 5 --dry-run
"""
import argparse
import csv
import os
import random
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

# ---------------- File Paths ----------------
PERF_CSV_PATH = Path("data/ran_network_performance.csv")
ALARM_CSV_PATH = Path("data/ran_network_alarms.csv")

# ---------------- KPI Thresholds ----------------
PERF_TP_LOW = 100.0     # Mbps
PERF_LAT_HIGH = 80.0    # ms
PERF_CDR_HIGH = 1.5     # %
PERF_HO_SR_LOW = 95.0   # %
PERF_PRB_HIGH = 85.0    # %
PERF_RRC_SR_LOW = 90.0  # %

# ---------------- Alarms CSV Schema (exact order you shared) ----------------
ALARM_FIELDS = [
    "Timestamp",
    "Alarm_ID",
    "Severity",
    "Network_Element",
    "Site_ID",
    "Alarm_Type",
    "Description",
    "Status",
    "IP_Address",
    "ClearTimeStamp",
    "TTStatus",
]


# ---------------- Utility: Printing thresholds ----------------
def print_thresholds() -> None:
    print("\n--- KPI Thresholds ---")
    print(f"PERF_TP_LOW     = {PERF_TP_LOW} Mbps")
    print(f"PERF_LAT_HIGH   = {PERF_LAT_HIGH} ms")
    print(f"PERF_CDR_HIGH   = {PERF_CDR_HIGH} %")
    print(f"PERF_HO_SR_LOW  = {PERF_HO_SR_LOW} %")
    print(f"PERF_PRB_HIGH   = {PERF_PRB_HIGH} %")
    print(f"PERF_RRC_SR_LOW = {PERF_RRC_SR_LOW} %\n")


# ---------------- Performance CSV helpers ----------------
def load_perf_rows_with_header(path: Path) -> Tuple[List[Dict], List[str]]:
    if not path.exists():
        raise SystemExit(f"Performance CSV not found: {path}")
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fieldnames = reader.fieldnames or (list(rows[0].keys()) if rows else [])
    return rows, fieldnames


def save_perf_rows(path: Path, rows: List[Dict], fieldnames: List[str]) -> None:
    if not rows:
        return
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


# ---------------- KPI calculations ----------------
def rrc_success_rate(row: Dict) -> float:
    try:
        attempts = float(row.get("RRC_Connection_Attempts", 0) or 0)
        success = float(row.get("Successful_RRC_Connections", 0) or 0)
        return (success / attempts * 100.0) if attempts > 0 else 0.0
    except Exception:
        return 0.0


def is_healthy(row: Dict) -> bool:
    try:
        tp = float(row.get("Throughput_Mbps", 0) or 0)
        lat = float(row.get("Latency_ms", 99999) or 99999)
        cdr = float(row.get("Call_Drop_Rate_%", 100) or 100)
        ho_sr = float(row.get("Handover_Success_Rate_%", 0) or 0)
        prb = float(row.get("PRB_Utilization_%", 100) or 100)
        rrc_sr = rrc_success_rate(row)
        return (
            tp >= PERF_TP_LOW
            and lat < PERF_LAT_HIGH
            and cdr <= PERF_CDR_HIGH
            and ho_sr >= PERF_HO_SR_LOW
            and prb <= PERF_PRB_HIGH
            and rrc_sr >= PERF_RRC_SR_LOW
        )
    except Exception:
        return False


def list_healthy_nodes(rows: List[Dict]) -> List[Dict]:
    return [r for r in rows if is_healthy(r)]


# ---------------- Interactive selection ----------------
def pick_healthy_node_interactive(healthy_rows: List[Dict]) -> Dict:
    print("Healthy nodes:")
    for i, r in enumerate(healthy_rows, start=1):
        print(
            f" {i}. {r.get('Network_Element')} ({r.get('Site_ID')}) "
            f"TP={r.get('Throughput_Mbps')} Mbps, Lat={r.get('Latency_ms')} ms, "
            f"CDR={r.get('Call_Drop_Rate_%')} %, HO_SR={r.get('Handover_Success_Rate_%')} %, "
            f"PRB={r.get('PRB_Utilization_%')} %, RRC_SR={rrc_success_rate(r):.2f} %"
        )
    while True:
        sel = input("Choose a node number: ").strip()
        if sel.isdigit() and 1 <= int(sel) <= len(healthy_rows):
            return healthy_rows[int(sel) - 1]
        print("Invalid choice. Try again.")


# ---------------- Latency computation ----------------
def compute_new_latency(current_latency: float, delta_ms: float, explicit_new: float = None) -> float:
    """
    If explicit_new provided -> must be > PERF_LAT_HIGH.
    Else -> add enough delta to exceed threshold by at least 0.1 ms,
            and also at least the user-given delta_ms.
    """
    if explicit_new is not None:
        if explicit_new <= PERF_LAT_HIGH:
            raise SystemExit(f"--new-latency must be > {PERF_LAT_HIGH} ms (got {explicit_new}).")
        return float(explicit_new)

    min_needed = (PERF_LAT_HIGH - current_latency) + 0.1  # cross threshold by 0.1 ms
    if min_needed < 0.1:  # already near/above threshold; still ensure we go above by 0.1
        min_needed = 0.1
    applied_delta = max(delta_ms, min_needed)
    return round(current_latency + applied_delta, 2)


# ---------------- Alarm helpers ----------------
def random_ip() -> str:
    return ".".join(str(random.randint(1, 254)) for _ in range(4))


def ensure_trailing_newline(path: Path) -> None:
    """
    If the existing file's last byte isn't a newline, append one so the next row
    doesn't get glued to the previous line.
    """
    if not path.exists():
        return
    try:
        with open(path, "rb+") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            if size == 0:
                return
            f.seek(-1, os.SEEK_END)
            last = f.read(1)
            if last not in (b"\n", b"\r"):
                f.write(b"\n")
    except Exception:
        # Fallback: best effort in text mode
        with open(path, "a", newline="") as f:
            f.write("\n")


def next_alarm_id(alarm_csv: Path) -> str:
    """
    Returns next ID by scanning numeric tails.
    Preserves the prefix of the highest numeric Alarm_ID if found (e.g., A10000 -> A10001).
    Defaults to 'A10000' series if none found.
    """
    prefix = "A"
    max_num = 9999
    if alarm_csv.exists():
        try:
            with open(alarm_csv, newline="") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    aid = (row.get("Alarm_ID") or "").strip()
                    m = re.fullmatch(r"([A-Za-z]*)(\d+)", aid)
                    if m:
                        p, n = m.group(1), int(m.group(2))
                        if n > max_num:
                            max_num = n
                            prefix = p if p != "" else prefix
        except Exception:
            pass
    return f"{prefix}{max_num + 1}"


def append_alarm(
    alarm_csv: Path,
    ne: str,
    site: str,
    ip_addr: str = None,
    alarm_type: str = "Latency Breached",
    description: str = "Simulated alarm for latency breach",
) -> str:
    """
    Appends ONE Critical 'Latency Breached' alarm in the exact column order provided.
    Ensures the previous line ends with a newline before appending.
    """
    # Prepare values
    alarm_id = next_alarm_id(alarm_csv)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    severity = "Critical"
    status = "Active"
    ip_val = ip_addr or random_ip()

    # Ensure folder
    alarm_csv.parent.mkdir(parents=True, exist_ok=True)

    # Determine if we need to write header
    need_header = (not alarm_csv.exists()) or (alarm_csv.exists() and alarm_csv.stat().st_size == 0)

    # If appending to an existing non-empty file, make sure it ends with newline
    if alarm_csv.exists() and not need_header:
        ensure_trailing_newline(alarm_csv)

    with open(alarm_csv, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=ALARM_FIELDS, lineterminator="\n")
        if need_header:
            writer.writeheader()
        writer.writerow(
            {
                "Timestamp": now_str,
                "Alarm_ID": alarm_id,
                "Severity": severity,
                "Network_Element": ne,
                "Site_ID": site,
                "Alarm_Type": alarm_type,
                "Description": description,
                "Status": status,
                "IP_Address": ip_val,
                "ClearTimeStamp": "",  # left empty for new Critical alarm
                "TTStatus": "",        # left empty unless you want a default
            }
        )
    return alarm_id


# ---------------- Main ----------------
def main():
    ap = argparse.ArgumentParser(
        description="Degrade Latency_ms for a healthy node and append a Critical 'Latency Breached' alarm."
    )
    ap.add_argument("--node", help="Network_Element (must be healthy to proceed)")
    ap.add_argument("--new-latency", type=float, help=f"Explicit Latency_ms to set (must be > {PERF_LAT_HIGH})")
    ap.add_argument(
        "--delta-ms",
        type=float,
        default=5.0,
        help="If --new-latency not provided, increase by at least this amount (default: 5 ms)",
    )
    ap.add_argument("--interactive", "-i", action="store_true", help="Pick a healthy node interactively")
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would change (no CSV write, no alarm).",
    )
    args = ap.parse_args()

    print_thresholds()
    rows, fieldnames = load_perf_rows_with_header(PERF_CSV_PATH)
    healthy = list_healthy_nodes(rows)
    if not healthy:
        raise SystemExit("No healthy nodes found (all nodes already violate one or more thresholds).")

    # Choose target node
    if args.node:
        target = next(
            (r for r in healthy if (r.get("Network_Element") or "").strip() == args.node),
            None,
        )
        if not target:
            raise SystemExit(
                f"Node '{args.node}' is either not present or not healthy. Use -i to pick from the healthy list."
            )
    elif args.interactive:
        target = pick_healthy_node_interactive(healthy)
    else:
        target = healthy[0]  # default to first healthy node

    ne = target.get("Network_Element")
    site = target.get("Site_ID")
    current_lat = float(target.get("Latency_ms", 0) or 0)
    new_latency = compute_new_latency(current_lat, args.delta_ms, args.new_latency)

    # Update ONLY Latency_ms for the chosen row
    target["Latency_ms"] = f"{new_latency:.2f}"

    if args.dry_run:
        print(f"[Dry-run] Would update {ne} ({site}) Latency_ms: {current_lat:.2f} -> {new_latency:.2f} ms")
        print("[Dry-run] No alarm will be raised.")
        return

    # Persist changes back to performance CSV
    for i, r in enumerate(rows):
        if r.get("Network_Element") == ne and r.get("Site_ID") == site:
            rows[i] = target
            break
    save_perf_rows(PERF_CSV_PATH, rows, fieldnames)
    print(f"Updated {ne} ({site}) Latency_ms: {current_lat:.2f} -> {new_latency:.2f} ms in {PERF_CSV_PATH}")

    # Raise a Critical 'Latency Breached' alarm now that the degradation is persisted
    ip_addr = target.get("IP_Address") if "IP_Address" in target else None
    alarm_id = append_alarm(
        ALARM_CSV_PATH,
        ne=ne,
        site=site,
        ip_addr=ip_addr,
        alarm_type="Latency Breached",
        description="Simulated alarm for latency breach",
    )
    print(f"Raised Critical alarm {alarm_id} for {ne} ({site}) - 'Latency Breached' appended to {ALARM_CSV_PATH}")


if __name__ == "__main__":
    main()