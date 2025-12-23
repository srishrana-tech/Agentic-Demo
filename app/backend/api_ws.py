 
# api_ws.py — FastAPI wrapper that runs the orchestrator in-process (no subprocess),
# preloads datasets, and streams real-time flow events via the orchestrator logger.
import sys
from pathlib import Path
import os
import json
import uuid
import time
import asyncio
import contextlib
import logging
import re
from typing import Any, Dict, Optional, List, Tuple, Union, Set
from datetime import datetime, timezone
from collections import deque
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Body, Request
from fastapi.responses import JSONResponse
from fastapi.responses import StreamingResponse, PlainTextResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import aiofiles
# ---- Import orchestrator + dataset utils from your main.py ----


from main import (
    graph,
    load_alarms_csv,
    nodes_from_alarms,
    load_performance_csv_local,
    load_inventory_csv_local,
    load_customers_csv_local,
    enhance_customer_df,
    _union_nodes_by_name,
    reset_chat_history,           # ← add this
    # chat_history,               # ← optional (for a count endpoint)
)
# ---------------------------- App & CORS ----------------------------
app = FastAPI(title="OSS Agent API (in-process)", version="3.2")

def _parse_bool(val: Optional[str], default: bool = False) -> bool:
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "t", "yes", "y", "on"}

CORS_ALLOW_ORIGINS = [
    o.strip() for o in os.getenv(
        "CORS_ALLOW_ORIGINS",
        os.getenv("CORS_ALLOW_ORIGIN", "http://localhost:5173,http://localhost:8080")
    ).split(",") if o.strip()
]
CORS_ALLOW_CREDENTIALS = _parse_bool(os.getenv("CORS_ALLOW_CREDENTIALS", "true"), True)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOW_ORIGINS if CORS_ALLOW_ORIGINS != ["*"] or not CORS_ALLOW_CREDENTIALS else ["http://localhost:9200"],
    allow_credentials=CORS_ALLOW_CREDENTIALS,
    allow_methods=["*"],
    allow_headers=["*"],
)
# ---- WebSocket Hub for Events (from server.py) ----
class WSClient:
    def __init__(self, ws: WebSocket, channel: str):
        self.ws = ws
        self.channel = channel

class Hub:
    def __init__(self):
        self.clients: Set[WSClient] = set()
        self.lock = asyncio.Lock()
    async def register(self, ws: WebSocket, channel: str):
        await ws.accept()
        async with self.lock:
            self.clients.add(WSClient(ws, channel))
    async def unregister(self, ws: WebSocket):
        async with self.lock:
            self.clients = {c for c in self.clients if c.ws is not ws}
    async def broadcast(self, message: Dict[str, Any], channel: Optional[str] = None):
        data = json.dumps(message, separators=(",", ":"), ensure_ascii=False)
        for c in list(self.clients):
            try:
                if channel in (None, "all") or c.channel in ("all", channel):
                    await c.ws.send_text(data)
            except Exception:
                await self.unregister(c.ws)

hub = Hub()

# ---- Runtime state for edge durations ----
ActiveAction = Dict[str, Any]  # {agent_id, started_ts}
active_actions: Dict[str, ActiveAction] = {}

# ---- Helpers: mapping & shaping for UI components ----
AGENT_TO_NODE = {
    "Orchestrator": "orchestrator",
    "FaultAgent": "fault_agent",
    "PerformanceAgent": "performance_agent",
    "CustomerAgent": "customer_agent",
    "NotificationAgent": "notification_agent",  # mapped to your diagram's node id
    "InventoryAgent": "inventory_agent",
    "DataFlowAgent": "data_flow_agent",
    "TicketImgAgent" : "ticketing_agent",
    "tt_agent": "ticketing_agent",
    "ConfigurationAgent": "configuration_agent",
}

def now_hms() -> str:
    return datetime.now().astimezone().strftime("%H:%M:%S")

def iso_utc(ts_str: Optional[str]) -> str:
    try:
        # if input is ISO8601 with timezone
        dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00")) if ts_str else datetime.now(timezone.utc)
    except Exception:
        dt = datetime.now(timezone.utc)
    return dt.isoformat()

def req_id_from_key(key_list: List[str]) -> str:
    # e.g., ["perf","eNodeB_280"] -> "perf:eNodeB_280"
    safe = [str(x) for x in key_list]
    return ":".join(safe)

def mk_log_entry(
    *,
    id_: str,
    level: str,
    category: str,
    source: str,
    message: str,
    details: Optional[str],
    request_id: Optional[str],
    timestamp_iso: Optional[str],
    duration_ms: Optional[int] = None,
) -> Dict[str, Any]:
    # Match OrchestratorLogs.tsx expected shape
    return {
        "id": id_,
        "timestamp": datetime.fromisoformat(timestamp_iso.replace("Z", "+00:00")).strftime("%H:%M:%S")
            if timestamp_iso else now_hms(),
        "level": level,  # "info" | "warning" | "error" | "success" | "debug"
        "category": category,  # "orchestrator" | "agent" | "system" | "network" | "database"
        "source": source,
        "message": message,
        "details": details,
        "duration": duration_ms,
        "requestId": request_id,
    }

