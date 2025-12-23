# background_orchestrator.py
# -*- coding: utf-8 -*-
"""
Background Orchestrator:
- Watches alarms CSV for changes.
- Detects NEW 'Active' alarm groups (CorrelationID-first).
- For new Critical (configurable), asks tt_agent to create/reuse tickets.
- Performs lightweight Inventory & Customer impact checks.
- Emits structured JSONL events for observability.
Prereqs: alarm_loader.py, tt_agent.py
"""
import os
import json
import time
import uuid
import math
import logging
import sys
from typing import Dict, Any, List, Optional, Set, Tuple
import pandas as pd
import datetime as dt
from dotenv import load_dotenv

load_dotenv()

# --- Config (env-driven) ------------------------------------------------------
ALARMS_CSV_PATH = os.getenv("ALARMS_CSV_PATH", "data/ran_network_alarms.csv")
INVENTORY_CSV_PATH = os.getenv("INVENTORY_CSV_PATH", "data/ran_network_inventory.csv")
CUSTOMERS_CSV_PATH = os.getenv("CUSTOMERS_CSV_PATH", "data/mobile_customers_usa_by_region.csv")
PERF_CSV_PATH = os.getenv("PERF_CSV_PATH", "data/ran_network_performance.csv")

BG_ORCH_LOG_UNCHANGED = os.getenv("BG_ORCH_LOG_UNCHANGED", "false").strip().lower() in {"1", "true", "yes", "on"}
POLL_INTERVAL_SEC = float(os.getenv("BG_ORCH_POLL_SEC", "5"))

# critical | major_plus | any
CREATE_TT_FOR_SEVERITY = os.getenv("BG_ORCH_TT_SEVERITY", "critical").strip().lower()

# State & logs
STATE_FILE = os.getenv("BG_ORCH_STATE", "logs/bg_state.json")
EVENTS_LOG = os.getenv("BG_ORCH_EVENTS_LOG", "logs/bg_orch_events.jsonl")

# Avoid LLM usage anywhere in this headless daemon
os.environ.setdefault("USE_LLM_SUMMARY", "false")

# --- Logging ------------------------------------------------------------------
LOG_LEVEL = os.getenv("BG_ORCH_LOG_LEVEL", "INFO").upper()
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s [%(levelname)s] [bg-orch] %(message)s"
)

# --- Imports from project modules ---------------------------------------------
# CSV normalization & status parsing
from tools.alarm_loader import load_alarms_csv  # harmonizes schema & status

# Ticket creation and deduplication stores (correlation-aware)

from tt_agent import create_ticket_external, close_ticket_external_by_key, patch_ticket_related


from agents_core import (
    FaultAgent, ImpactHelper, NotificationAgent,
    load_inventory_csv, load_customers_csv, enrich_customers,
    load_performance_csv, PerformanceAgent, ProcessFlow,
    ServiceNowAlarmClient,
    ConfigurationAgent,   # <--- ADD THIS
)



# === NEW: Live Events Ingest (send lines to the FastAPI /ingest/plain) ========
# Mirrors ProcessFlow.agent/log as plain-text lines that our server parses
# into { type:"graph" | "log", data: ... } WebSocket events for the UI.
import atexit
import threading
import queue as _q
from datetime import datetime, timezone

