
#!/usr/bin/env python3
import os
import csv
import ipaddress
import re
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


# ---------------------------------------------
# Settings & Thresholds (robust paths + env overrides)
# ---------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
# Project directory that contains 'api' and 'data'
PROJECT_DIR = BASE_DIR.parent


def _p(env_name: str, default: Path) -> Path:
    v = os.getenv(env_name)
    return Path(v) if v else default


# Default to .../backend/data (overridable via env vars)
DATA_DIR = Path(os.getenv('DATA_DIR', PROJECT_DIR / 'data')).resolve()
PERF_CSV_PATH = _p('PERF_CSV_PATH', DATA_DIR / 'ran_network_performance.csv')
ALARMS_CSV_PATH = _p('ALARMS_CSV_PATH', DATA_DIR / 'ran_network_alarms.csv')

# --- KPI Thresholds ---
PERF_TP_LOW = 100.0  # Mbps
PERF_LAT_HIGH = 80.0  # ms
PERF_CDR_HIGH = 1.5  # %
PERF_HO_SR_LOW = 95.0  # %
PERF_PRB_HIGH = 85.0  # %
PERF_RRC_SR_LOW = 90.0  # %

# --- Alarm type choices (includes Latency Breached for parity with CLI) ---
ALARM_TYPE_CHOICES = [
    "Latency Breached",
    "Cell Down",
    "Power Failure",
    "Link Down",
    "License Expiry",
    "Backhaul Failure",
    "Transmission Failure",
    "Clock Sync Lost",
    "Over Temperature",
    "Fan Failure",
    "PIM Detected",
    "Node Down",
    "Interface Down"
]

# ---------------------------------------------
# FastAPI app
# ---------------------------------------------

# Read allowed origins from env (comma-separated), default to your frontend
_default_origin = "http://localhost:9300, http://127.0.0.1:9300"
ALLOWED_ORIGINS = [
    o.strip()
    for o in os.getenv("ALLOWED_ORIGINS", _default_origin).split(",")
    if o.strip()
]

app = FastAPI(title="RAN Backend API", version="1.1.1")

# CORS: allow only the known frontend(s).
# NOTE: If you don't send cookies/Authorization from the browser,
#       you can set allow_credentials=False.
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["*"],
    max_age=86400,
)

# ---------------------------------------------
# Startup: ensure data files exist (avoid 404 on first run)
# ---------------------------------------------
@app.on_event("startup")
def _startup_init():
    PERF_CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    ALARMS_CSV_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Helpful debug logs
    print(f'[startup] DATA_DIR = {DATA_DIR}')
    print(f'[startup] PERF_CSV_PATH = {PERF_CSV_PATH} (exists={PERF_CSV_PATH.exists()})')
    print(f'[startup] ALARMS_CSV_PATH = {ALARMS_CSV_PATH} (exists={ALARMS_CSV_PATH.exists()})')

    if not PERF_CSV_PATH.exists():
        PERF_CSV_PATH.write_text(
            "Network_Element,Site_ID,Throughput_Mbps,Latency_ms,Call_Drop_Rate_%,"
            "Handover_Success_Rate_%,PRB_Utilization_%,RRC_Connection_Attempts,Successful_RRC_Connections\n",
            encoding="utf-8",
        )
        # Optionally seed a couple of healthy rows:
        with open(PERF_CSV_PATH, "a", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["eNodeB_181", "Site_42", 145.3, 45.5, 0.9, 97.2, 68.4, 1200, 1130])
            w.writerow(["eNodeB_182", "Site_43", 120.0, 50.0, 1.1, 96.0, 70.0, 980, 900])

    if not ALARMS_CSV_PATH.exists():
        ALARMS_CSV_PATH.write_text(
            "Timestamp,Alarm_ID,Severity,Network_Element,Site_ID,Alarm_Type,Description,"
            "Status,IP_Address,ClearTimeStamp,TTStatus\n",
            encoding="utf-8",
        )

    print(f"[startup] PERF_CSV_PATH = {PERF_CSV_PATH} (exists={PERF_CSV_PATH.exists()})")
    print(f"[startup] ALARMS_CSV_PATH = {ALARMS_CSV_PATH} (exists={ALARMS_CSV_PATH.exists()})")


