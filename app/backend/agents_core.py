# agents_core.py
# -*- coding: utf-8 -*-
"""
Core agents and utilities:
- CSV loaders for Inventory / Customers (canonized to predictable columns)
- FaultAgent: groups Active alarms (CorrelationID-first)
- ImpactAgent: maps Node -> Site -> Region -> Customers, computes blast-radius
- NotificationAgent: crafts customer-friendly messages & writes a notifications queue
- ProcessFlow: unified step logger that emits the 6 logs you asked for

No LLM usage here; fully deterministic & idempotent.
"""

import os
import json
import math
import uuid
import datetime as dt
from typing import Dict, Any, List, Optional, Tuple, Set
import pandas as pd

# === ADD near top (after imports) ============================================
import tempfile
import uuid


import threading
import time
import random
from urllib.parse import urlsplit, quote, urlencode
import re

# --- Load .env very early (anchored to this file's directory) ---
import os
from pathlib import Path

_DOTENV_LOADED = False
_DOTENV_FROM = ""
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).resolve().with_name(".env")  # <repo>/NetworkBuddy/.env
    if env_path.exists():
        load_dotenv(dotenv_path=env_path, override=True)    # <-- ensure .env wins
        _DOTENV_LOADED = True
        _DOTENV_FROM = str(env_path)
except Exception:
    # Non-fatal: continue with defaults
    pass


# At top-level (with other env config if present)
NOTIFICATIONS_LOG = os.getenv("NOTIFICATIONS_LOG", "logs/notifications.jsonl")

NOTIFS_LOG = os.getenv("NOTIFICATIONS_LOG", "logs/notifications.jsonl")
USE_LLM = os.getenv("USE_LLM_NOTIFICATIONS", "false").strip().lower() in {"1", "true", "yes", "on"}
_LLM = None  # lazy init to avoid import overhead if disabled

CONFIG_QUEUE_PATH = os.getenv("CONFIG_QUEUE_PATH", "logs/config_queue.jsonl")
CONFIG_RESULTS_LOG = os.getenv("CONFIG_RESULTS_LOG", "logs/config_results.jsonl")
CFG_APPLY_TO_PERF_CSV = os.getenv("CFG_APPLY_TO_PERF_CSV", "false").strip().lower() in {"1","true","yes","on"}

# Keep in sync with PerformanceAgent default threshold (ms)
_PERF_LAT_THRESH = float(os.getenv("PERF_LAT_HIGH", "80"))  # used as a target for "reduce latency"
# ============================================================================


# ---------------------------------------------------------------------------
# Canonical loaders (aligned with your CSV samples)
# Inventory CSV sample columns you shared:
# Nodename,SiteID,Site Location,EMSName,Region,State,IPAddress,Hostname,MaintenancePoint,
# SiteType,SiteName,Latitude,Longitude,SiteStatus,FacilityID,MaintenancePointCode,
# EquipmentType,EquipmentStatus,ParentSite,ParentEquipment,ParentSiteFacilityID
# ---------------------------------------------------------------------------

def load_inventory_csv(path: str) -> Optional[pd.DataFrame]:
    try:
        df = pd.read_csv(path)
        # normalize
        cols = {str(c).strip().lower().replace(" ", "_").replace("-", "_") for c in df.columns}
        df.columns = [str(c).strip().lower().replace(" ", "_").replace("-", "_") for c in df.columns]
        # rename to canonical
        rename = {
            "nodename": "node",
            "siteid": "site_id",
            "site_location": "site_location",
            "emsname": "ems_name",
            "region": "region",
            "state": "state",
            "ipaddress": "ip_address",
            "hostname": "hostname",
            "maintenancepoint": "maintenance_point",
            "sitetype": "site_type",
            "sitename": "site_name",
            "latitude": "latitude",
            "longitude": "longitude",
            "sitestatus": "site_status",
            "facilityid": "facility_id",
            "maintenancepointcode": "maintenance_point_code",
            "equipmenttype": "equipment_type",
            "equipmentstatus": "equipment_status",
            "parentsite": "parent_site",
            "parentequipment": "parent_equipment",
            "parentsitefacilityid": "parent_site_facility_id",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
        if "node" not in df.columns:
            raise ValueError("Inventory CSV missing Nodename->node")
        return df
    except Exception as e:
        print(f"[agents_core] inventory load failed: {e}")
        return None

# ---------------------------------------------------------------------------
# Customers CSV sample columns you shared:
# CustomerID,Region,State,City,CityTier,Gender,Age,PlanType,NetworkType,
# TenureMonths,CustomerSince,ARPU_INR,DataUsage_GB,VoiceMinutes,SMSCount,
# RechargeFreqPerMonth,PaymentMethod,HandsetBrand,OTTBundle,FamilyPlan,
# ComplaintsLast90Days,NPS,RoamingDays,Churn
# ---------------------------------------------------------------------------

def load_customers_csv(path: str) -> Optional[pd.DataFrame]:
    try:
        df = pd.read_csv(path)
        # Normalize names (lower snake); keep canonical PascalCase for key fields
        import re as _re
        df.columns = [_re.sub(r"[^\w]+", "_", str(c).strip()).lower() for c in df.columns]

        # --- Patched: include CustomerTier mappings
        rename = {
            "customerid": "CustomerID",
            "region": "Region",
            "state": "State",
            "city": "City",
            "citytier": "CityTier",
            "age": "Age",
            "plantype": "PlanType",
            "networktype": "NetworkType",
            "tenuremonths": "TenureMonths",
            "customersince": "CustomerSince",
            "arpu_inr": "ARPU_INR",
            "complaintslast90days": "ComplaintsLast90Days",
            "nps": "NPS",
            "roamingdays": "RoamingDays",
            "churn": "Churn",
            # NEW: robust handling for the new column
            "customertier": "CustomerTier",
            "customer_tier": "CustomerTier",
        }

        out = {}
        for c in df.columns:
            out[rename.get(c, c)] = df[c]
        z = pd.DataFrame(out)

        # Fill expected columns if missing
        for c in ["ComplaintsLast90Days", "NPS"]:
            if c not in z.columns:
                z[c] = 0

        # --- NEW: Guarantee canonical CustomerTier column exists and is tidy
        if "CustomerTier" not in z.columns:
            # Back-compat: adopt alternative spellings if present; else default
            picked = None
            for alt in ("customertier", "customer_tier"):
                if alt in z.columns:
                    picked = alt
                    break
            if picked:
                z["CustomerTier"] = z[picked]
            else:
                z["CustomerTier"] = "Regular"

        # Tidy values (keep original case semantics for display; counting will normalize)
        z["CustomerTier"] = z["CustomerTier"].astype(str).str.strip()

        return z
    except Exception as e:
        print(f"[agents_core] customers load failed: {e}")
        return None

# ---------------------------------------------------------------------------
# Enrichment: churn probability, risk level, display name, simple CLV
# (mirrors your main.py heuristics; deterministic & fast)
# ---------------------------------------------------------------------------

def enrich_customers(df: Optional[pd.DataFrame]) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame()

    z = df.copy()
    def _seed(k: str) -> int:
        return hash(k) % (2**32)

    import numpy as _np
    def _satisfaction(cid: str) -> int:
        rng = _np.random.RandomState(_seed(f"{cid}_s"))
        return int(rng.choice(range(1, 11), p=[0.05,0.05,0.10,0.10,0.15,0.15,0.15,0.15,0.05,0.05]))

    def _call_drop(cid: str) -> float:
        rng = _np.random.RandomState(_seed(f"{cid}_n"))
        return float(rng.uniform(0.5, 8.0))

    z["satisfaction_score"] = z["CustomerID"].astype(str).map(_satisfaction)
    z["call_drop_rate"]    = z["CustomerID"].astype(str).map(_call_drop)

    def _churn_prob(row) -> float:
        prob = 0.0
        s = row.get("satisfaction_score", 7)
        if s <= 3: prob += 0.4
        elif s <= 5: prob += 0.25
        elif s <= 7: prob += 0.1

        c = row.get("ComplaintsLast90Days", 0)
        if c > 2: prob += 0.2
        elif c > 0: prob += 0.1

        t = row.get("TenureMonths", 0)
        if t < 6: prob += 0.15
        elif t < 12: prob += 0.1

        d = row.get("call_drop_rate", 0.0)
        if d > 5.0: prob += 0.15
        elif d > 3.0: prob += 0.1

        nps = row.get("NPS", 0)
        if nps < -20: prob += 0.1
        elif nps < 0: prob += 0.05
        return min(prob, 1.0)

    z["churn_probability"] = z.apply(_churn_prob, axis=1)

    def _risk(p: float) -> str:
        if p >= 0.7: return "Critical"
        if p >= 0.5: return "High"
        if p >= 0.3: return "Medium"
        return "Low"

    z["risk_level"] = z["churn_probability"].apply(_risk)

    # Simplified CLV
    def _f(x): 
        try: return float(x)
        except: return 0.0
    z["customer_lifetime_value"] = _f(1) * z.get("ARPU_INR", 0).apply(_f) * z.get("TenureMonths", 0).apply(_f) * (1.0 - z["churn_probability"])

    # Friendly display
    def _name(cid: str) -> str:
        try:
            suffix = str(cid).replace("CUST", "").lstrip("0")
            return f"Customer_{suffix or '0'}"
        except:
            return f"Customer_{cid}"
    z["customer_name"] = z["CustomerID"].astype(str).map(_name)
    return z

# ---------------------------------------------------------------------------
# Fault Agent (Correlation-first grouping of Active alarms)
# We use your existing alarm loader in the orchestrator; here we just group.
# ---------------------------------------------------------------------------

SEV_RANK = {"critical": 3, "major": 2, "minor": 1, "warning": 0}
SEV_RANK_PERF = {"critical": 3, "major": 2, "minor": 1, "ok": 0}
PERF_IMPROVEMENT_DELTA = int(os.getenv("PERF_IMPROVEMENT_DELTA", "2"))  # score drop to call out improvement


# === ADD: ConfigurationAgent =================================================
class ConfigurationAgent:
    """
    Applies configuration changes (simulated) in response to queued actions.
    - reduce_latency: lowers the effective latency for a node towards target.
    If CFG_APPLY_TO_PERF_CSV=true and a perf CSV path is provided, it edits
    the CSV row for that node to persist the improvement (so Orchestrator's
    performance loop sees it on next scan).
    """

    @staticmethod
    def _safe_dir(path: str) -> None:
        d = os.path.dirname(path) or "."
        os.makedirs(d, exist_ok=True)

    @classmethod
    def _write_result(cls, payload: dict) -> None:
        cls._safe_dir(CONFIG_RESULTS_LOG)
        with open(CONFIG_RESULTS_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False, default=str) + "\n")

    @staticmethod
    def _cap_ms(x: float) -> float:
        try:
            v = float(x)
            return max(1.0, min(v, 10000.0))
        except Exception:
            return 1.0

    @classmethod
    def _update_perf_csv_latency(cls, perf_csv_path: str, node: str, new_latency_ms: float) -> bool:
        try:
            if not (perf_csv_path and os.path.exists(perf_csv_path)):
                return False
            df = pd.read_csv(perf_csv_path)
            if "Network_Element" not in df.columns or "Latency_ms" not in df.columns:
                return False
            mask = df["Network_Element"].astype(str).str.strip() == str(node).strip()
            if not mask.any():
                return False
            df.loc[mask, "Latency_ms"] = float(new_latency_ms)
            if "Throughput_Mbps" in df.columns:
                df.loc[mask, "Throughput_Mbps"] = pd.to_numeric(
                    df.loc[mask, "Throughput_Mbps"], errors="coerce"
                ).fillna(0) * 1.05
            tmp = perf_csv_path + f".tmp-{uuid.uuid4().hex}.csv"
            df.to_csv(tmp, index=False)
            os.replace(tmp, perf_csv_path)
            return True
        except Exception as e:
            print(f"[ConfigurationAgent] WARN: CSV update failed: {e}")
            return False

    @classmethod
    def reduce_latency(cls, *, node: str, site_id: str, regions: list,
                       current_latency_ms: float, target_latency_ms: float,
                       perf_csv_path: str = "") -> dict:
        tgt = cls._cap_ms(target_latency_ms or _PERF_LAT_THRESH)
        cur = cls._cap_ms(current_latency_ms or (tgt * 1.5))
        new_latency = min(cur, max(tgt * 0.90, tgt - 10.0, cur * 0.80))
        new_latency = round(new_latency, 1)
        steps = [
            "QoS policy tune (lower BE queue depth)",
            "RRC/DRX optimization for latency-sensitive traffic",
            "PRB scheduler bias reduce contention",
            "Backhaul route preference (if applicable)"
        ]
        applied_to_csv = False
        if CFG_APPLY_TO_PERF_CSV and perf_csv_path:
            applied_to_csv = cls._update_perf_csv_latency(perf_csv_path, node, new_latency)
        result = {
            "action": "reduce_latency",
            "node": node,
            "site_id": site_id,
            "regions": regions or [],
            "current_latency_ms": cur,
            "target_latency_ms": tgt,
            "new_latency_ms": new_latency,
            "applied_to_perf_csv": applied_to_csv,
            "approach": steps,
            "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
        }
        cls._write_result(result)
        return result

    # === NEW: Intelligent ticket closure ===
    @classmethod
    def close_latency_alarms(cls, *, alarm_type: str, index_key: str, alarm_id: str, node: str) -> dict:
        """
        Decide whether to auto-close ticket based on alarm_type.
        If alarm_type == 'Latency Breached', close ticket via tt_agent and clear alarm in ServiceNow.
        Else, log that manual intervention is required.
        """
        from tt_agent import close_ticket_external_by_key
        from agents_core import ServiceNowAlarmClient, ProcessFlow
        result = {"action": "manual", "reason": "Unsupported alarm type", "alarm_type": alarm_type}
        try:
            if str(alarm_type).strip().lower() == 'latency breached':
                closed = close_ticket_external_by_key(index_key)
                sn_resp = ServiceNowAlarmClient.clear_via_post(
                    alarm_id,
                    clear_system_id='VFUK_AI_AGENT',
                    clear_user_id='vfuk_ai'
                )
                result = {
                    "action": "closed",
                    "alarm_type": alarm_type,
                    "ticket_close_result": closed,
                    "servicenow_clear_result": sn_resp
                }
                ProcessFlow.agent("ConfigurationAgent", "close_latency_alarm", node=node, alarm_type=alarm_type)
                ProcessFlow.log(8, "Latency alarm auto-closed", node=node, alarm_type=alarm_type, result=result)
            else:
                ProcessFlow.agent("ConfigurationAgent", "manual_intervention_required", node=node, alarm_type=alarm_type)
                ProcessFlow.log(8, "Manual intervention required for alarm", node=node, alarm_type=alarm_type)
        except Exception as e:
            result = {"action": "error", "error": str(e), "alarm_type": alarm_type}
            ProcessFlow.log(8, "Error in close_latency_alarms", node=node, alarm_type=alarm_type, error=str(e))
        cls._write_result(result)
        return result