# ---- Configuration (tweak via env) -------------------------------------------
EVENTS_ENABLED = os.getenv("EVENTS_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}
EVENTS_INGEST_URL = os.getenv("EVENTS_INGEST_URL", os.getenv("EVENTS_API_URL", "http://localhost:9200/ingest/plain"))
EVENTS_BATCH_SIZE = int(os.getenv("EVENTS_BATCH_SIZE", "50"))
EVENTS_FLUSH_MS = int(os.getenv("EVENTS_FLUSH_MS", "300"))  # flush at most every 300ms
EVENTS_QUEUE_MAX = int(os.getenv("EVENTS_QUEUE_MAX", "10000"))
EVENTS_AUTH_TOKEN = os.getenv("EVENTS_AUTH_TOKEN", "")
# Option flags: choose what to emit
EVENTS_EMIT_AGENT = os.getenv("EVENTS_EMIT_AGENT", "true").strip().lower() in {"1", "true", "yes", "on"}
EVENTS_EMIT_STEP = os.getenv("EVENTS_EMIT_STEP", "true").strip().lower() in {"1", "true", "yes", "on"}

# --- ADD after other env/config constants -----------------------------------
CONFIG_QUEUE_PATH = os.getenv("CONFIG_QUEUE_PATH", "logs/config_queue.jsonl")
CONFIG_RESULTS_LOG = os.getenv("CONFIG_RESULTS_LOG", "logs/config_results.jsonl")
CFG_APPLY_TO_PERF_CSV = os.getenv("CFG_APPLY_TO_PERF_CSV", "false").strip().lower() in {"1","true","yes","on"}
# ----------------------------------------------------------------------------


# ---- HTTP post (requests if available; fallback to urllib) -------------------
try:
    import requests as _requests
    _USE_REQUESTS = True
except Exception:
    import urllib.request as _urllib_request
    _USE_REQUESTS = False


def _http_post_text(url: str, text: str, token: str = "") -> None:
    if _USE_REQUESTS:
        headers = {"Content-Type": "text/plain; charset=utf-8"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        try:
            _requests.post(url, data=text.encode("utf-8"), headers=headers, timeout=3)
        except Exception:
            # swallow to keep daemon healthy
            pass
    else:
        headers = {"Content-Type": "text/plain; charset=utf-8"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        data = text.encode("utf-8")
        req = _urllib_request.Request(url, data=data, headers=headers, method="POST")
        try:
            with _urllib_request.urlopen(req, timeout=3) as _:
                pass
        except Exception:
            pass


class _EventEmitter:
    def __init__(self, url: str, token: str, qmax: int, batch: int, flush_ms: int):
        self.url = url
        self.token = token
        self.q = _q.Queue(maxsize=qmax)
        self.batch = max(1, batch)
        self.flush_ms = max(50, flush_ms)
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._run, name="events-ingest", daemon=True)
        self.thread.start()

    def send(self, line: str) -> None:
        try:
            self.q.put_nowait(line)
        except _q.Full:
            # Drop new line to protect the daemon if downstream is slow.
            pass
    def _run(self):
        buf: list[str] = []
        last_flush = time.time()
        while not self.stop.is_set():
            timeout = max(0.01, self.flush_ms / 1000.0)
            try:
                item = self.q.get(timeout=timeout)
                buf.append(item)
            except _q.Empty:
                pass

            # Flush when batch size reached or flush interval elapsed
            now = time.time()
            if buf and (len(buf) >= self.batch or (now - last_flush) * 1000.0 >= self.flush_ms):
                try:
                    _http_post_text(self.url, "\n".join(buf), self.token)
                except Exception:
                    pass
                buf.clear()
                last_flush = now

        # Final drain
        if buf:
            try:
                _http_post_text(self.url, "\n".join(buf), self.token)
            except Exception:
                pass

    def close(self):
        self.stop.set()
        try:
            self.thread.join(timeout=1.0)
        except Exception:
            pass


_emitter: Optional[_EventEmitter] = None


def _utc_iso() -> str:
    # e.g., "2025-09-18T17:25:07.125211+00:00"
    return datetime.now(timezone.utc).isoformat()


def _key_json_from_kwargs(kwargs: dict) -> str:
    # Expect kwargs like key=["perf","eNodeB_280"] (string or list)
    val = kwargs.get("key")
    if isinstance(val, (list, tuple)):
        try:
            return json.dumps(list(val), ensure_ascii=False)
        except Exception:
            return "[]"
    if isinstance(val, str):
        s = val.strip()
        if s.startswith("[") and s.endswith("]"):
            return s
        try:
            parsed = json.loads(val)
            if isinstance(parsed, list):
                return json.dumps(parsed, ensure_ascii=False)
        except Exception:
            pass
        return json.dumps([val], ensure_ascii=False)
    return "[]"


def _node_from_kwargs(kwargs: dict) -> str:
    # Prefer explicit 'node'; fall back to 'site_id' or empty
    node = kwargs.get("node") or kwargs.get("site_id") or ""
    return str(node)


def _install_ingest_hooks() -> None:
    global _emitter
    if not EVENTS_ENABLED:
        logging.info("[bg-orch] Live events ingest disabled (EVENTS_ENABLED=false)")
        return
    try:
        # start emitter...
        _emitter = _EventEmitter(
            url=EVENTS_INGEST_URL,
            token=EVENTS_AUTH_TOKEN,
            qmax=EVENTS_QUEUE_MAX,
            batch=EVENTS_BATCH_SIZE,
            flush_ms=EVENTS_FLUSH_MS,
        )
        atexit.register(lambda: (_emitter and _emitter.close()))
    except Exception:
        logging.exception("[bg-orch] Failed to start events emitter")
        _emitter = None

    # Monkey-patch ProcessFlow.agent and ProcessFlow.log
    try:
        _orig_agent = ProcessFlow.agent
        _orig_log = ProcessFlow.log

        def _patched_agent(agent_name: str, action: str, **kwargs):
            # Only emit if enabled
            if _emitter is not None and EVENTS_EMIT_AGENT:
                ts = _utc_iso()
                key_json = _key_json_from_kwargs(kwargs)
                node = _node_from_kwargs(kwargs)
                line = f"{ts} AGENT={agent_name} ACTION={action} key={key_json} node={node}"
                _emitter.send(line)
            # Always call the original for internal behavior
            return _orig_agent(agent_name, action, **kwargs)

        def _patched_log(step: int, message: str, **kwargs):
            # Only emit if enabled
            if _emitter is not None and EVENTS_EMIT_STEP:
                ts = _utc_iso()
                key_json = _key_json_from_kwargs(kwargs)
                node = _node_from_kwargs(kwargs)
                try:
                    s = int(step)
                except Exception:
                    s = step
                line = f"{ts} Log {s} - {message} key={key_json} node={node}"
                _emitter.send(line)
            return _orig_log(step, message, **kwargs)

        ProcessFlow.agent = _patched_agent
        ProcessFlow.log = _patched_log
        logging.info("[bg-orch] Live events ingest -> %s (batch=%d, flush=%dms)",
                     EVENTS_INGEST_URL, EVENTS_BATCH_SIZE, EVENTS_FLUSH_MS)
    except Exception:
        logging.exception("[bg-orch] Failed to install ProcessFlow hooks")


# Install hooks immediately after ProcessFlow is imported
_install_ingest_hooks()

# ================================================================================
##HELPER##
import hashlib


def _file_sha256(path: str) -> str:
    """Fast, stable fingerprint of a file's content. Empty string if path missing/error."""
    try:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return ""


# Simple in-memory caches to avoid reloading on every mtime tick
_INV_CACHE = None
_CUST_CACHE_ENRICHED = None


def _get_inventory() -> Optional[pd.DataFrame]:
    global _INV_CACHE
    if _INV_CACHE is None:
        _INV_CACHE = load_inventory_csv(INVENTORY_CSV_PATH)
    return _INV_CACHE


def _get_customers_enriched() -> Optional[pd.DataFrame]:
    global _CUST_CACHE_ENRICHED
    if _CUST_CACHE_ENRICHED is None:
        raw = load_customers_csv(CUSTOMERS_CSV_PATH)
        _CUST_CACHE_ENRICHED = enrich_customers(raw)
        # NEW: explicit CustomerAgent logs for visibility
        ProcessFlow.agent(
            "CustomerAgent", "load_and_enrich",
            path=CUSTOMERS_CSV_PATH,
            rows=0 if _CUST_CACHE_ENRICHED is None else len(_CUST_CACHE_ENRICHED)
        )
        ProcessFlow.log(
            0, "Customers loaded & enriched",
            path=CUSTOMERS_CSV_PATH,
            total=0 if _CUST_CACHE_ENRICHED is None else len(_CUST_CACHE_ENRICHED)
        )
    return _CUST_CACHE_ENRICHED


SEV_RANK = {"critical": 3, "major": 2, "minor": 1, "warning": 0}
SEV_RANK_PERF = {"critical": 3, "major": 2, "minor": 1, "ok": 0}
PERF_IMPROVEMENT_DELTA = int(os.getenv("PERF_IMPROVEMENT_DELTA", "2"))  # score drop to call out improvement


def _sev_rank_value(s: str) -> int:
    return SEV_RANK.get((s or "").strip().lower(), -1)


def _safe_dir(path: str) -> str:
    d = os.path.dirname(path) or "."
    os.makedirs(d, exist_ok=True)
    return d


def _load_state() -> Dict[str, Any]:
    """
    State schema:
    {
      "groups": { ... },  # alarm groups
      "perf":   { ... },  # performance degradations (per key)
      "perf_meta": {      # performance-global metadata
        "csv_mtime": <float>,   # last processed mod-time
        "csv_hash": "<hex>"     # sha256 of last processed file content
      }
    }
    """
    try:
        if os.path.exists(STATE_FILE):
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                obj = json.load(f)
            obj.setdefault("groups", {})
            obj.setdefault("perf", {})
            pm = obj.setdefault("perf_meta", {})
            pm.setdefault("csv_mtime", 0.0)
            pm.setdefault("csv_hash", "")
            obj["perf_meta"] = pm
            obj.setdefault("config", {"processed_ids": []})
            return obj

        # Back-compat import of old seen-keys file, if any
        old_path = os.getenv("BG_ORCH_STATE_OLD", "logs/bg_seen_active_keys.json")
        if os.path.exists(old_path):
            with open(old_path, "r", encoding="utf-8") as f:
                old = json.load(f)
            seen = old.get("seen_keys") or []
            return {
                "groups": {k: {"sig": (), "severity": "", "last_seen": ""} for k in seen},
                "perf": {},
                "perf_meta": {"csv_mtime": 0.0, "csv_hash": ""},
            }      
        return {
            "groups": {},
            "perf": {},
            "perf_meta": {"csv_mtime": 0.0, "csv_hash": ""},
            "config": {"processed_ids": []},      # <<< ADD THIS
        }

    except Exception: 
        return {
            "groups": {},
            "perf": {},
            "perf_meta": {"csv_mtime": 0.0, "csv_hash": ""},
            "config": {"processed_ids": []},      # <<< ADD THIS
        }



def _save_state(obj: Dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(STATE_FILE) or ".", exist_ok=True)
    tmp = STATE_FILE + f".tmp-{uuid.uuid4().hex}.json"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False, default=str)
    os.replace(tmp, STATE_FILE)


def _emit_event(ev: Dict[str, Any]) -> None:
    try:
        _safe_dir(EVENTS_LOG)
        payload = {**ev}
        payload.setdefault("source", "bg-orchestrator")
        payload["ts"] = dt.datetime.now(dt.timezone.utc).isoformat()
        with open(EVENTS_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False, default=str) + "\n")
    except Exception:
        logging.exception("[bg-orch] Failed to write event")