def mk_graph_delta(
    *,
    request_id: str,
    node_updates: List[Dict[str, Any]],
    edge_updates: List[Dict[str, Any]]
) -> Dict[str, Any]:
    # Match AgentDiagram props { requestId, nodeUpdates[], edgeUpdates[] }
    return {
        "requestId": request_id,
        "nodeUpdates": node_updates,  # [{ nodeId, status }]
        "edgeUpdates": edge_updates,  # [{ from, to, status, reason?, elapsed_ms? }]
    }

# ---- Plain-text log parsers for your given format ----
RE_AGENT = re.compile(
    r"^\s*(?P<ts>\S+)\s+AGENT=(?P<agent>[A-Za-z_]+)\s+ACTION=(?P<action>[\w.\-]+)\s+key=(?P<key>\[.*?\])\s+node=(?P<node>\S+)"
)
RE_LOG = re.compile(
    r"^\s*(?P<ts>\S+)\s+Log\s+(?P<step>\d+)\s*\-\s*(?P<msg>.+?)\s+key=(?P<key>\[.*?\])\s+node=(?P<node>\S+)"
)

def parse_key_list(key_json: str) -> List[str]:
    try:
        return json.loads(key_json)
    except Exception:
        # Fallback for any malformed list: strip [ ] and split by comma
        k = key_json.strip().strip("[]")
        return [x.strip().strip("'\"") for x in k.split(",") if x.strip()]

def to_node_id(agent_name: str) -> str:
    return AGENT_TO_NODE.get(agent_name, agent_name.strip().lower())

# ---- Transformers: agent line -> graph+log; log line -> log + finish previous edge ----

def handle_agent_line(m: re.Match) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    ts = m.group("ts")
    agent_name = m.group("agent")
    action = m.group("action")
    key_list = parse_key_list(m.group("key"))
    node = m.group("node")

    request_id = req_id_from_key(key_list)
    node_id = to_node_id(agent_name)

    # Close previous running action for this requestId (if any)
    finished_edge = None
    prev = active_actions.get(request_id)
    if prev:
        elapsed = int((time.time() - prev["started_ts"]) * 1000)
        finished_edge = mk_graph_delta(
            request_id=request_id,
            node_updates=[{"nodeId": prev["agent_id"], "status": "success"}],
            edge_updates=[{"from": "orchestrator", "to": prev["agent_id"], "status": "finished", "elapsed_ms": elapsed}],
        )

    # Start new action -> node running, edge started
    active_actions[request_id] = {"agent_id": node_id, "started_ts": time.time()}
    graph = mk_graph_delta(
        request_id=request_id,
        node_updates=[{"nodeId": "orchestrator", "status": "running"},
                      {"nodeId": node_id, "status": "running"}],
        edge_updates=[{"from": "orchestrator", "to": node_id, "status": "started", "reason": action}],
    )

    # Brief log line for the list
    details = f'key={key_list} node={node} action={action}'
    log = mk_log_entry(
        id_=f"LOG-{int(time.time()*1000)}",
        timestamp_iso=ts,
        level="info",
        category="agent",
        source=agent_name,
        message=action,
        details=details,
        request_id=request_id,
    )

    # Prefer to emit "finished" (prev step) first if present
    if finished_edge:
        return {"type": "graph", "data": finished_edge}, {"type": "graph", "data": graph}, {"type": "log", "data": log}
    return {"type": "graph", "data": graph}, None, {"type": "log", "data": log}


def handle_log_line(m: re.Match) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    ts = m.group("ts")
    step = int(m.group("step"))
    msg = m.group("msg").strip()
    key_list = parse_key_list(m.group("key"))
    node = m.group("node")
    request_id = req_id_from_key(key_list)

    # Finish any currently running action on this req
    graph = None
    prev = active_actions.pop(request_id, None)
    if prev:
        elapsed = int((time.time() - prev["started_ts"]) * 1000)
        graph = mk_graph_delta(
            request_id=request_id,
            node_updates=[{"nodeId": prev["agent_id"], "status": "success"}, {"nodeId": "orchestrator", "status": "success"}],
            edge_updates=[{"from": "orchestrator", "to": prev["agent_id"], "status": "finished", "elapsed_ms": elapsed}],
        )

    level = "success" if step >= 3 else "info"
    log = mk_log_entry(
        id_=f"LOG-{int(time.time()*1000)}",
        timestamp_iso=ts,
        level=level,
        category="orchestrator",
        source="Orchestrator",
        message=msg,
        details=f"key={key_list} node={node} step={step}",
        request_id=request_id,
    )
    return graph and {"type": "graph", "data": graph}, {"type": "log", "data": log}

# ---- Warm datasets (loaded once) ----
ALARMS: List[Dict[str, Any]] = []
PERF: List[Dict[str, Any]] = []
INV: List[Dict[str, Any]] = []
CUST: List[Dict[str, Any]] = []
NODES: List[Dict[str, Any]] = []