class FaultAgent:
   
    @staticmethod
    def group_active_by_correlation(df: pd.DataFrame) -> Dict[str, Dict[str, Any]]:
        """
        Produce a dict: key -> payload

        key:
          - If a node has any Critical alarm: ["corr", <corr_id_for_node>]
          - Else (no Critical on node):
              ["corr", <CorrelationID>] if present on the row/group
              else [NodeID, AlarmID, AlarmType]  (JSON-encoded string)

        payload:
          node, alarm_id, alarm_type, severity, description, correlation_id, rows[],
          has_critical: bool,
          related_alarms: [{alarm_id, alarm_type, severity}],
          related_alarm: "<Node:AlarmID(IP), ...>",
          ip_address: "<from primary row>"
        """
        out: Dict[str, Dict[str, Any]] = {}
        if df is None or df.empty or "AlarmStatus" not in df.columns:
            return out

        # Active alarms only
        dd = df[df["AlarmStatus"].astype(str).str.strip().str.lower() == "active"].copy()
        if dd.empty:
            return out

        # Tie-break time column (first available)
        dd["_t"] = pd.NaT
        for c in ("CreateTime", "Timestamp", "EventTime"):
            if c in dd.columns:
                dd["_t"] = pd.to_datetime(dd[c], errors="coerce", utc=True)
                break

        # ---- helpers (local; no top-level changes) ---------------------------
        def _sev_rank(s: str) -> int:
            return SEV_RANK.get(str(s).lower().strip(), -1)

        def _first_critical_iso(g: pd.DataFrame) -> str:
            gcrit = g[g["Severity"].astype(str).str.lower().str.strip() == "critical"].copy()
            if gcrit.empty:
                return ""
            ts = gcrit["_t"] if "_t" in gcrit.columns else None
            if ts is None or ts.isna().all():
                return ""
            return ts.min().isoformat()

        # Pre-compute per-node: whether it has a Critical; and what corr_id to use
        import hashlib

        node_groups = dd.groupby("NodeID", dropna=False)
        node_corr: Dict[str, str] = {}
        node_has_crit: Dict[str, bool] = {}

        for node, g in node_groups:
            node_str = (str(node) or "").strip()
            has_crit = (g["Severity"].astype(str).str.lower().str.strip() == "critical").any()
            node_has_crit[node_str] = bool(has_crit)

            if has_crit:
                # Prefer CSV correlation from any CRITICAL row on this node
                corr_csv = ""
                try:
                    crit_rows = g[g["Severity"].astype(str).str.lower().str.strip() == "critical"]
                    vals = crit_rows.get("CorrelationID", pd.Series(dtype=str)).astype(str).str.strip().tolist()
                    corr_csv = next((v for v in vals if v), "")
                except Exception:
                    corr_csv = ""

                if corr_csv:
                    node_corr[node_str] = corr_csv
                else:
                    # Deterministic corr id: node + earliest critical time
                    anchor = _first_critical_iso(g)
                    base = f"{node_str}|{anchor}".encode("utf-8", "ignore")
                    node_corr[node_str] = "CORR-" + hashlib.sha1(base).hexdigest().upper()[:10]

        # Case A: nodes WITH Critical -> group ALL their active rows under that corr
        # Case A: nodes WITH Critical -> group ALL their active rows under that corr
        for node, g in node_groups:
            node_str = (str(node) or "").strip()
            g = g.copy()
            if node_has_crit.get(node_str, False):
                corr_id = node_corr.get(node_str, "")
                g["_rank"] = g["Severity"].map(_sev_rank)
                g.sort_values(by=["_rank", "_t"], ascending=[False, False], inplace=True, na_position="last")

                primary = g.iloc[0].to_dict()
                # primary tuple
                alarm_id_p = (primary.get("AlarmID") or "").strip()
                alarm_type_p = (primary.get("AlarmType") or "").strip()
                sev_p = (primary.get("Severity") or "").strip()

                # --- DEDUP relateds PER (alarm_id, alarm_type), prefer entry with IP over '-' ---
                best_by_key: Dict[Tuple[str, str], Dict[str, Any]] = {}
                for _, r in g.iterrows():
                    rid = (str(r.get("AlarmID") or "").strip())
                    rtype = (str(r.get("AlarmType") or "").strip())
                    # Never include the primary alarm itself as related (regardless of severity)
                    if rid == alarm_id_p and rtype == alarm_type_p:
                        continue
                    rsev = (str(r.get("Severity") or "").strip())
                    ip = (str(r.get("IPAddress") or r.get("IP_Address") or "")).strip()

                    k = (rid, rtype)
                    cand = {
                        "alarm_id": rid,
                        "alarm_type": rtype,
                        "severity": rsev.capitalize(),
                        "ip_address": ip,
                    }
                    cur = best_by_key.get(k)
                    if cur is None:
                        best_by_key[k] = cand
                    else:
                        cur_ip = (cur.get("ip_address") or "").strip()
                        # Upgrade placeholder to real IP if available
                        if (not cur_ip or cur_ip == "-") and ip:
                            best_by_key[k] = cand

                # Final related structures
                related_list: List[Dict[str, Any]] = list(best_by_key.values())
                related_str_items: List[str] = [
                    f"{node_str}:{r['alarm_id']}({(r.get('ip_address') or '-')})" for r in related_list
                ]
                related_str = ", ".join(related_str_items)

                key = json.dumps(["corr", corr_id], ensure_ascii=False, separators=(",", ":"))
                out[key] = {
                    "node": node_str,
                    "alarm_id": alarm_id_p,
                    "alarm_type": alarm_type_p,
                    "severity": (primary.get("Severity") or "").strip(),
                    "description": (primary.get("AlarmDescription") or "").strip(),
                    "correlation_id": corr_id,
                    "rows": [r.to_dict() for _, r in g.iterrows()],
                    "has_critical": True,
                    "related_alarms": related_list,      # structured (deduped, IP-aware)
                    "related_alarm": related_str,        # pretty string (deduped, IP-aware)
                    "ip_address": (primary.get("IPAddress") or primary.get("IP_Address") or "").strip(),
                }

        # Case B: nodes with NO Critical -> keep your existing behavior
        dd["__corr"] = dd.get("CorrelationID", "").astype(str).str.strip()

        # Only rows from nodes that do NOT have critical
        nodes_without_crit = [n for n, h in node_has_crit.items() if not h]
        subset = dd[dd["NodeID"].astype(str).isin(nodes_without_crit)].copy()

        has_corr = subset[subset["__corr"].str.len() > 0]
        no_corr = subset[subset["__corr"].str.len() == 0]

        # with correlation id (no Critical on node)
        if not has_corr.empty:
            for corr_id, g in has_corr.groupby("__corr", dropna=False):
                g = g.copy()
                g["_rank"] = g["Severity"].map(lambda s: SEV_RANK.get(str(s).lower().strip(), -1))
                g.sort_values(by=["_rank", "_t"], ascending=[False, False], inplace=True, na_position="last")
                primary = g.iloc[0].to_dict()
                key = json.dumps(["corr", corr_id], ensure_ascii=False, separators=(",", ":"))
                out[key] = {
                    "node": (primary.get("NodeID") or "").strip(),
                    "alarm_id": (primary.get("AlarmID") or "").strip(),
                    "alarm_type": (primary.get("AlarmType") or "").strip(),
                    "severity": (primary.get("Severity") or "").strip(),
                    "description": (primary.get("AlarmDescription") or "").strip(),
                    "correlation_id": corr_id,
                    "rows": [r.to_dict() for _, r in g.iterrows()],
                    "has_critical": False,
                    "related_alarms": [],
                    "related_alarm": "",
                    "ip_address": (primary.get("IPAddress") or primary.get("IP_Address") or "").strip(),
                }

        # without correlation id (no Critical on node) -> per-alarm uniqueness
        if not no_corr.empty:
            seen: Set[str] = set()
            for _, r in no_corr.iterrows():
                row = r.to_dict()
                key = json.dumps([
                    (row.get("NodeID") or "").strip(),
                    (row.get("AlarmID") or "").strip(),
                    (row.get("AlarmType") or "").strip()
                ], ensure_ascii=False, separators=(",", ":"))
                if key in seen:
                    continue
                out[key] = {
                    "node": (row.get("NodeID") or "").strip(),
                    "alarm_id": (row.get("AlarmID") or "").strip(),
                    "alarm_type": (row.get("AlarmType") or "").strip(),
                    "severity": (row.get("Severity") or "").strip(),
                    "description": (row.get("AlarmDescription") or "").strip(),
                    "correlation_id": "",
                    "rows": [row],
                    "has_critical": False,
                    "related_alarms": [],
                    "related_alarm": "",
                    "ip_address": (row.get("IPAddress") or row.get("IP_Address") or "").strip(),
                }
                seen.add(key)

        return out

# --------------------------------------------------------------------------------------------------
# Performance CSV loader + PerformanceAgent (detects KPI degradations)
# --------------------------------------------------------------------------------------------------

def load_performance_csv(path: str) -> Optional[pd.DataFrame]:
    """
    Load & normalize performance CSV:
    Expected columns:
      Network_Element, Site_ID, Throughput_Mbps, Latency_ms, Call_Drop_Rate_%,
      Handover_Success_Rate_%, PRB_Utilization_%, RRC_Connection_Attempts, Successful_RRC_Connections
    """
    try:
        df = pd.read_csv(path)
        # normalize column names
        df.columns = [str(c).strip() for c in df.columns]
        # coerce numeric fields
        num_cols = [
            "Throughput_Mbps", "Latency_ms", "Call_Drop_Rate_%",
            "Handover_Success_Rate_%", "PRB_Utilization_%",
            "RRC_Connection_Attempts", "Successful_RRC_Connections",
        ]
        for c in num_cols:
            if c in df.columns:
                df[c] = pd.to_numeric(df[c], errors="coerce")
        # derived KPI: RRC success rate %
        if {"RRC_Connection_Attempts", "Successful_RRC_Connections"}.issubset(df.columns):
            attempts = df["RRC_Connection_Attempts"].replace(0, pd.NA)
            df["RRC_Success_Rate_%"] = (df["Successful_RRC_Connections"] / attempts) * 100.0
            df["RRC_Success_Rate_%"] = df["RRC_Success_Rate_%"].fillna(0.0)
        else:
            df["RRC_Success_Rate_%"] = 100.0
        # canonical keys
        if "Network_Element" not in df.columns:
            raise ValueError("Performance CSV missing Network_Element")
        if "Site_ID" not in df.columns:
            df["Site_ID"] = ""
        return df
    except Exception as e:
        print(f"[agents_core] performance load failed: {e}")
        return None