def _key_for_row(row: Dict[str, Any]) -> str:
    """Correlation-first unique key; else per alarm"""
    corr = (row.get("CorrelationID") or "").strip()
    if corr:
        return json.dumps(["corr", corr], ensure_ascii=False, separators=(",", ":"))
    node = (row.get("NodeID") or "").strip()
    aid = (row.get("AlarmID") or "").strip()
    atype = (row.get("AlarmType") or "").strip()
    return json.dumps([node, aid, atype], ensure_ascii=False, separators=(",", ":"))


def _group_active_alarms(df: Optional[pd.DataFrame]) -> Dict[str, Dict[str, Any]]:
    """
    Return map key->payload for ACTIVE alarm groups.
    Payload includes: node, alarm_id, alarm_type, severity, description, correlation_id, ip_address, rows.
    """
    out: Dict[str, Dict[str, Any]] = {}
    if df is None or df.empty or "AlarmStatus" not in df.columns:
        return out
    dd = df[df["AlarmStatus"].astype(str).str.strip().str.lower() == "active"].copy()
    if dd.empty:
        return out

    # A parsed time column for tie-break
    parsed = None
    for c in ("CreateTime", "Timestamp", "EventTime"):
        if c in dd.columns:
            parsed = pd.to_datetime(dd[c], errors="coerce", utc=True)
            dd["_t"] = parsed
            break

    # Split by correlation id presence
    dd["__corr"] = dd.get("CorrelationID", "").astype(str).str.strip()
    has_corr = dd[dd["__corr"].str.len() > 0]
    no_corr = dd[dd["__corr"].str.len() == 0]

    # 1) With correlation id
    if not has_corr.empty:
        g = has_corr.groupby("__corr", dropna=False)
        for corr_id, grp in g:
            grp = grp.copy()
            grp["_rank"] = grp["Severity"].map(lambda s: _sev_rank_value(s))
            grp.sort_values(by=["_rank", "_t"], ascending=[False, False], inplace=True, na_position="last")
            primary = grp.iloc[0].to_dict()
            key = json.dumps(["corr", corr_id], ensure_ascii=False, separators=(",", ":"))
            out[key] = {
                "node": (primary.get("NodeID") or "").strip(),
                "alarm_id": (primary.get("AlarmID") or "").strip(),
                "alarm_type": (primary.get("AlarmType") or "").strip(),
                "severity": (primary.get("Severity") or "").strip(),
                "description": (primary.get("AlarmDescription") or "").strip(),
                "correlation_id": corr_id,
                "ip_address": (primary.get("IPAddress") or primary.get("IP_Address") or "").strip(),
                "rows": [r._asdict() if hasattr(r, "_asdict") else {**r} for _, r in grp.iterrows()],
            }

    # 2) Without correlation id -> per-alarm uniqueness
    if not no_corr.empty:
        seen: Set[str] = set()
        for _, r in no_corr.iterrows():
            row = r.to_dict()
            node = (row.get("NodeID") or "").strip()
            aid = (row.get("AlarmID") or "").strip()
            atype = (row.get("AlarmType") or "").strip()
            key = json.dumps([node, aid, atype], ensure_ascii=False, separators=(",", ":"))
            if key in seen:
                continue
            out[key] = {
                "node": node,
                "alarm_id": aid,
                "alarm_type": atype,
                "severity": (row.get("Severity") or "").strip(),
                "description": (row.get("AlarmDescription") or "").strip(),
                "correlation_id": "",
                "ip_address": (row.get("IPAddress") or row.get("IP_Address") or "").strip(),
                "rows": [row],
            }
            seen.add(key)
    return out


def _severity_gate(sev: str) -> bool:
    s = (sev or "").strip().lower()
    if CREATE_TT_FOR_SEVERITY == "any":
        return True
    if CREATE_TT_FOR_SEVERITY == "major_plus":
        return SEV_RANK.get(s, -1) >= SEV_RANK["major"]
    return s == "critical"