# ---------------------------------------------
# CSV Helpers & KPI Logic
# ---------------------------------------------
def load_perf_rows() -> List[Dict]:
    if not PERF_CSV_PATH.exists():
        raise HTTPException(status_code=404, detail=f"Performance CSV not found: {PERF_CSV_PATH}")
    with open(PERF_CSV_PATH, newline="") as f:
        return list(csv.DictReader(f))


def save_perf_rows(rows: List[Dict]) -> None:
    if not rows:
        return
    fieldnames = list(rows[0].keys())
    with open(PERF_CSV_PATH, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def rrc_success_rate(row: Dict) -> float:
    try:
        attempts = int(row["RRC_Connection_Attempts"])
        success = int(row["Successful_RRC_Connections"])
        return (success / attempts * 100.0) if attempts > 0 else 0.0
    except Exception:
        return 0.0


def is_healthy(row: Dict) -> bool:
    try:
        tp = float(row["Throughput_Mbps"])
        lat = float(row["Latency_ms"])
        cdr = float(row["Call_Drop_Rate_%"])
        ho_sr = float(row["Handover_Success_Rate_%"])
        prb = float(row["PRB_Utilization_%"])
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


def compute_new_latency(current_latency: float, delta_ms: float, explicit_new: Optional[float]) -> float:
    if explicit_new is not None:
        if explicit_new <= PERF_LAT_HIGH:
            raise HTTPException(status_code=400, detail=f"`new_latency` must be > {PERF_LAT_HIGH} ms")
        return float(explicit_new)
    # Minimum increase to safely cross threshold by at least 0.1 ms
    min_needed = max((PERF_LAT_HIGH - current_latency) + 0.1, 0.1)
    applied_delta = max(delta_ms, min_needed)
    return round(current_latency + applied_delta, 2)


def load_alarms_rows() -> List[Dict]:
    if not ALARMS_CSV_PATH.exists():
        return []
    with open(ALARMS_CSV_PATH, newline="") as f:
        return list(csv.DictReader(f))


def append_alarm_row(row: Dict) -> None:
    existing = load_alarms_rows()
    if existing:
        fieldnames = list(existing[0].keys())
    else:
        fieldnames = [
            "Timestamp", "Alarm_ID", "Severity", "Network_Element", "Site_ID",
            "Alarm_Type", "Description", "Status", "IP_Address", "ClearTimeStamp", "TTStatus"
        ]
    file_exists = ALARMS_CSV_PATH.exists()
    with open(ALARMS_CSV_PATH, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        if not file_exists or ALARMS_CSV_PATH.stat().st_size == 0:
            w.writeheader()
        w.writerow(row)


DEFAULT_ALARM_ID = "SIM20000"  # change to "A10000" if you prefer 'A' series


def next_alarm_id(existing_rows: List[Dict]) -> str:
    """
    Returns next ID by scanning numeric tails and preserving the prefix
    of the highest numeric Alarm_ID found. Defaults to DEFAULT_ALARM_ID if none.
    Examples: SIM20000 -> SIM20001, A10000 -> A10001, ALM099 -> ALM100
    """
    m_prefix = re.match(r"([A-Za-z]+)", DEFAULT_ALARM_ID)
    prefix = m_prefix.group(1) if m_prefix else "A"
    try:
        max_num = int(re.search(r"(\d+)$", DEFAULT_ALARM_ID).group(1))
    except Exception:
        max_num = 0
    for r in existing_rows:
        aid = (r.get("Alarm_ID") or "").strip()
        m = re.fullmatch(r"([A-Za-z]+)(\d+)", aid)
        if m:
            p, n = m.group(1), int(m.group(2))
            if n > max_num:
                max_num = n
                prefix = p if p else prefix
    return f"{prefix}{max_num + 1}"


def validate_ipv4_or_generate(ip: Optional[str]) -> str:
    if ip is None or ip.strip() == "":
        # simple private IP generator: 10.x.x.x
        import random
        return f"10.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(1,254)}"
    try:
        ipaddress.IPv4Address(ip)
        return ip
    except Exception:
        raise HTTPException(status_code=400, detail=f"Invalid IPv4 address: {ip}")


# ---------------------------------------------
# Schemas
# ---------------------------------------------
class Thresholds(BaseModel):
    PERF_TP_LOW: float = PERF_TP_LOW
    PERF_LAT_HIGH: float = PERF_LAT_HIGH
    PERF_CDR_HIGH: float = PERF_CDR_HIGH
    PERF_HO_SR_LOW: float = PERF_HO_SR_LOW
    PERF_PRB_HIGH: float = PERF_PRB_HIGH
    PERF_RRC_SR_LOW: float = PERF_RRC_SR_LOW
    markdown: str


class HealthyNode(BaseModel):
    Network_Element: str
    Site_ID: str
    Throughput_Mbps: float
    Latency_ms: float
    Call_Drop_Rate_pct: float
    Handover_Success_Rate_pct: float
    PRB_Utilization_pct: float
    RRC_Connection_Attempts: int
    Successful_RRC_Connections: int
    RRC_Success_Rate_pct: float


class HealthyNodesResponse(BaseModel):
    count: int
    nodes: List[HealthyNode]
    markdown: str


class DegradeLatencyRequest(BaseModel):
    node: Optional[str] = Field(None, description="Network_Element; must be healthy")
    new_latency: Optional[float] = Field(None, description=f"Explicit Latency_ms; must be > {PERF_LAT_HIGH}")
    delta_ms: float = Field(5.0, description="Increase amount if new_latency is not provided")
    raise_alarm: bool = Field(True, description="If True, create a Critical 'Latency Breached' alarm")


class AlarmEvent(BaseModel):
    Timestamp: str
    Alarm_ID: str
    Severity: str
    Network_Element: str
    Site_ID: str
    Alarm_Type: str
    Description: str
    Status: str
    IP_Address: str
    ClearTimeStamp: str
    TTStatus: str


class DegradeLatencyResponse(BaseModel):
    updated: bool
    node: str
    site_id: str
    before_latency_ms: float
    after_latency_ms: float
    markdown: str
    alarm_event: Optional[AlarmEvent] = None


class CreateCriticalAlarmRequest(BaseModel):
    node: Optional[str] = Field(None, description="Network_Element (e.g., eNodeB_181)")
    site_id: Optional[str] = Field(None, description="Site_ID (e.g., Site_42)")
    alarm_type: str = Field("Cell Down", description=f"One of: {', '.join(ALARM_TYPE_CHOICES)}")
    description: Optional[str] = Field(None, description="Alarm description")
    ip_address: Optional[str] = Field(None, description="IPv4; private IP will be generated if omitted")


class CreateCriticalAlarmResponse(BaseModel):
    appended: bool
    event: AlarmEvent
    markdown: str


# ---------------------------------------------
# Routes
# ---------------------------------------------
@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/thresholds", response_model=Thresholds)
def get_thresholds():
    md = f"""### KPI Thresholds
- **PERF_TP_LOW**: `{PERF_TP_LOW} Mbps`
- **PERF_LAT_HIGH**: `{PERF_LAT_HIGH} ms`
- **PERF_CDR_HIGH**: `{PERF_CDR_HIGH} %`
- **PERF_HO_SR_LOW**: `{PERF_HO_SR_LOW} %`
- **PERF_PRB_HIGH**: `{PERF_PRB_HIGH} %`
- **PERF_RRC_SR_LOW**: `{PERF_RRC_SR_LOW} %`
"""
    return Thresholds(
        markdown=md,
        PERF_TP_LOW=PERF_TP_LOW,
        PERF_LAT_HIGH=PERF_LAT_HIGH,
        PERF_CDR_HIGH=PERF_CDR_HIGH,
        PERF_HO_SR_LOW=PERF_HO_SR_LOW,
        PERF_PRB_HIGH=PERF_PRB_HIGH,
        PERF_RRC_SR_LOW=PERF_RRC_SR_LOW,
    )


@app.get("/healthy-nodes", response_model=HealthyNodesResponse)
def healthy_nodes():
    rows = load_perf_rows()
    healthy = list_healthy_nodes(rows)
    nodes: List[HealthyNode] = []
    for r in healthy:
        nodes.append(HealthyNode(
            Network_Element=r["Network_Element"],
            Site_ID=r["Site_ID"],
            Throughput_Mbps=float(r["Throughput_Mbps"]),
            Latency_ms=float(r["Latency_ms"]),
            Call_Drop_Rate_pct=float(r["Call_Drop_Rate_%"]),
            Handover_Success_Rate_pct=float(r["Handover_Success_Rate_%"]),
            PRB_Utilization_pct=float(r["PRB_Utilization_%"]),
            RRC_Connection_Attempts=int(r["RRC_Connection_Attempts"]),
            Successful_RRC_Connections=int(r["Successful_RRC_Connections"]),
            RRC_Success_Rate_pct=rrc_success_rate(r),
        ))

    md_lines = [
        "### Healthy Nodes",
        "",
        " NE | Site | TP (Mbps) | Lat (ms) | CDR (%) | HO_SR (%) | PRB (%) | RRC_SR (%) ",
        " ---|---|---:|---:|---:|---:|---:|---: ",
    ]
    for n in nodes:
        md_lines.append(
            f" `{n.Network_Element}` | `{n.Site_ID}` | {n.Throughput_Mbps:.2f} | "
            f"{n.Latency_ms:.2f} | {n.Call_Drop_Rate_pct:.2f} | {n.Handover_Success_Rate_pct:.2f} | "
            f"{n.PRB_Utilization_pct:.2f} | {n.RRC_Success_Rate_pct:.2f} "
        )
    md_lines.append("\n> Use `POST /degrade-latency` with a chosen `node` to raise latency above threshold.")

    return HealthyNodesResponse(count=len(nodes), nodes=nodes, markdown="\n".join(md_lines))


@app.post("/degrade-latency", response_model=DegradeLatencyResponse)
def degrade_latency(req: DegradeLatencyRequest):
    rows = load_perf_rows()
    healthy = list_healthy_nodes(rows)
    if not healthy:
        raise HTTPException(status_code=404, detail="No healthy nodes found.")

    # pick target
    target = None
    if req.node:
        target = next((r for r in healthy if (r.get("Network_Element") or "").strip() == req.node), None)
        if not target:
            raise HTTPException(
                status_code=400,
                detail=f"Node '{req.node}' not found among healthy nodes. Call /healthy-nodes to list options."
            )
    else:
        target = healthy[0]

    ne = target["Network_Element"]
    site = target["Site_ID"]
    before = float(target["Latency_ms"])
    after = compute_new_latency(before, req.delta_ms, req.new_latency)

    # persist latency change
    target["Latency_ms"] = f"{after:.2f}"
    for i, r in enumerate(rows):
        if r["Network_Element"] == ne and r["Site_ID"] == site:
            rows[i] = target
            break
    save_perf_rows(rows)

    alarm_evt: Optional[AlarmEvent] = None
    if req.raise_alarm:
        # Create Critical 'Latency Breached' alarm (parity with CLI tool)
        existing = load_alarms_rows()
        alarm_id = next_alarm_id(existing)
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ip = target.get("IP_Address") if "IP_Address" in target else validate_ipv4_or_generate(None)
        alarm_evt = AlarmEvent(
            Timestamp=ts,
            Alarm_ID=alarm_id,
            Severity="Critical",
            Network_Element=ne,
            Site_ID=site,
            Alarm_Type="Latency Breached",
            Description="Simulated alarm for latency breach",
            Status="Active",
            IP_Address=ip,
            ClearTimeStamp="",
            TTStatus="",
        )
        append_alarm_row(alarm_evt.dict())

    md = (
        f"### Latency Degraded\n"
        f"- **Node**: `{ne}`\n"
        f"- **Site**: `{site}`\n"
        f"- **Latency**: `{before:.2f} ms` → `{after:.2f} ms`\n"
        f"- **Threshold (PERF_LAT_HIGH)**: `{PERF_LAT_HIGH} ms`\n"
        + (
            "\n### Alarm Raised\n"
            f"- **Alarm_ID**: `{alarm_evt.Alarm_ID}`\n"
            f"- **Type**: `{alarm_evt.Alarm_Type}`\n"
            f"- **Severity**: `{alarm_evt.Severity}`\n"
            f"- **IP**: `{alarm_evt.IP_Address}`\n"
            f"- **Timestamp**: `{alarm_evt.Timestamp}`\n"
            if alarm_evt else ""
        )
    )

    return DegradeLatencyResponse(
        updated=True,
        node=ne,
        site_id=site,
        before_latency_ms=before,
        after_latency_ms=after,
        markdown=md,
        alarm_event=alarm_evt,
    )


@app.post("/alarms/critical", response_model=CreateCriticalAlarmResponse)
def create_critical_alarm(req: CreateCriticalAlarmRequest):
    # Resolve NE & Site (by either node or site_id)
    rows = load_perf_rows()
    by_ne = {(r["Network_Element"] or "").strip(): r for r in rows if (r.get("Network_Element") or "").strip()}
    by_site: Dict[str, List[Dict]] = {}
    for r in rows:
        s = (r["Site_ID"] or "").strip()
        if s:
            by_site.setdefault(s, []).append(r)

    ne = req.node
    site = req.site_id

    if ne and not site:
        site = (by_ne.get(ne) or {}).get("Site_ID") or "UNKNOWN"
    elif site and not ne:
        candidates = by_site.get(site, [])
        ne = candidates[0]["Network_Element"] if candidates else f"NE_{site}"
    elif not ne and not site:
        raise HTTPException(status_code=400, detail="Provide at least `node` or `site_id`.")

    # Validate alarm type
    if req.alarm_type not in ALARM_TYPE_CHOICES:
        raise HTTPException(status_code=400, detail=f"alarm_type must be one of: {', '.join(ALARM_TYPE_CHOICES)}")

    ip = validate_ipv4_or_generate(req.ip_address)
    desc = req.description or "Manual critical event"

    existing = load_alarms_rows()
    alarm_id = next_alarm_id(existing)
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    event = AlarmEvent(
        Timestamp=ts,
        Alarm_ID=alarm_id,
        Severity="Critical",
        Network_Element=ne,
        Site_ID=site,
        Alarm_Type=req.alarm_type,
        Description=desc,
        Status="Active",
        IP_Address=ip,
        ClearTimeStamp="",
        TTStatus="",
    )

    append_alarm_row(event.dict())

    md = (
        f"### Critical Alarm Created\n"
        f"- **Alarm_ID**: `{alarm_id}`\n"
        f"- **Node**: `{ne}`\n"
        f"- **Site**: `{site}`\n"
        f"- **Type**: `{req.alarm_type}`\n"
        f"- **Severity**: `Critical`\n"
        f"- **IP**: `{ip}`\n"
        f"- **Description**: {desc}\n"
        f"- **Timestamp**: `{ts}`\n"
    )

    return CreateCriticalAlarmResponse(
        appended=True,
        event=event,
        markdown=md
    )


if __name__ == "__main__":
    # Optional: run with `python main.py`
    import uvicorn
    
    uvicorn.run("main:app", host="0.0.0.0", port=int(os.getenv("PORT", "9300")), reload=False)