class PerformanceAgent:
    """
    Detect performance degradations using simple thresholds and a composite severity score.
    Severity mapping (sum of points):
      0-1: none, 2-3: minor, 4-6: major, >=7: critical
    Thresholds are overrideable via env:
      PERF_TP_LOW (Mbps), PERF_LAT_HIGH (ms), PERF_CDR_HIGH (%),
      PERF_HO_SR_LOW (%), PERF_PRB_HIGH (%), PERF_RRC_SR_LOW (%)
    """

    # Defaults (can be overridden via environment)
    TP_LOW = float(os.getenv("PERF_TP_LOW", "100"))
    LAT_HIGH = float(os.getenv("PERF_LAT_HIGH", "80"))
    CDR_HIGH = float(os.getenv("PERF_CDR_HIGH", "1.5"))
    HO_SR_LOW = float(os.getenv("PERF_HO_SR_LOW", "95"))
    PRB_HIGH = float(os.getenv("PERF_PRB_HIGH", "85"))
    RRC_SR_LOW = float(os.getenv("PERF_RRC_SR_LOW", "90"))

    @classmethod
    def _score_row(cls, r: Dict[str, Any]) -> Tuple[int, List[str]]:
        """
        Return (score, reasons[]) based on rule triggers.
        Higher score => worse condition.
        """
        score = 0
        reasons: List[str] = []

        tp = float(r.get("Throughput_Mbps", 0.0) or 0.0)
        lat = float(r.get("Latency_ms", 0.0) or 0.0)
        cdr = float(r.get("Call_Drop_Rate_%", 0.0) or 0.0)
        ho = float(r.get("Handover_Success_Rate_%", 100.0) or 100.0)
        prb = float(r.get("PRB_Utilization_%", 0.0) or 0.0)
        rrc = float(r.get("RRC_Success_Rate_%", 100.0) or 100.0)

        # Throughput low
        if tp < cls.TP_LOW:
            if tp < cls.TP_LOW * 0.5:
                score += 3
                reasons.append(f"Throughput low: {tp:.1f} Mbps")
            else:
                score += 2
                reasons.append(f"Throughput below target: {tp:.1f} Mbps")

        # Latency high
        if lat > cls.LAT_HIGH:
            if lat > cls.LAT_HIGH * 1.5:
                score += 3
                reasons.append(f"Latency high: {lat:.1f} ms")
            else:
                score += 2
                reasons.append(f"Latency above target: {lat:.1f} ms")

        # Call drop rate high
        if cdr > cls.CDR_HIGH:
            if cdr > cls.CDR_HIGH * 2:
                score += 3
                reasons.append(f"Call drop high: {cdr:.2f}%")
            else:
                score += 2
                reasons.append(f"Call drop above target: {cdr:.2f}%")

        # Handover success low
        if ho < cls.HO_SR_LOW:
            if ho < cls.HO_SR_LOW - 5:
                score += 2
            else:
                score += 1
            reasons.append(f"Handover success low: {ho:.2f}%")

        # PRB very high (congestion)
        if prb > cls.PRB_HIGH:
            if prb > cls.PRB_HIGH + 10:
                score += 2
            else:
                score += 1
            reasons.append(f"PRB utilization high: {prb:.2f}%")

        # RRC success low
        if rrc < cls.RRC_SR_LOW:
            if rrc < cls.RRC_SR_LOW - 10:
                score += 3
            else:
                score += 2
            reasons.append(f"RRC success low: {rrc:.2f}%")

        return score, reasons

    @staticmethod
    def _sev_from_score(score: int) -> str:
        if score >= 7:
            return "critical"
        if score >= 4:
            return "major"
        if score >= 2:
            return "minor"
        return "ok"

    @classmethod
    def detect_degradation(cls, df: Optional[pd.DataFrame]) -> Dict[str, Dict[str, Any]]:
        """
        Returns dict: key -> payload
          key: JSON ["perf", Network_Element]  (unique per element)
          payload: {
             "node": <Network_Element>, "site_id": <Site_ID>, "severity": <str>,
             "score": <int>, "reasons": [..], "metrics": {...}
          }
        Only entries with severity != "ok" are returned.
        """
        out: Dict[str, Dict[str, Any]] = {}
        if df is None or df.empty:
            return out

        for _, row in df.iterrows():
            r = row.to_dict()
            ne = str(r.get("Network_Element") or "").strip()
            site_id = str(r.get("Site_ID") or "").strip()
            if not ne:
                continue

            score, reasons = cls._score_row(r)
            sev = cls._sev_from_score(score)
            if sev == "ok":
                continue

            key = json.dumps(["perf", ne], ensure_ascii=False, separators=(",", ":"))
            metrics = {
                "Throughput_Mbps": float(r.get("Throughput_Mbps", 0.0) or 0.0),
                "Latency_ms": float(r.get("Latency_ms", 0.0) or 0.0),
                "Call_Drop_Rate_%": float(r.get("Call_Drop_Rate_%", 0.0) or 0.0),
                "Handover_Success_Rate_%": float(r.get("Handover_Success_Rate_%", 0.0) or 0.0),
                "PRB_Utilization_%": float(r.get("PRB_Utilization_%", 0.0) or 0.0),
                "RRC_Success_Rate_%": float(r.get("RRC_Success_Rate_%", 100.0) or 100.0),
            }
            out[key] = {
                "node": ne,
                "site_id": site_id,
                "severity": sev,
                "score": score,
                "reasons": reasons,
                "metrics": metrics,
            }
        return out


# Impact Helper (Site/Region mapping + Customer enrichment + Blast Radius)
# --------------------------------------------------------------------------------------------------
class ImpactHelper:
    """
    Orchestrator-owned helper (not a standalone agent):
    - Map nodes -> site -> region (via inventory)
    - Pull customers by impacted regions
    - Compute blast-radius score (0..100)
    """
    RISK_W = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1}

    @staticmethod
    def map_nodes_to_regions(nodes: List[str], inv: Optional[pd.DataFrame]) -> Tuple[List[str], Dict[str, Any]]:
        if inv is None or not nodes:
            return [], {"regions": [], "by_node": {}}
        inv = inv.copy()
        inv["node_l"] = inv["node"].astype(str).str.strip().str.lower()
        node_set = {n.strip().lower() for n in nodes}
        sub = inv[inv["node_l"].isin(node_set)]
        regions = sorted({str(x) for x in sub.get("region", pd.Series(dtype=str)).dropna().unique().tolist()})
        by_node = {}
        for _, r in sub.iterrows():
            by_node[str(r["node"])] = {
                "site_id": r.get("site_id"),
                "region": r.get("region"),
                "state": r.get("state"),
                "site_status": r.get("site_status"),
                "equipment_status": r.get("equipment_status"),
            }
        return regions, {"regions": regions, "by_node": by_node}

    @classmethod
    def customers_in_regions(cls, cust_enriched: Optional[pd.DataFrame], regions: List[str]) -> pd.DataFrame:
        if cust_enriched is None or not regions:
            return pd.DataFrame()
        return cust_enriched[cust_enriched["Region"].isin(regions)].copy()

    @classmethod
    def blast_radius(cls, customers: pd.DataFrame) -> Dict[str, Any]:
        """
        Compute blast radius metrics for the selected customers.

        Returns:
        {
            "score": int,
            "high_risk": int,
            "total": int,
            "risk_counts": {...},
            "by_region": [...],
            # NEW:
            "tier_counts": {"Regular": int, "VIP": int, "VVIP": int},
            "vvip_count": int,
            "vvip_ids": [<CustomerID>, ...]
        }
        """
        if customers is None or customers.empty:
            return {
                "score": 0,
                "high_risk": 0,
                "total": 0,
                "risk_counts": {"Critical": 0, "High": 0, "Medium": 0, "Low": 0},
                "by_region": [],
                # NEW
                "tier_counts": {"Regular": 0, "VIP": 0, "VVIP": 0},
                "vvip_count": 0,
                "vvip_ids": [],
            }

        total = int(len(customers))
        wsum = 0
        risk_counts = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}

        # Existing risk aggregation
        for _, r in customers.iterrows():
            risk = r.get("risk_level", "Low")
            risk_counts[risk] = risk_counts.get(risk, 0) + 1
            wsum += cls.RISK_W.get(risk, 1)

        # Normalize to 0..100 (4 = max weight)
        score = int(round(100.0 * (wsum / (4.0 * max(1, total)))))

        by_region = (
            customers.groupby("Region")["customer_lifetime_value"]
            .agg(["count", "sum"])
            .reset_index()
            .rename(columns={"count": "customers", "sum": "clv_sum"})
            .to_dict(orient="records")
        )

        # --- NEW: Tier counts + VVIP IDs
        # We normalized the loader to provide "CustomerTier"; still be defensive.
        tier_col = None
        for c in ("CustomerTier", "customertier", "customer_tier"):
            if c in customers.columns:
                tier_col = c
                break

        if tier_col is not None:
            tier_norm = (
                customers[tier_col].astype(str)
                .str.strip()
                .str.replace(r"[_\s\-]+", "", regex=True)
                .str.upper()
            )
            n_regular = int((tier_norm == "REGULAR").sum())
            n_vip     = int((tier_norm == "VIP").sum())
            n_vvip    = int((tier_norm == "VVIP").sum())
            vvip_ids  = (
                customers.loc[tier_norm == "VVIP", "CustomerID"].astype(str).tolist()
                if "CustomerID" in customers.columns else []
            )
        else:
            n_regular = n_vip = n_vvip = 0
            vvip_ids = []

        return {
            "score": score,
            "high_risk": int((customers["churn_probability"] >= 0.5).sum()),
            "total": total,
            "risk_counts": risk_counts,
            "by_region": by_region,
            # NEW:
            "tier_counts": {"Regular": n_regular, "VIP": n_vip, "VVIP": n_vvip},
            "vvip_count": n_vvip,
            "vvip_ids": vvip_ids,
        }

# ---------------------------------------------------------------------------
# Notification Agent (customer-friendly messages)
# Writes to logs/notifications.jsonl (append-only)
# ---------------------------------------------------------------------------

# Add this import near the top of agents_core.py
# === PATCH: Replace the entire NotificationAgent class in agents_core.py ===t)


try:
    from gmail import send_mail as _gmail_send_mail
except Exception:
    _gmail_send_mail = None

class NotificationAgent:
    """
    NotificationAgent with optional LLM integration and email notifications.
    Adds ledger-level dedupe so duplicates are not appended to logs/notifications.jsonl.
    """

    NOTIFS_LOG = os.getenv("NOTIFICATIONS_LOG", "logs/notifications.jsonl")
    USE_LLM = os.getenv("USE_LLM_NOTIFICATIONS", "false").strip().lower() in {"1", "true", "yes", "on"}
    _LLM = None  # lazy init

    # Email feature flags
    EMAIL_ON_NOTIFICATION = os.getenv("EMAIL_ON_NOTIFICATION", "false").strip().lower() in {"1", "true", "yes", "on"}
    EMAIL_TO = os.getenv("TO_EMAIL", "")
    EMAIL_CC = os.getenv("CC_EMAILS", "")

    # --- NEW: ledger dedupe controls ---
    LEDGER_DEDUP = os.getenv("NOTIF_LEDGER_DEDUP", "true").strip().lower() in {"1", "true", "yes", "on"}
    LEDGER_TTL_SEC = int(os.getenv("NOTIF_LEDGER_TTL_SEC", "0") or "0")  # 0 = permanent dedupe

    # in-memory index built lazily from notifications.jsonl
    _LEDGER_IDX: dict[str, dict] = {}
    _LEDGER_MTIME: float = 0.0
    _LEDGER_BUILT: bool = False

    @staticmethod
    def _safe_dir(path: str) -> None:
        d = os.path.dirname(path) or "."
        os.makedirs(d, exist_ok=True)

    @staticmethod
    def _regions_phrase(regions: list[str]) -> str:
        if not regions:
            return "your area"
        if len(regions) == 1:
            return regions[0]
        if len(regions) == 2:
            return f"{regions[0]} and {regions[1]}"
        return f"{', '.join(regions[:-1])}, and {regions[-1]}"

    # --- LLM helpers (unchanged short versions) --


    @classmethod
    def _lazy_llm(cls):
        if not cls.USE_LLM:
            return None
        if cls._LLM is not None:
            return cls._LLM
        try:
            from dotenv import load_dotenv
            load_dotenv()
            from langchain_openai import AzureChatOpenAI
            deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o-mini")
            cls._LLM = AzureChatOpenAI(deployment_name=deployment, temperature=0.0)
            return cls._LLM
        except Exception as e:
            cls._LLM = None
            cls.USE_LLM = False
            print(f"[NotificationAgent] LLM init disabled due to error: {e}")
            return None

    @classmethod
    def _gen_llm_text(cls, system_text: str, user_text: str) -> str:
        llm = cls._lazy_llm()
        if llm is None:
            return ""
        try:
            from langchain.schema import SystemMessage, HumanMessage
            resp = llm.invoke([SystemMessage(content=system_text), HumanMessage(content=user_text)])
            text = (getattr(resp, "content", "") or "").strip()
            return text[:800]
        except Exception as e:
            print(f"[NotificationAgent] LLM generate error: {e}")
            return ""

    # --- EMAIL helpers ---
    @classmethod
    def _email_subject(cls, payload: dict) -> str:
        t = payload.get("type", "").lower()
        regions = payload.get("regions", [])
        area = cls._regions_phrase(regions)
        if t == "incident":
            return f"[{payload.get('severity','').upper()}] Network incident in {area}"
        if t == "resolution":
            return f"[RESOLVED] Issue in {area}"
        if t == "performance":
            return f"[{payload.get('severity','').upper()}] Performance degradation in {area}"
        if t == "performance_improvement":
            return f"[IMPROVING] Performance update for {area}"
        # --- NEW ---
        if t == "manual_intervention":
            return f"[ACTION NEEDED] Manual intervention in {area}"
        # -----------
        return f"Network notification for {area}"

    @classmethod
    def _send_email_if_enabled(cls, payload: dict) -> bool:
        if not (cls.EMAIL_ON_NOTIFICATION and _gmail_send_mail):
            return False
        try:
            subject = cls._email_subject(payload)
            body = str(payload.get("message", "")).strip()
            if not body:
                return False
            cc = [x.strip() for x in cls.EMAIL_CC.split(",") if x.strip()] if cls.EMAIL_CC else None
            _gmail_send_mail(subject, body, to=cls.EMAIL_TO or None, cc=cc)
            return True
        except Exception as e:
            print(f"[NotificationAgent] email send failed: {e}")
            return False

    # --- LEDGER DEDUPE ---
    @staticmethod
    def _dedup_key(payload: dict) -> str:
        t = (payload.get("type") or "").strip().lower()
        node = (payload.get("node") or "").strip()
        site = (payload.get("site_id") or "").strip()
        sev = (payload.get("severity") or "").strip().lower()
        regions = ",".join(sorted([str(r).strip() for r in (payload.get("regions") or [])]))
        raw_reasons = payload.get("reasons") or []
        reasons = []
        for r in raw_reasons:
            base = str(r).split(":", 1)[0].strip().lower().replace(" ", "_").replace("-", "_")
            if base:
                reasons.append(base)
        reasons_key = ",".join(sorted(set(reasons)))
        alarm_type = (payload.get("alarm_type") or "").strip().lower()
        return "|".join([t, node, site, regions, sev, reasons_key, alarm_type])

    @classmethod
    def _load_ledger_index(cls) -> None:
        if not cls.LEDGER_DEDUP:
            return
        path = cls.NOTIFS_LOG
        if not os.path.exists(path):
            cls._LEDGER_IDX.clear()
            cls._LEDGER_BUILT = True
            cls._LEDGER_MTIME = 0.0
            return
        try:
            mtime = os.path.getmtime(path)
        except Exception:
            mtime = 0.0
        if cls._LEDGER_BUILT and mtime == cls._LEDGER_MTIME:
            return

        idx: dict[str, dict] = {}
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
                    key = cls._dedup_key(obj)
                    if not key:
                        continue
                    idx[key] = {
                        "ts": obj.get("ts") or "",
                        "type": obj.get("type") or "",
                    }
        except Exception as e:
            print(f"[NotificationAgent] WARN: ledger index refresh failed: {e}")

        cls._LEDGER_IDX = idx
        cls._LEDGER_MTIME = mtime
        cls._LEDGER_BUILT = True

    @classmethod
    def _ledger_hit(cls, payload: dict) -> bool:
        if not cls.LEDGER_DEDUP:
            return False
        try:
            cls._load_ledger_index()
            key = cls._dedup_key(payload)
            if not key:
                return False
            hit = cls._LEDGER_IDX.get(key)
            if not hit:
                return False
            if cls.LEDGER_TTL_SEC > 0:
                try:
                    old_ts = pd.to_datetime(hit.get("ts"), utc=True)
                    if (pd.Timestamp.utcnow() - old_ts) > pd.Timedelta(seconds=cls.LEDGER_TTL_SEC):
                        return False
                except Exception:
                    return False
            return True
        except Exception:
            return False

    # --- Public methods (each uses ledger dedupe guard before writing) ---
