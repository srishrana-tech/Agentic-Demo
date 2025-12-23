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
import importlib 
import re
from dotenv import load_dotenv

load_dotenv()

# --- Config (env-driven) ------------------------------------------------------
ALARMS_CSV_PATH = os.getenv("ALARMS_CSV_PATH", "data/ran_network_alarms.csv")
INVENTORY_CSV_PATH = os.getenv("INVENTORY_CSV_PATH", "data/ran_network_inventory.csv")
CUSTOMERS_CSV_PATH = os.getenv("CUSTOMERS_CSV_PATH", "data/mobile_customers_usa_by_region.csv")
PERF_CSV_PATH = os.getenv("PERF_CSV_PATH", "data/ran_network_performance.csv")


# --- NEW: Configuration directories & file pattern (env) ---
CONFIG_BASE_DIR     = os.getenv("CONFIG_BASE_DIR", "configs")
CONFIG_BACKUP_DIR   = os.getenv("CONFIG_BACKUP_DIR", os.path.join(CONFIG_BASE_DIR, "backup"))
CONFIG_CURRENT_DIR  = os.getenv("CONFIG_CURRENT_DIR", os.path.join(CONFIG_BASE_DIR, "current"))
CONFIG_FILE_PATTERN = os.getenv("CONFIG_FILE_PATTERN", "{node}.cfg")

BG_ORCH_LOG_UNCHANGED = os.getenv("BG_ORCH_LOG_UNCHANGED", "false").strip().lower() in {"1", "true", "yes", "on"}
POLL_INTERVAL_SEC = float(os.getenv("BG_ORCH_POLL_SEC", "5"))

CFG_SCAN_LOG = os.getenv("CFG_SCAN_LOG", "min").strip().lower()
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

from tt_agent import create_ticket_external, close_ticket_external_by_key, patch_ticket_related,close_ticket_external