def _load_all_datasets() -> None:
    """Load CSVs once and prepare records + derived nodes."""
    global ALARMS, PERF, INV, CUST, NODES
    alarms_csv = os.getenv("ALARMS_CSV_PATH", "data/ran_network_alarms.csv")
    perf_csv = os.getenv("PERFORMANCE_CSV_PATH", "data/ran_network_performance.csv")
    inv_csv = os.getenv("INVENTORY_CSV_PATH", "data/ran_network_inventory.csv")
    cust_csv = os.getenv("CUSTOMERS_CSV_PATH", "data/mobile_customers_usa_by_region.csv")

    # Alarms
    alarms_df = load_alarms_csv(alarms_csv)
    ALARMS = alarms_df.to_dict(orient="records") if alarms_df is not None else []

    # Performance
    perf_df = load_performance_csv_local(perf_csv)
    PERF = perf_df.to_dict(orient="records") if perf_df is not None else []

    # Inventory
    inv_df = load_inventory_csv_local(inv_csv)
    INV = inv_df.to_dict(orient="records") if inv_df is not None else []

    # Customers (enrich)
    cust_df_raw = load_customers_csv_local(cust_csv)
    cust_df = enhance_customer_df(cust_df_raw) if cust_df_raw is not None else None
    CUST = cust_df.to_dict(orient="records") if cust_df is not None else []

    # Derived nodes from alarms + union with perf/inv
    derived_nodes = nodes_from_alarms(alarms_df) if alarms_df is not None else []
    NODES = _union_nodes_by_name(derived_nodes, PERF, INV)


def _build_initial_state(user_input: str, session_id: str, request_id: Optional[str]) -> Dict[str, Any]:
    """Create the initial AgentState payload for graph.invoke."""
    return {
        "user_input": user_input,
        "session_id": session_id,
        "request_id": request_id,  # pre-seed to correlate, if used
        "nodes": NODES,
        "alarms": ALARMS,
        "performance_records": PERF,
        "inventory_records": INV,
        "customer_records": CUST,
    }

# ---------------------------- Lifespan ----------------------------
@app.on_event("startup")
def _startup():
    _load_all_datasets()
    app.state.ready = True

@app.on_event("shutdown")
def _shutdown():
    app.state.ready = False
    # Gracefully stop simulator if running
    try:
        loop = asyncio.get_event_loop()
        if sim_state.proc and sim_state.proc.returncode is None:
            loop.run_until_complete(stop_simulator())
    except Exception:
        pass