# --- Defaults for manual intervention (env-tunable) ---
    ASSIGNED_GROUP_DEFAULT = os.getenv("ASSIGNED_GROUP_DEFAULT", "Backhaul-Network")
    MANUAL_INTERVENTION_PRIORITY = int(os.getenv("MANUAL_INTERVENTION_PRIORITY", "990") or "990")

    @classmethod
    def send_manual_intervention(cls,
                                 *,
                                 node: str,
                                 site_id: str,
                                 regions: list,
                                 severity: str,
                                 alarm_type: str,
                                 correlation_id: str,
                                 incident_id: str,
                                 assigned_group: str | None = None,
                                 reason: str = "",
                                 message: str | None = None) -> dict:
        """
        Emit a manual intervention notification with the exact payload shape requested.
        Dedupe ledger prevents duplicates in logs/notifications.jsonl.
        """
        # Normalize regions list
        try:
            if isinstance(regions, str):
                regions = [r.strip() for r in regions.split(",") if r.strip()]
        except Exception:
            regions = regions or []

        assigned_group = (assigned_group or cls.ASSIGNED_GROUP_DEFAULT).strip()

        # Default message per request format
        if not message:
            message = (f"We’ve escalated the issue on {node} for manual intervention. "
                       f"Reason: {reason}. Our engineers have been notified.")

        payload = {
            "type": "manual_intervention",
            "status": "manual",
            "priority": cls.MANUAL_INTERVENTION_PRIORITY,
            "node": node,
            "site_id": site_id or "",
            "regions": regions or [],
            "severity": (severity or "").strip().lower(),
            "alarm_type": alarm_type,
            "correlation_id": correlation_id,
            "incident_id": incident_id,              # ServiceNow Incident ID (e.g., INC0091829)
            "assigned_group": assigned_group,        # e.g., Backhaul-Network
            "reason": reason,
            "message": message,
            "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
        }

        # --- LEDGER DEDUPE GUARD ---
        if cls._ledger_hit(payload):
            payload["dedup_skipped"] = True
            return payload

        # Persist notification
        cls._safe_dir(cls.NOTIFS_LOG)
        with open(cls.NOTIFS_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")

        # Optional email
        payload["email_sent"] = cls._send_email_if_enabled(payload)
        return payload
    
    @classmethod
    def send_incident(cls, node: str, regions: list[str], sev: str, alarm_type: str,
                      blast: dict, correlation_id: str = "") -> dict:
        llm_used = False
        area = cls._regions_phrase(regions)
        if cls.USE_LLM:
            system = ("You are a telecom provider's customer communications assistant. "
                      "Write clear, empathetic, plain-language updates (≤2 sentences). "
                      "Avoid internal jargon, IDs, or blame.")
            user = (f"Issue context:\n- Area: {area}\n- Severity: {sev}\n- Type: {alarm_type}\n"
                    f"- Estimated impact score (0-100): {blast.get('score', 0)}\n"
                    f"- High-risk customers: {blast.get('high_risk', 0)} of {blast.get('total', 0)}\n\n"
                    f"Write a customer-facing incident update (≤2 sentences).")
            message = cls._gen_llm_text(system, user)
            llm_used = bool(message)
        if not llm_used:
            message = (f"We’re investigating a network issue affecting {area} (Severity {sev}). "
                       f"Estimated impact: {blast.get('score', 0)}% blast radius; "
                       f"{blast.get('high_risk', 0)} high‑risk customers in scope. "
                       f"Our teams have initiated self‑healing and will update you shortly.")

        payload = {
            "type": "incident",
            "node": node,
            "regions": regions,
            "severity": sev,
            "alarm_type": alarm_type,
            "blast_radius": blast,
            "correlation_id": correlation_id,
            "message": message,
            "llm_used": llm_used,
            "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
        }

        if cls._ledger_hit(payload):
            payload["dedup_skipped"] = True
            return payload

        cls._safe_dir(cls.NOTIFS_LOG)
        with open(cls.NOTIFS_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
        payload["email_sent"] = cls._send_email_if_enabled(payload)
        return payload

    @classmethod
    def send_resolution(cls, node: str, regions: list[str], alarm_type: str, correlation_id: str = "") -> dict:
        llm_used = False
        area = cls._regions_phrase(regions)
        if cls.USE_LLM:
            system = ("You are a telecom provider's customer communications assistant. "
                      "Write clear, appreciative, plain-language resolution updates (≤2 sentences).")
            user = (f"Outage/incident has been resolved.\n- Area: {area}\n- Type: {alarm_type}\n\n"
                    f"Write a customer-facing resolution update (≤2 sentences).")
            message = cls._gen_llm_text(system, user)
            llm_used = bool(message)
        if not llm_used:
            message = (f"Good news — the network issue in {area} ({alarm_type}) has been resolved. "
                       f"Services should be back to normal. Thanks for your patience.")

        payload = {
            "type": "resolution",
            "node": node,
            "regions": regions,
            "alarm_type": alarm_type,
            "correlation_id": correlation_id,
            "message": message,
            "llm_used": llm_used,
            "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
        }

        if cls._ledger_hit(payload):
            payload["dedup_skipped"] = True
            return payload

        cls._safe_dir(cls.NOTIFS_LOG)
        with open(cls.NOTIFS_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
        payload["email_sent"] = cls._send_email_if_enabled(payload)
        return payload

    @classmethod
    def send_performance(cls, node: str, site_id: str, regions: list[str], severity: str,
                         metrics: dict, affected_customers: int, reasons: list[str], correlation_id: str = "") -> dict:
        llm_used = False
        area = cls._regions_phrase(regions)
        if cls.USE_LLM:
            system = ("You are a telecom provider's customer communications assistant. "
                      "Write clear, empathetic, short updates (≤2 sentences).")
            user = (f"Performance degradation detected.\n- Area: {area}\n- Severity: {severity}\n"
                    f"- Affected customers (estimate): {affected_customers}\n"
                    f"- KPIs: {json.dumps(metrics, ensure_ascii=False)}\n"
                    f"- Reasons: {', '.join(reasons)}\n\n"
                    f"Write a customer-facing update (≤2 sentences), suggesting we are working to restore quality.")
            message = cls._gen_llm_text(system, user)
            llm_used = bool(message)
        if not llm_used:
            message = (f"We’re addressing a network performance issue in {area} (severity {severity}). "
                       f"Estimated {affected_customers} customers may notice slower speeds or higher latency. "
                       f"Our teams are optimizing the network and will update you soon.")

        payload = {
            "type": "performance",
            "node": node,
            "site_id": site_id,
            "regions": regions,
            "severity": severity,
            "metrics": metrics,
            "affected_customers": affected_customers,
            "reasons": reasons,
            "correlation_id": correlation_id,
            "message": message,
            "llm_used": llm_used,
            "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
        }

        if cls._ledger_hit(payload):
            payload["dedup_skipped"] = True
            return payload

        cls._safe_dir(cls.NOTIFS_LOG)
        with open(cls.NOTIFS_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
        payload["email_sent"] = cls._send_email_if_enabled(payload)

        # Optional: enqueue config action if latency above target/high (unchanged)
        try:
            cls._enqueue_config_action_reduce_latency(
                node=node,
                site_id=site_id,
                regions=regions,
                metrics=metrics,
                reasons=reasons,
            )
        except Exception:
            pass

        return payload

    @classmethod
    def send_performance_improvement(cls, node: str, site_id: str, regions: list[str], severity: str,
                                     old_severity: str, metrics: dict, affected_customers: int,
                                     reasons: list[str], old_score: int = 0, new_score: int = 0,
                                     correlation_id: str = "") -> dict:
        llm_used = False
        area = cls._regions_phrase(regions)
        if cls.USE_LLM:
            system = ("You are a telecom provider's customer communications assistant. "
                      "Write brief, positive, plain-language updates (≤2 sentences).")
            user = (f"Network performance is trending better.\n- Area: {area}\n"
                    f"- Severity: improving from {old_severity} to {severity}\n"
                    f"- Affected customers (estimate): {affected_customers}\n"
                    f"- KPIs now: {json.dumps(metrics, ensure_ascii=False)}\n"
                    f"- Reasons: {', '.join(reasons)}\n- Score: {old_score} → {new_score}\n\n"
                    f"Write a customer-facing improvement update (≤2 sentences).")
            message = cls._gen_llm_text(system, user)
            llm_used = bool(message)
        if not llm_used:
            message = (f"Service quality in {area} is improving (now {severity}). "
                       f"An estimated {affected_customers} customers may still notice some impact while we complete optimizations.")

        payload = {
            "type": "performance_improvement",
            "node": node,
            "site_id": site_id,
            "regions": regions,
            "severity": severity,
            "old_severity": old_severity,
            "metrics": metrics,
            "affected_customers": affected_customers,
            "reasons": reasons,
            "old_score": old_score,
            "new_score": new_score,
            "correlation_id": correlation_id,
            "message": message,
            "llm_used": llm_used,
            "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
        }

        if cls._ledger_hit(payload):
            payload["dedup_skipped"] = True
            return payload

        cls._safe_dir(cls.NOTIFS_LOG)
        with open(cls.NOTIFS_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
        payload["email_sent"] = cls._send_email_if_enabled(payload)
        return payload

    # --- Existing enqueue method (unchanged) ---
    @classmethod
    def _enqueue_config_action_reduce_latency(cls, *, node: str, site_id: str, regions: list,
                                              metrics: dict, reasons: list) -> dict:
        """
        Enqueue a 'reduce_latency' configuration action only when latency-related reasons are present.
        Includes a 'not_before' timestamp honoring CFG_QUEUE_DELAY_SEC (default 120s).
        """
        lat = 0.0
        try:
            lat = float((metrics or {}).get("Latency_ms", 0.0) or 0.0)
        except Exception:
            pass
        reasons_l = [str(r).strip().lower() for r in (reasons or [])]
        if not any(("latency above target" in r) or ("latency high" in r) for r in reasons_l):
            return {}

        delay_sec = int(os.getenv("CFG_QUEUE_DELAY_SEC", "120") or "120")
        not_before = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=max(0, delay_sec))).isoformat()

        action = {
            "id": uuid.uuid4().hex,
            "type": "reduce_latency",
            "node": node,
            "site_id": site_id,
            "regions": regions or [],
            "current_latency_ms": lat,
            "target_latency_ms": float(os.getenv("PERF_LAT_HIGH", "80")),
            "not_before": not_before,  # <-- NEW: enforce delay gate
            "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
            "source": "NotificationAgent",
        }
        try:
            d = os.path.dirname(CONFIG_QUEUE_PATH) or "."
            os.makedirs(d, exist_ok=True)
            with open(CONFIG_QUEUE_PATH, "a", encoding="utf-8") as f:
                f.write(json.dumps(action, ensure_ascii=False) + "\n")
        except Exception as e:
            print(f"[NotificationAgent] WARN: failed to enqueue config action: {e}")
            return {}
        try:
            ProcessFlow.agent("NotificationAgent", "enqueue_config",
                              config_action="reduce_latency", node=node, site_id=site_id, delay_sec=delay_sec)
        except Exception:
            pass
        return action
# ---------------------------------------------------------------------------
# ProcessFlow logger — emits numbered steps you asked for
# Writes a JSONL stream; also emits a simple text line in same object
# ---------------------------------------------------------------------------

# ---- REPLACE ProcessFlow class in agents_core.py ----
import time
import tempfile

class ProcessFlow:
    """
    Unified process/agent logger.
    - log(step_no, message, **fields): your numbered flow logs (Log 1..6)
    - agent(agent, action, **fields): emits AGENT=... ACTION=... lines before steps
    Both write to PROCESS_FLOW_LOG (JSONL) and mirror a compact line to console.
    Robust against Windows/OneDrive file locks: retries + fallback.
    """

    # Expand %ENVVARS% and ~ in the path, default to project ./data
    _cfg_path = os.getenv("PROCESS_FLOW_LOG", "logs/process_flow.jsonl")
    FLOW_LOG = os.path.expanduser(os.path.expandvars(_cfg_path))

    TO_CONSOLE = os.getenv("PROCESS_FLOW_TO_CONSOLE", "true").strip().lower() in {"1", "true", "yes", "on"}

    # Retry settings for transient locks (e.g., OneDrive/AV)
    _RETRIES = int(os.getenv("PROCESS_FLOW_RETRIES", "5"))          # attempts
    _BACKOFF_SEC = float(os.getenv("PROCESS_FLOW_BACKOFF_SEC", "0.25"))  # base backoff seconds

    @staticmethod
    def _safe_dir(path: str) -> None:
        d = os.path.dirname(path) or "."
        os.makedirs(d, exist_ok=True)

    @classmethod
    def _fallback_path(cls) -> str:
        """Fallback to a temp folder if the primary path keeps failing."""
        d = os.path.join(tempfile.gettempdir(), "vfuk_ai_agent")
        os.makedirs(d, exist_ok=True)
        return os.path.join(d, "process_flow.jsonl")

    @classmethod
    def _try_open_append(cls, path: str):
        """Open file for append with retries; return file handle or raise."""
        cls._safe_dir(path)
        last_err = None
        for i in range(cls._RETRIES):
            try:
                return open(path, "a", encoding="utf-8")
            except PermissionError as e:
                last_err = e
                # Exponential-ish backoff
                time.sleep(cls._BACKOFF_SEC * (i + 1))
            except FileNotFoundError:
                # Directory may have been removed between attempts
                cls._safe_dir(path)
                time.sleep(0.05)
        if last_err:
            raise last_err
        raise PermissionError(f"Could not open {path} for append")

    @classmethod
    def _write(cls, obj: dict):
        # First try primary path with retries
        try:
            with cls._try_open_append(cls.FLOW_LOG) as f:
                f.write(json.dumps(obj, ensure_ascii=False, default=str) + "\n")
                return
        except PermissionError as e:
            # Fall back to a temp location to keep the daemon alive
            fb = cls._fallback_path()
            try:
                with cls._try_open_append(fb) as f:
                    f.write(json.dumps(obj, ensure_ascii=False, default=str) + "\n")
                print(f"[ProcessFlow] WARN: Permission denied on '{cls.FLOW_LOG}'. "
                      f"Wrote to fallback '{fb}'. err={e}")
            except Exception as e2:
                # Last resort: emit to console only
                print(f"[ProcessFlow] ERROR: Failed to write both primary '{cls.FLOW_LOG}' and fallback. err={e2}")
        except Exception as e:
            print(f"[ProcessFlow] ERROR: Unexpected write error: {e}")

    @classmethod
    def agent(cls, agent: str, action: str, **fields):
        payload = {
            "kind": "agent",
            "agent": agent,
            "action": action,
            "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
            **fields
        }
        cls._write(payload)
        if cls.TO_CONSOLE:
            key = fields.get("key", "")
            node = fields.get("node", "")
            print(f'{payload["ts"]} AGENT={agent:<16} ACTION={action:<24} key={key} node={node}')
        return payload

    @classmethod
    def log(cls, step_no: int, message: str, **fields):
        payload = {
            "kind": "step",
            "step": step_no,
            "text": f"Log {step_no} - {message}",
            "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
            **fields
        }
        cls._write(payload)
        if cls.TO_CONSOLE:
            key = fields.get("key", "")
            node = fields.get("node", "")
            print(f'{payload["ts"]} {payload["text"]:<45} key={key} node={node}')
        return payload
# ---- END REPLACE ----

# ----------------------------- ServiceNow TMF642 Alarm integration -----------------------------
# Maps native alarm JSON -> ServiceNow POST payload, posts it, and stores responses in /data.

import ssl
import urllib.request, urllib.error

def _normalize_probable_cause(alarm_type: str) -> str:
    if not alarm_type:
        return "Unknown"
    s = str(alarm_type).lower()
    if "power" in s: return "Power"
    if "cpu" in s: return "CPU"
    if "memory" in s: return "Memory"
    if "link" in s or "ethernet" in s: return "Link"
    if "disk" in s or "storage" in s: return "Storage"
    if "license" in s: return "License"
    return alarm_type

def _normalize_severity(sev: str) -> str:
    """
    TMF642/ServiceNow requires uppercase enumerations:
    CLEAR, CRITICAL, MAJOR, MINOR, WARNING  (Zurich docs)
    """
    s = (sev or "").strip().upper()
    if s in {"CLEAR","CRITICAL","MAJOR","MINOR","WARNING"}: return s
    if s == "CRIT": return "CRITICAL"
    if s == "WARN": return "WARNING"
    return s or "MAJOR"  # safe default
# Ref for enums & state semantics: ServiceNow Alarm Management Open API (Zurich)
# https://www.servicenow.com/docs/bundle/zurich-api-reference/page/integrate/inbound-rest/concept/alarm-open-api.html

def _map_status_to_state(status: str) -> str:
    """
    For new incoming alarms, 'Ready' is appropriate (creates Alert).
    Other values in docs: Ready / Processed / Ignored / Error.
    """
    s = (status or "").strip().upper()
    if s == "OPEN": return "Ready"
    if s in {"ACK","ACKNOWLEDGED"}: return "Processed"
    if s in {"CLOSED","CLEAR","CLEARED","RESOLVED"}: return "Processed"
    return "Ready"

def _build_alarm_details(description: str | None, ip: str | None, related: str | None) -> str:
    parts = []
    if description: parts.append(str(description))
    if ip: parts.append(f"ip={ip}")
    if related: parts.append(f"related={related}")
    return " | ".join(parts)

def map_to_servicenow(body: dict, source_system_id: str = None, use_corr_as_msg_key: bool = None) -> dict:
    source_system_id = source_system_id or os.getenv("SN_SOURCE_SYSTEM_ID", "Alarm Management Open API")
    if use_corr_as_msg_key is None:
        use_corr_as_msg_key = os.getenv("SN_USE_CORR_AS_MSG_KEY", "true").strip().lower() in {"1", "true", "yes", "on"}

    alarm_type = body.get("alarm_type")

    def _build_alarm_details(description: str = None, ip: str = None, related: str = None) -> str:
        parts = []
        if description:
            parts.append(str(description))
        if ip:
            parts.append(f"ip={ip}")
        if related:
            parts.append(f"related={related}")
        return " \n ".join(parts)

    payload = {
        "alarmType": alarm_type,
        "perceivedSeverity": _normalize_severity(body.get("severity")),
        "probableCause": _normalize_probable_cause(alarm_type),
        "alarmedObject": {"id": body.get("node")},
        "sourceSystemId": source_system_id,
        "externalAlarmId": body.get("alarm_id"),
        "state": _map_status_to_state(body.get("status")),  # 'Ready' for OPEN
        "alarmDetails": _build_alarm_details(
            body.get("description"),
            body.get("ip_address"),
            body.get("related_alarm"),
        ),
        # Make message_key stable & de-duplicable
        "message_key": (
            f"{body.get('correlation_id')}_{body.get('node')}" if use_corr_as_msg_key and body.get("correlation_id")
            else body.get("alarm_id")
        ) or body.get("alarm_id") or body.get("correlation_id") or "",
    }

    # NEW: TMF relatedAlarm array when FaultAgent supplied structured related_alarms
    rel = body.get("related_alarms") or []
    if isinstance(rel, list) and rel:
        payload["relatedAlarm"] = [
            {
                "name": f"{(r.get('alarm_id') or '')}-{(r.get('alarm_type') or '')}".strip("-"),
                "description": f"Related {r.get('severity', '')}",
            }
            for r in rel
        ]

    return payload
import os, re, json, threading, time, random, datetime as dt
import urllib.request, urllib.error, urllib.parse, ssl


class ServiceNowAlarmClient:

    # === BEGIN: Incident polling configuration & state =========================
    TICKETS_OPEN_PATH = os.getenv("TICKETS_OPEN_PATH", "logs/tickets_open.json")
    TABLE_TIMEOUT = float(os.getenv("SN_TABLE_TIMEOUT", "10"))

    # Poller toggles / timing (tune as needed)
    INCIDENT_POLL_ENABLED = os.getenv("SN_INCIDENT_POLL_ENABLED", "true").strip().lower() in {"1","true","yes","on"}
    INCIDENT_MAX_WAIT_SEC = int(os.getenv("SN_INCIDENT_MAX_WAIT_SEC", "600"))     # total time to keep trying (default 10m)
    INCIDENT_INITIAL_DELAY_SEC = int(os.getenv("SN_INCIDENT_INITIAL_DELAY_SEC", "5"))
    INCIDENT_BACKOFF_BASE_SEC = float(os.getenv("SN_INCIDENT_BACKOFF_BASE_SEC", "2"))  # exponential backoff base
    INCIDENT_BACKOFF_MAX_SEC = float(os.getenv("SN_INCIDENT_BACKOFF_MAX_SEC", "30"))   # cap per-sleep
    INCIDENT_JITTER_FRAC = float(os.getenv("SN_INCIDENT_JITTER_FRAC", "0.25"))        # +/-25% jitter

    # Internal coordination
    _POLLING_ALARMS: set[str] = set()
    _POLL_LOCK = threading.Lock()
    _TICKETS_LOCK = threading.Lock()
    # === END: Incident polling configuration & state ===========================
    # --- Ticket ledgers / caches ---
    TICKETS_EXTRA_PATHS = [p for p in os.getenv("TICKETS_EXTRA_PATHS","").split(":") if p.strip()]
    TICKETS_INDEX_PATH  = os.getenv("TICKETS_INDEX_PATH","")
    TICKETS_CLOSED_PATH = os.getenv("TICKETS_CLOSED_PATH","")


    """
    POSTs TMF642 alarm payloads to ServiceNow and persists the bundle on disk.
    """
    POST_URL = os.getenv("SN_POST_URL","https://cognizantdemo8.service-now.com/api/sn_ind_tmf642/alarm_mgmt/alarm")
    GET_URL_TMPL = os.getenv("SN_GET_URL_TMPL","https://cognizantdemo8.service-now.com/api/sn_ind_tmf642/alarm_mgmt/alarm/{id}")
    USER = os.getenv("SN_USER")
    PASS = os.getenv("SN_PASS")
    TIMEOUT = float(os.getenv("SN_TIMEOUT","15"))
    VERIFY_SSL = os.getenv("SN_VERIFY_SSL","true").strip().lower() in {"1","true","yes","on"}
    RESP_DIR = os.getenv("SN_RESP_DIR","logs/servicenow")
    RESP_LOG = os.getenv("SN_RESP_LOG","logs/servicenow_responses.jsonl")

    # Add near your config (top of class)
    TICKETS_EXTRA_PATHS = [p for p in os.getenv("TICKETS_EXTRA_PATHS", "").split(":") if p.strip()]
    # Map alarm_id -> correlation_id for use by the poller & fast path lookups
    _ALARM_TO_CORR: dict[str, str] = {}
    # Add with other class constants (inside ServiceNowAlarmClient)
    CLEAR_URL_TMPL = os.getenv(
        "SN_CLEAR_URL_TMPL",
        "https://cognizantdemo8.service-now.com/api/sn_ind_tmf642/alarm_mgmt/alarm/{id}/clear"
    )

    @classmethod
    def clear_via_post(cls, alarm_id: str, *, clear_system_id: str, clear_user_id: str,
                    cleared_time_iso: Optional[str] = None) -> dict:
        """
        Clear an alarm using the ServiceNow Clear POST endpoint:
        POST /api/sn_ind_tmf642/alarm_mgmt/alarm/{id}/clear

        Sends a minimal JSON body with clearSystemId, clearUserId and optional alarmClearedTime.
        Persists the bundle and emits ProcessFlow logs (920/921).
        """
        if not alarm_id:
            return {}

        if cleared_time_iso is None:
            cleared_time_iso = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

        # Build URL (allow env override)
        url = (os.getenv("SN_CLEAR_URL_TMPL") or cls.CLEAR_URL_TMPL).format(
            id=quote(alarm_id, safe="")
        )
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        auth = (cls.USER, cls.PASS) if cls.USER and cls.PASS else None
        body = {
            "clearSystemId": clear_system_id,
            "clearUserId": clear_user_id,
            "alarmClearedTime": cleared_time_iso,
        }

        resp_json, status, error, err_body = None, None, None, ""
        # Try 'requests' first
        try:
            import requests  # type: ignore
            try:
                r = requests.post(url, json=body, headers=headers, auth=auth,
                                timeout=cls.TIMEOUT, verify=cls.VERIFY_SSL)
                status = r.status_code
                ct = r.headers.get("Content-Type", "")
                r.raise_for_status()
                resp_json = r.json() if "json" in ct.lower() else {"raw": r.text}
            except Exception as e:
                status = getattr(getattr(e, "response", None), "status_code", None)
                try:
                    err_body = getattr(e, "response", None).text  # type: ignore
                except Exception:
                    pass
                error = f"{type(e).__name__}: {e}"
        except Exception:
            # urllib fallback
            data_bytes = json.dumps(body).encode("utf-8")
            req = urllib.request.Request(url, data=data_bytes, headers=headers, method="POST")
            context = None
            if not cls.VERIFY_SSL:
                context = ssl._create_unverified_context()
            try:
                with urllib.request.urlopen(req, timeout=cls.TIMEOUT, context=context) as resp:
                    status = getattr(resp, "status", None)
                    text = resp.read().decode("utf-8", "ignore")
                    try:
                        resp_json = json.loads(text)
                    except Exception:
                        resp_json = {"raw": text}
            except urllib.error.HTTPError as e:
                status = e.code
                err_body = e.read().decode("utf-8", "ignore")
                error = f"HTTPError {e.code}"
            except Exception as e:
                error = f"{type(e).__name__}: {e}"

        # Persist bundle (method tag = 'post_clear')
        try:
            cls._persist_bundle("post_clear", url, body, resp_json, status, error)
        except Exception:
            pass

        # ProcessFlow logs
        try:
            ProcessFlow.agent("ServiceNow", "POST_CLEAR", id=alarm_id, status=status)
            if error:
                ProcessFlow.log(920, "ServiceNow CLEAR POST failed",
                                id=alarm_id, status=status, error=error, error_body=err_body)
            else:
                ProcessFlow.log(921, "ServiceNow CLEAR POST success",
                                id=alarm_id, status=status)
        except Exception:
            pass

        if error:
            raise RuntimeError(error if not err_body else f"{error}; body={err_body}")
        return resp_json or {}


    @classmethod
    def _update_ticket_files(cls, alarm_id: str, incident_number: str) -> None:
        """
        Update tickets ledgers for the specific alarm -> incident mapping, then
        (temporarily) kick off a background backfill so other tickets that are still
        missing incident_id get populated asynchronously.

        NOTE: This preserves existing behavior and only adds a non-blocking call to
        cls._spawn_backfill() at the end. If the shim is not present, the try/except
        makes it a safe no-op.
        """
        # Primary file
        cls._update_tickets_open(alarm_id, incident_number)

        # Additional ledgers/caches
        for extra in cls.TICKETS_EXTRA_PATHS:
            saved = cls.TICKETS_OPEN_PATH
            try:
                # reuse the same update routine for each extra path
                cls.TICKETS_OPEN_PATH = extra
                cls._update_tickets_open(alarm_id, incident_number)
            finally:
                cls.TICKETS_OPEN_PATH = saved

        # --- TEMPORARY: trigger async backfill run so other tickets without
        # incident_id are updated in near "real-time" after any ticket change.
        try:
            cls._spawn_backfill()  # non-blocking; coalesced to 1 at a time
        except Exception:
            # If the shim isn't present or anything goes wrong, ignore silently
            pass

            # Primary file
            cls._update_tickets_open(alarm_id, incident_number)
            # Additional ledgers/caches
            for extra in cls.TICKETS_EXTRA_PATHS:
                saved = cls.TICKETS_OPEN_PATH
                try:
                    cls.TICKETS_OPEN_PATH = extra     # reuse the same update routine
                    cls._update_tickets_open(alarm_id, incident_number)
                finally:
                    cls.TICKETS_OPEN_PATH = saved


    @classmethod
    def _ensure_dirs(cls):
        os.makedirs(cls.RESP_DIR, exist_ok=True)
        os.makedirs(os.path.dirname(cls.RESP_LOG) or ".", exist_ok=True)

    @classmethod
    def post_from_native(cls, native_alarm: dict, source_system_id: str | None = None,
                         use_corr_as_msg_key: bool | None = None) -> dict:
        payload = map_to_servicenow(native_alarm, source_system_id, use_corr_as_msg_key)
        # capture correlation_id for this alarm_id
        try:
            corr_id = (native_alarm or {}).get("correlation_id") or ""
            alarm_id = (native_alarm or {}).get("alarm_id") or (payload or {}).get("externalAlarmId") or ""
            if alarm_id and corr_id:
                cls._ALARM_TO_CORR[alarm_id] = corr_id
        except Exception:
            pass


        # Check ledger de-dup BEFORE posting
        skip, prior_resp = cls._ledger_dedup_hit(payload)
        if skip:
            # Log a lightweight ProcessFlow entry, do NOT write a new ledger line
            try:
                ProcessFlow.log(902, "ServiceNow POST skipped (ledger de-dup)",
                                message_key=payload.get("message_key",""),
                                externalAlarmId=payload.get("externalAlarmId",""),
                                snow_id=prior_resp.get("id",""))
            except Exception:
                pass
            # Return prior response so caller can continue as if POST succeeded
            return prior_resp

        # Proceed with a real POST (will be persisted to ledger by _post_payload)
        return cls._post_payload(payload, native=native_alarm)
    
    @classmethod
    def _alert_query_variants_for_keys(cls, keys: list[str]) -> list[str]:
        q = []
        for k in [x for x in keys if x]:
            q.extend([
                f"message_key={k}^ORDERBYDESCsys_updated_on",
                f"message_keyENDSWITH{k}^ORDERBYDESCsys_updated_on",
                f"message_keyLIKE{k}^ORDERBYDESCsys_updated_on",
            ])
        return q


    @classmethod
    def _post_payload(cls, payload: dict, native: dict | None = None) -> dict:
        cls._ensure_dirs()

        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        auth = (cls.USER, cls.PASS) if cls.USER and cls.PASS else None
        resp_json: dict | None = None
        status = None
        error = None
        err_body = ""

        # Try requests first
        try:
            import requests  # type: ignore
            try:
                r = requests.post(
                    cls.POST_URL, json=payload, headers=headers, auth=auth,
                    timeout=cls.TIMEOUT, verify=cls.VERIFY_SSL
                )
                status = r.status_code
                ct = r.headers.get("Content-Type", "")
                r.raise_for_status()
                resp_json = r.json() if "json" in ct.lower() else {"raw": r.text}
            except Exception as e:
                status = getattr(getattr(e, "response", None), "status_code", None)
                try:
                    err_body = getattr(e, "response", None).text  # type: ignore
                except Exception:
                    pass
                error = f"{type(e).__name__}: {e}"
        except Exception:
            # urllib fallback
            data_bytes = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(cls.POST_URL, data=data_bytes, headers=headers, method="POST")
            context = None
            if not cls.VERIFY_SSL:
                context = ssl._create_unverified_context()
            try:
                with urllib.request.urlopen(req, timeout=cls.TIMEOUT, context=context) as resp:
                    status = getattr(resp, "status", None)
                    body = resp.read().decode("utf-8", "ignore")
                    try:
                        resp_json = json.loads(body)
                    except Exception:
                        resp_json = {"raw": body}
            except urllib.error.HTTPError as e:
                status = e.code
                body = e.read().decode("utf-8", "ignore")
                error = f"HTTPError {e.code}"
                err_body = body
            except Exception as e:
                error = f"{type(e).__name__}: {e}"

        # Persist bundle (POST)
        ts = dt.datetime.now(dt.timezone.utc)
        stamp = ts.strftime("%Y%m%dT%H%M%SZ")
        snow_id = (resp_json or {}).get("id") if isinstance(resp_json, dict) else None
        safe_id = (snow_id or "noid").replace("/", "_")
        file_path = os.path.join(cls.RESP_DIR, f"post_{stamp}_{safe_id}.json")
        bundle = {
            "ts": ts.isoformat(),
            "method": "POST",
            "status": status,
            "request": payload,
            "native": native,
            "response": (resp_json or ({"error_body": err_body} if err_body else None)),
            "error": (error if error else None),
        }
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(bundle, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[ServiceNowAlarmClient] WARN: persist failed: {e}")
        try:
            with open(cls.RESP_LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps(bundle, ensure_ascii=False) + "\n")
        except Exception as e:
            print(f"[ServiceNowAlarmClient] WARN: ledger append failed: {e}")

        # Update in-memory index on success (so subsequent posts in same run are deduped)
        try:
            cls._ledger_update_index_on_success(payload, resp_json or {}, status or 0)
        except Exception:
            pass

        # ProcessFlow logs
        try:
            ProcessFlow.agent("ServiceNow", "POST", id=snow_id or "", status=status)
            if error:
                ProcessFlow.log(900, "ServiceNow POST failed", status=status, error=error, error_body=err_body)
            else:
                ProcessFlow.log(901, "ServiceNow POST success", id=snow_id or "", status=status,
                                href=(resp_json or {}).get("href", ""))
        except Exception:
            pass

        if error:
            raise RuntimeError(error if not err_body else f"{error}; body={err_body}")

        # === Hook: fetch incident now; if not yet available, poll in background ==
        try:
            alarm_id = ""
            if isinstance(native, dict):
                alarm_id = (native.get("alarm_id") or "").strip()
            if not alarm_id:
                alarm_id = (payload.get("externalAlarmId") or "").strip()

            if alarm_id:
                # Try once immediately
                _, inc_num = cls._get_incident_for_alarm(alarm_id)
                if inc_num:
                    # Update ALL ledgers: open + extras + index + closed
                    cls._update_ticket_files(alarm_id, inc_num)
                else:
                    # Spawn non-blocking poller to keep checking until it appears
                    cls._spawn_incident_poll(alarm_id)

        except Exception:
            pass

        return resp_json or {}

    @classmethod
    def get_by_id(cls, snow_id: str) -> dict:
        url = cls.GET_URL_TMPL.format(id=urllib.parse.quote(snow_id, safe=""))
        headers = {"Accept":"application/json"}
        auth = (cls.USER, cls.PASS) if cls.USER and cls.PASS else None
        try:
            import requests  # type: ignore
            r = requests.get(url, headers=headers, auth=auth, timeout=cls.TIMEOUT, verify=cls.VERIFY_SSL)
            r.raise_for_status()
            return r.json()
        except Exception:
            req = urllib.request.Request(url, headers=headers, method="GET")
            context = None
            if not cls.VERIFY_SSL:
                context = ssl._create_unverified_context()
            with urllib.request.urlopen(req, timeout=cls.TIMEOUT, context=context) as resp:
                body = resp.read().decode("utf-8","ignore")
                try:
                    return json.loads(body)
                except Exception:
                    return {"raw": body}
    # ---------------- PATCH helpers ----------------
    @classmethod
    def _persist_bundle(cls, kind: str, url: str, request_obj: dict, response_obj: dict | None,
                        status: int | None, error: str | None) -> None:
        """Shared persistence for PATCH/POST/GET."""
        cls._ensure_dirs()
        ts = dt.datetime.now(dt.timezone.utc)
        stamp = ts.strftime("%Y%m%dT%H%M%SZ")
        snow_id = (response_obj or {}).get("id") if isinstance(response_obj, dict) else None
        safe_id = (snow_id or "noid").replace("/", "_")
        file_path = os.path.join(cls.RESP_DIR, f"{kind}_{stamp}_{safe_id}.json")
        bundle = {
            "ts": ts.isoformat(),
            "method": kind.upper(),
            "url": url,
            "request": request_obj,
            "response": response_obj,
            "status": status,
            "error": error,
        }
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(bundle, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[ServiceNowAlarmClient] WARN: persist failed: {e}")
        try:
            with open(cls.RESP_LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps(bundle, ensure_ascii=False) + "\n")
        except Exception as e:
            print(f"[ServiceNowAlarmClient] WARN: ledger append failed: {e}")

    @classmethod
    def patch_by_id(cls, alarm_id: str, patch: dict) -> dict:
        """
        PATCH /api/sn_ind_tmf642/alarm_mgmt/alarm/{id}
        Provide only the fields you want to change (partial update).
        Examples: {"ackState": "acknowledged"}, {"perceivedSeverity":"MAJOR"}, {"alarmDetails":"..."}.
        """
        # Build URL
        url = cls.GET_URL_TMPL.format(id=urllib.parse.quote(alarm_id, safe=""))
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        auth = (cls.USER, cls.PASS) if cls.USER and cls.PASS else None

        resp_json, status, error, err_body = None, None, None, ""
        # Try 'requests' first
        try:
            import requests  # type: ignore
            try:
                r = requests.patch(url, json=patch, headers=headers, auth=auth,
                                   timeout=cls.TIMEOUT, verify=cls.VERIFY_SSL)
                status = r.status_code
                ct = r.headers.get("Content-Type", "")
                r.raise_for_status()
                resp_json = r.json() if "json" in ct else {"raw": r.text}
            except Exception as e:
                status = getattr(getattr(e, "response", None), "status_code", None)
                try:
                    err_body = getattr(e, "response", None).text  # type: ignore
                except Exception:
                    pass
                error = f"{type(e).__name__}: {e}"
        except Exception:
            # urllib fallback
            data_bytes = json.dumps(patch).encode("utf-8")
            req = urllib.request.Request(url, data=data_bytes, headers=headers, method="PATCH")
            context = None
            if not cls.VERIFY_SSL:
                context = ssl._create_unverified_context()
            try:
                with urllib.request.urlopen(req, timeout=cls.TIMEOUT, context=context) as resp:
                    status = getattr(resp, "status", None)
                    body = resp.read().decode("utf-8", "ignore")
                    try:
                        resp_json = json.loads(body)
                    except Exception:
                        resp_json = {"raw": body}
            except urllib.error.HTTPError as e:
                status = e.code
                body = e.read().decode("utf-8", "ignore")
                error = f"HTTPError {e.code}"
                err_body = body
            except Exception as e:
                error = f"{type(e).__name__}: {e}"

        # Persist & log
        cls._persist_bundle("patch", url, patch, resp_json or ({"error_body": err_body} if err_body else None),
                            status, error)
        try:
            ProcessFlow.agent("ServiceNow", "PATCH", id=alarm_id, status=status)
            if error:
                ProcessFlow.log(910, "ServiceNow PATCH failed", id=alarm_id, status=status,
                                error=error, error_body=err_body)
            else:
                ProcessFlow.log(911, "ServiceNow PATCH success", id=alarm_id, status=status)
        except Exception:
            pass
        if error:
            raise RuntimeError(error if not err_body else f"{error}; body={err_body}")
        return resp_json or {}
    
    @classmethod
    def patch_related_alarms(cls, alarm_id: str, related_alarms: List[Dict[str, Any]]) -> dict:
        """
        Append/merge related alarms using TMF 'relatedAlarm' field.
        Uses the same PATCH endpoint: /api/sn_ind_tmf642/alarm_mgmt/alarm/{id}
        """
        if not (alarm_id and related_alarms):
            return {}
        patch = {
            "relatedAlarm": [
                {
                    "name": f"{(r.get('alarm_id') or '')}-{(r.get('alarm_type') or '')}".strip("-"),
                    "description": f"Related {r.get('severity', '')}",
                }
                for r in (related_alarms or [])
            ]
        }
        return cls.patch_by_id(alarm_id, patch)

    # Convenience wrappers -------------
    @classmethod
    def acknowledge(cls, alarm_id: str) -> dict:
        """
        Acknowledge an alarm (typical PATCH body).
        """
        # Doc examples show 'ackState' on the alarm object.
        # Allowed values vary by instance; 'acknowledged' is shown in SN examples.
        patch = {"ackState": "acknowledged"}
        return cls.patch_by_id(alarm_id, patch)

    @classmethod
    def update_fields(cls, alarm_id: str, *, severity: str | None = None,
                      state: str | None = None, details: str | None = None,
                      probable_cause: str | None = None, specific_problem: str | None = None) -> dict:
        """
        Generic field updates; only sends provided fields.
        Values should respect TMF642 enums (e.g., severity: CLEAR/CRITICAL/MAJOR/MINOR/WARNING).
        """
        patch: dict = {}
        if severity:
            patch["perceivedSeverity"] = (severity or "").strip().upper()
        if state:
            patch["state"] = state  # e.g., Ready/Processed/Ignored/Error per SN doc
        if details is not None:
            patch["alarmDetails"] = details
        if probable_cause is not None:
            patch["probableCause"] = probable_cause
        if specific_problem is not None:
            patch["specificProblem"] = specific_problem
        if not patch:
            return {}
        return cls.patch_by_id(alarm_id, patch)

    @classmethod
    def clear(cls, alarm_id: str, *, clear_system_id: str, clear_user_id: str,
              cleared_time_iso: str | None = None) -> dict:
        """
        Clear an alarm using the typical payload shown in SN TMF642 quick guide (PATCH).
        If cleared_time_iso is None, uses current UTC.
        """
        # Community article shows this shape for clear:
        # { "alarmClearedTime": "YYYY-MM-DD HH:MM:SS",
        #   "clearSystemId": "...", "clearUserId": "..." }
        # Some instances accept ISO8601 as well; we'll send ISO 8601 by default.
        if cleared_time_iso is None:
            cleared_time_iso = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        patch = {
            "alarmClearedTime": cleared_time_iso,
            "clearSystemId": clear_system_id,
            "clearUserId": clear_user_id,
        }
        return cls.patch_by_id(alarm_id, patch)
    
    # === BEGIN: Helpers for table API, GETs, lookup & tickets_open update ======
    @classmethod
    def _instance_base_url(cls) -> str:
        try:
            parts = urlsplit(cls.POST_URL)
            return f"{parts.scheme}://{parts.netloc}"
        except Exception:
            base = cls.POST_URL.split("/api/")[0].rstrip("/")
            return base if base.startswith("http") else ""

    @classmethod
    def _table_api_base(cls) -> str:
        base = cls._instance_base_url()
        return f"{base}/api/now/table" if base else ""

    @classmethod
    def _http_get_json(cls, url: str) -> dict:
        headers = {"Accept": "application/json"}
        auth = (cls.USER, cls.PASS) if cls.USER and cls.PASS else None
        # Try requests
        try:
            import requests  # type: ignore
            r = requests.get(url, headers=headers, auth=auth,
                             timeout=cls.TABLE_TIMEOUT, verify=cls.VERIFY_SSL)
            r.raise_for_status()
            return r.json()
        except Exception:
            import urllib.request, ssl, json as _json
            req = urllib.request.Request(url, headers=headers, method="GET")
            context = None
            if not cls.VERIFY_SSL:
                context = ssl._create_unverified_context()
            with urllib.request.urlopen(req, timeout=cls.TABLE_TIMEOUT, context=context) as resp:
                body = resp.read().decode("utf-8", "ignore")
                try:
                    return _json.loads(body)
                except Exception:
                    return {"raw": body}

    @classmethod
    def _alert_query_variants(cls, alarm_id: str) -> list[str]:
        """
        Your instance embeds the external alarm ID inside message_key (e.g., '<hash>_<alarmId>').
        Try exact equality, then ENDSWITH, then LIKE (newest first).
        """
        return [
            f"message_key={alarm_id}^ORDERBYDESCsys_updated_on",
            f"message_keyENDSWITH{alarm_id}^ORDERBYDESCsys_updated_on",
            f"message_keyLIKE{alarm_id}^ORDERBYDESCsys_updated_on",
        ]


    @classmethod
    def _get_incident_for_alarm(cls, alarm_id: str) -> tuple[str, str]:
        try:
            base = cls._table_api_base()
            if not (base and alarm_id):
                return "", ""
            keys = []
            corr = cls._ALARM_TO_CORR.get(alarm_id, "")
            if corr:
                keys.append(corr)         # try correlation_id first if present
            keys.append(alarm_id)          # then alarm_id
            for query in cls._alert_query_variants_for_keys(keys):
                params = {
                    "sysparm_query": query,
                    "sysparm_fields": "number,incident,message_key,sys_updated_on",
                    "sysparm_display_value": "all",
                    "sysparm_limit": "1",
                }
                url = f"{base}/em_alert?{urllib.parse.urlencode(params)}"
                alert_obj = cls._http_get_json(url)
                results = (alert_obj or {}).get('result') or []
                if not results:
                    continue
                inc = (results[0] or {}).get('incident')
                if isinstance(inc, dict):
                    inc_num = (inc.get('display_value') or "").strip()
                    inc_sys = (inc.get('value') or "").strip()
                    if not inc_sys:
                        link = inc.get('link') or ""
                        if link:
                            inc_sys = link.rstrip("/").split("/")[-1]
                    if inc_num:
                        try:
                            ProcessFlow.log(912, "ServiceNow incident linked",
                                            alarm_id=alarm_id,
                                            incident_id=inc_sys,
                                            incident_number=inc_num)
                        except Exception:
                            pass
                        return inc_sys, inc_num
            return "", ""
        except Exception:
            return "", ""

            """
            Return (incident_sys_id, incident_number) for an alarm_id, or ("","") if not found.
            This queries em_alert with message_key <variants> and reads incident.display_value (INC…).
            """
            try:
                base = cls._table_api_base()
                if not (base and alarm_id):
                    return "", ""
                for query in cls._alert_query_variants(alarm_id):
                    params = {
                        "sysparm_query": query,
                        "sysparm_fields": "number,incident,message_key,sys_updated_on",
                        "sysparm_display_value": "all",          # get display_value (INC…) + value (sys_id) when possible
                        "sysparm_limit": "1",
                    }
                    url = f"{base}/em_alert?{urllib.parse.urlencode(params)}"
                    alert_obj = cls._http_get_json(url)
                    results = (alert_obj or {}).get('result') or []
                    if not results:
                        continue

                    inc = (results[0] or {}).get('incident')
                    incident_number, incident_sys_id = "", ""
                    if isinstance(inc, dict):
                        incident_number = (inc.get('display_value') or "").strip()     # e.g., INC0090260
                        incident_sys_id  = (inc.get('value') or "").strip()            # sys_id (if present)
                        if not incident_sys_id:
                            link = inc.get('link') or ""                               # sometimes only a /task/<sys_id> link exists
                            if link:
                                incident_sys_id = link.rstrip("/").split("/")[-1]

                    if incident_number:
                        try:
                            ProcessFlow.log(912, "ServiceNow incident linked",
                                            alarm_id=alarm_id,
                                            incident_id=incident_sys_id,
                                            incident_number=incident_number)
                        except Exception:
                            pass
                        return incident_sys_id, incident_number
                return "", ""
            except Exception:
                return "", ""

                """Return (incident_sys_id, incident_number) for an alarm_id, or ("","") if missing."""
                try:
                    base = cls._table_api_base()
                    if not (base and alarm_id):
                        return "", ""
                    q = urlencode({"sysparm_query": f"alarm_id={alarm_id}",
                                "sysparm_fields": "incident"})
                    alert_url = f"{base}/em_alert?{q}"
                    alert_obj = cls._http_get_json(alert_url)
                    results = (alert_obj or {}).get("result") or []
                    if not results:
                        return "", ""
                    inc_ref = (results[0] or {}).get("incident") or {}
                    incident_sys_id = (inc_ref.get("value") or "").strip()
                    if not incident_sys_id:
                        return "", ""
                    inc_url = f"{base}/incident/{quote(incident_sys_id, safe='')}"
                    inc_obj = cls._http_get_json(inc_url)
                    inc_res = (inc_obj or {}).get("result") or {}
                    incident_number = (inc_res.get("number") or "").strip()
                    try:
                        ProcessFlow.log(912, "ServiceNow incident linked",
                                        alarm_id=alarm_id,
                                        incident_id=incident_sys_id,
                                        incident_number=incident_number)
                    except Exception:
                        pass
                    return incident_sys_id, incident_number
                except Exception:
                    return "", ""

    @classmethod
    def _update_tickets_open(cls, alarm_id: str, incident_number: str) -> None:
        """
        Update tickets_open.json:
        - If it's a JSON object keyed by ticket id, find entry with obj['alarm_id'] == alarm_id and set obj['incident_id'].
        - Else (legacy text), append/replace 'incident_id <INC#>' on the matching line.
        """
        if not (alarm_id and incident_number):
            return
        path = cls.TICKETS_OPEN_PATH
        try:
            if not os.path.exists(path):
                return
            with cls._TICKETS_LOCK:
                raw = open(path, "r", encoding="utf-8").read()

                # Try JSON first (current shape)
                updated = False
                try:
                    data = json.loads(raw)
                    if isinstance(data, dict):
                        for _, obj in data.items():
                            if isinstance(obj, dict) and (obj.get("alarm_id") == alarm_id):
                                obj["incident_id"] = incident_number
                                updated = True
                                break
                        if updated:
                            open(path, "w", encoding="utf-8").write(json.dumps(data, ensure_ascii=False, indent=2))
                except Exception:
                    pass

                # Legacy line format fallback
                if not updated:
                    lines = raw.splitlines()
                    out, did = [], False
                    pat = re.compile(rf"(\balarm_id\s+{re.escape(alarm_id)}\b)")
                    for ln in lines:
                        if pat.search(ln):
                            if re.search(r"\bincident_id\s+\S+\b", ln):
                                ln = re.sub(r"(\bincident_id\s+)\S+\b", rf"\1{incident_number}", ln)
                            else:
                                ln = ln.rstrip("\n") + f" incident_id {incident_number}"
                            did = True
                        out.append(ln)
                    if did:
                        open(path, "w", encoding="utf-8").write("\n".join(out) + ("\n" if out else ""))

            try:
                ProcessFlow.log(913, "tickets_open updated with incident",
                                alarm_id=alarm_id, incident_number=incident_number, path=path)
            except Exception:
                pass
        except Exception:
            try:
                ProcessFlow.log(914, "tickets_open update failed", alarm_id=alarm_id, path=path)
            except Exception:
                pass

        # === END: Helpers ==========================================================

        # === BEGIN: Background incident poller =====================================
        @classmethod
        def _spawn_incident_poll(cls, alarm_id: str) -> None:
            """Ensure only one poller per alarm_id; spawn a daemon thread to poll until incident appears or times out."""
            if not (cls.INCIDENT_POLL_ENABLED and alarm_id):
                return
            with cls._POLL_LOCK:
                if alarm_id in cls._POLLING_ALARMS:
                    return
                cls._POLLING_ALARMS.add(alarm_id)
            t = threading.Thread(target=cls._incident_poll_worker,
                                name=f"sn-incident-poll-{alarm_id}",
                                args=(alarm_id,), daemon=True)
            t.start()

    @classmethod
    def _incident_poll_worker(cls, alarm_id: str) -> None:
        """Poll em_alert→incident until found or timeout. Logs progress and updates tickets_open when found."""
        start = time.monotonic()
        deadline = start + max(1, cls.INCIDENT_MAX_WAIT_SEC)
        attempt = 0
        # Optional initial settling delay
        wait = max(0, cls.INCIDENT_INITIAL_DELAY_SEC)
        try:
            try:
                ProcessFlow.log(915, "Incident poll started", alarm_id=alarm_id,
                                max_wait_sec=cls.INCIDENT_MAX_WAIT_SEC)
            except Exception:
                pass

            while time.monotonic() < deadline:
                if wait:
                    time.sleep(wait)
                attempt += 1
                try:
                    # Attempt
                    try:
                        ProcessFlow.log(916, "Incident poll attempt",
                                        alarm_id=alarm_id, attempt=attempt)
                    except Exception:
                        pass
                    _, inc_num = cls._get_incident_for_alarm(alarm_id)
                    if inc_num:
                        # Update ALL ledgers: open + extras + index + closed
                        cls._update_ticket_files(alarm_id, inc_num)
                        try:
                            ProcessFlow.log(917, "Incident poll success",
                                            alarm_id=alarm_id, incident_number=inc_num,
                                            attempts=attempt)

                        except Exception:
                            pass
                        return
                except Exception:
                    # Swallow and continue with backoff
                    pass

                # Compute next backoff with jitter
                sleep_base = min(cls.INCIDENT_BACKOFF_MAX_SEC,
                                 cls.INCIDENT_BACKOFF_BASE_SEC * (2 ** (attempt - 1)))
                jitter = sleep_base * cls.INCIDENT_JITTER_FRAC
                wait = max(1.0, sleep_base + random.uniform(-jitter, jitter))

            # Timed out
            try:
                ProcessFlow.log(918, "Incident poll timeout",
                                alarm_id=alarm_id, attempts=attempt,
                                waited_sec=int(time.monotonic() - start))
            except Exception:
                pass
        finally:
            with cls._POLL_LOCK:
                cls._POLLING_ALARMS.discard(alarm_id)
    # === END: Background incident poller =======================================


    
    LEDGER_DEDUP = os.getenv("SN_LEDGER_DEDUP", "true").strip().lower() in {"1","true","yes","on"}
    LEDGER_TTL_SEC = int(os.getenv("SN_LEDGER_DEDUP_TTL_SEC", "0") or "0")  # 0 = no expiry
    _LEDGER_INDEX: dict[str, dict] = {}    # dedup_key -> {id, href, ts_iso, status}
    _LEDGER_MTIME: float = 0.0
    _LEDGER_BUILT: bool = False

    # ---------- De-dup helpers ----------
    @staticmethod
    def _dedup_key_from_payload(payload: dict) -> str:
        """Prefer message_key; else externalAlarmId|alarmedObject.id."""
        mk = (payload or {}).get("message_key") or ""
        if mk:
            return str(mk)
        ext = (payload or {}).get("externalAlarmId") or ""
        obj = ((payload or {}).get("alarmedObject") or {}).get("id") or ""
        return f"{ext}|{obj}"

    @classmethod
    def _dedup_key_from_ledger_record(cls, rec: dict) -> str:
        """Build key from a ledger JSONL record (which stores 'request')."""
        req = (rec or {}).get("request") or {}
        return cls._dedup_key_from_payload(req)

    @classmethod
    def _ledger_path(cls) -> str:
        return cls.RESP_LOG

    @classmethod
    def _load_ledger_index(cls) -> None:
        """
        Build/refresh an in-memory index from logs/servicenow_responses.jsonl.
        Keeps only the latest SUCCESS (2xx) POST for each de-dup key.
        """
        if not cls.LEDGER_DEDUP:
            return
        path = cls._ledger_path()
        if not os.path.exists(path):
            cls._LEDGER_INDEX.clear()
            cls._LEDGER_BUILT = True
            cls._LEDGER_MTIME = 0.0
            return

        try:
            mtime = os.path.getmtime(path)
        except Exception:
            mtime = 0.0

        # Avoid rescanning if unchanged
        if cls._LEDGER_BUILT and mtime == cls._LEDGER_MTIME:
            return

        idx: dict[str, dict] = {}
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
                    # Only consider POST success responses
                    method = (obj.get("method") or "").upper()
                    status = int(obj.get("status") or 0)
                    # Back-compat: older entries may not have "method"; treat any entry with "request"
                    # and 2xx status as a POST (since our client writes POSTs there).
                    is_success = 200 <= status < 300
                    is_postish = (method == "POST") or ("request" in obj and method == "")

                    if not (is_success and is_postish):
                        continue

                    key = cls._dedup_key_from_ledger_record(obj)
                    if not key:
                        continue
                    # Prefer the last occurrence (the file grows in time order)
                    resp = obj.get("response") or {}
                    rid = resp.get("id") if isinstance(resp, dict) else None
                    href = resp.get("href") if isinstance(resp, dict) else None
                    if not rid:
                        # Some older entries could store response differently; allow 'request' id fallback (rare)
                        rid = obj.get("id") or ""
                    idx[key] = {
                        "id": rid or "",
                        "href": href or "",
                        "ts": obj.get("ts") or "",
                        "status": status,
                    }
        except Exception as e:
            # Do not fail posting due to index read issues
            print(f"[ServiceNowAlarmClient] WARN: ledger index refresh failed: {e}")

        cls._LEDGER_INDEX = idx
        cls._LEDGER_MTIME = mtime
        cls._LEDGER_BUILT = True

    @classmethod
    def _ledger_dedup_hit(cls, payload: dict) -> tuple[bool, dict]:
        """
        Return (True, prior_response) if this payload's de-dup key already had a successful POST
        within TTL (or TTL==0 -> permanent), else (False, {}).
        """
        if not cls.LEDGER_DEDUP:
            return False, {}

        cls._load_ledger_index()
        key = cls._dedup_key_from_payload(payload)
        if not key:
            return False, {}

        hit = cls._LEDGER_INDEX.get(key)
        if not hit:
            return False, {}

        # TTL check
        if cls.LEDGER_TTL_SEC > 0:
            try:
                old_ts = pd.to_datetime(hit.get("ts"), utc=True)
                if (pd.Timestamp.utcnow() - old_ts) > pd.Timedelta(seconds=cls.LEDGER_TTL_SEC):
                    return False, {}
            except Exception:
                # If ts cannot be parsed, be conservative: do not skip
                return False, {}

        # Build a minimal response-like object the caller expects (id + href)
        return True, {"id": hit.get("id", ""), "href": hit.get("href", "")}

    @classmethod
    def _ledger_update_index_on_success(cls, payload: dict, resp_json: dict, status: int) -> None:
        """Update in-memory index after a successful real POST."""
        if not (200 <= int(status or 0) < 300):
            return
        key = cls._dedup_key_from_payload(payload)
        if not key:
            return
        cls._LEDGER_INDEX[key] = {
            "id": (resp_json or {}).get("id", ""),
            "href": (resp_json or {}).get("href", ""),
            "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
            "status": int(status or 0),
        }

    # === TEMP: Backfill shim (from servicenowclass.txt) =========================
    # Non-blocking backfill of incident_id across ledgers after any ticket update.
    # Mirrors the logic in your servicenowclass.txt, adapted to use existing
    # ServiceNowAlarmClient HTTP helpers and env-configured paths. (Temporary)
    _BF_LOCK = threading.Lock()
    _BF_RUNNING = False

    @classmethod
    def _bf_alert_query_variants(cls, alarm_id: str) -> list[str]:
        # Same variants as your script: exact -> ENDSWITH -> LIKE (newest first)
        return [
            f"message_key={alarm_id}^ORDERBYDESCsys_updated_on",
            f"message_keyENDSWITH{alarm_id}^ORDERBYDESCsys_updated_on",
            f"message_keyLIKE{alarm_id}^ORDERBYDESCsys_updated_on",
        ]

    @classmethod
    def _bf_find_incident_for_alarm(cls, alarm_id: str) -> tuple[str, str]:
        """
        Return (incident_sys_id, incident_number) for alarm_id, or ("","") if not found.
        Uses em_alert table with message_key query variants.
        """
        try:
            base = cls._table_api_base()
            if not (base and alarm_id):
                return "", ""
            for query in cls._bf_alert_query_variants(alarm_id):
                params = {
                    "sysparm_query": query,
                    "sysparm_fields": "number,incident,message_key,sys_updated_on",
                    "sysparm_display_value": "all",
                    "sysparm_limit": "1",
                }
                url = f"{base}/em_alert?{urllib.parse.urlencode(params)}"
                alert_obj = cls._http_get_json(url) or {}
                results = alert_obj.get("result") or []
                if not results:
                    continue
                inc = (results[0] or {}).get("incident")
                if isinstance(inc, dict):
                    inc_num = (inc.get("display_value") or "").strip()    # INC…
                    inc_sys = (inc.get("value") or "").strip()            # sys_id
                    if not inc_sys:
                        link = inc.get("link") or ""
                        if link:
                            inc_sys = link.rstrip("/").split("/")[-1]
                    if inc_num:
                        return inc_sys, inc_num
            return "", ""
        except Exception:
            return "", ""

    # ---- File helpers (mirroring your script’s behavior) ------------------------
    @staticmethod
    def _bf_backup_file(path: str) -> None:
        try:
            ts = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            backup = f"{path}.bak.{ts}"
            with open(path, "rb") as src, open(backup, "wb") as dst:
                dst.write(src.read())
        except Exception:
            pass

    @staticmethod
    def _bf_update_json_object_like(obj: dict, alarm_id: str, incident_number: str) -> bool:
        changed = False
        for _, val in list(obj.items()):
            if isinstance(val, dict) and val.get("alarm_id") == alarm_id:
                if val.get("incident_id") != incident_number:
                    val["incident_id"] = incident_number
                    changed = True
            elif isinstance(val, list):
                if ServiceNowAlarmClient._bf_update_json_array_like(val, alarm_id, incident_number):
                    changed = True
        return changed

    @staticmethod
    def _bf_update_json_array_like(arr: list, alarm_id: str, incident_number: str) -> bool:
        changed = False
        for item in arr:
            if isinstance(item, dict) and item.get("alarm_id") == alarm_id:
                if item.get("incident_id") != incident_number:
                    item["incident_id"] = incident_number
                    changed = True
        return changed

    @classmethod
    def _bf_update_json_file_generic(cls, path: str, alarm_id: str, incident_number: str) -> bool:
        if not os.path.exists(path):
            return False
        try:
            raw = open(path, "r", encoding="utf-8").read()
        except Exception:
            return False
        try:
            data = json.loads(raw)
        except Exception:
            # Fallback to legacy text format
            return cls._bf_update_legacy_file_with_incident(path, alarm_id, incident_number)

        changed = False
        if isinstance(data, dict):
            changed = cls._bf_update_json_object_like(data, alarm_id, incident_number)
        elif isinstance(data, list):
            changed = cls._bf_update_json_array_like(data, alarm_id, incident_number)
        else:
            return False

        if changed:
            cls._bf_backup_file(path)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        return changed

    @classmethod
    def _bf_update_jsonl_file(cls, path: str, alarm_id: str, incident_number: str) -> bool:
        if not os.path.exists(path):
            return False
        changed = False
        out_lines = []
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    out_lines.append(line)
                    continue
                try:
                    obj = json.loads(line)
                except Exception:
                    out_lines.append(line)
                    continue
                if isinstance(obj, dict) and obj.get("alarm_id") == alarm_id:
                    if obj.get("incident_id") != incident_number:
                        obj["incident_id"] = incident_number
                        changed = True
                    out_lines.append(json.dumps(obj, ensure_ascii=False))
                else:
                    out_lines.append(line.rstrip("\n"))
        if changed:
            cls._bf_backup_file(path)
            tmp = f"{path}.tmp"
            with open(tmp, "w", encoding="utf-8") as w:
                w.write("\n".join(out_lines) + ("\n" if out_lines else ""))
            os.replace(tmp, path)
        return changed

    @classmethod
    def _bf_update_legacy_file_with_incident(cls, path: str, alarm_id: str, incident_number: str) -> bool:
        try:
            txt = open(path, "r", encoding="utf-8").read()
        except Exception:
            return False
        import re
        lines = txt.splitlines()
        out, wrote = [], False
        pat = re.compile(rf"(\balarm_id\s+{re.escape(str(alarm_id))}\b)")
        for ln in lines:
            if pat.search(ln):
                if re.search(r"\bincident_id\s+\S+\b", ln):
                    ln = re.sub(r"(\bincident_id\s+)\S+\b", rf"\1{incident_number}", ln)
                else:
                    ln = ln.rstrip("\n") + f" incident_id {incident_number}"
                wrote = True
            out.append(ln)
        if wrote:
            cls._bf_backup_file(path)
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(out) + ("\n" if out else ""))
        return wrote

    @classmethod
    def _bf_update_any_ticket_file(cls, path: str, alarm_id: str, incident_number: str) -> bool:
        if not path:
            return False
        ext = os.path.splitext(path)[1].lower()
        if ext == ".jsonl":
            return cls._bf_update_jsonl_file(path, alarm_id, incident_number)
        return cls._bf_update_json_file_generic(path, alarm_id, incident_number)

    @classmethod
    def _bf_run_once(cls, limit: int = 0) -> None:
        """
        Scan TICKETS_OPEN_PATH for entries missing incident_id, fetch incident, then
        backfill into OPEN, EXTRA_PATHS, INDEX_PATH (if any) and CLOSED_PATH (if any).
        """
        path = cls.TICKETS_OPEN_PATH
        if not (path and os.path.exists(path)):
            return
        try:
            ledger = json.load(open(path, "r", encoding="utf-8"))
        except Exception:
            return
        if not isinstance(ledger, dict):
            # Your backfill expects a dict keyed by ticket id (TT-...).
            return

        items = list(ledger.items())
        todo = [(tt, obj) for tt, obj in items
                if isinstance(obj, dict) and not obj.get("incident_id") and obj.get("alarm_id")]
        if limit > 0:
            todo = todo[:limit]

        for _, obj in todo:
            alarm_id = str(obj.get("alarm_id") or "").strip()
            if not alarm_id:
                continue
            # Query em_alert → incident (INC number)
            _, inc_num = cls._bf_find_incident_for_alarm(alarm_id)
            if not inc_num:
                continue
            # Primary
            cls._bf_update_json_file_generic(path, alarm_id, inc_num)

            # Extras
            for extra in cls.TICKETS_EXTRA_PATHS:
                cls._bf_update_any_ticket_file(extra, alarm_id, inc_num)

            # Index (optional)
            if getattr(cls, "TICKETS_INDEX_PATH", ""):
                cls._bf_update_any_ticket_file(cls.TICKETS_INDEX_PATH, alarm_id, inc_num)

            # Closed (optional; JSONL commonly)
            if getattr(cls, "TICKETS_CLOSED_PATH", ""):
                closed = cls.TICKETS_CLOSED_PATH
                if os.path.splitext(closed)[1].lower() == ".jsonl":
                    cls._bf_update_jsonl_file(closed, alarm_id, inc_num)
                else:
                    cls._bf_update_any_ticket_file(closed, alarm_id, inc_num)

            time.sleep(0.1)  # be polite to API

    @classmethod
    def _spawn_backfill(cls, limit: int = 0) -> None:
        """Run backfill once in a daemon thread (coalesced to 1 at a time)."""
        with cls._BF_LOCK:
            if cls._BF_RUNNING:
                return
            cls._BF_RUNNING = True

        def _worker():
            try:
                cls._bf_run_once(limit=limit)
            finally:
                with cls._BF_LOCK:
                    cls._BF_RUNNING = False

        t = threading.Thread(target=_worker, name="sn-backfill", daemon=True)
        t.start()
# === END TEMP: Backfill shim ================================================



# --------------------------- end ServiceNow TMF642 Alarm integration ---------------------------
# --- Refresh class attributes from env after .env was loaded ---
try:
    SN = ServiceNowAlarmClient
    if _DOTENV_LOADED:
        SN.TICKETS_OPEN_PATH   = os.getenv("TICKETS_OPEN_PATH", SN.TICKETS_OPEN_PATH)
        SN.TICKETS_EXTRA_PATHS = [p for p in (os.getenv("TICKETS_EXTRA_PATHS", "")).split(":") if p.strip()]
        SN.TICKETS_INDEX_PATH  = os.getenv("TICKETS_INDEX_PATH", SN.TICKETS_INDEX_PATH)
        SN.TICKETS_CLOSED_PATH = os.getenv("TICKETS_CLOSED_PATH", SN.TICKETS_CLOSED_PATH)
        # Optional debug toggle:
        if os.getenv("DEBUG_ENV", "").strip().lower() in {"1","true","yes","on"}:
            print(f"[SN] .env loaded from: {_DOTENV_FROM}")
            print(f"[SN] TICKETS_OPEN_PATH   = {SN.TICKETS_OPEN_PATH}")
            print(f"[SN] TICKETS_EXTRA_PATHS = {SN.TICKETS_EXTRA_PATHS}")
            print(f"[SN] TICKETS_INDEX_PATH  = {SN.TICKETS_INDEX_PATH}")
            print(f"[SN] TICKETS_CLOSED_PATH = {SN.TICKETS_CLOSED_PATH}")
except Exception:
    pass