# --- Lightweight inventory & customer impact ----------------------------------
def _load_inventory_df(path: str) -> Optional[pd.DataFrame]:
    try:
        df = pd.read_csv(path)
        # Canonicalize like in alarm_loader (subset for inventory).
        df.columns = [str(c).strip().lower().replace("-", "_").replace("%", "percent").replace(" ", "_") for c in df.columns]
        rename = {
            "nodename": "node",
            "sitestatus": "site_status",
            "equipmenttype": "equipment_type",
            "equipmentstatus": "equipment_status",
            "region": "region",
            "ipaddress": "ip_address",
            "hostname": "hostname",
            "siteid": "site_id",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
        if "node" not in df.columns:
            raise ValueError("Inventory CSV missing Nodename->node column")
        return df
    except Exception as e:
        logging.warning(f"[bg-orch] inventory load failed: {e}")
        return None


def _load_customers_df_enriched(path: str) -> Optional[pd.DataFrame]:
    """
    Reuse enrichment heuristics; minimal inline version to avoid LLM paths.
    """
    try:
        df = pd.read_csv(path)
        import re as _re
        df.columns = [_re.sub(r"[^\w]+", "_", str(c).strip()).lower() for c in df.columns]
        rename = {
            "customerid": "CustomerID",
            "region": "Region",
            "tenuremonths": "TenureMonths",
            "arpu_inr": "ARPU_INR",
            "complaintslast90days": "ComplaintsLast90Days",
            "nps": "NPS",
        }
        out = {}
        for c in df.columns:
            out[rename.get(c, c)] = df[c]
        z = pd.DataFrame(out)
        # defaults
        if "ComplaintsLast90Days" not in z.columns:
            z["ComplaintsLast90Days"] = 0
        if "NPS" not in z.columns:
            z["NPS"] = 0

        # Deterministic enrichment
        def _seed(k: str) -> int:
            return hash(k) % (2**32)

        import numpy as _np
        _np.random.seed(42)
        z["satisfaction_score"] = z["CustomerID"].astype(str).map(
            lambda cid: _np.random.RandomState(_seed(f"{cid}_s")).choice(
                range(1, 11), p=[0.05, 0.05, 0.10, 0.10, 0.15, 0.15, 0.15, 0.15, 0.05, 0.05]
            )
        )
        z["call_drop_rate"] = z["CustomerID"].astype(str).map(
            lambda cid: float(_np.random.RandomState(_seed(f"{cid}_n")).uniform(0.5, 8.0))
        )

        def _churn(row) -> float:
            prob = 0.0
            s = row.get("satisfaction_score", 7)
            if s <= 3:
                prob += 0.4
            elif s <= 5:
                prob += 0.25
            elif s <= 7:
                prob += 0.1
            c = row.get("ComplaintsLast90Days", 0)
            if c > 2:
                prob += 0.2
            elif c > 0:
                prob += 0.1
            t = row.get("TenureMonths", 0)
            if t < 6:
                prob += 0.15
            elif t < 12:
                prob += 0.1
            d = row.get("call_drop_rate", 0.0)
            if d > 5.0:
                prob += 0.15
            elif d > 3.0:
                prob += 0.1
            nps = row.get("NPS", 0)
            if nps < -20:
                prob += 0.1
            elif nps < 0:
                prob += 0.05
            return min(prob, 1.0)

        z["churn_probability"] = z.apply(_churn, axis=1)

        def _risk(p: float) -> str:
            if p >= 0.7:
                return "Critical"
            if p >= 0.5:
                return "High"
            if p >= 0.3:
                return "Medium"
            return "Low"

        z["risk_level"] = z["churn_probability"].apply(_risk)
        return z
    except Exception as e:
        logging.warning(f"[bg-orch] customers load failed: {e}")
        return None


def _inventory_impact(inv_df: Optional[pd.DataFrame], nodes: List[str]) -> Dict[str, Any]:
    if inv_df is None or not nodes:
        return {"regions": [], "issues": []}
    inv_df = inv_df.copy()
    inv_df["node_l"] = inv_df["node"].astype(str).str.strip().str.lower()
    node_set = {n.strip().lower() for n in nodes}
    sub = inv_df[inv_df["node_l"].isin(node_set)]
    issues = []
    for _, r in sub.iterrows():
        equip = str(r.get("equipment_status", "")).strip().lower()
        site = str(r.get("site_status", "")).strip().lower()
        if site and site != "active":
            issues.append(f"Site inactive: {r.get('node')} (site_status={r.get('site_status')})")
        if equip and equip not in {"operational", "active", "ok"}:
            issues.append(f"Equipment status issue: {r.get('node')} = {r.get('equipment_status')}")
    regions = sorted({str(x) for x in sub.get("region", pd.Series(dtype=str)).dropna().unique().tolist()})
    return {"regions": regions, "issues": issues}


def _customer_impact(cust_df: Optional[pd.DataFrame], regions: List[str]) -> Dict[str, Any]:
    if cust_df is None or not regions:
        return {"regions_considered": [], "high_risk_count": 0, "top_regions": []}
    sub = cust_df[cust_df["Region"].isin(regions)].copy()
    sub["is_high"] = sub["churn_probability"] >= 0.5
    high = int(sub["is_high"].sum())
    by_region = (
        sub.groupby("Region")["is_high"].sum()
        .sort_values(ascending=False)
        .head(5)
        .reset_index()
        .values.tolist()
    )
    return {"regions_considered": regions, "high_risk_count": high, "top_regions": by_region}


# --- Optional Ticket Image agent integration (non-fatal if missing) -----------
try:
    # expected signature:
    # generate_ticket_image(ticket_id, *, node, severity, regions, alarm_type, correlation_id, status) -> str (image path/URL)
    from ticketimg_agent import generate_ticket_image as _ticketimg_generate
except Exception:
    _ticketimg_generate = None


# --- Core loop helpers ---------------------------------------------------------

def _process_change(df: pd.DataFrame, state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Detect NEW/CHANGED active alarms, notify, create/patch ServiceNow alarms (POST + PATCH relatedAlarm),
    and clear SN alarms when issues resolve.

    Enhancements:
    • FaultAgent provides dynamic correlation_id (node-level when Critical exists) and related_alarms[].
    • On first POST, we include related_alarms via TMF 'relatedAlarm' array.
    • On subsequent cycles, if new related alarms appear for the same correlation_id, we PATCH SN
      and update local open tickets JSON.
    • If the group's Critical clears (has_critical flips True→False), we close the whole correlation group.
    """
    # 0) Group Active alarms (FaultAgent)
    groups_now = FaultAgent.group_active_by_correlation(df)
    state.setdefault("groups", {})
    prev: Dict[str, Dict[str, Any]] = state["groups"]

    inv_df = _get_inventory()
    cust_all = _get_customers_enriched()

    def _last_event_epoch(rows):
        vals = []
        for r in rows or []:
            for c in ("CreateTime", "Timestamp", "EventTime", "ModifiedTime"):
                v = r.get(c)
                if v:
                    vals.append(v)
        if not vals:
            return 0
        ts = pd.to_datetime(pd.Series(vals), errors="coerce", utc=True)
        return 0 if ts.isna().all() else int(ts.max().timestamp())

    for key, payload in groups_now.items():
        node = payload.get("node", "")
        sev = (payload.get("severity") or "").strip()
        at = (payload.get("alarm_type") or "").strip()
        corr = (payload.get("correlation_id") or "").strip()
        # NEW: FaultAgent extras
        has_critical = bool(payload.get("has_critical", False))
        related_alarms = payload.get("related_alarms", []) or []
        related_alarm_text = payload.get("related_alarm", "")  # pretty string, back-compat
        ip_addr = payload.get("ip_address", "")

        # -- FaultAgent: grouped this key
        ProcessFlow.agent("FaultAgent", "group_active", key=key, node=node, severity=sev,
                          alarm_type=at, correlation_id=corr, has_critical=has_critical)

        # Signature includes severity rank, row count, last event time, and count of related alarms
        new_sig = (
            SEV_RANK.get(sev.lower(), -1),
            len(payload.get("rows", [])),
            _last_event_epoch(payload.get("rows", [])),
            len(related_alarms),
        )
        old = prev.get(key) or {}
        old_sig = tuple(old.get("sig") or ())
        old_sev = (old.get("severity") or "").strip().lower()
        severity_up = SEV_RANK.get(sev.lower(), -1) > SEV_RANK.get(old_sev, -1)

        # Change detection
        changed = (old == {}) or (old_sig != new_sig) or severity_up

        # Log 1 (only when changed), or optionally "unchanged"
        if changed:
            ProcessFlow.log(1, "Alarm identified", key=key, node=node,
                            severity=sev, alarm_type=at, correlation_id=corr)
        elif BG_ORCH_LOG_UNCHANGED:
            ProcessFlow.log(1, "Alarm observed (unchanged)", key=key, node=node,
                            severity=sev, alarm_type=at, correlation_id=corr)

        # Impact mapping
        ProcessFlow.agent("Orchestrator", "impact.map_nodes_to_regions", key=key, node=node)
        regions, node_map = ImpactHelper.map_nodes_to_regions([node], inv_df)
        ProcessFlow.log(2, "Alarm correlated and customer identified",
                        key=key, node=node, regions=regions, correlation_id=corr, mapping=node_map)

        # Customer filter
        ProcessFlow.agent("CustomerAgent", "filter_by_regions", key=key, node=node, regions=regions,
                          source_rows=0 if cust_all is None else len(cust_all))
        cust_sub = ImpactHelper.customers_in_regions(cust_all, regions)
        ProcessFlow.log(3, "Customers selected for impacted regions", key=key, node=node,
                        regions=regions, selected=len(cust_sub))

        # Blast radius
        ProcessFlow.agent("Orchestrator", "impact.compute_blast_radius", key=key, node=node, regions=regions)
        blast = ImpactHelper.blast_radius(cust_sub)
        ProcessFlow.log(3, "Analyse customer churn", key=key, node=node, regions=regions,
                        blast=blast, high_risk=blast.get("high_risk", 0))

        # Severity gate
        ProcessFlow.agent("Orchestrator", "severity_gate",
                          required=os.getenv("BG_ORCH_TT_SEVERITY", "critical"),
                          current=sev, key=key, node=node)

        def _sev_gate_ok(s: str) -> bool:
            s = (s or "").strip().lower()
            if CREATE_TT_FOR_SEVERITY == "any":
                return True
            if CREATE_TT_FOR_SEVERITY == "major_plus":
                return SEV_RANK.get(s, -1) >= SEV_RANK["major"]
            return s == "critical"

        # Pre-seed existing snow id and related list from snapshot
        sn_id = (old.get("snow_id") or "").strip()
        old_related = old.get("related_alarms", []) or []
        did_post = False
        ticket_id = old.get("ticket_id", "")

        if not _sev_gate_ok(sev) and not sn_id:
            # Non-critical and no existing SN — log skip
            ProcessFlow.log(4, "Non-critical alarm observed; TT skipped", key=key, node=node,
                            severity=sev, alarm_type=at, correlation_id=corr)
        else:
            # On change → notify + ServiceNow + local ticketing
            if changed:
                # Notification
                ProcessFlow.agent("NotificationAgent", "send_incident", key=key, node=node, regions=regions)
                inc_payload = NotificationAgent.send_incident(
                    node=node, regions=regions, sev=sev,
                    alarm_type=at, blast=blast, correlation_id=corr
                )
                ProcessFlow.log(4, "Initiate notification", key=key, node=node, notification=inc_payload)

                # ---- ServiceNow TMF642: POST (dedupbed by ledger); include related_alarms on first POST
                posted_sig_prev = tuple(old.get("posted_sig") or ())
                already_posted_for_this_sig = (posted_sig_prev == new_sig)
                existing_sn_id = sn_id
                force_escalation_post = os.getenv("SN_POST_ON_ESCALATION", "true").strip().lower() in {"1", "true", "yes", "on"}
                should_try_post = (not existing_sn_id) or (force_escalation_post and severity_up)

                try:
                    if os.getenv("SN_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}:
                        if should_try_post:
                            # Throttle
                            min_gap = int(os.getenv("SN_MIN_POST_INTERVAL_SEC", "0") or "0")
                            last_post_ts = old.get("last_post_ts")
                            too_soon = False
                            if min_gap and last_post_ts:
                                try:
                                    last_dt = pd.to_datetime(last_post_ts, utc=True)
                                    too_soon = (pd.Timestamp.utcnow() - last_dt) < pd.Timedelta(seconds=min_gap)
                                except Exception:
                                    too_soon = False

                            if already_posted_for_this_sig:
                                ProcessFlow.log(4, "ServiceNow POST skipped (signature already posted)",
                                                key=key, node=node, sig=new_sig)
                                sn_id = existing_sn_id or ""
                            elif too_soon:
                                ProcessFlow.log(4, "ServiceNow POST throttled (min gap not met)",
                                                key=key, node=node, min_gap_sec=min_gap)
                                sn_id = existing_sn_id or ""
                            else:
                                # Build native + include related_alarms; mapper will add TMF relatedAlarm array
                                ProcessFlow.agent("TicketImgAgent", "post_alarm", key=key, node=node,
                                                  severity=sev, correlation_id=corr)
                                sn_native = {
                                    "correlation_id": corr or "",
                                    "node": node,
                                    "status": "OPEN",   # maps to 'Ready'
                                    "alarm_id": payload.get("alarm_id", ""),
                                    "alarm_type": at,
                                    "severity": sev,
                                    "description": payload.get("description", ""),
                                    "ip_address": ip_addr,
                                    "related_alarm": related_alarm_text,   # pretty
                                    "related_alarms": related_alarms,      # structured (new)
                                }
                                sn_resp = ServiceNowAlarmClient.post_from_native(sn_native)
                                sn_id = (sn_resp or {}).get("id", "") or existing_sn_id
                                did_post = True
                                ProcessFlow.log(4, "ServiceNow POST success",
                                                key=key, node=node, correlation_id=corr,
                                                snow_id=sn_id, href=(sn_resp or {}).get("href", ""))
                        else:
                            sn_id = existing_sn_id
                            ProcessFlow.log(4, "ServiceNow update skipped (no new POST required)",
                                            key=key, node=node, snow_id=existing_sn_id)
                    else:
                        sn_id = existing_sn_id or ""
                        ProcessFlow.log(4, "ServiceNow action skipped (SN_ENABLED=false)", key=key, node=node)
                except Exception as e:
                    sn_id = existing_sn_id or ""
                    ProcessFlow.log(4, "ServiceNow action failed", key=key, node=node,
                                    correlation_id=corr, error=str(e))

                # ---- Local ticket: create (first time), else will patch below if new relateds
                ProcessFlow.agent("tt_agent", "create_ticket", key=key, node=node, alarm_type=at,
                                  severity=sev, correlation_id=corr)
                res = create_ticket_external(
                    node=node, alarm_id=payload.get("alarm_id", ""), alarm_type=at,
                    severity=sev, create_time="", description=payload.get("description", ""),
                    correlation_id=corr, related_alarm=related_alarm_text, ip_address=ip_addr
                )
                ProcessFlow.log(5, "Create ticket and initiate self heal", key=key, node=node,
                                ticket_result=res, correlation_id=corr)

                if isinstance(res, dict):
                    # Try to capture ticket_id for snapshot (best-effort)
                    ticket_id = str(res.get("id") or res.get("ticket_id") or res.get("key") or res.get("url") or "").strip()

            # ---- PATCH path: if we now have more related alarms than before, append them in SN + local file
            # Compute diff by (alarm_id, alarm_type, severity)
            old_rel_set = {(r.get("alarm_id", ""), r.get("alarm_type", ""), r.get("severity", "")) for r in (old_related or [])}
            new_related = []
            for r in (related_alarms or []):
                tup = (r.get("alarm_id", ""), r.get("alarm_type", ""), r.get("severity", ""))
                if tup not in old_rel_set:
                    new_related.append(r)

            if new_related:
                # ServiceNow PATCH (if we have an sn_id at this point)
                if sn_id:
                    try:
                        sn_patch = ServiceNowAlarmClient.patch_related_alarms(sn_id, new_related)
                        ProcessFlow.log(5, "ServiceNow PATCH related alarms", key=key, node=node,
                                        snow_id=sn_id, related_count=len(new_related), result=sn_patch)
                    except Exception as e:
                        ProcessFlow.log(5, "ServiceNow PATCH failed", key=key, node=node,
                                        snow_id=sn_id, error=str(e))
                # Local tickets_open.json patch (back-compat string field)
                try:
                    patch_ticket_related(correlation_id=corr, related_alarms=new_related)
                    ProcessFlow.log(5, "Local ticket patched (related_alarms)", key=key, node=node,
                                    correlation_id=corr, related_count=len(new_related))
                except Exception as e:
                    ProcessFlow.log(5, "Local ticket patch failed", key=key, node=node,
                                    correlation_id=corr, error=str(e))

        # Update snapshot (persist ServiceNow tracking and new fields)
        prev[key] = {
            "sig": new_sig,
            "severity": sev.lower(),
            "last_seen": dt.datetime.now(dt.timezone.utc).isoformat(),
            "regions": regions,
            "alarm_type": at,
            "node": node,
            "correlation_id": corr,
            # ServiceNow dedupe tracking
            "snow_id": (sn_id if changed else old.get("snow_id", "")),
            "posted_sig": (new_sig if (changed and did_post) else old.get("posted_sig", ())),
            "last_post_ts": (dt.datetime.now(dt.timezone.utc).isoformat()
                             if (changed and did_post) else old.get("last_post_ts")),
            # NEW persistence
            "ticket_id": ticket_id or old.get("ticket_id", ""),
            "related_alarms": related_alarms,     # full list as of this cycle
            "has_critical": has_critical,
        }

    # (A) Keys that disappeared -> close as before
    active_keys = set(groups_now.keys())
    stale = [k for k in list(prev.keys()) if k not in active_keys]
    for k in stale:
        snapshot = prev.get(k, {})
        node = snapshot.get("node", "")
        regions = snapshot.get("regions", []) or []
        at = snapshot.get("alarm_type", "")
        corr = snapshot.get("correlation_id", "")

        # FaultAgent: interpret disappearance as 'detected clear'
        ProcessFlow.agent("FaultAgent", "detect_clear", key=k, node=node)

        # Local ticket close
        ProcessFlow.agent("tt_agent", "close_ticket", key=k, node=node, correlation_id=corr)
        try:
            res = close_ticket_external_by_key(k)
        except Exception as e:
            res = {"error": str(e)}

        # Notification resolution
        ProcessFlow.agent("NotificationAgent", "send_resolution", key=k, node=node, regions=regions)
        res_payload = NotificationAgent.send_resolution(node=node, regions=regions, alarm_type=at, correlation_id=corr)
        ProcessFlow.log(6, "Issue resolved & customer notified", key=k, node=node,
                        ticket_close_result=res, resolution_notification=res_payload)

        # ServiceNow CLEAR via POST if we have an id
        sn_id = snapshot.get("snow_id", "")
        if sn_id:
            ProcessFlow.agent("ServiceNow", "post_clear", key=k, node=node, snow_id=sn_id)
            try:
                ServiceNowAlarmClient.clear_via_post(
                    sn_id,
                    clear_system_id=os.getenv("SN_CLEAR_SYSTEM_ID", "VFUK_AI_AGENT"),
                    clear_user_id=os.getenv("SN_CLEAR_USER_ID", "vfuk_ai"),
                )
                ProcessFlow.log(6, "ServiceNow alarm cleared (POST)", key=k, node=node, snow_id=sn_id)
            except Exception as e:
                ProcessFlow.log(6, "ServiceNow clear failed (POST)", key=k, node=node, snow_id=sn_id, error=str(e))
        else:
            ProcessFlow.log(6, "No ServiceNow id to clear", key=k, node=node)

        # Remove stale key
        del prev[k]

    # (B) Critical cleared while correlation group remains -> close group anyway
    still_active = {k: v for k, v in prev.items() if k in active_keys}
    for k, snapshot in list(still_active.items()):
        # If previously had critical, but this cycle's group reports has_critical == False, close now
        if snapshot.get("has_critical", False) and not (groups_now.get(k, {}).get("has_critical", False)):
            node = snapshot.get("node", "")
            regions = snapshot.get("regions", []) or []
            at = snapshot.get("alarm_type", "")
            corr = snapshot.get("correlation_id", "")

            ProcessFlow.agent("FaultAgent", "detect_critical_clear", key=k, node=node)

            # Close local
            try:
                res = close_ticket_external_by_key(k)
            except Exception as e:
                res = {"error": str(e)}

            # Resolution notice
            ProcessFlow.agent("NotificationAgent", "send_resolution", key=k, node=node, regions=regions)
            res_payload = NotificationAgent.send_resolution(node=node, regions=regions,
                                                           alarm_type=at, correlation_id=corr)
            ProcessFlow.log(6, "Critical resolved -> closing correlated alarms", key=k, node=node,
                            ticket_close_result=res, resolution_notification=res_payload)

            # SN clear
            sn_id = snapshot.get("snow_id", "")
            if sn_id:
                ProcessFlow.agent("ServiceNow", "post_clear", key=k, node=node, snow_id=sn_id)
                try:
                    ServiceNowAlarmClient.clear_via_post(
                        sn_id,
                        clear_system_id=os.getenv("SN_CLEAR_SYSTEM_ID", "VFUK_AI_AGENT"),
                        clear_user_id=os.getenv("SN_CLEAR_USER_ID", "vfuk_ai"),
                    )
                    ProcessFlow.log(6, "ServiceNow alarm cleared (POST)", key=k, node=node, snow_id=sn_id)
                except Exception as e:
                    ProcessFlow.log(6, "ServiceNow clear failed (POST)", key=k, node=node, snow_id=sn_id, error=str(e))
            else:
                ProcessFlow.log(6, "No ServiceNow id to clear", key=k, node=node)

            # Remove snapshot
            del prev[k]

    state["groups"] = prev
    return state


def _process_performance(state: Dict[str, Any], perf_force: bool = False) -> Dict[str, Any]:
    """
    Detect performance degradations, improvements, and recovery; deduped across restarts.
    """
    state.setdefault("perf", {})
    meta = state.setdefault("perf_meta", {"csv_mtime": 0.0, "csv_hash": ""})

    # --- Current file state ---
    current_mtime = 0.0
    current_hash = ""
    try:
        if os.path.exists(PERF_CSV_PATH):
            current_mtime = float(os.path.getmtime(PERF_CSV_PATH))
            current_hash = _file_sha256(PERF_CSV_PATH)
    except Exception:
        pass
    last_mtime = float(meta.get("csv_mtime", 0.0))
    last_hash = meta.get("csv_hash", "")

    # --- Skip if nothing changed ---
    if (not perf_force) and (current_mtime <= last_mtime):
        return state
    if current_hash and (current_hash == last_hash):
        # content identical -> still update mtime to avoid repeated checks
        meta["csv_mtime"] = current_mtime
        state["perf_meta"] = meta
        return state

    # --- Load and detect ---
    dfp = load_performance_csv(PERF_CSV_PATH)
    perf_now = PerformanceAgent.detect_degradation(dfp)  # key -> payload

    prev: Dict[str, Dict[str, Any]] = state["perf"]
    inv_df = _get_inventory()
    cust_all = _get_customers_enriched()

    def _canon_reason_keys(reasons: List[str]) -> Tuple[str, ...]:
        """
        Convert 'Latency high: 92.79 ms' -> 'latency_high'
        Convert 'Call drop above target: 2.18%' -> 'call_drop_above_target'
        Ensures signature ignores numeric jitter.
        """
        keys = []
        for r in reasons or []:
            base = r.split(":", 1)[0].strip().lower().replace(" ", "_").replace("-", "_")
            if base:
                keys.append(base)
        return tuple(sorted(set(keys)))

    # ---- NEW/CHANGED/IMPROVING degradations ----
    for key, payload in perf_now.items():
        node = payload.get("node", "")
        site_id = payload.get("site_id", "")
        sev = (payload.get("severity") or "").strip().lower()
        reasons = payload.get("reasons", [])
        metrics = payload.get("metrics", {})
        score = int(payload.get("score", 0))

        ProcessFlow.agent("PerformanceAgent", "detect_degradation", key=key, node=node, site_id=site_id, severity=sev)
        ProcessFlow.log(1, "Performance degradation identified", key=key, node=node, site_id=site_id,
                        severity=sev, reasons=reasons, metrics=metrics)
        # If the degradation includes a latency reason, emit a ConfigAgent log immediately
        try:
            reasons_l = [str(r).strip().lower() for r in (reasons or [])]
            if any(("latency above target" in r) or ("latency high" in r) for r in reasons_l):
                ProcessFlow.agent(
                    "ConfigurationAgent",
                    "detect_latency_degradation",
                    node=node,
                    site_id=site_id,
                    severity=sev,
                    latency_ms=metrics.get("Latency_ms", 0.0),
                )
        except Exception:
            # non-fatal: logging should never break pipeline
            pass

        # Stable signature
        new_sig = (score, sev, _canon_reason_keys(reasons))
        old = prev.get(key) or {}
        old_sig = tuple(old.get("sig") or ())
        notified_sig = tuple(old.get("notified_sig") or ())
        old_sev = (old.get("severity") or "").strip().lower()
        try:
            old_score = int(old_sig[0]) if old_sig else 0
        except Exception:
            old_score = 0

        # Regions & customers
        ProcessFlow.agent("Orchestrator", "impact.map_nodes_to_regions", key=key, node=node)
        regions, node_map = ImpactHelper.map_nodes_to_regions([node], inv_df)
        ProcessFlow.log(2, "Performance correlated to regions", key=key, node=node, site_id=site_id,
                        regions=regions, mapping=node_map)

        ProcessFlow.agent("CustomerAgent", "filter_by_regions", key=key, node=node, regions=regions,
                          source_rows=0 if cust_all is None else len(cust_all))
        cust_sub = ImpactHelper.customers_in_regions(cust_all, regions)
        ProcessFlow.log(3, "Customers selected for performance impact", key=key, node=node,
                        regions=regions, selected=len(cust_sub))

        ProcessFlow.agent("Orchestrator", "impact.compute_blast_radius", key=key, node=node, regions=regions)
        blast = ImpactHelper.blast_radius(cust_sub)
        affected = int(blast.get("total", 0))
        ProcessFlow.log(3, "Analyse customer impact from performance", key=key, node=node, regions=regions,
                        blast=blast, affected_customers=affected)

        # Change classification
        old_rank = SEV_RANK_PERF.get(old_sev, 0)
        new_rank = SEV_RANK_PERF.get(sev, 0)
        sev_improved = new_rank < old_rank
        score_improved = (old_sig and (old_score >= score + max(1, PERF_IMPROVEMENT_DELTA)))
        changed = (old == {}) or (old_sig != new_sig)

        # Notify only if signature changed AND not already notified
        should_notify = changed and (new_sig != notified_sig)
        if should_notify:
            if sev_improved or score_improved:
                ProcessFlow.log(4, "Performance trending better", key=key, node=node,
                                old_severity=old_sev, new_severity=sev, old_score=old_score, new_score=score)
                ProcessFlow.agent("NotificationAgent", "send_performance_improvement", key=key, node=node, regions=regions)
                perf_msg = NotificationAgent.send_performance_improvement(
                    node=node, site_id=site_id, regions=regions, severity=sev,
                    old_severity=old_sev, metrics=metrics, affected_customers=affected,
                    reasons=reasons, old_score=old_score, new_score=score, correlation_id=""
                )
                ProcessFlow.log(5, "Performance improvement notification sent", key=key, node=node, notification=perf_msg)
            else:
                ProcessFlow.agent("NotificationAgent", "send_performance", key=key, node=node, regions=regions)
                perf_msg = NotificationAgent.send_performance(
                    node=node, site_id=site_id, regions=regions, severity=sev,
                    metrics=metrics, affected_customers=affected, reasons=reasons, correlation_id=""
                )
                ProcessFlow.log(5, "Performance notification sent", key=key, node=node, notification=perf_msg)
            notified_sig = new_sig  # mark as notified

        # Update snapshot
        prev[key] = {
            "sig": new_sig,
            "notified_sig": notified_sig,
            "severity": sev,
            "last_seen": dt.datetime.now(dt.timezone.utc).isoformat(),
            "regions": regions,
            "node": node,
            "site_id": site_id,
        }

    # ---- RECOVERY (no longer degraded) ----
    active_keys = set(perf_now.keys())
    stale = [k for k in list(prev.keys()) if k not in active_keys]
    for k in stale:
        snapshot = prev.get(k, {})
        node = snapshot.get("node", "")
        site_id = snapshot.get("site_id", "")
        regions = snapshot.get("regions", []) or []
        had_notified = bool(snapshot.get("notified_sig"))

        ProcessFlow.agent("PerformanceAgent", "detect_recovery", key=k, node=node, site_id=site_id)
        if had_notified:
            ProcessFlow.agent("NotificationAgent", "send_resolution", key=k, node=node, regions=regions)
            res_payload = NotificationAgent.send_resolution(node=node, regions=regions, alarm_type="performance")
            ProcessFlow.log(6, "Performance issue resolved & customers notified", key=k, node=node,
                            resolution_notification=res_payload)
        del prev[k]

    # Persist latest mtime & hash (prevents reprocess on save-only)
    meta["csv_mtime"] = current_mtime
    meta["csv_hash"] = current_hash
    state["perf_meta"] = meta
    state["perf"] = prev
    return state

def _iter_new_config_actions(queue_path: str, processed_ids: Set[str]):
    """
    Yield only new (unprocessed) config actions from the JSONL queue file.
    """
    if not os.path.exists(queue_path):
        return
    try:
        with open(queue_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except Exception:
                    continue
                aid = str(obj.get("id") or "").strip()
                if not aid or aid in processed_ids:
                    continue
                yield obj
    except Exception as e:
        logging.warning(f"[bg-orch] config queue read failed: {e}")
        return


def _process_config_queue(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Consume new config actions and apply changes (e.g., reduce_latency).
    """
    cfg = state.setdefault("config", {"processed_ids": []})
    seen: Set[str] = set(cfg.get("processed_ids") or [])

    for action in list(_iter_new_config_actions(CONFIG_QUEUE_PATH, seen) or []):
        a_type = (action.get("type") or "").lower().strip()
        node = action.get("node") or ""
        site_id = action.get("site_id") or ""
        regions = action.get("regions") or []
        cur_lat = float(action.get("current_latency_ms") or 0.0)
        tgt_lat = float(action.get("target_latency_ms") or 0.0)
        aid = str(action.get("id") or "").strip()

        # Visibility: queue consumption
        ProcessFlow.agent("ConfigurationAgent", "apply_latency_fix", node=node, site_id=site_id, config_action=a_type)

        if a_type == "reduce_latency":
            result = ConfigurationAgent.reduce_latency(
                node=node, site_id=site_id, regions=regions,
                current_latency_ms=cur_lat, target_latency_ms=tgt_lat,
                perf_csv_path=PERF_CSV_PATH if CFG_APPLY_TO_PERF_CSV else ""
            )
            # Orchestrator acknowledgement (new Log step 7)
            ProcessFlow.agent(
                "Orchestrator", "config.latency_reduced",
                node=node, site_id=site_id,
                delta_ms=max(0.0, result.get("current_latency_ms", 0.0) - result.get("new_latency_ms", 0.0))
            )
            ProcessFlow.log(7, "Applied configuration to reduce latency",
                            node=node, site_id=site_id, result=result)
        else:
            ProcessFlow.log(7, "Unknown config action (skipped)", node=node, site_id=site_id, action=a_type)

        # Mark action as processed
        seen.add(aid)

    cfg["processed_ids"] = sorted(list(seen))
    state["config"] = cfg
    return state

def run_daemon() -> None:
    logging.info(
        f"[bg-orch] Watching alarms={ALARMS_CSV_PATH} & performance={PERF_CSV_PATH} "
        f"every {POLL_INTERVAL_SEC:.0f}s"
    )
    state = _load_state()
    # Start with persisted perf mtime to avoid false reprocessing on restart
    last_alarm_mtime = 0.0
    last_perf_mtime = float(state.get("perf_meta", {}).get("csv_mtime", 0.0))
    last_cfg_mtime = 0.0  # NEW: track config queue file mtime

    while True:
        try:
            alarm_changed = False
            perf_changed = False
            cfg_changed = False  # NEW: track config queue changes

            # --- Check alarms CSV mtime ---
            try:
                if os.path.exists(ALARMS_CSV_PATH):
                    m_alarm = os.path.getmtime(ALARMS_CSV_PATH)
                    if m_alarm > last_alarm_mtime:
                        alarm_changed = True
                        last_alarm_mtime = m_alarm
                else:
                    # Optional: log occasionally if missing
                    pass
            except Exception:
                logging.exception("[bg-orch] Failed to stat alarms CSV")

            # --- Check performance CSV mtime ---
            try:
                if os.path.exists(PERF_CSV_PATH):
                    m_perf = os.path.getmtime(PERF_CSV_PATH)
                    if m_perf > last_perf_mtime:
                        perf_changed = True
                        last_perf_mtime = m_perf
                else:
                    pass
            except Exception:
                logging.exception("[bg-orch] Failed to stat performance CSV")

            # --- Check configuration queue mtime (NEW) ---
            try:
                if os.path.exists(CONFIG_QUEUE_PATH):
                    m_cfg = os.path.getmtime(CONFIG_QUEUE_PATH)
                    if m_cfg > last_cfg_mtime:
                        cfg_changed = True
                        last_cfg_mtime = m_cfg
                else:
                    pass
            except Exception:
                logging.exception("[bg-orch] Failed to stat config queue")

            # If nothing changed, sleep and poll again
            if not alarm_changed and not perf_changed and not cfg_changed:
                time.sleep(POLL_INTERVAL_SEC)
                continue

            # --- Process alarms flow if alarms CSV changed ---
            if alarm_changed:
                ProcessFlow.agent(
                    "FaultAgent",
                    "detect_alarms",
                    details="Alarms CSV mtime changed; scanning for Active alarms",
                    path=ALARMS_CSV_PATH,
                )
                df = load_alarms_csv(ALARMS_CSV_PATH)  # normalized & parsed
                state = _process_change(df, state)     # alarms flow (Log 1..6)

            # --- Process performance flow if performance CSV changed ---
            if perf_changed:
                ProcessFlow.agent(
                    "PerformanceAgent",
                    "detect_file_change",
                    path=PERF_CSV_PATH,
                    details="Performance CSV mtime changed; scanning for degradations"
                )
                # We saw a real mtime change, so force processing; dedupe still prevents re-notify
                state = _process_performance(state, perf_force=True)

            # --- Process configuration queue if changed (NEW) ---
            if cfg_changed:
                ProcessFlow.agent(
                    "ConfigurationAgent",
                    "detect_latency_degradation",
                    path=CONFIG_QUEUE_PATH,
                )
                state = _process_config_queue(state)

            # Persist updated state ("groups", "perf"+"perf_meta", and "config")
            _save_state(state)

        except KeyboardInterrupt:
            print("\n[bg-orch] Stopped.")
            break
        except Exception as e:
            logging.exception(f"[bg-orch] Error: {e}")
            time.sleep(POLL_INTERVAL_SEC)


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description="Background Orchestrator daemon.")
    p.add_argument("-d", "--daemon", action="store_true", help="Run daemon loop (default).")
    p.add_argument("--once", action="store_true", help="Run a single pass if CSV changed.")
    args = p.parse_args()

    if args.once:
        df = load_alarms_csv(ALARMS_CSV_PATH)
        state = _load_state()
        state = _process_change(df, state)           # alarms flow
        state = _process_performance(state, perf_force=True)  # force performance once, dedupe by notified_sig
        _save_state(state)
        # optional: print a small summary
        print(json.dumps({
            "ok": True,
            "groups": len(state.get("groups", {})),
            "perf_keys": len(state.get("perf", {})),
            "perf_csv_mtime": state.get("perf_meta", {}).get("csv_mtime", 0.0)
        }, indent=2))
        sys.exit(0)
    else:
        run_daemon()