# ---------------------------- Utilities ----------------------------
async def _invoke_graph(initial_state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Run graph.invoke in a thread so we don't block the event loop.
    Your graph.invoke is synchronous; this keeps FastAPI responsive.
    """
    return await asyncio.to_thread(graph.invoke, initial_state)

# ---------------------------- Health & reload ----------------------------
@app.get("/healthz")
async def health():
    return {
        "ok": bool(getattr(app.state, "ready", False)),
        "version": app.version,
        "events_clients": len(hub.clients),
        "datasets": {
            "alarms": len(ALARMS),
            "performance": len(PERF),
            "inventory": len(INV),
            "customers": len(CUST),
            "nodes": len(NODES),
        },
    }

@app.post("/reload")
async def reload_datasets():
    """Reload CSVs on demand without restarting the API."""
    _load_all_datasets()
    return {
        "reloaded": True,
        "datasets": {
            "alarms": len(ALARMS),
            "performance": len(PERF),
            "inventory": len(INV),
            "customers": len(CUST),
            "nodes": len(NODES),
        },
    }

# ---------------------------- GET /notifications ----------------------------

def _notifications_path() -> str:
    path = os.getenv("NOTIFICATIONS_LOG", "logs/notifications.jsonl")
    return os.path.expanduser(os.path.expandvars(path))

@app.get("/notifications")
async def get_notifications(format: str = "ndjson", limit: int = 200):
    """
    Return notifications from the JSONL file.
    - format=ndjson (default): raw lines (NDJSON) as text/plain
    - format=json: array of parsed JSON objects
    - limit: tail N lines (default 200)
    """
    path = _notifications_path()
    lines: List[str] = []
    try:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                dq = deque(f, maxlen=max(1, int(limit)))
                lines = list(dq)
        else:
            lines = []
    except Exception:
        # Fail open: return empty
        lines = []

    if (format or "").strip().lower() == "json":
        out: List[Dict[str, Any]] = []
        for ln in lines:
            try:
                obj = json.loads(ln)
                if isinstance(obj, dict):
                    out.append(obj)
            except Exception:
                # skip malformed lines
                pass
        return JSONResponse(content=out)

    # Default: raw NDJSON (serve as text/plain so browsers render instead of download)
    ndjson_text = "".join(lines)
    return PlainTextResponse(content=ndjson_text, media_type="text/plain; charset=utf-8")

# ---------------------------- POST /run (non-stream) ----------------------------
@app.post("/run")
async def run_once(body: Dict[str, Any] = Body(..., example={"session_id": "web_session", "user_input": "Show open tickets"})):
    user_input = (body.get("user_input") or "").strip()
    if not user_input:
        return JSONResponse(status_code=400, content={"error": "user_input is required"})
    session_id = (body.get("session_id") or "web_session").strip() or "web_session"
    request_id = f"req-{uuid.uuid4().hex[:12]}"
    init = _build_initial_state(user_input=user_input, session_id=session_id, request_id=request_id)
    output = await _invoke_graph(init)
    # 'output' is the dict returned by finalize_agent in main.py (includes 'result', 'trace', etc.)
    return JSONResponse(content={"output": output})

# ---------------------------- WS /ws/chat (streaming with logger tap) ----------------------------

# --- WS /ws/performance (performance KPIs streaming) --------------------------
from fastapi import Query
from pathlib import Path

def _perf_csv_path() -> str:
    return os.path.expanduser(os.path.expandvars(
        os.getenv("PERFORMANCE_CSV_PATH", "data/ran_network_performance.csv")
    ))

def _parse_iso_or_epoch(val: Optional[str]) -> Optional[float]:
    if not val:
        return None
    s = val.strip()
    try:
        # epoch seconds
        return float(s)
    except Exception:
        pass
    try:
        # ISO8601 -> epoch seconds (UTC if 'Z')
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return dt.timestamp()
    except Exception:
        return None

def _filter_perf_rows(rows: List[Dict[str, Any]],
                      node: Optional[str],
                      kpis: Optional[Set[str]],
                      since_epoch: Optional[float]) -> List[Dict[str, Any]]:
    out = []
    for r in rows:
        if node:
            # Accept common field names; fall back to any 'node' in record
            rn = (r.get("node") or r.get("name") or r.get("NE") or "")
            if rn != node:
                continue
        if since_epoch is not None:
            ts = r.get("timestamp")
            t_epoch = None
            # support epoch numeric or ISO str
            if isinstance(ts, (int, float)):
                t_epoch = float(ts)
            elif isinstance(ts, str):
                t_epoch = _parse_iso_or_epoch(ts)
            if t_epoch is None or t_epoch <= since_epoch:
                continue
        # reduce to requested KPIs (+ node, timestamp always kept)
        if kpis:
            keep = {"timestamp": r.get("timestamp"),
                    "node": r.get("node") or r.get("name") or r.get("NE")}
            for k in kpis:
                if k in r:
                    keep[k] = r[k]
            out.append(keep)
        else:
            out.append(r)
    return out

async def _send_json(ws: WebSocket, obj: Any):
    await ws.send_text(json.dumps(obj, separators=(",", ":"), ensure_ascii=False))

@app.websocket("/ws/performance")
async def ws_performance(
    ws: WebSocket,
    node: Optional[str] = None,
    kpi: Optional[str] = None,
    since: Optional[str] = None,
    interval: float = 5.0,
    mode: str = "auto",
    token: Optional[str] = None,
):
    """
    Stream performance KPI data.

    Query:
      - node: exact node/name filter
      - kpi: comma-separated KPI columns to include (e.g., "ThroughputDL,PRBUtil")
      - since: ISO8601 or epoch seconds (initial filter)
      - interval: seconds between emissions (default 5)
      - mode: "poll" (file tail) | "tick" (emit snapshot periodically) | "auto"
      - token: optional auth; compared with env PERF_WS_TOKEN
    """
    expected = os.getenv("PERF_WS_TOKEN")
    supplied = token or ws.query_params.get("token")
    if expected and supplied != expected:
        await ws.close(code=1008, reason="Unauthorized")
        return

    await ws.accept()

    # Prepare filters
    kpis_set: Optional[Set[str]] = None
    if kpi:
        kpis_set = {x.strip() for x in kpi.split(",") if x.strip()}
    since_epoch = _parse_iso_or_epoch(since)

    # Resolve mode
    perf_path = _perf_csv_path()
    perf_file_exists = os.path.exists(perf_path)
    if mode == "auto":
        mode = "poll" if perf_file_exists else "tick"
    mode = mode.lower()

    # Helper to (re)load perf into memory
    async def load_perf() -> List[Dict[str, Any]]:
        try:
            # use existing in-memory PERF if file missing (keeps consistent with app)
            if not perf_file_exists and isinstance(PERF, list):
                return PERF
            # else reload from file (non-blocking thread)
            df = await asyncio.to_thread(load_performance_csv_local, perf_path)
            return df.to_dict(orient="records") if df is not None else []
        except Exception:
            return []

    # Initial snapshot
    rows = await load_perf()
    initial = _filter_perf_rows(rows, node=node, kpis=kpis_set, since_epoch=since_epoch)
    await _send_json(ws, {"event": "perf.initial", "count": len(initial), "rows": initial})

    # State for polling
    last_size = os.path.getsize(perf_path) if (mode == "poll" and perf_file_exists) else 0

    try:
        while True:
            if mode == "tick":
                # Just emit the filtered snapshot again (useful for dashboards)
                rows = await load_perf()
                data = _filter_perf_rows(rows, node=node, kpis=kpis_set, since_epoch=since_epoch)
                await _send_json(ws, {"event": "perf.tick", "count": len(data), "rows": data})
                await asyncio.sleep(max(0.5, float(interval)))
                continue

            # mode == "poll"
            if not perf_file_exists:
                # fallback to in-memory ticker if file disappears
                rows = await load_perf()
                data = _filter_perf_rows(rows, node=node, kpis=kpis_set, since_epoch=since_epoch)
                await _send_json(ws, {"event": "perf.tick", "count": len(data), "rows": data})
                await asyncio.sleep(max(0.5, float(interval)))
                continue

            try:
                current_size = os.path.getsize(perf_path)
                if current_size < last_size:
                    # rotated/truncated
                    last_size = 0
                if current_size > last_size:
                    # read new tail
                    async with aiofiles.open(perf_path, "r", encoding="utf-8") as f:
                        await f.seek(last_size)
                        tail = await f.read()
                        last_size = current_size
                    new_lines = [ln for ln in tail.splitlines() if ln.strip()]
                    new_rows: List[Dict[str, Any]] = []
                    for ln in new_lines:
                        try:
                            # CSV tailing: if your file is CSV (not JSONL), this simple line parse
                            # won't work. Replace with a small CSV reader over the new chunk.
                            # If you export JSONL, this is OK.
                            obj = json.loads(ln)
                            if isinstance(obj, dict):
                                new_rows.append(obj)
                        except Exception:
                            # Not JSON; ignore. Optionally parse CSV here.
                            pass
                    if not new_rows:
                        # If JSONL not used, do a cheap reload and diff by timestamp
                        rows = await load_perf()
                        data = _filter_perf_rows(rows, node=node, kpis=kpis_set, since_epoch=since_epoch)
                        await _send_json(ws, {"event": "perf.poll", "count": len(data), "rows": data})
                    else:
                        data = _filter_perf_rows(new_rows, node=node, kpis=kpis_set, since_epoch=since_epoch)
                        if data:
                            await _send_json(ws, {"event": "perf.append", "count": len(data), "rows": data})
                await asyncio.sleep(max(0.5, float(interval)))
            except Exception:
                # soft failure; wait and retry
                await asyncio.sleep(max(1.0, float(interval)))
    except WebSocketDisconnect:
        pass
    except Exception:
        # Optional: log via orchestrator logger/hub if desired
        try:
            await _send_json(ws, {"event": "perf.error", "message": "Unexpected server error"})
        except Exception:
            pass
    finally:
        with contextlib.suppress(Exception):
            await ws.close()


@app.websocket("/ws/chat")
async def ws_chat(ws: WebSocket):
    await ws.accept()
    loop = asyncio.get_running_loop()
    log_q: asyncio.Queue = asyncio.Queue()
    orch_logger = logging.getLogger("orchestrator")

    # ---------------- robust sender: logs size and re-raises on error ----------------
    async def _send(kind: str, payload: dict):
        text = None
        try:
            data = {"event": kind, **payload}
            text = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
            await ws.send_text(text)
        except Exception as e:
            size = -1
            try:
                if text is None:
                    text = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
                size = len(text.encode("utf-8"))
            except Exception:
                pass
            orch_logger.exception("WS send failed (event=%s, size=%s bytes): %s", kind, size, e)
            raise

    # ---- tap orchestrator logger -> stream 'flow' / 'log' over WS ----
    class _WsFlowHandler(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            try:
                msg = record.getMessage()
                obj = None
                if isinstance(msg, str) and msg.strip().startswith("{") and msg.strip().endswith("}"):
                    try:
                        parsed = json.loads(msg)
                        if isinstance(parsed, dict) and parsed.get("event"):
                            obj = parsed
                    except Exception:
                        obj = None
                if obj:
                    loop.call_soon_threadsafe(log_q.put_nowait, ("flow", obj))
                else:
                    loop.call_soon_threadsafe(
                        log_q.put_nowait,
                        ("log", {
                            "source": getattr(record, "name", "orchestrator"),
                            "level": record.levelname.lower(),
                            "line": msg
                        })
                    )
            except Exception:
                # never break the logging thread
                pass

    ws_handler = _WsFlowHandler()
    ws_handler.setFormatter(logging.Formatter("%(message)s"))

    STOP = ("__stop__", None)

    async def pump():
        try:
            while True:
                kind, payload = await log_q.get()
                if kind == "__stop__":
                    break
                try:
                    if kind == "flow":
                        await _send("flow", {"data": payload})
                    else:
                        await _send("log", payload)
                except Exception:
                    # client likely gone; stop pumping
                    break
        except asyncio.CancelledError:
            pass

    # ---- helpers: fit-in-budget + extract answer ----
    def _fits(obj, budget_bytes: int) -> bool:
        try:
            return len(json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8")) <= budget_bytes
        except Exception:
            return False

    def _shrink_output_for_ws(output: dict, budget_kb: int | None = None) -> dict:
        """
        Make sure the final payload fits a safe size budget to avoid 1009 (message too big).
        Strategy: drop known heavy keys; if still too big, keep only 'result'.
        Tunable via env: FINAL_MAX_KB (default 512 KB).
        """
        budget_kb = int(os.getenv("FINAL_MAX_KB", "512")) if budget_kb is None else budget_kb
        budget = max(16, budget_kb) * 1024  # hard floor 16KB
        if _fits(output, budget):
            return output
        DROP_KEYS = {
            "nodes", "alerts", "tickets", "signals",
            "fault_summary", "performance_summary", "inventory_summary",
            "data_flow_actions", "data_flow_summary",
        }
        if isinstance(output, dict):
            trimmed = {k: v for k, v in output.items() if k not in DROP_KEYS}
        else:
            trimmed = output
        if _fits(trimmed, budget):
            return trimmed
        # last resort: only ship result & a flag
        return {
            "result": (output or {}).get("result"),
            "_omitted": True,
        }

    def _extract_answer_markdown(output: dict) -> str | None:
        try:
            result = (output or {}).get("result") or {}
            return result.get("markdown") or result.get("answer") or result.get("text")
        except Exception:
            return None

    pump_task = None
    try:
        # attach logger handler once per connection
        orch_logger.addHandler(ws_handler)
        if orch_logger.level > logging.INFO:
            orch_logger.setLevel(logging.INFO)
        pump_task = asyncio.create_task(pump())

        # keep the socket open for multiple requests
        while True:
            init_msg = await ws.receive_text()
            # parse request
            try:
                req = json.loads(init_msg)
            except Exception:
                with contextlib.suppress(Exception):
                    await _send("error", {"message": "Invalid JSON"})
                continue
            user_input = (req.get("user_input") or "").strip()
            if not user_input:
                with contextlib.suppress(Exception):
                    await _send("error", {"message": "user_input is required"})
                continue
            session_id = (req.get("session_id") or "web_session").strip() or "web_session"
            request_id = f"req-{uuid.uuid4().hex[:12]}"
            with contextlib.suppress(Exception):
                await _send("log", {"source": "system", "level": "info", "line": "Processing started"})

            # build + run
            init_state = _build_initial_state(
                user_input=user_input,
                session_id=session_id,
                request_id=request_id,
            )
            t0 = time.perf_counter()
            output = await _invoke_graph(init_state)
            dt_ms = int((time.perf_counter() - t0) * 1000)

            # finalize & send
            answer_md = _extract_answer_markdown(output)
            safe_output = _shrink_output_for_ws(output)
            await _send("final", {
                "payload": {
                    "output": safe_output,
                    "answer_markdown": answer_md,  # ← convenience field for clients
                    "duration_ms": dt_ms
                }
            })

            # trailing info log
            with contextlib.suppress(Exception):
                await _send("log", {"source": "system", "level": "info", "line": "Flow complete"})

    except WebSocketDisconnect:
        # client closed the socket
        pass
    except Exception:
        # unexpected exceptions
        orch_logger.exception("Unexpected error in /ws/chat")
    finally:
        with contextlib.suppress(Exception):
            orch_logger.removeHandler(ws_handler)
        if pump_task and not pump_task.done():
            with contextlib.suppress(Exception):
                log_q.put_nowait(STOP)
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await pump_task
        with contextlib.suppress(Exception):
            await ws.close()

# ---------------------------- WS /ws/events (background events) ----------------------------
@app.websocket("/ws/events")
async def ws_events(ws: WebSocket, channel: str = "all", token: Optional[str] = None):
    # If you want to enforce a token, put a check here (env LOGS_WS_TOKEN)
    expected = os.getenv("LOGS_WS_TOKEN")
    if expected and (token or ws.query_params.get("token")) != expected:
        await ws.close(code=1008)
        return

    await hub.register(ws, channel)
    try:
        while True:
            # we don't expect messages from client; keep-alive sleep
            await asyncio.sleep(60)
    except WebSocketDisconnect:
        pass
    finally:
        await hub.unregister(ws)

# ---------------------------- WS /ws/notifications (continuous notifications streaming) ----------------------------
@app.websocket("/ws/notifications")
async def ws_notifications(ws: WebSocket, format: str = "json", limit: int = 200, token: Optional[str] = None):
    """
    WebSocket endpoint for continuously streaming notifications.
    - format=json (default): JSON objects
    - format=ndjson: raw NDJSON lines
    - limit: initial batch size (default 200)
    - token: optional authentication token
    """
    # If you want to enforce a token, put a check here (env NOTIFICATIONS_WS_TOKEN)
    expected = os.getenv("NOTIFICATIONS_WS_TOKEN")
    if expected and (token or ws.query_params.get("token")) != expected:
        await ws.close(code=1008)
        return

    await ws.accept()
    path = _notifications_path()

    # Send initial batch of existing notifications
    try:
        await _send_initial_notifications(ws, path, format, limit)
    except Exception as e:
        await ws.close(code=1011, reason=f"Failed to send initial notifications: {str(e)}")
        return

    # Watch for new notifications and stream them
    try:
        await _watch_and_stream_notifications(ws, path, format)
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        try:
            await ws.close()
        except Exception:
            pass

async def _send_initial_notifications(ws: WebSocket, path: str, format: str, limit: int):
    """Send initial batch of existing notifications"""
    lines: List[str] = []
    try:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                dq = deque(f, maxlen=max(1, int(limit)))
                lines = list(dq)
        else:
            lines = []
    except Exception:
        lines = []

    if format.strip().lower() == "ndjson":
        # Send each line as separate message
        for line in lines:
            if line.strip():
                await ws.send_text(line.strip())
    else:
        # Send as JSON objects
        for line in lines:
            if line.strip():
                try:
                    obj = json.loads(line)
                    if isinstance(obj, dict):
                        await ws.send_text(json.dumps(obj, separators=(",", ":")))
                except Exception:
                    # Skip malformed lines
                    pass

async def _watch_and_stream_notifications(ws: WebSocket, path: str, format: str):
    """Watch notifications file and stream new entries"""
    # Track last position in file
    last_position = 0
    if os.path.exists(path):
        last_position = os.path.getsize(path)

    while True:
        try:
            # Check if file exists and has grown
            if os.path.exists(path):
                current_size = os.path.getsize(path)
                if current_size > last_position:
                    # Read new content
                    async with aiofiles.open(path, "r", encoding="utf-8") as f:
                        await f.seek(last_position)
                        new_content = await f.read()
                        last_position = current_size
                    # Process new lines
                    new_lines = [line for line in new_content.splitlines() if line.strip()]
                    if format.strip().lower() == "ndjson":
                        # Send each line as separate message
                        for line in new_lines:
                            await ws.send_text(line)
                    else:
                        # Send as JSON objects
                        for line in new_lines:
                            try:
                                obj = json.loads(line)
                                if isinstance(obj, dict):
                                    await ws.send_text(json.dumps(obj, separators=(",", ":")))
                            except Exception:
                                # Skip malformed lines
                                pass
                elif current_size < last_position:
                    # File was truncated/rotated, restart from beginning
                    last_position = 0
            # Wait before checking again
            await asyncio.sleep(1.0)
        except Exception:
            # On any error, wait and continue
            await asyncio.sleep(5.0)

# ---- RAN Simulator: start/stop/status + stdout->notifications.jsonl ----
class _SimState:
    def __init__(self) -> None:
        self.proc: asyncio.subprocess.Process | None = None
        self.out_task: asyncio.Task | None = None
        self.err_task: asyncio.Task | None = None
        self.status: str = "stopped"  # "running"|"stopped"|"error"
        self.info: dict = {}

sim_state = _SimState()

def _resolve_sim_script() -> Path:
    env = os.getenv("RAN_SIM_PATH")
    if env:
        p = Path(env).expanduser().resolve()
        if p.exists():
            return p
    here = Path(__file__).parent.resolve()
    for c in [here / "ran_realtime_simulator.py", here.parent / "ran_realtime_simulator.py"]:
        if c.exists():
            return c
    raise RuntimeError("Simulator script not found. Set RAN_SIM_PATH or place ran_realtime_simulator.py near api_ws.py.")

def _resolve_data_dir() -> Path:
    env = os.getenv("DATA_DIR")
    if env:
        return Path(env).expanduser().resolve()
    return Path(__file__).parent.parent.resolve() / "data"

async def _notifications_append(obj: dict) -> None:
    path = _notifications_path()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(obj, separators=(",", ":"), ensure_ascii=False) + "\n"
    async with aiofiles.open(path, "a", encoding="utf-8") as f:
        await f.write(line)

# ======================= PATCH START =======================
# We do NOT want any logs originating from ran_realtime_simulator.py
# to be written into notifications.jsonl. Therefore, we consume the
# simulator stdout/stderr streams but DO NOT append them.
# ===========================================================
async def _pump_stdout(proc: asyncio.subprocess.Process) -> None:
    try:
        assert proc.stdout
        while True:
            line = await proc.stdout.readline()
            if not line:
                break
            # Discard simulator stdout completely (no writes to notifications.jsonl)
            # If needed, one could route to a separate log or a logger.
            # text = line.decode("utf-8", errors="replace").strip()
            # (intentionally ignored)
    except asyncio.CancelledError:
        pass
    except Exception:
        # Swallow errors silently; do not write to notifications.jsonl
        pass
    finally:
        if not sim_state.proc or sim_state.proc.returncode is not None:
            sim_state.status = "stopped"
            sim_state.proc = None
            sim_state.out_task = None
            sim_state.err_task = None

async def _pump_stderr(proc: asyncio.subprocess.Process) -> None:
    try:
        assert proc.stderr
        while True:
            line = await proc.stderr.readline()
            if not line:
                break
            # Discard simulator stderr completely (no writes to notifications.jsonl)
            # text = line.decode("utf-8", errors="replace").strip()
            # (intentionally ignored)
    except asyncio.CancelledError:
        pass
    except Exception:
        # Swallow errors silently; do not write to notifications.jsonl
        pass
# ======================== PATCH END ========================

async def start_simulator(perf_interval: float = 30.0,
                          alarm_interval: float = 60.0,
                          seed: int | None = None) -> dict:
    if sim_state.proc and sim_state.proc.returncode is None:
        return {"status": "running", "pid": sim_state.proc.pid, **sim_state.info}

    script = _resolve_sim_script()
    data_dir = _resolve_data_dir()
    args = [
        sys.executable, str(script),
        "--data-dir", str(data_dir),
        "--perf-interval", str(perf_interval),
        "--alarm-interval", str(alarm_interval),
        "--autosave-perf",
        "--autosave-alarms",
        "--watch-csv",
    ]
    if seed is not None:
        args += ["--seed", str(seed)]

    proc = await asyncio.create_subprocess_exec(
        *args,
        cwd=str(script.parent),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    sim_state.proc = proc
    sim_state.status = "running"
    sim_state.info = {"args": args, "script": str(script), "data_dir": str(data_dir)}

    # Start pumps (they now discard simulator outputs)
    sim_state.out_task = asyncio.create_task(_pump_stdout(proc))
    sim_state.err_task = asyncio.create_task(_pump_stderr(proc))

    # Wrapper emits its own START (kept)
    await _notifications_append({
        "type": "SIMULATOR_START",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "perf_interval_sec": perf_interval,
        "alarm_interval_sec": alarm_interval,
        "pid": proc.pid
    })
    return {"status": "running", "pid": proc.pid, **sim_state.info}

async def stop_simulator() -> dict:
    if not sim_state.proc or sim_state.proc.returncode is not None:
        sim_state.status = "stopped"
        return {"status": "stopped"}
    try:
        sim_state.proc.terminate()
        try:
            await asyncio.wait_for(sim_state.proc.wait(), timeout=5)
        except asyncio.TimeoutError:
            sim_state.proc.kill()
            await sim_state.proc.wait()
    finally:
        if sim_state.out_task:
            sim_state.out_task.cancel()
            with contextlib.suppress(Exception, asyncio.CancelledError):
                await sim_state.out_task
        if sim_state.err_task:
            sim_state.err_task.cancel()
            with contextlib.suppress(Exception, asyncio.CancelledError):
                await sim_state.err_task
        # Wrapper emits its own STOP (kept)
        await _notifications_append({"type": "SIMULATOR_STOP", "timestamp": datetime.now(timezone.utc).isoformat()})
        sim_state.proc = None
        sim_state.out_task = None
        sim_state.err_task = None
        sim_state.status = "stopped"
    return {"status": "stopped"}


def simulator_status() -> dict:
    if sim_state.proc and sim_state.proc.returncode is None:
        return {"status": "running", "pid": sim_state.proc.pid, **sim_state.info}
    return {"status": sim_state.status, **sim_state.info}




@app.post("/history/reset")
async def history_reset(body: Dict[str, Any] = Body(..., example={"session_id": "web_session"})):
    """
    Clears the chat history buffer for the given session_id.
    """
    session_id = (body.get("session_id") or "web_session").strip() or "web_session"
    try:
        reset_chat_history(session_id)
        return {"ok": True, "session_id": session_id, "cleared": True}
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})


@app.get("/history/count")
async def history_count(session_id: str = "web_session"):
    from main import chat_history
    try:
        hist = chat_history(session_id)
        return {"session_id": session_id, "message_count": len(hist.messages)}
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})



# ---------------------------- Ingestion API for background events ----------------------------
@app.post("/ingest/plain", response_class=JSONResponse)
async def ingest_plain(request: Request):
    body = await request.body()
    text = body.decode("utf-8", errors="ignore")
    lines = [l for l in (text.splitlines() if text else []) if l.strip()]
    emitted = 0
    for line in lines:
        m = RE_AGENT.match(line)
        if m:
            # may produce up to 3 messages (finish prev, start new, and a log)
            parts = handle_agent_line(m)
            for part in parts:
                if not part:
                    continue
                await hub.broadcast(part, channel="all")
                emitted += 1
            continue
        m2 = RE_LOG.match(line)
        if m2:
            parts2 = handle_log_line(m2)
            for part in parts2:
                if not part:
                    continue
                await hub.broadcast(part, channel="all")
                emitted += 1
            continue
        # Non-matching lines: drop or forward as debug logs
        dbg = mk_log_entry(
            id_=f"LOG-{int(time.time()*1000)}",
            timestamp_iso=None,
            level="debug",
            category="system",
            source="ingest",
            message="Unparsed line",
            details=line,
            request_id=None,
        )
        await hub.broadcast({"type": "log", "data": dbg}, channel="all")
        emitted += 1
    return {"ok": True, "lines": len(lines), "events_emitted": emitted}

# ---------------------------- RAN Simulator HTTP API ----------------------------
@app.get("/api/simulator/status")
async def api_simulator_status():
    return simulator_status()

@app.post("/api/simulator/start")
async def api_simulator_start(
    perf_interval: float = Body(120.0),
    alarm_interval: float = Body(120.0),
    seed: int | None = Body(None),
    request: Request = None,  # add request for logging
):
    try:
        # Minimal audit log so you know when/how it was triggered
        client = None
        try:
            client = request.client.host if request and request.client else None
        except Exception:
            pass
        print(f"[SIM-API] POST /api/simulator/start from {client} @ {datetime.now(timezone.utc).isoformat()} "
              f"(perf={perf_interval}, alarm={alarm_interval}, seed={seed})")
        return await start_simulator(
            perf_interval=perf_interval,
            alarm_interval=alarm_interval,
            seed=seed
        )
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.post("/api/simulator/stop")
async def api_simulator_stop():
    try:
        return await stop_simulator()
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

# ---------------------------- Root ----------------------------
@app.get("/")
def root():
    return {
        "service": app.title,
        "version": app.version,
        "endpoints": {
            "ws_chat": "/ws/chat",
            "ws_events": "/ws/events",
            "ws_notifications": "/ws/notifications",
            "ingest": "POST /ingest/plain",
            "run_once": "POST /run",
            "reload": "POST /reload",
            "health": "GET /healthz",
            "notifications": "GET /notifications (deprecated - use ws_notifications)",
        },
        "datasets": {
            "alarms": len(ALARMS),
            "performance": len(PERF),
            "inventory": len(INV),
            "customers": len(CUST),
            "nodes": len(NODES),
        },
    }

if __name__ == "__main__":
    uvicorn.run("api_ws:app", host="0.0.0.0", port=int(os.getenv("PORT", "8000")), reload=False)