from agents_core import (
    FaultAgent, ImpactHelper, NotificationAgent,
    load_inventory_csv, load_customers_csv, enrich_customers,
    load_performance_csv, PerformanceAgent, ProcessFlow,
    ServiceNowAlarmClient,
    ConfigurationAgent,  # <--- ADD THIS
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
    from tt_agent import generate_ticket_image as _ticketimg_generate
except Exception:
    _ticketimg_generate = None


# --- Core loop helpers ---------------------------------------------------------
# --- ServiceNow POST ledger (persisted dedupe across restarts) ---
SN_LEDGER_PATH = os.getenv("SN_LEDGER_PATH", "logs/snow_ledger.jsonl")
SN_LEDGER_DEDUP = os.getenv("SN_LEDGER_DEDUP", "true").strip().lower() in {"1", "true", "yes", "on"}
SN_LEDGER_TTL_SEC = int(os.getenv("SN_LEDGER_TTL_SEC", "0") or "0")  # 0 = permanent dedupe

_SN_LEDGER_IDX: Dict[str, Dict[str, Any]] = {}
_SN_LEDGER_MTIME: float = 0.0
_SN_LEDGER_BUILT: bool = False
# --- Tickets ledger path (adjust if you already have a constant) ---
TICKETS_OPEN_PATH = os.getenv("TICKETS_OPEN_PATH", "logs/tickets_open.json")

# --- START: assignment group decision helper ---------------------------------

# --- START: strict CSV alarm checks ------------------------------------------

def _ledger_get_ticket_by_corr(corr_key: str, corr_id: str) -> Dict[str, Any]:
    """
    Return the tickets_open.json entry for this correlation if present.
    Supports both keys:
      - '["corr","CORR-..."]'
      - 'CORR-...'
    """
    try:
        path = TICKETS_OPEN_PATH
        if not os.path.exists(path):
            return {}
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return {}

        # 1) direct
        if corr_key and corr_key in data and isinstance(data[corr_key], dict):
            return data[corr_key]

        # 2) JSON array key -> plain
        if corr_key:
            try:
                parsed = json.loads(corr_key)
                if isinstance(parsed, list) and len(parsed) == 2 and str(parsed[0]).lower() == "corr":
                    plain = str(parsed[1]).strip()
                    if plain and plain in data and isinstance(data[plain], dict):
                        return data[plain]
            except Exception:
                pass

        # 3) plain corr id
        if corr_id and corr_id in data and isinstance(data[corr_id], dict):
            return data[corr_id]

        return {}
    except Exception:
        return {}


def _ledger_ticket_status_is_open(corr_key: str, corr_id: str) -> bool:
    """
    True iff the ticket in tickets_open.json for this correlation is present and status == OPEN.
    """
    try:
        v = _ledger_get_ticket_by_corr(corr_key, corr_id)
        st = str((v or {}).get("status", "")).strip().upper()
        return (st == "OPEN")
    except Exception:
        return False

def _ledger_get_alarm_fields_by_corr(corr_key: str, corr_id: str) -> Dict[str, str]:
    """
    Read tickets_open.json and return best-known fields for the correlated alarm:
      { "alarm_id": "...", "alarm_type": "...", "site_id": "...", "node": "..." }
    Supports both ledger keys:
      - '["corr","CORR-..."]'
      - 'CORR-...'
    """
    out = {"alarm_id": "", "alarm_type": "", "site_id": "", "node": ""}
    try:
        path = TICKETS_OPEN_PATH
        if not os.path.exists(path):
            return out
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return out

        # direct by corr_key
        if corr_key and corr_key in data and isinstance(data[corr_key], dict):
            v = data[corr_key]
            out["alarm_id"]   = str(v.get("alarm_id", "")).strip() or out["alarm_id"]
            out["alarm_type"] = str(v.get("alarm_type", "")).strip() or out["alarm_type"]
            out["site_id"]    = str(v.get("site_id", "")).strip() or out["site_id"]
            out["node"]       = str(v.get("node", "")).strip() or out["node"]
            return out

        # JSON key -> plain 'CORR-...'
        if corr_key:
            try:
                parsed = json.loads(corr_key)
                if isinstance(parsed, list) and len(parsed) == 2 and str(parsed[0]).lower() == "corr":
                    plain = str(parsed[1]).strip()
                    if plain and plain in data and isinstance(data[plain], dict):
                        v = data[plain]
                        out["alarm_id"]   = str(v.get("alarm_id", "")).strip() or out["alarm_id"]
                        out["alarm_type"] = str(v.get("alarm_type", "")).strip() or out["alarm_type"]
                        out["site_id"]    = str(v.get("site_id", "")).strip() or out["site_id"]
                        out["node"]       = str(v.get("node", "")).strip() or out["node"]
                        return out
            except Exception:
                pass

        # Fallback by corr_id plain key
        if corr_id and corr_id in data and isinstance(data[corr_id], dict):
            v = data[corr_id]
            out["alarm_id"]   = str(v.get("alarm_id", "")).strip() or out["alarm_id"]
            out["alarm_type"] = str(v.get("alarm_type", "")).strip() or out["alarm_type"]
            out["site_id"]    = str(v.get("site_id", "")).strip() or out["site_id"]
            out["node"]       = str(v.get("node", "")).strip() or out["node"]

        return out
    except Exception:
        return out

def _csv_load() -> pd.DataFrame:
    try:
        if not os.path.exists(ALARMS_CSV_PATH):
            return pd.DataFrame()
        df = pd.read_csv(ALARMS_CSV_PATH)
        # normalize key columns (defensive)
        for col in ("Network_Element", "Site_ID", "Alarm_ID", "Alarm_Type", "Status", "Severity"):
            if col not in df.columns:
                df[col] = ""
        df["Network_Element"] = df["Network_Element"].astype(str).str.strip()
        df["Site_ID"]         = df["Site_ID"].astype(str).str.strip()
        df["Alarm_ID"]        = df["Alarm_ID"].astype(str).str.strip()
        df["Alarm_Type"]      = df["Alarm_Type"].astype(str).str.strip()
        df["Status"]          = df["Status"].astype(str).str.strip().str.lower()
        df["Severity"]        = df["Severity"].astype(str).str.strip().str.lower()
        return df
    except Exception:
        return pd.DataFrame()


def _csv_mask_exact(df: pd.DataFrame, *, node: str, site_id: str, alarm_id: str, alarm_type: str) -> pd.Series:
    """
    Exact identity match for an alarm row in CSV.
    If site_id is empty, we match on (node + alarm_id + alarm_type) only.
    This prevents false negatives when site_id isn't available in the action payload yet.
    """
    base = (
        (df["Network_Element"].str.lower() == str(node or "").strip().lower()) &
        (df["Alarm_ID"].str.lower()        == str(alarm_id or "").strip().lower()) &
        (df["Alarm_Type"].str.lower()      == str(alarm_type or "").strip().lower())
    )
    if str(site_id or "").strip():
        return base & (df["Site_ID"].str.lower() == str(site_id).strip().lower())
    return base


def _alarm_is_active_exact(*, node: str, site_id: str, alarm_id: str, alarm_type: str) -> bool:
    """
    TRUE only if the exact alarm row still exists and is ACTIVE (and still Critical).
    """
    df = _csv_load()
    if df.empty:
        return False
    m = _csv_mask_exact(df, node=node, site_id=site_id, alarm_id=alarm_id, alarm_type=alarm_type)
    if not m.any():
        return False
    rows = df.loc[m]
    # If any matching row is ACTIVE + CRITICAL, treat it as still active for manual escalation
    return ((rows["Status"] == "active") & (rows["Severity"] == "critical")).any()

def _alarm_is_cleared_or_downgraded_exact(*, node: str, site_id: str, alarm_id: str, alarm_type: str) -> bool:
    """
    TRUE only if the exact alarm is NOT 'active & critical' anymore,
    i.e., either Status != Active OR Severity < Critical.
    """
    return not _alarm_is_active_exact(node=node, site_id=site_id, alarm_id=alarm_id, alarm_type=alarm_type)
# --- END: strict CSV alarm checks --------------------------------------------


def _decide_assignment_group(*, node: str, alarm_type: str, regions: list[str] | None = None, site_id: str = "") -> str:
    """
    Decide the assignment/owner group based on alarm_type (and optionally node/region/site).
    Priority inside this function:
      1) Env exact overrides: ASSIGNMENT_GROUP_MAP_JSON (dict: { "Alarm Type": "Group" })
      2) Built-in exact map (case-insensitive)
      3) Env regex overrides: ASSIGNMENT_GROUP_MAP_REGEX (list of {pattern, group})
      4) Built-in regex map (first match wins)
    Returns "" if undecided so the caller can fall back to inventory/env default.
    """
    at = (alarm_type or "").strip()
    atl = at.lower()

    # 1) Env exact overrides (highest priority)
    try:
        raw_exact = os.getenv("ASSIGNMENT_GROUP_MAP_JSON", "").strip()
        if raw_exact:
            try:
                obj = json.loads(raw_exact) or {}
                env_exact = {str(k).strip().lower(): str(v).strip() for k, v in obj.items()}
                grp = env_exact.get(atl, "")
                if grp:
                    return grp
            except Exception:
                pass
    except Exception:
        pass

    # 2) Built-in exact map (your 10 alarm types)
    EXACT_MAP = {
        "cell down":              "RAN-Access",
        "power failure":          "Facilities-Power",
        "link down":              "Backhaul-Network",
        "license expiry":         "Licensing-OSS",
        "backhaul failure":       "Backhaul-Network",
        "transmission failure":   "Transport-Network",
        "clock sync lost":        "Timing-Synchronization",
        "over temperature":       "Facilities-Environment",
        "fan failure":            "Hardware-Field",
        "pim detected":           "RF-Optimization",
    }
    grp = EXACT_MAP.get(atl, "")
    if grp:
        return grp

    # 3) Env regex overrides (first match wins)
    try:
        raw_rx = os.getenv("ASSIGNMENT_GROUP_MAP_REGEX", "").strip()
        if raw_rx:
            try:
                arr = json.loads(raw_rx) or []
                for item in arr:
                    pat = str((item or {}).get("pattern", "")).strip()
                    g   = str((item or {}).get("group", "")).strip()
                    if pat and g:
                        try:
                            if re.search(pat, at, flags=re.IGNORECASE):
                                return g
                        except Exception:
                            continue
            except Exception:
                pass
    except Exception:
        pass

    # 4) Built-in regex map (order matters; first match wins)
    RX_MAP = [
        # Access/RAN impacts
        (r"\b(cell\s*down|sector\s*down|node\s*down)\b",                  "RAN-Access"),
        # Power / Environment
        (r"\b(power\s*fail|psu|rectifier|battery)\b",                     "Facilities-Power"),
        (r"\b(over\s*temp|temperature\s*high|thermal)\b",                 "Facilities-Environment"),
        (r"\b(fan\s*fail|cooling)\b",                                     "Hardware-Field"),
        # Backhaul / Transport
        (r"\b(link\s*down|backhaul.*(down|fail)|transmission\s*fail|los\b|lof\b)\b", "Backhaul-Network"),
        (r"\b(transmission|microwave|ethernet|fiber|sdh|mpls|ptp)\b",     "Transport-Network"),
        # Timing / Sync
        (r"\b(sync|clock|ntp|ptp|time\s*sync|time\s*source)\b",           "Timing-Synchronization"),
        # Licensing / OSS
        (r"\b(license|licence|expiry|grace)\b",                           "Licensing-OSS"),
        # RF / Optimization
        (r"\b(pim|interference|vswr|swr|feeder)\b",                       "RF-Optimization"),
    ]
    for pat, g in RX_MAP:
        try:
            if re.search(pat, at, flags=re.IGNORECASE):
                return g
        except Exception:
            continue

    # Optionally adjust by region/site if you want to specialize (example commented):
    # if regions and "Northeast" in regions and "Backhaul" in atl:
    #     return "Backhaul-Network-NE"

    # Not decided here -> let caller fall back to inventory/env/default
    return ""
# --- END: assignment group decision helper -----------------------------------

def _ledger_get_incident_id(corr_key: str, corr_id: str) -> str:
    """
    Return incident number (INC...) from tickets_open.json if present.
    Supports both ledger key styles:
      - '["corr","CORR-..."]'
      - 'CORR-...'
    """
    try:
        path = TICKETS_OPEN_PATH
        if not os.path.exists(path):
            return ""
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return ""

        # 1) direct
        if corr_key and corr_key in data:
            inc = str((data[corr_key] or {}).get("incident_id") or "")
            if inc.upper().startswith("INC"):
                return inc

        # 2) JSON -> plain 'CORR-...'
        if corr_key:
            try:
                parsed = json.loads(corr_key)
                if isinstance(parsed, list) and len(parsed) == 2 and str(parsed[0]).lower() == "corr":
                    plain_corr = str(parsed[1]).strip()
                    if plain_corr and plain_corr in data:
                        inc = str((data[plain_corr] or {}).get("incident_id") or "")
                        if inc.upper().startswith("INC"):
                            return inc
            except Exception:
                pass

        # 3) direct corr_id if provided as plain key
        if corr_id and corr_id in data:
            inc = str((data[corr_id] or {}).get("incident_id") or "")
            if inc.upper().startswith("INC"):
                return inc
        return ""
    except Exception:
        return ""


def _incident_number_from_servicenow(alarm_id: str) -> str:
    """
    Best-effort: ask ServiceNowAlarmClient to map alarm_id -> (incident_sys_id, incident_number).
    Returns incident_number (e.g., INC0091829) or "" if not found.
    """
    try:
        if not alarm_id:
            return ""
        sys_id, inc_num = ServiceNowAlarmClient._get_incident_for_alarm(alarm_id)  # existing helper
        inc_num = (inc_num or "").strip()
        return inc_num if inc_num.upper().startswith("INC") else ""
    except Exception:
        return ""


def _resolve_incident_id_for_action(key: str, corr_id: str, alarm_id: str) -> str:
    """
    Unified resolver used by manual_intervention notifications:
      1) tickets_open.json (supports both key styles)
      2) ServiceNow table lookup by alarm_id
      3) fallback: ""
    """
    inc = _ledger_get_incident_id(key, corr_id)
    if inc:
        return inc
    inc = _incident_number_from_servicenow(alarm_id)
    return inc or ""


def _close_ticket_if_no_active_on_ticket(state: Dict[str, Any], *, snow_id: str, node: str, exclude_key: str = "") -> bool:
    """
    Return True only if there are NO active & critical alarms tied to this incident on this node.
    Minimal strict version: checks the primary alarm recorded for the open ticket.

    - If your ledger maintains a list of related alarms per incident, iterate them here
      and require ALL to be inactive & non-critical before returning True.
    """
    try:
        path = TICKETS_OPEN_PATH
        if not os.path.exists(path):
            return False

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return False

        # Find the ledger entry matching this ServiceNow incident sys-id (snow_id)
        primary_alarm_id = ""
        primary_alarm_type = ""
        site_id = ""
        for _, v in (data or {}).items():
            if not isinstance(v, dict):
                continue
            # ledger may store incident_id as TMF alarm sys-id or as INC number; here we compare snow_id (sys-id path)
            if str(v.get("incident_id", "")).strip() == str(snow_id).strip():
                # Extract primary alarm details
                primary_alarm_id = str(v.get("alarm_id", "")).strip()
                primary_alarm_type = str(v.get("alarm_type", "")).strip()
                site_id = str(v.get("site_id", "") or "").strip()
                if not site_id:
                    site_id = _resolve_site_id(node)
                break

        # If nothing found, be conservative: don't close
        if not primary_alarm_id or not primary_alarm_type:
            return False

        # STRICT CHECK: if the primary alarm is still ACTIVE & CRITICAL, do NOT close
        if _alarm_is_active_exact(node=node, site_id=site_id,
                                  alarm_id=primary_alarm_id, alarm_type=primary_alarm_type):
            return False

        # If you track related alarms list, check them all here (example):
        # related = (v.get("related_alarms", []) if isinstance(v, dict) else [])
        # for ra in related:
        #     if _alarm_is_active_exact(node=node, site_id=ra["site_id"], alarm_id=ra["alarm_id"], alarm_type=ra["alarm_type"]):
        #         return False

        return True
    except Exception:
        return False

def _bind_action_to_alarm_ticket(state: Dict[str, Any], action: Dict[str, Any]) -> Dict[str, Any]:
    """
    Enrich a config action (especially those originating from PerformanceAgent) with
    the alarm correlation/ticket info of the CRITICAL 'Latency Breached' alarm for the same node.
    Returns a NEW enriched action dict (does not mutate input).
    Priority sources:
      1) state["groups"] snapshot (by node & alarm_type 'Latency Breached' & severity critical)
      2) tickets_open.json (correlation key or per-alarm key)
    """
    enriched = dict(action or {})
    node = (action.get("node") or "").strip()
    if not node:
        return enriched

    # Short-circuit if already enriched
    corr = (enriched.get("correlation_id") or "").strip()
    key  = enriched.get("key")
    snow = (enriched.get("snow_id") or "").strip()
    ttid = (enriched.get("ticket_id") or "").strip()
    sev  = (enriched.get("severity") or "").strip().lower()

    if corr and key and snow and ttid and sev:
        return enriched  # already bound

    # 1) Search orchestrator snapshot
    try:
        groups = (state or {}).get("groups", {}) or {}
        for gkey, snap in groups.items():
            if (str(snap.get("node") or "").strip().lower() == node.lower() and
                str(snap.get("alarm_type") or "").strip() == "Latency Breached" and
                str(snap.get("severity") or "").strip().lower() == "critical"):
                enriched.setdefault("correlation_id", snap.get("correlation_id", ""))
                enriched.setdefault("key", gkey)
                enriched.setdefault("snow_id", snap.get("snow_id", ""))
                enriched.setdefault("ticket_id", snap.get("ticket_id", ""))
                enriched.setdefault("severity", snap.get("severity", "critical"))
                break
    except Exception:
        pass

    # 2) Fallback: tickets_open.json
    try:
        if not enriched.get("ticket_id"):
            path = os.getenv("TICKETS_OPEN_PATH", "logs/tickets_open.json")
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    # Try correlation key first
                    if enriched.get("key") and enriched["key"] in data:
                        v = data[enriched["key"]]
                        enriched["ticket_id"] = str(v.get("id") or v.get("ticket_id") or "").strip()
                    # Otherwise scan for per-alarm key ["node","alarm_id","Latency Breached"]
                    if not enriched.get("ticket_id"):
                        for k, v in data.items():
                            try:
                                kk = json.loads(k)
                            except Exception:
                                kk = None
                            if isinstance(kk, list) and len(kk) == 3:
                                n_, aid_, at_ = kk
                                if str(n_).strip().lower() == node.lower() and str(at_).strip() == "Latency Breached":
                                    enriched["key"] = k
                                    enriched["ticket_id"] = str(v.get("id") or v.get("ticket_id") or "").strip()
                                    break
                # severity fallback if missing
                enriched.setdefault("severity", "critical")
    except Exception:
        pass

    return enriched

def _resolve_assigned_group(
    *, node: str, alarm_type: str, regions: list, site_id: str = "", inv_df: pd.DataFrame | None = None
) -> str:
    """
    Resolve 'assigned_group' without hard dependency on routing_agent.
    Priority:
      1) Dynamic resolver from .env (ASSIGNMENT_AGENT_MODULE + ASSIGNMENT_AGENT_CLASS) -> .resolve_group(...)
      2) ServiceNowAlarmClient.resolve_assignment_group(...) (if implemented)
      3) Inventory columns: assigned_group / ops_group / owner_group
      4) Env JSON mapping (ASSIGNMENT_GROUP_MAP_JSON or ASSIGNMENT_GROUP_MAP_REGEX)
      5) Env default ASSIGNED_GROUP_DEFAULT ('Backhaul-Network')
    """

    try:
        g0 = _decide_assignment_group(node=node, alarm_type=alarm_type, regions=regions, site_id=site_id)
        if g0:
            return str(g0).strip()
    except Exception:
        pass

    # 1) Dynamic resolver from .env
    try:
        mod_name = (os.getenv("ASSIGNMENT_AGENT_MODULE") or "").strip()
        cls_name = (os.getenv("ASSIGNMENT_AGENT_CLASS") or "AssignmentAgent").strip()
        if mod_name:
            mod = importlib.import_module(mod_name)
            resolver_cls = getattr(mod, cls_name, None)
            if resolver_cls and hasattr(resolver_cls, "resolve_group"):
                g = resolver_cls.resolve_group(
                    node=node, alarm_type=alarm_type, regions=regions, site_id=site_id
                )
                if g:
                    return str(g).strip()
    except Exception:
        pass

    # 2) ServiceNow client hook (optional)
    try:
        if hasattr(ServiceNowAlarmClient, "resolve_assignment_group"):
            g = ServiceNowAlarmClient.resolve_assignment_group(
                node=node, alarm_type=alarm_type, regions=regions, site_id=site_id
            )
            if g:
                return str(g).strip()
    except Exception:
        pass

    # 3) Inventory mapping
    try:
        inv_df = inv_df if inv_df is not None else _get_inventory()
        if inv_df is not None and "node" in inv_df.columns:
            m = inv_df["node"].astype(str).str.strip().str.lower() == str(node).strip().lower()
            if m.any():
                for col in ("assigned_group", "ops_group", "owner_group"):
                    if col in inv_df.columns:
                        g = str(inv_df.loc[m, col].iloc[0] or "").strip()
                        if g:
                            return g
    except Exception:
        pass

    # 4) Env JSON mapping (exact type or regex)
    try:
        # Exact mapping by alarm_type
        raw = (os.getenv("ASSIGNMENT_GROUP_MAP_JSON") or "").strip()
        if raw:
            mp = json.loads(raw)
            g = str(mp.get(alarm_type, "")).strip()
            if g:
                return g
        # Regex mapping list: [{"pattern": ".*Link Down.*", "group": "Backhaul-Network"}, ...]
        raw_rx = (os.getenv("ASSIGNMENT_GROUP_MAP_REGEX") or "").strip()
        if raw_rx:
            arr = json.loads(raw_rx)
            for item in (arr or []):
                pat = str(item.get("pattern", "")).strip()
                grp = str(item.get("group", "")).strip()
                if pat and grp:
                    try:
                        if re.search(pat, alarm_type or "", flags=re.IGNORECASE):
                            return grp
                    except Exception:
                        continue
    except Exception:
        pass

    # 5) Fallback default
    return os.getenv("ASSIGNED_GROUP_DEFAULT", "Not Defined")

def _ticket_exists(*, corr_key: str = "", ticket_id: str = "") -> bool:
    """
    Best-effort: check if a ticket exists in logs/tickets_open.json by correlation key or ticket_id.
    Returns True if found; else False.

    PATCH: tolerate both correlation-key styles
    - JSON array form: '["corr","CORR-..."]'
    - Plain corr-id form: 'CORR-...'
    """
    try:
        path = TICKETS_OPEN_PATH  # already env-backed
        if not os.path.exists(path):
            return False
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return False

        # 1) Direct membership using the provided key (legacy might match already)
        if corr_key and corr_key in data:
            return True

        # 2) NEW: if corr_key looks like '["corr","CORR-..."]', also check plain 'CORR-...'
        if corr_key:
            try:
                parsed = json.loads(corr_key)
                if isinstance(parsed, list) and len(parsed) == 2 and str(parsed[0]).lower() == "corr":
                    plain_corr = str(parsed[1]).strip()
                    if plain_corr and plain_corr in data:
                        return True
            except Exception:
                # not a JSON array key; ignore
                pass

        # 3) Fallback: scan by ticket_id if provided
        if ticket_id:
            tid = str(ticket_id).strip()
            for v in data.values():
                if not isinstance(v, dict):
                    continue
                vid = str(v.get("id") or v.get("ticket_id") or v.get("key") or "").strip()
                if vid and vid == tid:
                    return True

        return False
    except Exception:
        return False

def _snow_ledger_key(correlation_id: str, key: Any, node: str, alarm_type: str) -> str:
    """
    Stable key for SN dedupe. Prefer correlation_id; else fallback to per-alarm tuple.
    """
    corr = (correlation_id or "").strip()
    if corr:
        return f"corr|{corr}"
    try:
        if isinstance(key, str):
            return f"key|{key}"
        return "alarm|" + json.dumps([str(node).strip(), str(alarm_type).strip()], ensure_ascii=False, separators=(',', ':'))
    except Exception:
        return f"alarm|{str(node).strip()}|{str(alarm_type).strip()}"

def _snow_ledger_load() -> None:
    """
    Load/refresh in-memory index from SN_LEDGER_PATH.
    Keeps last record per key: { 'snow_id': ..., 'sig': tuple, 'ts': iso }
    """
    global _SN_LEDGER_IDX, _SN_LEDGER_MTIME, _SN_LEDGER_BUILT
    if not SN_LEDGER_DEDUP:
        return
    path = SN_LEDGER_PATH
    if not os.path.exists(path):
        _SN_LEDGER_IDX.clear()
        _SN_LEDGER_MTIME = 0.0
        _SN_LEDGER_BUILT = True
        return
    try:
        mtime = os.path.getmtime(path)
    except Exception:
        mtime = 0.0
    if _SN_LEDGER_BUILT and mtime == _SN_LEDGER_MTIME:
        return
    idx: Dict[str, Dict[str, Any]] = {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except Exception:
                    continue
                k = str(obj.get("key") or "").strip()
                if not k:
                    continue
                rec = {
                    "snow_id": (obj.get("snow_id") or "").strip(),
                    "sig": tuple(obj.get("sig") or ()),
                    "ts": obj.get("ts") or "",
                }
                idx[k] = rec
    except Exception as e:
        logging.warning(f"[bg-orch] snow ledger refresh failed: {e}")
    _SN_LEDGER_IDX = idx
    _SN_LEDGER_MTIME = mtime
    _SN_LEDGER_BUILT = True

def _snow_ledger_hit(key: str, sig: Tuple[Any, ...]) -> Tuple[bool, str]:
    """
    Returns (hit, snow_id). Hit = True when same key & same signature exists
    and within TTL window (or permanent if TTL==0).
    """
    if not SN_LEDGER_DEDUP:
        return (False, "")
    try:
        _snow_ledger_load()
        rec = _SN_LEDGER_IDX.get(key)
        if not rec:
            return (False, "")
        # Sig match?
        if tuple(rec.get("sig") or ()) != tuple(sig or ()):
            return (False, "")
        # TTL check
        if SN_LEDGER_TTL_SEC > 0:
            try:
                old_ts = pd.to_datetime(rec.get("ts"), utc=True)
                if (pd.Timestamp.utcnow() - old_ts) > pd.Timedelta(seconds=SN_LEDGER_TTL_SEC):
                    return (False, "")
            except Exception:
                return (False, "")
        snow_id = (rec.get("snow_id") or "").strip()
        return (bool(snow_id), snow_id)
    except Exception:
        return (False, "")

def _snow_ledger_put(key: str, snow_id: str, sig: Tuple[Any, ...]) -> None:
    """
    Append a ledger record and update in-memory index.
    """
    if not SN_LEDGER_DEDUP:
        return
    payload = {
        "key": key,
        "snow_id": (snow_id or "").strip(),
        "sig": list(sig or ()),
        "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    try:
        d = os.path.dirname(SN_LEDGER_PATH) or "."
        os.makedirs(d, exist_ok=True)
        with open(SN_LEDGER_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
        # Update memory
        _SN_LEDGER_IDX[key] = {"snow_id": payload["snow_id"], "sig": tuple(sig or ()), "ts": payload["ts"]}
        _SN_LEDGER_MTIME = os.path.getmtime(SN_LEDGER_PATH)
        _SN_LEDGER_BUILT = True
    except Exception as e:
        logging.warning(f"[bg-orch] snow ledger write failed: {e}")

# ======================================================================
# NEW: Process the configuration queue (remove_params / restore_params)
# ======================================================================
def _process_config_queue(state: Dict[str, Any]) -> Dict[str, Any]:
    try:
        if not os.path.exists(CONFIG_QUEUE_PATH):
            return state

        processed: List[str] = list((state.get("config") or {}).get("processed_ids") or [])
        max_tail = int(os.getenv("CONFIG_QUEUE_TAIL_MAX", "5000"))
        actions: List[Dict[str, Any]] = []

        from collections import deque
        with open(CONFIG_QUEUE_PATH, "r", encoding="utf-8") as f:
            dq = deque(f, maxlen=max_tail)
            for line in dq:
                s = line.strip()
                if not s:
                    continue
                try:
                    obj = json.loads(s)
                    if isinstance(obj, dict):
                        actions.append(obj)
                except Exception:
                    continue

        now = dt.datetime.now(dt.timezone.utc)
        for act in actions:
            aid = str(act.get("id") or "").strip() or uuid.uuid4().hex
            if aid in processed:
                continue
            not_before = pd.to_datetime(act.get("not_before"), errors="coerce", utc=True)
            if (not_before is not None) and (not_before.to_pydatetime() > now):
                continue

            a_type    = str(act.get("type") or "").strip().lower()
            node      = str(act.get("node") or "").strip()
            site_id   = str(act.get("site_id") or "").strip()
            params    = list(act.get("params") or [])
            from_file = str(act.get("from_file") or "current").strip().lower()           
            target_customer_id = str(act.get("customer_id") or "").strip()
            if not node:
                continue

            # --- remove_params ---
            if a_type == "remove_params":
                ProcessFlow.agent("Configurationagent", "remove_parameters",
                                  node=node, site_id=site_id, params=params, from_file=from_file)
                remove_res = Configurationagent.remove_parameters(node, params, from_file=from_file)
                ProcessFlow.log(2, "Parameters removed from config", node=node,
                                removed_count=remove_res["removed_count"], from_file=from_file)

                inj = _inject_network_alarm(node=node, site_id=site_id,
                                            description="Parameters removed; site unreachable",
                                            severity="Critical")
                corr = inj["correlation_id"]

                inv_df = _get_inventory(); cust_all = _get_customers_enriched()
                regions, mapping = ImpactHelper.map_nodes_to_regions([node], inv_df)
                cust_sub = ImpactHelper.customers_in_regions(cust_all, regions)

                ledger_key = _snow_ledger_key(corr, ["corr", corr], node, "Site Not Reachable")
                sig = (3, 1, int(now.timestamp()), 0)
                hit, old_snow_id = _snow_ledger_hit(ledger_key, sig)

                snow_id = old_snow_id
                if not hit and os.getenv("SN_ENABLED", "true").strip().lower() in {"1","true","yes","on"}:
                    sn_native = {
                        "correlation_id": corr, "node": node, "status": "OPEN",
                        "alarm_id": inj["alarm_id"], "alarm_type": inj["alarm_type"],
                        "severity": "Critical", "description": "Site not reachable after config parameter removal.",
                        "ip_address": "", "related_alarm": "", "related_alarms": []
                    }
                    try:
                        sn_resp = ServiceNowAlarmClient.post_from_native(sn_native)
                        snow_id = (sn_resp or {}).get("id", "") or snow_id
                        ProcessFlow.log(3, "ServiceNow POST success", node=node,
                                        correlation_id=corr, snow_id=snow_id,
                                        href=(sn_resp or {}).get("href", ""))
                        _snow_ledger_put(ledger_key, snow_id, sig)
                    except Exception as e:
                        ProcessFlow.log(3, "ServiceNow POST failed",
                                        node=node, correlation_id=corr, error=str(e))

                tt_res = create_ticket_external(
                    node=node, alarm_id=inj["alarm_id"], alarm_type=inj["alarm_type"],
                    severity="Critical", create_time="", description="Site not reachable",
                    correlation_id=corr, related_alarm="", ip_address=""
                )
                ProcessFlow.log(4, "Create ticket for network alarm",
                                node=node, correlation_id=corr, ticket_result=tt_res)

                ProcessFlow.agent("NotificationAgent", "send_incident",
                                  node=node, regions=regions, correlation_id=corr,
                                  target_customer_id=target_customer_id or "")
                inc_payload = NotificationAgent.send_incident(
                    node=node, regions=regions, sev="Critical",
                    alarm_type="Site Not Reachable",
                    blast=ImpactHelper.blast_radius(cust_sub),
                    correlation_id=corr, target_customer_id=target_customer_id or ""
                )
                ProcessFlow.log(5, "Incident notification dispatched", node=node,
                                correlation_id=corr, notification=inc_payload,
                                target_customer_id=target_customer_id or "")

                _safe_dir(CONFIG_RESULTS_LOG)
                with open(CONFIG_RESULTS_LOG, "a", encoding="utf-8") as f:
                    f.write(json.dumps({
                        "id": aid, "type": a_type, "node": node, "site_id": site_id,
                        "removed_count": remove_res["removed_count"],
                        "correlation_id": corr, "snow_id": snow_id,
                        "ticket": tt_res, "ts": dt.datetime.now(dt.timezone.utc).isoformat()
                    }, ensure_ascii=False) + "\n")
                processed.append(aid)

            # --- restore_params ---
            elif a_type == "restore_params":
                ProcessFlow.agent("Configurationagent", "compare_and_restore",
                                  node=node, site_id=site_id)
                restore_res = Configurationagent.compare_and_restore(node)
                ProcessFlow.log(2, "Parameters restored to current config",
                                node=node, restored_count=restore_res["restored_count"])

                corr = ""
                try:
                    groups = (state or {}).get("groups", {}) or {}
                    for k, snap in groups.items():
                        if (str(snap.get("node", "")).strip().lower() == node.strip().lower() and
                            str(snap.get("alarm_type", "")) == "Site Not Reachable"):
                            corr = str(snap.get("correlation_id") or "")
                            break
                except Exception:
                    pass

                _clear_alarm_in_csv(ALARMS_CSV_PATH, correlation_id=corr or "",
                                    node=node, alarm_type="Site Not Reachable")

                if corr:
                    try:
                        close_res = close_ticket_external_by_key(json.dumps(["corr", corr], ensure_ascii=False))
                    except Exception as e:
                        close_res = {"error": str(e)}
                else:
                    close_res = {"note": "no correlation id found for this node; TT close skipped"}

                snow_id = ""
                try:
                    snow_id = _ledger_get_incident_id(corr_key=json.dumps(["corr", corr], ensure_ascii=False),
                                                      corr_id=corr)
                except Exception:
                    snow_id = ""

                if snow_id:
                    ProcessFlow.agent("ServiceNow", "post_clear", node=node, snow_id=snow_id)
                    try:
                        ServiceNowAlarmClient.clear_via_post(
                            snow_id,
                            clear_system_id=os.getenv("SN_CLEAR_SYSTEM_ID", "VFUK_AI_AGENT"),
                            clear_user_id=os.getenv("SN_CLEAR_USER_ID", "vfuk_ai"),
                        )
                        ProcessFlow.log(3, "ServiceNow alarm cleared (POST)", node=node, snow_id=snow_id)
                    except Exception as e:
                        ProcessFlow.log(3, "ServiceNow clear failed (POST)", node=node,
                                        snow_id=snow_id, error=str(e))

                inv_df = _get_inventory()
                regions, mapping = ImpactHelper.map_nodes_to_regions([node], inv_df)
                ProcessFlow.agent("NotificationAgent", "send_resolution",
                                  node=node, regions=regions, correlation_id=corr)
                res_payload = NotificationAgent.send_resolution(
                    node=node, regions=regions, alarm_type="Site Not Reachable", correlation_id=corr
                )
                ProcessFlow.log(4, "Issue resolved & customer notified", node=node,
                                correlation_id=corr, ticket_close_result=close_res,
                                resolution_notification=res_payload)

                _safe_dir(CONFIG_RESULTS_LOG)
                with open(CONFIG_RESULTS_LOG, "a", encoding="utf-8") as f:
                    f.write(json.dumps({
                        "id": aid, "type": a_type, "node": node, "site_id": site_id,
                        "restored_count": restore_res["restored_count"],
                        "correlation_id": corr, "snow_id": snow_id,
                        "ticket_close": close_res, "ts": dt.datetime.now(dt.timezone.utc).isoformat()
                    }, ensure_ascii=False) + "\n")
                processed.append(aid)

        st = dict(state or {})
        st.setdefault("config", {"processed_ids": []})
        st["config"]["processed_ids"] = processed[:]
        _save_state(st)
        return st

    except Exception as e:
        logging.error(f"[bg-orch] _process_config_queue failed: {e}")


def _resolve_site_id(node: str) -> str:
    """
    Resolve Site_ID for a given Network Element (node).
    Priority:
      1) Inventory CSV (load once, canonical 'site_id' column if present)
      2) Performance CSV (columns: 'Network_Element' + 'Site_ID')
    Returns empty string if not found.
    """
    site_id = ""
    try:
        inv_df = _get_inventory()
        if inv_df is not None:
            # inventory columns were normalized earlier to lower_snake; prefer 'site_id'
            if "site_id" in inv_df.columns and "node" in inv_df.columns:
                m = inv_df["node"].astype(str).str.strip().str.lower() == str(node).strip().lower()
                if m.any():
                    site_id = str(inv_df.loc[m, "site_id"].iloc[0] or "")
    except Exception:
        pass

    # Fallback: performance CSV (your schema has 'Network_Element' & 'Site_ID')
    if not site_id:
        try:
            dfp = load_performance_csv(PERF_CSV_PATH)
            if dfp is not None and "Network_Element" in dfp.columns and "Site_ID" in dfp.columns:
                mm = dfp["Network_Element"].astype(str).str.strip().str.lower() == str(node).strip().lower()
                if mm.any():
                    site_id = str(dfp.loc[mm, "Site_ID"].iloc[0] or "")
        except Exception:
            pass

    return site_id

def _clear_alarm_in_csv(path: str, *, correlation_id: str, node: str, alarm_type: str, alarm_id: str = "") -> None:
    """
    Best-effort: set Status='Cleared' for rows matching Network_Element + Alarm_Type (+ optional Alarm_ID).
    CSV headers: Timestamp,Alarm_ID,Severity,Network_Element,Site_ID,Alarm_Type,Description,Status,IP_Address,ClearTimeStamp,TTStatus
    """
    if not os.path.exists(path):
        return
    df = pd.read_csv(path)

    cols = {c.lower(): c for c in df.columns}
    def _col(*opts):
        for o in opts:
            if o.lower() in cols:
                return cols[o.lower()]
        return None

    c_status    = _col("Status")
    c_node      = _col("Network_Element")
    c_type      = _col("Alarm_Type")
    c_clear_ts  = _col("ClearTimeStamp")
    c_alarm_id  = _col("Alarm_ID")

    if not (c_status and c_node and c_type):
        return
    mask = ((df[c_node].astype(str).str.strip() == str(node).strip()) &
            (df[c_type].astype(str).str.strip() == str(alarm_type).strip()))
    if c_alarm_id and str(alarm_id).strip():
        mask = mask & (df[c_alarm_id].astype(str).str.strip() == str(alarm_id).strip())

    if mask.any():
        df.loc[mask, c_status] = "Cleared"
        if c_clear_ts:
            df.loc[mask, c_clear_ts] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        tmp = path + f".tmp-{uuid.uuid4().hex}.csv"
        df.to_csv(tmp, index=False)
        os.replace(tmp, path)

def _csv_confirms_cleared(*, node: str, alarm_id: str = "", alarm_type: str = "") -> bool:
    """
    Return True if alarms CSV confirms that a given node/alarm is CLEARED.
    Uses your actual columns: Network_Element, Alarm_Type, Status, Alarm_ID.
    If alarm_id is provided, it takes priority; otherwise we check node+type.
    """
    try:
        csv_path = ALARMS_CSV_PATH
        if not os.path.exists(csv_path):
            return False
        df = pd.read_csv(csv_path)

        col_node   = "Network_Element"
        col_type   = "Alarm_Type"
        col_status = "Status"
        col_id     = "Alarm_ID"
        if not all(c in df.columns for c in [col_node, col_status]):
            return False

        status_cleared = df[col_status].astype(str).str.strip().str.lower() == "cleared"

        if alarm_id and (col_id in df.columns):
            m = (df[col_id].astype(str).str.strip() == str(alarm_id).strip())
            return bool((m & status_cleared).any())

        # fall back to node + type check
        node_m = df[col_node].astype(str).str.strip().str.lower() == node.strip().lower()
        type_m = False
        if col_type in df.columns and alarm_type:
            type_m = df[col_type].astype(str).str.strip().str.lower() == alarm_type.strip().lower()
        return bool((node_m & type_m & status_cleared).any()) if alarm_type else False
    except Exception:
        return False


# ======================================================================
# NEW: ConfigurationAgent – file edits & remediation
# ======================================================================
class Configurationagent:
    """Edits device configuration files and performs remediation."""
    @staticmethod
    def _safe_dir(path: str) -> str:
        d = os.path.dirname(path) or "."
        os.makedirs(d, exist_ok=True)
        return d

    @staticmethod
    def _atomic_write(path: str, text: str) -> None:
        Configurationagent._safe_dir(path)
        tmp = path + f".tmp-{uuid.uuid4().hex}"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            try:
                os.fsync(f.fileno())
            except Exception:
                pass
        os.replace(tmp, path)

    @staticmethod
    def get_paths(node: str) -> Tuple[str, str]:
        fname = CONFIG_FILE_PATTERN.format(node=str(node).strip())
        return (os.path.join(CONFIG_BACKUP_DIR, fname),
                os.path.join(CONFIG_CURRENT_DIR, fname))

    @staticmethod
    def _load_lines(path: str) -> List[str]:
        try:
            with open(path, "r", encoding="utf-8") as f:
                return f.read().splitlines()
        except FileNotFoundError:
            return []
        except Exception:
            return []

    @staticmethod
    def _write_lines(path: str, lines: List[str]) -> None:
        text = "\n".join(lines) + ("\n" if lines else "")
        Configurationagent._atomic_write(path, text)

    @staticmethod
    def remove_parameters(node: str, params: List[str], from_file: str = "current") -> Dict[str, Any]:
        """Remove lines starting with any token in `params` (case-insensitive)."""
        backup, current = Configurationagent.get_paths(node)
        target = backup if (from_file or "").strip().lower() == "backup" else current
        lines = Configurationagent._load_lines(target)

        tokens = {str(p).strip().lower() for p in (params or []) if str(p).strip()}
        kept, removed = [], []
        for ln in lines:
            lcl = ln.strip().lower()
            if any(lcl.startswith(t) for t in tokens):
                removed.append(ln)
            else:
                kept.append(ln)

        Configurationagent._write_lines(target, kept)
        return {"node": node, "path": target,
                "removed_count": len(removed), "kept_count": len(kept),
                "removed_preview": removed[:20]}

    @staticmethod
    def compare_and_restore(node: str) -> Dict[str, Any]:
        """Restore missing keys from backup into current (atomic write)."""
        backup, current = Configurationagent.get_paths(node)
        b_lines = Configurationagent._load_lines(backup)
        c_lines = Configurationagent._load_lines(current)

        def key_of(ln: str) -> str:
            s = str(ln or "").strip()
            if not s:
                return ""
            for sep in ("=", " "):
                if sep in s:
                    return s.split(sep, 1)[0].strip().lower()
            return s.lower()

        cur_keys = {key_of(x) for x in c_lines if key_of(x)}
        to_add = [x for x in b_lines if key_of(x) and key_of(x) not in cur_keys]
        merged = list(c_lines) + to_add
        Configurationagent._write_lines(current, merged)
        return {"node": node, "backup_path": backup, "current_path": current,
                "restored_count": len(to_add), "merged_count": len(merged),
                "restored_preview": to_add[:20]}


# ======================================================================
# NEW: Synthetic network alarm injection (Site Not Reachable)
# ======================================================================
def _inject_network_alarm(*, node: str, site_id: str = "", description: str = "",
                          severity: str = "Critical", correlation_id: Optional[str] = None,
                          ip_address: str = "") -> Dict[str, Any]:
    """
    Append a Critical 'Site Not Reachable' row into ALARMS_CSV_PATH (Status=Active).
    Columns: Timestamp, Alarm_ID, Severity, Network_Element, Site_ID,
             Alarm_Type, Description, Status, IP_Address, ClearTimeStamp, TTStatus, CorrelationID
    """
    alarm_type = "NODE DOWN"
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    alarm_id = f"SNR-{uuid.uuid4().hex[:8].upper()}"
    corr = (correlation_id or f"CORR-SNR-{node}-{uuid.uuid4().hex[:6].upper()}")

    exists = os.path.exists(ALARMS_CSV_PATH)
    df = pd.read_csv(ALARMS_CSV_PATH) if exists else pd.DataFrame(columns=[
        "Timestamp","Alarm_ID","Severity","Network_Element","Site_ID",
        "Alarm_Type","Description","Status","IP_Address","ClearTimeStamp","TTStatus",
        "CorrelationID"
    ])

    new_row = {
        "Timestamp": now,
        "Alarm_ID": alarm_id,
        "Severity": severity.title(),
        "Network_Element": node,
        "Site_ID": site_id or "",
        "Alarm_Type": alarm_type,
        "Description": description or "Parameters removed from device configuration; site connectivity lost.",
        "Status": "Active",
        "IP_Address": ip_address or "",
        "ClearTimeStamp": "",
        "TTStatus": "",
        "CorrelationID": corr,
    }
    df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)

    tmp = ALARMS_CSV_PATH + f".tmp-{uuid.uuid4().hex}.csv"
    df.to_csv(tmp, index=False)
    os.replace(tmp, ALARMS_CSV_PATH)

    _emit_event({"event": "alarm_injected", "type": "network",
                 "alarm_type": alarm_type, "node": node,
                 "correlation_id": corr, "alarm_id": alarm_id,
                 "severity": severity.title()})

    ProcessFlow.agent("Configurationgent", "inject_network_alarm",
                      node=node, alarm_type=alarm_type, correlation_id=corr)
    ProcessFlow.log(1, "Network alarm injected (Site Not Reachable)",
                    node=node, alarm_type=alarm_type, correlation_id=corr)

    return {"ok": True, "alarm_id": alarm_id, "correlation_id": corr, "alarm_type": alarm_type}

# --- background_orchestrator.py ---

# Add near other config/env constants
CONFIG_ACTION_DEFER_SEC = int(os.getenv("CONFIG_ACTION_DEFER_SEC", "60"))  # reuse your 2-min defer

def _process_alarm_timers(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Timer-based housekeeping. We no longer emit 'scan_config_queue' on each poll
    to avoid spam in process_flow.jsonl. Actual logging happens inside
    _process_config_queue(...) ONLY when actions are due.
    """
    try:
        # do not emit ProcessFlow.agent("ConfigurationAgent", "scan_config_queue")
        return state
    except Exception as e:
        logging.error(f"[bg-orch] _process_alarm_timers failed: {e}")
        return state


def _process_change(df: pd.DataFrame, state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Detect NEW/CHANGED active alarms, notify (deduped), create/patch ServiceNow alarms (POST deduped via ledger),
    and clear SN alarms when issues resolve.

    Enhancements:
    • Critical "Latency Breached": enqueue 2‑min delayed config → heal → clear SN + TT + mark alarms CSV 'Cleared'.
    • Incident notification dedupe via persisted 'notified_sig'.
    • ServiceNow POST dedupe via persisted ledger (SN_LEDGER_PATH) across restarts.
    """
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

        has_critical = bool(payload.get("has_critical", False))
        related_alarms = payload.get("related_alarms", []) or []
        related_alarm_text = payload.get("related_alarm", "")
        ip_addr = payload.get("ip_address", "")

        ProcessFlow.agent("FaultAgent", "group_active", key=key, node=node, severity=sev,
                          alarm_type=at, correlation_id=corr, has_critical=has_critical)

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

        # Incident dedupe
        did_notify_incident = False
        already_notified = tuple(old.get("notified_sig") or ()) == new_sig

        changed = (old == {}) or (old_sig != new_sig) or severity_up

        if changed:
            ProcessFlow.log(1, "Alarm identified", key=key, node=node,
                            severity=sev, alarm_type=at, correlation_id=corr)
        elif BG_ORCH_LOG_UNCHANGED:
            ProcessFlow.log(1, "Alarm observed (unchanged)", key=key, node=node,
                            severity=sev, alarm_type=at, correlation_id=corr)

        # Regions/customers
        ProcessFlow.agent("Orchestrator", "impact.map_nodes_to_regions", key=key, node=node)
        regions, node_map = ImpactHelper.map_nodes_to_regions([node], inv_df)
        ProcessFlow.log(2, "Alarm correlated and customer identified",
                        key=key, node=node, regions=regions, correlation_id=corr, mapping=node_map)

        ProcessFlow.agent("CustomerAgent", "filter_by_regions", key=key, node=node, regions=regions,
                          source_rows=0 if cust_all is None else len(cust_all))
        cust_sub = ImpactHelper.customers_in_regions(cust_all, regions)
        ProcessFlow.log(3, "Customers selected for impacted regions", key=key, node=node,
                        regions=regions, selected=len(cust_sub))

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

        sn_id = (old.get("snow_id") or "").strip()
        old_related = old.get("related_alarms", []) or []
        did_post = False
        ticket_id = old.get("ticket_id", "")

        is_latency_breached = (sev.strip().lower() == "critical" and at.strip() == "Latency Breached")

        if not _sev_gate_ok(sev) and not sn_id:
            ProcessFlow.log(4, "Non-critical alarm observed; TT skipped", key=key, node=node,
                            severity=sev, alarm_type=at, correlation_id=corr)
        else:
            # Incident (deduped)
# --- PATCHED: notify incidents for Critical LB as well (config will still be enqueued)
            LB_NOTIFY = os.getenv("NOTIFY_LATENCY_BREACHED", "true").strip().lower() in {"1", "true", "yes", "on"}
            if changed and (not is_latency_breached or LB_NOTIFY):
                if already_notified:
                    ProcessFlow.log(4, "Incident notification skipped (dedup)", key=key, node=node, sig=new_sig)
                else:
                    ProcessFlow.agent("NotificationAgent", "send_incident", key=key, node=node, regions=regions)
                    inc_payload = NotificationAgent.send_incident(
                        node=node, regions=regions, sev=sev,
                        alarm_type=at, blast=blast, correlation_id=corr
                    )
                    ProcessFlow.log(4, "Initiate notification (incident)", key=key, node=node, notification=inc_payload)
                    did_notify_incident = True
            else:
                # For LB when notifications are disabled: just log routing
                if changed and is_latency_breached:
                    ProcessFlow.log(4, "Latency Breached detected; routing to ConfigurationAgent", key=key, node=node)
            # --- ServiceNow POST dedupe via ledger + snapshot ---
            ledger_key = _snow_ledger_key(corr, key, node, at)
            hit, ledger_sn_id = _snow_ledger_hit(ledger_key, new_sig)
            posted_sig_prev = tuple(old.get("posted_sig") or ())
            already_posted_for_this_sig = (posted_sig_prev == new_sig)

            existing_sn_id = sn_id or ledger_sn_id
            force_escalation_post = os.getenv("SN_POST_ON_ESCALATION", "true").strip().lower() in {"1", "true", "yes", "on"}
            should_try_post = (not existing_sn_id) or (force_escalation_post and severity_up)

            if hit:
                sn_id = ledger_sn_id
                ProcessFlow.log(4, "ServiceNow POST skipped (ledger dedup)", key=key, node=node,
                                snow_id=sn_id, sig=new_sig)
            else:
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
                                ProcessFlow.log(4, "ServiceNow POST skipped (snapshot dedup)",
                                                key=key, node=node, sig=new_sig)
                                sn_id = existing_sn_id or ""
                            elif too_soon:
                                ProcessFlow.log(4, "ServiceNow POST throttled (min gap not met)",
                                                key=key, node=node, min_gap_sec=min_gap)
                                sn_id = existing_sn_id or ""
                            else:
                                # Build native; include related_alarms
                                ProcessFlow.agent("TicketImgAgent", "post_alarm", key=key, node=node,
                                                  severity=sev, correlation_id=corr)
                                sn_native = {
                                    "correlation_id": corr or "",
                                    "node": node,
                                    "status": "OPEN",
                                    "alarm_id": payload.get("alarm_id", ""),
                                    "alarm_type": at,
                                    "severity": sev,
                                    "description": payload.get("description", ""),
                                    "ip_address": ip_addr,
                                    "related_alarm": related_alarm_text,
                                    "related_alarms": related_alarms,
                                }
                                sn_resp = ServiceNowAlarmClient.post_from_native(sn_native)
                                sn_id = (sn_resp or {}).get("id", "") or existing_sn_id
                                did_post = True
                                ProcessFlow.log(4, "ServiceNow POST success",
                                                key=key, node=node, correlation_id=corr,
                                                snow_id=sn_id, href=(sn_resp or {}).get("href", ""))
                                # Record in ledger for restart dedupe
                                try:
                                    _snow_ledger_put(ledger_key, sn_id, new_sig)
                                except Exception:
                                    pass
                        else:
                            sn_id = existing_sn_id or ""
                            ProcessFlow.log(4, "ServiceNow update skipped (no new POST required)",
                                            key=key, node=node, snow_id=sn_id)
                    else:
                        sn_id = existing_sn_id or ""
                        ProcessFlow.log(4, "ServiceNow action skipped (SN_ENABLED=false)", key=key, node=node)
                except Exception as e:
                    sn_id = existing_sn_id or ""
                    ProcessFlow.log(4, "ServiceNow action failed", key=key, node=node,
                                    correlation_id=corr, error=str(e))

            # Local ticket create (unchanged)
            ProcessFlow.agent("tt_agent", "create_ticket", key=key, node=node, alarm_type=at,
                              severity=sev, correlation_id=corr)
            res = create_ticket_external(
                node=node, alarm_id=payload.get("alarm_id", ""), alarm_type=at,
                severity=sev, create_time="", description=payload.get("description", ""),
                correlation_id=corr, related_alarm=related_alarm_text, ip_address=ip_addr
            )
            ProcessFlow.log(5, "Create ticket and initiate self heal", key=key, node=node,
                            ticket_result=res, correlation_id=corr)
            # --- PATCH START (manual_intervention enqueue for non-LB critical alarms) ---
            # For critical alarms that are NOT "Latency Breached", enqueue a manual intervention action
            try:
                is_latency_breached = (sev.strip().lower() == "critical" and at.strip() == "Latency Breached")
            except Exception:
                is_latency_breached = False

            if sev.strip().lower() == "critical" and (not is_latency_breached) and changed:
                # Resolve site_id for convenience
                site_id = _resolve_site_id(node)
                delay_sec = int(os.getenv("MANUAL_INTERVENTION_DEFER_SEC", "60") or "60")

                action = {
                    "id": uuid.uuid4().hex,
                    "type": "manual_intervention",
                    "node": node,
                    "site_id": site_id,
                    "regions": regions or [],
                    "alarm_type": at,
                    "alarm_id": payload.get("alarm_id", ""),
                    "severity": sev.strip().lower(),
                    "correlation_id": corr,
                    "key": key,
                    "ticket_id": ticket_id,   # carry TT id
                    "snow_id": sn_id,         # ServiceNow incident id (if any)
                    "reason": "Automated remediation unsupported for this alarm type",
                    "not_before": (dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=delay_sec)).isoformat(),
                    "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "source": "bg-orchestrator"
                }
                try:
                    _safe_dir(CONFIG_QUEUE_PATH)
                    with open(CONFIG_QUEUE_PATH, "a", encoding="utf-8") as f:
                        f.write(json.dumps(action, ensure_ascii=False) + "\n")
                    ProcessFlow.agent("ConfigurationAgent", "enqueue_manual_intervention",
                                    key=key, node=node, site_id=site_id, correlation_id=corr, delay_sec=delay_sec)
                except Exception as e:
                    ProcessFlow.log(4, "Failed to enqueue manual intervention",
                                    key=key, node=node, correlation_id=corr, error=str(e))
            # --- PATCH END ---
            # Latency Breached: enqueue delayed config
# --- Enqueue delayed config for Latency Breached ONLY AFTER TT exists ---
            if is_latency_breached and changed:
                # capture ticket_id from create_ticket_external result (best-effort)
                ticket_id = ticket_id or str(
                    (res or {}).get("id") or (res or {}).get("ticket_id") or (res or {}).get("key") or ""
                ).strip()

                if (ticket_id or _ticket_exists(corr_key=key)) and _sev_gate_ok(sev):
                    site_id = (ImpactHelper.map_nodes_to_regions([node], inv_df)[1].get("by_node", {}).get(node, {}) or {}).get("site_id", "")
                    cur_latency = 0.0
                    try:
                        dfp = load_performance_csv(PERF_CSV_PATH)
                        if dfp is not None and "Network_Element" in dfp.columns and "Latency_ms" in dfp.columns:
                            m = dfp["Network_Element"].astype(str).str.strip() == str(node).strip()
                            if m.any():
                                cur_latency = float(dfp.loc[m, "Latency_ms"].iloc[0] or 0.0)
                    except Exception:
                        pass

                    action = {
                        "id": uuid.uuid4().hex,
                        "type": "reduce_latency",
                        "node": node,
                        "site_id": site_id,
                        "regions": regions or [],
                        "current_latency_ms": cur_latency,
                        "target_latency_ms": float(os.getenv("PERF_LAT_HIGH", "80")),
                        "alarm_type": at,
                        "alarm_id": payload.get("alarm_id", ""),
                        "correlation_id": corr,
                        "key": key,
                        "ticket_id": ticket_id,            # carry TT id
                        "severity": sev.strip().lower(),   # carry severity
                        "snow_id": sn_id,                  # incident id
                        "not_before": (dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=60)).isoformat(),
                        "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
                        "source": "bg-orchestrator"
                    }
                    try:
                        _safe_dir(CONFIG_QUEUE_PATH)
                        with open(CONFIG_QUEUE_PATH, "a", encoding="utf-8") as f:
                            f.write(json.dumps(action, ensure_ascii=False) + "\n")
                        ProcessFlow.agent("ConfigurationAgent", "enqueue_reduce_latency",
                                          key=key, node=node, site_id=site_id, correlation_id=corr, delay_sec=60)
                    except Exception as e:
                        ProcessFlow.log(4, "Failed to enqueue config for Latency Breached",
                                        key=key, node=node, error=str(e))
                else:
                    ProcessFlow.log(4, "Latency Breached: config enqueue skipped (ticket missing or non-critical)",
                                    key=key, node=node, severity=sev, ticket_id=ticket_id)

            # Related alarms patch
            if isinstance(res, dict):
                ticket_id = str(res.get("id") or res.get("ticket_id") or res.get("key") or res.get("url") or "").strip()
                old_rel_set = {(r.get("alarm_id", ""), r.get("alarm_type", ""), r.get("severity", "")) for r in (old_related or [])}
                new_related = []
                for r in (related_alarms or []):
                    tup = (r.get("alarm_id", ""), r.get("alarm_type", ""), r.get("severity", ""))
                    if tup not in old_rel_set:
                        new_related.append(r)
                if new_related and sn_id:
                    try:
                        sn_patch = ServiceNowAlarmClient.patch_related_alarms(sn_id, new_related)
                        ProcessFlow.log(5, "ServiceNow PATCH related alarms", key=key, node=node,
                                        snow_id=sn_id, related_count=len(new_related), result=sn_patch)
                    except Exception as e:
                        ProcessFlow.log(5, "ServiceNow PATCH failed", key=key, node=node,
                                        snow_id=sn_id, error=str(e))
                if new_related:
                    try:
                        patch_ticket_related(correlation_id=corr, related_alarms=new_related)
                        ProcessFlow.log(5, "Local ticket patched (related_alarms)", key=key, node=node,
                                        correlation_id=corr, related_count=len(new_related))
                    except Exception as e:
                        ProcessFlow.log(5, "Local ticket patch failed", key=key, node=node,
                                        correlation_id=corr, error=str(e))

        # Snapshot persist
        prev[key] = {
            "sig": new_sig,
            "severity": sev.lower(),
            "last_seen": dt.datetime.now(dt.timezone.utc).isoformat(),
            "regions": regions,
            "alarm_type": at,
            "node": node,
            "correlation_id": corr,
            "snow_id": (sn_id if changed else old.get("snow_id", "")),
            "posted_sig": (new_sig if (changed and did_post) else old.get("posted_sig", ())),
            "last_post_ts": (dt.datetime.now(dt.timezone.utc).isoformat()
                             if (changed and did_post) else old.get("last_post_ts")),
            "ticket_id": ticket_id or old.get("ticket_id", ""),
            "related_alarms": related_alarms,
            "has_critical": has_critical,
            "notified_sig": (new_sig if did_notify_incident else old.get("notified_sig", ())),
        }

    # (A) Disappeared keys -> resolve & clear SN
    active_keys = set(groups_now.keys())
    stale = [k for k in list(prev.keys()) if k not in active_keys]
    for k in stale:
        snapshot = prev.get(k, {})
        node = snapshot.get("node", "")
        regions = snapshot.get("regions", []) or []
        at = snapshot.get("alarm_type", "")
        corr = snapshot.get("correlation_id", "")

        ProcessFlow.agent("FaultAgent", "detect_clear", key=k, node=node)

        ProcessFlow.agent("tt_agent", "close_ticket", key=k, node=node, correlation_id=corr)
        try:
            res = close_ticket_external_by_key(k)
        except Exception as e:
            res = {"error": str(e)}

        ProcessFlow.agent("NotificationAgent", "send_resolution", key=k, node=node, regions=regions)
        res_payload = NotificationAgent.send_resolution(node=node, regions=regions,
                                                       alarm_type=at, correlation_id=corr)
        ProcessFlow.log(6, "Issue resolved & customer notified", key=k, node=node,
                        ticket_close_result=res, resolution_notification=res_payload)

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

        del prev[k]

    # (B) Critical cleared while group remains -> close now
    still_active = {k: v for k, v in prev.items() if k in active_keys}
    for k, snapshot in list(still_active.items()):
        if snapshot.get("has_critical", False) and not (groups_now.get(k, {}).get("has_critical", False)):
            node = snapshot.get("node", "")
            regions = snapshot.get("regions", []) or []
            at = snapshot.get("alarm_type", "")
            corr = snapshot.get("correlation_id", "")

            ProcessFlow.agent("FaultAgent", "detect_critical_clear", key=k, node=node)

            try:
                res = close_ticket_external_by_key(k)
            except Exception as e:
                res = {"error": str(e)}

            ProcessFlow.agent("NotificationAgent", "send_resolution", key=k, node=node, regions=regions)
            res_payload = NotificationAgent.send_resolution(node=node, regions=regions,
                                                            alarm_type=at, correlation_id=corr)
            ProcessFlow.log(6, "Critical resolved -> closing correlated alarms", key=k, node=node,
                            ticket_close_result=res, resolution_notification=res_payload)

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

            del prev[k]

    state["groups"] = prev
    return state

def _process_performance(state: Dict[str, Any], perf_force: bool = False) -> Dict[str, Any]:
    """
    Detect performance degradations, improvements, and recovery; deduped across restarts.
    """
    state.setdefault("perf", {})
    meta = state.setdefault("perf_meta", {"csv_mtime": 0.0, "csv_hash": ""})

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

    if (not perf_force) and (current_mtime <= last_mtime):
        return state
    if current_hash and (current_hash == last_hash):
        meta["csv_mtime"] = current_mtime
        state["perf_meta"] = meta
        return state

    dfp = load_performance_csv(PERF_CSV_PATH)
    perf_now = PerformanceAgent.detect_degradation(dfp)
    prev: Dict[str, Dict[str, Any]] = state["perf"]

    inv_df = _get_inventory()
    cust_all = _get_customers_enriched()

    def _canon_reason_keys(reasons: List[str]) -> Tuple[str, ...]:
        keys = []
        for r in reasons or []:
            base = r.split(":", 1)[0].strip().lower().replace(" ", "_").replace("-", "_")
            if base:
                keys.append(base)
        return tuple(sorted(set(keys)))

    SEV_RANK_PERF = {"critical": 3, "major": 2, "minor": 1, "ok": 0}
    PERF_IMPROVEMENT_DELTA = int(os.getenv("PERF_IMPROVEMENT_DELTA", "2"))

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
            pass

        new_sig = (score, sev, _canon_reason_keys(reasons))
        old = prev.get(key) or {}
        old_sig = tuple(old.get("sig") or ())
        notified_sig = tuple(old.get("notified_sig") or ())
        old_sev = (old.get("severity") or "").strip().lower()
        try:
            old_score = int(old_sig[0]) if old_sig else 0
        except Exception:
            old_score = 0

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

        old_rank = SEV_RANK_PERF.get(old_sev, 0)
        new_rank = SEV_RANK_PERF.get(sev, 0)
        sev_improved = new_rank < old_rank
        score_improved = (old_sig and (old_score >= score + max(1, PERF_IMPROVEMENT_DELTA)))
        changed = (old == {}) or (old_sig != new_sig)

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

            notified_sig = new_sig

        prev[key] = {
            "sig": new_sig,
            "notified_sig": notified_sig,
            "severity": sev,
            "last_seen": dt.datetime.now(dt.timezone.utc).isoformat(),
            "regions": regions,
            "node": node,
            "site_id": site_id,
        }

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

    meta["csv_mtime"] = current_mtime
    meta["csv_hash"] = current_hash
    state["perf_meta"] = meta
    state["perf"] = prev
    return state
def _iter_new_config_actions(queue_path: str, processed_ids: Set[str]):
    """
    Yield only new (unprocessed) config actions from the JSONL queue file.
    Enforces a 'not_before' timestamp so actions execute only after the configured delay.
    """
    if not os.path.exists(queue_path):
        return
    now_utc = dt.datetime.now(dt.timezone.utc)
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
                # --- NEW: delayed execution gate ---
                nb = obj.get("not_before", "")
                if nb:
                    try:
                        nb_dt = pd.to_datetime(nb, errors="coerce", utc=True)
                        if not pd.isna(nb_dt) and nb_dt.to_pydatetime() > now_utc:
                            continue  # too early: wait until next poll
                    except Exception:
                        pass
                yield obj
    except Exception as e:
        logging.warning(f"[bg-orch] config queue read failed: {e}")
        return


def _process_config_queue(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Consume new config actions and apply changes (e.g., reduce_latency, manual_intervention).

    Minimal logging: we log a single 'scan_config_queue' only when actions are
    actually due (i.e., past their not_before timestamp). No per-poll heartbeat.
    """
    # Maintain processed action ids
    cfg = state.setdefault("config", {"processed_ids": []})
    seen: Set[str] = set(cfg.get("processed_ids") or [])

    # --- NEW: collect due actions up-front (materialize the generator) ---
    due_actions = list(_iter_new_config_actions(CONFIG_QUEUE_PATH, seen) or [])

    # --- NEW: log only when there is something to do ---
    if CFG_SCAN_LOG in {"min", "verbose"} and due_actions:
        ProcessFlow.agent(
            "Configurationagent", "scan_config_queue",
            path=CONFIG_QUEUE_PATH, due=len(due_actions)
        )

    # proceed with normal processing (existing logic continues below)
    for action_raw in due_actions:
        action = _bind_action_to_alarm_ticket(state, action_raw)
        a_type = (action.get("type") or "").lower().strip()
        node = action.get("node") or ""
        site_id = action.get("site_id") or ""
        regions = action.get("regions") or []
        cur_lat = float(action.get("current_latency_ms") or 0.0)
        tgt_lat = float(action.get("target_latency_ms") or 0.0)
        aid = str(action.get("id") or "").strip()


        if a_type == "manual_intervention":
            alarm_type = action.get("alarm_type") or ""
            alarm_id = (action.get("alarm_id") or "").strip()
            corr = action.get("correlation_id", "")
            key = action.get("key", "")
            snow_alarm_sysid = (action.get("snow_id") or "").strip()  # TMF alarm sys-id (not shown)
            ticket_id = (action.get("ticket_id") or "").strip()
            sev = (action.get("severity") or "").strip().lower() or "critical"
            reason = action.get("reason") or "Automated remediation unsupported for this alarm type"

            # --- Backfill identity from ledger if missing ---
            if not alarm_id or not alarm_type or not site_id:
                from_ledger = _ledger_get_alarm_fields_by_corr(key, corr)
                alarm_id   = alarm_id   or from_ledger.get("alarm_id", "") or ""
                alarm_type = alarm_type or from_ledger.get("alarm_type", "") or ""
                site_id    = site_id    or from_ledger.get("site_id", "") or ""
                node       = node or from_ledger.get("node", "") or node

            # Resolve site_id from inventory as last resort
            if not site_id:
                site_id = _resolve_site_id(node)

            # Instrumentation so we can see what we actually checked
            ProcessFlow.log(
                6, "ManualIntervention identity",
                key=key, node=node, site_id=site_id, alarm_id=alarm_id, alarm_type=alarm_type, severity=sev
            )

            # --- Decide if we should escalate ---
            # Rule:
            #   A) If identity is COMPLETE (alarm_id & alarm_type present) -> use STRICT CSV check.
            #      - If exact alarm is ACTIVE & CRITICAL -> escalate
            #      - Else -> suppress
            #   B) If identity is PARTIAL -> FAIL-OPEN if the ledger ticket is OPEN -> escalate
            #      (prevents false suppression when fields are missing / race conditions)
            identity_complete = bool(alarm_id and alarm_type)

            escalate = False
            if identity_complete:
                is_active_exact = _alarm_is_active_exact(node=node, site_id=site_id, alarm_id=alarm_id, alarm_type=alarm_type)
                escalate = bool(is_active_exact)
                ProcessFlow.agent("ConfigurationAgent", "manual_intervention.strict_gate",
                                key=key, node=node, site_id=site_id, alarm_id=alarm_id,
                                alarm_type=alarm_type, active_exact=bool(is_active_exact))
            else:
                # Partial identity -> rely on ledger TT status
                escalate = _ledger_ticket_status_is_open(key, corr)
                ProcessFlow.agent("ConfigurationAgent", "manual_intervention.partial_identity",
                                key=key, node=node, site_id=site_id, alarm_id=alarm_id, alarm_type=alarm_type,
                                ticket_open=bool(escalate))

            if not escalate:
                ProcessFlow.log(
                    6, "Manual intervention suppressed",
                    key=key, node=node, site_id=site_id, alarm_id=alarm_id, alarm_type=alarm_type,
                    identity_complete=identity_complete
                )
                # Mark processed and persist (no escalation)
                seen.add(aid)
                cfg["processed_ids"] = sorted(list(seen))
                state["config"] = cfg
                continue

            # Resolve assignment group (decision func -> inv/env/default)
            assigned_group_resolved = _resolve_assigned_group(
                node=node, alarm_type=alarm_type, regions=regions, site_id=site_id, inv_df=_get_inventory()
            )

            # Ticket existence gate
            tt_exists = bool(ticket_id) or _ticket_exists(corr_key=key, ticket_id=ticket_id)
            if tt_exists:
                try:
                    # Resolve INC number (prefer ledger; fallback SN lookup by alarm_id)
                    inc_id = _resolve_incident_id_for_action(key, corr, alarm_id)

                    notif = NotificationAgent.send_manual_intervention(
                        node=node,
                        site_id=site_id,
                        regions=regions,
                        severity=sev,
                        alarm_type=alarm_type,
                        correlation_id=corr,
                        incident_id=inc_id,            # INC number presented to users
                        assigned_group=assigned_group_resolved,
                        reason=reason,
                    )
                    ProcessFlow.agent("Routing", "assignment_group_resolved",
                                    key=key, node=node, alarm_type=alarm_type, assigned_group=assigned_group_resolved)
                    ProcessFlow.log(
                        6, "Manual intervention notification sent (timer)",
                        key=key, node=node, correlation_id=corr, notification=notif
                    )
                except Exception as e:
                    ProcessFlow.log(
                        6, "Manual intervention notification failed",
                        key=key, node=node, correlation_id=corr, error=str(e)
                    )
            else:
                ProcessFlow.log(
                    6, "Manual intervention skipped (no ticket)",
                    key=key, node=node, severity=sev, ticket_id=ticket_id
                )

            # Mark processed and persist (manual_intervention)
            seen.add(aid)
            cfg["processed_ids"] = sorted(list(seen))
            state["config"] = cfg
            continue

        # --- BRANCH: reduce_latency (LB only) ---
        ProcessFlow.agent("ConfigurationAgent", "apply_latency_fix",
                          node=node, site_id=site_id, config_action=a_type)
        if a_type == "reduce_latency":
            # Attempt remediation
            result = {}
            failed = False
            err_msg = ""
            try:
                result = ConfigurationAgent.reduce_latency(
                    node=node, site_id=site_id, regions=regions,
                    current_latency_ms=cur_lat, target_latency_ms=tgt_lat,
                    perf_csv_path=PERF_CSV_PATH if CFG_APPLY_TO_PERF_CSV else ""
                )
                new_lat = float(result.get("new_latency_ms", result.get("current_latency_ms", cur_lat)) or cur_lat)
                failed = (new_lat > tgt_lat)
            except Exception as e:
                failed = True
                err_msg = str(e)

            ProcessFlow.agent(
                "Orchestrator", "config.latency_result",
                node=node, site_id=site_id,
                status=("failed" if failed else "success"),
                delta_ms=max(0.0, (result.get("current_latency_ms", cur_lat) or cur_lat)
                             - (result.get("new_latency_ms", cur_lat) or cur_lat)),
                error=err_msg
            )
            ProcessFlow.log(
                7, "Latency remediation attempt complete",
                node=node, site_id=site_id, result=result, failed=failed, error=err_msg
            )

            # Linkage
            alarm_type = action.get("alarm_type") or "Latency Breached"
            alarm_id = (action.get("alarm_id") or "").strip()
            corr = action.get("correlation_id", "")
            key = action.get("key", "")
            snow_alarm_sysid = (action.get("snow_id") or "").strip()
            ticket_id = (action.get("ticket_id") or "").strip()
            sev = (action.get("severity") or "").strip().lower() or "critical"

            # If linkage missing, try bind again
            if not corr or not key or not snow_alarm_sysid or not ticket_id:
                bound = _bind_action_to_alarm_ticket(state, action)
                corr = bound.get("correlation_id", corr)
                key = bound.get("key", key)
                snow_alarm_sysid = bound.get("snow_id", snow_alarm_sysid)
                ticket_id = bound.get("ticket_id", ticket_id)
                sev = (bound.get("severity", sev) or sev)

            if not failed:
                # SUCCESS: clear ONLY this LB related-alarm in ServiceNow
                if snow_alarm_sysid:
                    try:
                        if hasattr(ServiceNowAlarmClient, "patch_related_alarm_state"):
                            ServiceNowAlarmClient.patch_related_alarm_state(
                                snow_id=snow_alarm_sysid,
                                alarm_id=alarm_id,
                                alarm_type=alarm_type,
                                status="CLEARED"
                            )
                            ProcessFlow.log(
                                6, "ServiceNow related alarm marked CLEARED (by id+type)",
                                node=node, snow_id=snow_alarm_sysid, correlation_id=corr,
                                alarm_id=alarm_id, alarm_type=alarm_type
                            )
                        else:
                            delta = [{"alarm_id": alarm_id, "alarm_type": alarm_type, "status": "CLEARED"}] if alarm_id else \
                                    [{"alarm_type": alarm_type, "status": "CLEARED"}]
                            _ = ServiceNowAlarmClient.patch_related_alarms(snow_alarm_sysid, delta)
                            ProcessFlow.log(
                                6, "ServiceNow related alarms patched (fallback)",
                                node=node, snow_id=snow_alarm_sysid, correlation_id=corr, patch=delta
                            )
                    except Exception as e:
                        ProcessFlow.log(
                            6, "ServiceNow related alarm clear failed",
                            node=node, snow_id=snow_alarm_sysid, correlation_id=corr, error=str(e)
                        )

                # CSV: clear rows for THIS alarm on THIS node only
                try:
                    _clear_alarm_in_csv(ALARMS_CSV_PATH, correlation_id=corr, node=node,
                                        alarm_type=alarm_type, alarm_id=alarm_id)
                    ProcessFlow.log(
                        6, "Alarm CSV updated to Cleared (specific alarm)",
                        node=node, correlation_id=corr, alarm_type=alarm_type, alarm_id=alarm_id
                    )
                except Exception as e:
                    ProcessFlow.log(
                        6, "Alarm CSV clear failed",
                        node=node, correlation_id=corr, error=str(e)
                    )

                # If no other active & critical alarms remain for this incident/node, clear SN incident & close TT
                can_close = bool(snow_alarm_sysid) and _close_ticket_if_no_active_on_ticket(
                    state, snow_id=snow_alarm_sysid, node=node, exclude_key=key
                )
                if can_close:
                    # Clear SN incident
                    if snow_alarm_sysid:
                        try:
                            ServiceNowAlarmClient.clear_via_post(
                                snow_alarm_sysid,
                                clear_system_id=os.getenv("SN_CLEAR_SYSTEM_ID", "VFUK_AI_AGENT"),
                                clear_user_id=os.getenv("SN_CLEAR_USER_ID", "vfuk_ai"),
                            )
                            ProcessFlow.log(
                                6, "ServiceNow incident cleared (no remaining alarms)",
                                node=node, snow_id=snow_alarm_sysid, correlation_id=corr
                            )
                        except Exception as e:
                            ProcessFlow.log(
                                6, "ServiceNow incident clear failed",
                                node=node, snow_id=snow_alarm_sysid, correlation_id=corr, error=str(e)
                            )

                    # Close local TT
                    try:
                        if key:
                            _ = close_ticket_external_by_key(key)
                        else:
                            per_key = json.dumps([node, alarm_id or "", alarm_type],
                                                 ensure_ascii=False, separators=(',', ':'))
                            _ = close_ticket_external_by_key(per_key)
                        ProcessFlow.log(
                            6, "Local ticket closed (no remaining alarms)",
                            key=key, node=node, correlation_id=corr
                        )
                    except Exception as e:
                        ProcessFlow.log(
                            6, "Local ticket close failed",
                            key=key, node=node, correlation_id=corr, error=str(e)
                        )

                    # Resolution notification (group-level)
                    try:
                        res_payload = NotificationAgent.send_resolution(
                            node=node, regions=regions, alarm_type="correlated_incident", correlation_id=corr
                        )
                        ProcessFlow.log(
                            6, "Issue resolved & customer notified (incident)",
                            key=key, node=node, resolution_notification=res_payload
                        )
                    except Exception as e:
                        ProcessFlow.log(
                            6, "Resolution notification failed",
                            key=key, node=node, error=str(e)
                        )
                else:
                    ProcessFlow.log(
                        6, "Partial resolution (other alarms still active); ticket left open",
                        key=key, node=node, snow_id=snow_alarm_sysid
                    )

            else:
                # FAILURE: Manual Intervention ONLY if TT exists
                tt_exists = bool(ticket_id) or _ticket_exists(corr_key=key, ticket_id=ticket_id)
                if tt_exists:
                    try:
                        assigned_group_resolved = _resolve_assigned_group(
                            node=node, alarm_type=alarm_type, regions=regions, site_id=site_id, inv_df=_get_inventory()
                        )
                        inc_id = _resolve_incident_id_for_action(key, corr, alarm_id)

                        notif = NotificationAgent.send_manual_intervention(
                            node=node,
                            site_id=site_id,
                            regions=regions,
                            severity=sev if sev else "major",
                            alarm_type=alarm_type,
                            correlation_id=corr,
                            incident_id=inc_id,             # INC number
                            assigned_group=assigned_group_resolved,
                            reason=err_msg or "Remediate Agent couldn't resolve; human intervention required",
                        )
                        ProcessFlow.agent("Routing", "assignment_group_resolved",
                                          key=key, node=node, alarm_type=alarm_type, assigned_group=assigned_group_resolved)
                        ProcessFlow.log(
                            6, "Manual intervention notification sent",
                            key=key, node=node, correlation_id=corr, notification=notif
                        )
                    except Exception as e:
                        ProcessFlow.log(
                            6, "Manual intervention notification failed",
                            key=key, node=node, correlation_id=corr, error=str(e)
                        )
                else:
                    ProcessFlow.log(
                        6, "Manual intervention skipped (no ticket)",
                        key=key, node=node, severity=sev, ticket_id=ticket_id
                    )

            # Mark processed and persist (reduce_latency)
            seen.add(aid)
            cfg["processed_ids"] = sorted(list(seen))
            state["config"] = cfg

        else:
            # Unknown action type
            ProcessFlow.log(7, "Unknown config action (skipped)", node=node, site_id=site_id, action=a_type)
            seen.add(aid)
            cfg["processed_ids"] = sorted(list(seen))
            state["config"] = cfg

    return state

def run_daemon() -> None:
    """
    Background loop:
      • Watches alarms/performance CSVs for changes.
      • On alarms CSV change -> _process_change(...)
      • On performance CSV change -> _process_performance(..., perf_force=True)
      • ALWAYS (each cycle):
          - _process_config_queue(state)   # 2-min defer inside
          - _process_alarm_timers(state)   # manual-intervention notifications for non-latency alarms
      • Persists state and sleeps POLL_INTERVAL_SEC seconds.
    """
    logging.info(
        f"[bg-orch] Watching alarms={ALARMS_CSV_PATH} & performance={PERF_CSV_PATH} "
        f"every {POLL_INTERVAL_SEC:.0f}s"
    )

    # Load persisted state (includes groups, perf, perf_meta, config, etc.)
    state = _load_state()

    # Initialize last-processed mtimes
    last_alarm_mtime = 0.0
    # Use the persisted perf mtime to avoid reprocessing on restarts if content unchanged
    try:
        last_perf_mtime = float(state.get("perf_meta", {}).get("csv_mtime", 0.0))
    except Exception:
        last_perf_mtime = 0.0

    while True:
        try:
            alarm_changed = False
            perf_changed = False

            # --- Check alarms CSV mtime (best-effort) ---
            try:
                if os.path.exists(ALARMS_CSV_PATH):
                    m_alarm = os.path.getmtime(ALARMS_CSV_PATH)
                    if m_alarm > last_alarm_mtime:
                        alarm_changed = True
                        last_alarm_mtime = m_alarm
            except Exception:
                logging.exception("[bg-orch] Failed to stat alarms CSV")

            # --- Check performance CSV mtime (best-effort) ---
            try:
                if os.path.exists(PERF_CSV_PATH):
                    m_perf = os.path.getmtime(PERF_CSV_PATH)
                    if m_perf > last_perf_mtime:
                        perf_changed = True
                        last_perf_mtime = m_perf
            except Exception:
                logging.exception("[bg-orch] Failed to stat performance CSV")

            # --- Process alarms flow if alarms CSV changed ---
            if alarm_changed:
                ProcessFlow.agent(
                    "FaultAgent",
                    "detect_alarms",
                    details="Alarms CSV mtime changed; scanning for Active alarms",
                    path=ALARMS_CSV_PATH,
                )
                
                try:
                    state = _process_performance(state, perf_force=True)
                except Exception as e:
                    logging.exception(f"[bg-orch] forced _process_performance failed: {e}")

                try:
                    df = load_alarms_csv(ALARMS_CSV_PATH)  # normalized & parsed by tools.alarm_loader
                    state = _process_change(df, state)      # alarms flow (Log steps 1..6)
                except Exception as e:
                    logging.exception(f"[bg-orch] _process_change failed: {e}")

            # --- Process performance flow if performance CSV changed ---
            if perf_changed:
                ProcessFlow.agent(
                    "PerformanceAgent",
                    "detect_file_change",
                    path=PERF_CSV_PATH,
                    details="Performance CSV mtime changed; scanning for degradations",
                )
                try:
                    # Force processing this cycle; _process_performance will still de-dupe notifications by signature
                    state = _process_performance(state, perf_force=True)
                except Exception as e:
                    logging.exception(f"[bg-orch] _process_performance failed: {e}")

            # --- ALWAYS evaluate configuration queue (2-minute defer lives inside the function) ---
            try:
                ProcessFlow.agent("ConfigurationAgent", "scan_config_queue", path=CONFIG_QUEUE_PATH)
                state = _process_config_queue(state)
            except Exception as e:
                logging.exception(f"[bg-orch] _process_config_queue failed: {e}")

            # --- ALWAYS evaluate manual timers for non-latency alarms (fires manual notifications after defer window) ---
            try:
                state = _process_alarm_timers(state)
            except Exception as e:
                logging.exception(f"[bg-orch] _process_alarm_timers failed: {e}")

            # --- Persist updated state every cycle ---
            try:
                _save_state(state)
            except Exception as e:
                logging.exception(f"[bg-orch] Failed to save state: {e}")

            # --- Sleep until next poll ---
            time.sleep(POLL_INTERVAL_SEC)

        except KeyboardInterrupt:
            print("\n[bg-orch] Stopped by user.")
            break
        except Exception as e:
            logging.exception(f"[bg-orch] Loop error: {e}")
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

