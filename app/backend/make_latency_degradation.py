#!/usr/bin/env python3
"""
make_latency_degradation.py
Set one node's latency to a specific value (default 90 ms) and emit ONE PERF_NOTIFICATION
using the same logic, health evaluation, and JSON schema as ran_realtime_simulator.py.
"""

import argparse
import json
from pathlib import Path

from ran_realtime_simulator import (
    Thresholds,
    load_performance_csv,
    save_performance_csv,
    evaluate_health,
    NotificationAgent,
)

def pick_node(nodes, ne_name=None):
    if ne_name:
        for n in nodes:
            if (n.network_element or "").strip() == ne_name:
                return n
        raise SystemExit(f"Node not found: {ne_name}")
    if not nodes:
        raise SystemExit("No nodes found in performance CSV")
    return nodes[0]

def reset_to_healthy(node, th: Thresholds):
    # Mirrors the simulator's "RESET_HEALTHY" behavior so the change is a clear degradation.  [logic preserved]
    node.throughput_mbps = max(th.PERF_TP_LOW * 1.3, 200.0)
    node.latency_ms = min(th.PERF_LAT_HIGH * 0.5, 30.0)
    node.cdr_percent = min(th.PERF_CDR_HIGH * 0.4, 0.5)
    node.ho_sr_percent = max(98.0, th.PERF_HO_SR_LOW + 3.0)
    node.prb_util_percent = min(60.0, th.PERF_PRB_HIGH - 20.0)
    # Aim for ~98% RRC SR (derive attempts/success deterministically)
    attempts = max(100, node.rrc_attempts or 200)
    success = int(attempts * 0.98)
    node.rrc_attempts = attempts
    node.rrc_success = min(success, attempts)

def main():
    p = argparse.ArgumentParser(
        description="Set a node latency to a given value (default 90ms) and emit one PERF_NOTIFICATION with action=DEGRADE."
    )
    p.add_argument("--data-dir", type=Path, default=Path("data"), help="Folder with ran_network_performance.csv")
    p.add_argument("--node", help="Exact Network_Element to target (default: first row)")
    p.add_argument("--latency", type=float, default=90.0, help="Latency in ms (default: 90)")
    p.add_argument("--no-save", action="store_true", help="Do not write the performance CSV back")
    p.add_argument("--reset-healthy", action="store_true",
                   help="Pre-set KPIs to a healthy state before applying latency (ensures a clear degradation)")
    # Optional threshold overrides (defaults align with the simulator)
    p.add_argument("--tp-low", type=float, default=100.0)
    p.add_argument("--lat-high", type=float, default=80.0)
    p.add_argument("--cdr-high", type=float, default=1.5)
    p.add_argument("--ho-sr-low", type=float, default=95.0)
    p.add_argument("--prb-high", type=float, default=85.0)
    p.add_argument("--rrc-sr-low", type=float, default=90.0)
    args = p.parse_args()

    perf_csv = args.data_dir / "ran_network_performance.csv"
    nodes = load_performance_csv(perf_csv)

    th = Thresholds(
        PERF_TP_LOW=args.tp_low,
        PERF_LAT_HIGH=args.lat_high,
        PERF_CDR_HIGH=args.cdr_high,
        PERF_HO_SR_LOW=args.ho_sr_low,
        PERF_PRB_HIGH=args.prb_high,
        PERF_RRC_SR_LOW=args.rrc_sr_low,
    )

    node = pick_node(nodes, args.node)

    # Evaluate previous health
    prev, _ = evaluate_health(node, th)

    # Optionally ensure the node is healthy first (so the next step is a clear degradation).
    if args.reset_healthy:
        reset_to_healthy(node, th)
        prev, _ = evaluate_health(node, th)

    # Apply the degradation: only latency set to user-specified value (default 90 ms)
    node.latency_ms = float(args.latency)

    # Re-evaluate and emit ONE PERF_NOTIFICATION (same JSON schema as the simulator)
    curr, violations = evaluate_health(node, th)
    NotificationAgent().notify_perf_change(
        node=node,
        prev=prev,
        curr=curr,
        violations=violations,
        action="DEGRADE",
        health_change=(prev != curr),
    )

    if not args.no_save:
        save_performance_csv(perf_csv, nodes)

if __name__ == "__main__":
    main()
