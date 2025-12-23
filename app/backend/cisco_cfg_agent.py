
# -*- coding: utf-8 -*-
"""
CiscoCfgAgent: Parse IOS-XE style config, extract "Telenet <Loopback0 IP>",
and implement "show interface <name>" details.

Blends with your stack by using ProcessFlow.agent/log so api_ws.py and the
background orchestrator can stream these events into the UI.
"""

from typing import Dict, Any, List, Optional, Tuple
import re
import datetime as dt

import os, re, uuid, datetime as dt
from typing import Dict, Any, Optional, List
import pandas as pd


# Reuse the same path as elsewhere in your repo
ALARMS_CSV_PATH = os.getenv("ALARMS_CSV_PATH", "data/ran_network_alarms.csv")

import os
print("ALARMS_CSV_PATH (absolute):", os.path.abspath(ALARMS_CSV_PATH))

# Reuse your project logger/event pipeline
# (agents_core provides ProcessFlow with console + JSONL output)

from agents_core import ProcessFlow
  # <- already in your repo  [3](https://cognizantonline-my.sharepoint.com/personal/2318437_cognizant_com/Documents/Microsoft%20Copilot%20Chat%20Files/agents_core.py)


# ---------------------------
# Utilities / Parsers
# ---------------------------

INTERFACE_START_RE = re.compile(r"^\s*interface\s+(\S+)\s*$", re.IGNORECASE)
HOSTNAME_RE        = re.compile(r"^\s*hostname\s+(\S+)\s*$", re.IGNORECASE)
IP_ADDR_RE         = re.compile(r"^\s*ip\s+address\s+(\S+)\s+(\S+)\s*$", re.IGNORECASE)
DESC_RE            = re.compile(r"^\s*description\s+(.+)$", re.IGNORECASE)
OSPF_RE            = re.compile(r"^\s*ip\s+ospf\s+(\d+)\s+area\s+(\S+)\s*$", re.IGNORECASE)
BFD_RE             = re.compile(r"^\s*bfd\s+interval\s+(\d+)\s+min_rx\s+(\d+)\s+multiplier\s+(\d+)\s*$", re.IGNORECASE)
MPLS_IP_RE         = re.compile(r"^\s*mpls\s+ip\s*$", re.IGNORECASE)
NO_SHUT_RE         = re.compile(r"^\s*no\s+shut(?:down)?\s*$", re.IGNORECASE)
SHUT_RE            = re.compile(r"^\s*shutdown\s*$", re.IGNORECASE)


def _split_blocks(cfg_text: str) -> List[List[str]]:
    """
    Split into blocks by 'interface' stanzas and top-level lines.
    """
    lines = cfg_text.splitlines()
    blocks: List[List[str]] = []
    cur: List[str] = []

    def flush():
        nonlocal cur, blocks
        if cur:
            blocks.append(cur)
            cur = []

    for ln in lines:
        if INTERFACE_START_RE.match(ln):
            flush()
            cur.append(ln)
        elif ln.strip() == "!":
            # treat '!' as boundary for readability
            cur.append(ln)
            flush()
        else:
            cur.append(ln)
    flush()
    return blocks


def _parse_hostname(cfg_text: str) -> str:
    for ln in cfg_text.splitlines():
        m = HOSTNAME_RE.match(ln)
        if m:
            return m.group(1).strip()
    return ""


def _parse_loopback0_ip(cfg_text: str) -> Optional[str]:
    """
    Find 'interface Loopback0' and take its 'ip address A.B.C.D MASK' line.
    """
    blocks = _split_blocks(cfg_text)
    for block in blocks:
        if not block:
            continue
        if INTERFACE_START_RE.match(block[0]):
            if_name = INTERFACE_START_RE.match(block[0]).group(1)
            if if_name.lower() == "loopback0":
                for ln in block[1:]:
                    m = IP_ADDR_RE.match(ln)
                    if m:
                        return m.group(1)  # the IPv4 address
    return None


def _parse_interface_block(block: List[str]) -> Dict[str, Any]:
    """
    Parse key attributes inside an interface block.
    """
    info: Dict[str, Any] = {
        "name": "",
        "description": "",
        "ip_address": "",
        "ip_mask": "",
        "mpls_ip": False,
        "ospf_process": None,
        "ospf_area": None,
        "bfd": {"interval": None, "min_rx": None, "multiplier": None},
        "admin_state": "shutdown",  # default assume shutdown unless 'no shut'
        "raw": block[:],
    }
    if not block:
        return info

    head = INTERFACE_START_RE.match(block[0])
    info["name"] = head.group(1) if head else ""

    for ln in block[1:]:
        if ln.strip() == "!":
            break
        m = DESC_RE.match(ln)
        if m:
            info["description"] = m.group(1).strip()
            continue
        m = IP_ADDR_RE.match(ln)
        if m:
            info["ip_address"] = m.group(1).strip()
            info["ip_mask"] = m.group(2).strip()
            continue
        if MPLS_IP_RE.match(ln):
            info["mpls_ip"] = True
            continue
        m = OSPF_RE.match(ln)
        if m:
            info["ospf_process"] = int(m.group(1))
            info["ospf_area"] = m.group(2)
            continue
        m = BFD_RE.match(ln)
        if m:
            info["bfd"] = {
                "interval": int(m.group(1)),
                "min_rx": int(m.group(2)),
                "multiplier": int(m.group(3)),
            }
            continue
        if NO_SHUT_RE.match(ln):
            info["admin_state"] = "up"
            continue
        if SHUT_RE.match(ln):
            info["admin_state"] = "shutdown"
            continue

    return info


def _find_interface(cfg_text: str, name: str) -> Optional[Dict[str, Any]]:
    blocks = _split_blocks(cfg_text)
    for block in blocks:
        if not block:
            continue
        m = INTERFACE_START_RE.match(block[0])
        if m and m.group(1).lower() == name.lower():
            return _parse_interface_block(block)
    return None


# ---------------------------
# Agent-facing APIs
# ---------------------------

def telenet_string_from_cfg(cfg_text: str) -> str:
    """
    Returns "Telenet <Loopback0-IP>" as requested.
    Emits agent/log entries compatible with your ingest pipeline.
    """
    hostname = _parse_hostname(cfg_text) or "unknown-host"
    key = ["cfg", hostname, "telenet"]
    ProcessFlow.agent("ConfigurationAgent", "cfg.parse_telenet", key=key, node=hostname)  # streams to UI  [1](https://cognizantonline-my.sharepoint.com/personal/2318437_cognizant_com/Documents/Microsoft%20Copilot%20Chat%20Files/api_ws.py)[2](https://cognizantonline-my.sharepoint.com/personal/2318437_cognizant_com/Documents/Microsoft%20Copilot%20Chat%20Files/background_orchestrator.py)

    ip = _parse_loopback0_ip(cfg_text)
    if not ip:
        ProcessFlow.log(1, "Loopback0 IP not found", key=key, node=hostname)
        return "Telenet -"

    result = f"Telenet {ip}"
    ProcessFlow.log(2, "Telenet derived from Loopback0", key=key, node=hostname, telenet=result)
    return result


def show_interface(cfg_text: str, name: str) -> Dict[str, Any]:
    """
    Emulate a 'show interface <name>' style structured output.
    Emits agent/log steps so your UI can render live progress.
    """
    hostname = _parse_hostname(cfg_text) or "unknown-host"
    key = ["cfg", hostname, name]
    ProcessFlow.agent("ConfigurationAgent", "cfg.parse_interface", key=key, node=name)  # emit AGENT line  [1](https://cognizantonline-my.sharepoint.com/personal/2318437_cognizant_com/Documents/Microsoft%20Copilot%20Chat%20Files/api_ws.py)[2](https://cognizantonline-my.sharepoint.com/personal/2318437_cognizant_com/Documents/Microsoft%20Copilot%20Chat%20Files/background_orchestrator.py)

    info = _find_interface(cfg_text, name)
    if not info:
        ProcessFlow.log(1, "Interface not found", key=key, node=name, hostname=hostname)
        return {"name": name, "found": False, "message": "Interface not found"}

    # A few human-friendly derived fields
    ospf_str = None
    if info["ospf_process"] is not None:
        ospf_str = f"OSPF {info['ospf_process']} area {info['ospf_area']}"

    bfd_str = None
    bfd = info.get("bfd") or {}
    if all(bfd.get(k) is not None for k in ("interval", "min_rx", "multiplier")):
        bfd_str = f"interval {bfd['interval']} min_rx {bfd['min_rx']} multiplier {bfd['multiplier']}"

    result = {
        "name": info["name"],
        "description": info["description"],
        "admin_state": info["admin_state"],              # up|shutdown
        "protocols": {
            "mpls": "enabled" if info["mpls_ip"] else "disabled",
            "ospf": ospf_str or "not configured",
            "bfd": bfd_str or "not configured",
        },
        "ipv4": {
            "address": info["ip_address"] or "<not set>",
            "mask": info["ip_mask"] or "<not set>",
        },
        "hostname": hostname,
        "raw_lines": info["raw"],
    }

    # Step logs for UI timeline
    ProcessFlow.log(2, "Interface parsed", key=key, node=name, admin_state=info["admin_state"])
    ProcessFlow.log(3, "Protocols summarized", key=key, node=name,
                    mpls=result["protocols"]["mpls"], ospf=result["protocols"]["ospf"], bfd=result["protocols"]["bfd"])
    ProcessFlow.log(4, "IPv4 address/mask extracted", key=key, node=name,
                    ip=result["ipv4"]["address"], mask=result["ipv4"]["mask"])
    ProcessFlow.log(5, "Show interface result ready", key=key, node=name)

    return result


# def run_cfg_request(cfg_text: str, request: str) -> Dict[str, Any]:
#     """
#     Convenience entrypoint that decides whether to produce the Telenet string
#     or a specific 'show interface <name>' response. Keeps the AGENT/log pattern
#     intact for your pipeline.
#     """
#     hostname = _parse_hostname(cfg_text) or "unknown-host"
#     req_norm = (request or "").strip().lower()
#     ProcessFlow.agent("ConfigurationAgent", "cfg.handle_request", node=hostname, key=["cfg", hostname])  #  [1](https://cognizantonline-my.sharepoint.com/personal/2318437_cognizant_com/Documents/Microsoft%20Copilot%20Chat%20Files/api_ws.py)[2](https://cognizantonline-my.sharepoint.com/personal/2318437_cognizant_com/Documents/Microsoft%20Copilot%20Chat%20Files/background_orchestrator.py)

#     # Match 'telenet' or 'show interface <name>'
#     if "telenet" in req_norm:
#         tel = telenet_string_from_cfg(cfg_text)
#         ProcessFlow.log(6, "Telenet completed", node=hostname, telenet=tel)
#         return {"type": "telenet", "hostname": hostname, "value": tel}

#     m = re.match(r"^show\s+interface\s+(\S+)$", req_norm)
#     if m:
#         if_name = m.group(1)
#         res = show_interface(cfg_text, if_name)
#         ProcessFlow.log(6, "Show interface completed", node=if_name, hostname=hostname)
#         return {"type": "show-interface", "hostname": hostname, "interface": res}

#     ProcessFlow.log(1, "Unsupported request", node=hostname, request=request)
#     return {"type": "error", "message": "Unsupported request. Try 'telenet' or 'show interface <name>'."}



def run_cfg_request(cfg_text: str, request: str) -> Dict[str, Any]:
    """
    Convenience entrypoint that decides whether to produce the Telenet string,
    or a specific 'show interface <name>' response, or apply:
      - 'Shut Interface <name>'  (add 'shutdown' in cfg + ingest Active alarm)
      - 'no shutdown Interface <name>' (remove 'shutdown' + clear alarm)
    Keeps the AGENT/log pattern intact for your pipeline.
    """
    hostname = _parse_hostname(cfg_text) or "unknown-host"
    req_norm = (request or "").strip().lower()
    ProcessFlow.agent("ConfigurationAgent", "cfg.handle_request", node=hostname, key=["cfg", hostname])  # [1]

    # --- telenet ---
    if "telenet" in req_norm:
        tel = telenet_string_from_cfg(cfg_text)
        ProcessFlow.log(6, "Telenet completed", node=hostname, telenet=tel)
        return {"type": "telenet", "hostname": hostname, "value": tel}

    # --- show interface <name> ---
    m = re.match(r"^show\s+interface\s+(\S+)$", req_norm)
    if m:
        if_name = m.group(1)
        res = show_interface(cfg_text, if_name)
        ProcessFlow.log(6, "Show interface completed", node=if_name, hostname=hostname)
        return {"type": "show-interface", "hostname": hostname, "interface": res}

    # --- Shut Interface <name> ---
    m = re.match(r"^shut\s+interface\s+(\S+)$", req_norm)
    if m:
        if_name = m.group(1)
        # Emit the exact message you requested
        print(f"Shut Interface {if_name}")
        ProcessFlow.log(6, f"Shut Interface {if_name}", node=hostname, interface=if_name)

        # Edit cfg_text (add 'shutdown' under the interface block)
        lines = (cfg_text or "").splitlines()
        start, end = _find_interface_block(lines, if_name)
        if start < 0:
            ProcessFlow.log(1, "Interface not found in cfg", node=hostname, interface=if_name)
            return {
                "type": "shut-interface",
                "hostname": hostname,
                "interface": if_name,
                "changed_cfg": False,
                "error": f"interface {if_name} not found in config",
            }

        block = lines[start:end]

        # Normalize return of _insert_shutdown_in_block: accept (new_block, changed_flag) or just new_block
        _res = _insert_shutdown_in_block(block)
        if isinstance(_res, tuple):
            new_block, changed_flag = _res
        else:
            new_block, changed_flag = _res, (_res != block)

        # Ensure new_block is a list for concatenation
        if isinstance(new_block, tuple):
            new_block = list(new_block)

        new_lines = lines[:start] + new_block + lines[end:]
        new_cfg_text = "\n".join(new_lines)

        # Ingest Active 'Interface Down' alarm
        inj = _inject_interface_down_alarm(node=hostname, interface=if_name, site_id="")

        return {
            "type": "shut-interface",
            "hostname": hostname,
            "interface": if_name,
            "changed_cfg": bool(changed_flag),
            "alarm": inj,
            "new_cfg_text": new_cfg_text,
        }

    # --- no shutdown Interface <name> ---
    m = re.match(r"^no\s+shutdown\s+interface\s+(\S+)$", req_norm)
    if m:
        if_name = m.group(1)
        # Emit the exact message you requested
        print(f"no shutdown Interface {if_name}")
        ProcessFlow.log(6, f"no shutdown Interface {if_name}", node=hostname, interface=if_name)

        # Edit cfg_text (remove 'shutdown' line from the interface block)
        lines = (cfg_text or "").splitlines()
        start, end = _find_interface_block(lines, if_name)
        if start < 0:
            ProcessFlow.log(1, "Interface not found in cfg", node=hostname, interface=if_name)
            return {
                "type": "no-shutdown-interface",
                "hostname": hostname,
                "interface": if_name,
                "changed_cfg": False,
                "error": f"interface {if_name} not found in config",
            }

        block = lines[start:end]

        # Normalize return of _remove_shutdown_in_block: accept (new_block, changed_flag) or just new_block
        _res = _remove_shutdown_in_block(block)
        if isinstance(_res, tuple):
            new_block, changed_flag = _res
        else:
            new_block, changed_flag = _res, (_res != block)

        # Ensure new_block is a list for concatenation
        if isinstance(new_block, tuple):
            new_block = list(new_block)

        new_lines = lines[:start] + new_block + lines[end:]
        new_cfg_text = "\n".join(new_lines)

        # Clear the 'Interface Down' alarm
        _ = _clear_interface_down_alarm_in_csv(node=hostname, interface=if_name)

        return {
            "type": "no-shutdown-interface",
            "hostname": hostname,
            "interface": if_name,
            "changed_cfg": bool(changed_flag),
            "cleared": True,
            "new_cfg_text": new_cfg_text,
        }

    # --- Unsupported ---
    ProcessFlow.log(1, "Unsupported request", node=hostname, request=request)
    return {
        "type": "error",
        "message": "Unsupported request. Try 'telenet', 'show interface <name>', 'Shut Interface <name>', or 'no shutdown Interface <name>'.",
    }


def _ensure_alarm_csv_header(path: str) -> None:
    if os.path.exists(path):
        return
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    cols = [
        "Timestamp","Alarm_ID","Severity","Network_Element","Site_ID",
        "Alarm_Type","Description","Status","IP_Address","ClearTimeStamp","TTStatus","CorrelationID"
    ]
    pd.DataFrame(columns=cols).to_csv(path, index=False)

def _inject_interface_down_alarm(
    *, node: str, interface: str, site_id: str = "", severity: str = "Major",
    description: str = "", correlation_id: Optional[str] = None, ip_address: str = ""
) -> Dict[str, Any]:
    _ensure_alarm_csv_header(ALARMS_CSV_PATH)
    df = pd.read_csv(ALARMS_CSV_PATH)

    alarm_type = "Interface Down"
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    alarm_id = f"IF-{interface}"
    corr = correlation_id or f"CORR-IF-{node}-{interface}-{uuid.uuid4().hex[:6].upper()}"

    new_row = {
        "Timestamp": now,
        "Alarm_ID": alarm_id,
        "Severity": (severity or "Major").title(),
        "Network_Element": node,
        "Site_ID": site_id or "",
        "Alarm_Type": alarm_type,
        "Description": description or f"{interface} administratively down (shutdown applied).",
        "Status": "Active",
        "IP_Address": ip_address or "",
        "ClearTimeStamp": "",
        "TTStatus": "",
        "CorrelationID": corr,
    }
    df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
    tmp = ALARMS_CSV_PATH + f".tmp-{uuid.uuid4().hex}.csv"
    df.to_csv(tmp, index=False); os.replace(tmp, ALARMS_CSV_PATH)

    ProcessFlow.agent("cisco_cfg_agent", "inject_alarm",
                      node=node, interface=interface, alarm_type=alarm_type, correlation_id=corr)
    ProcessFlow.log(1, "Interface Down alarm injected",
                    node=node, interface=interface, correlation_id=corr)
    df.to_csv(tmp, index=False)
    os.replace(tmp, ALARMS_CSV_PATH)
    print(f"[alarms] Row appended; CSV updated:", os.path.abspath(ALARMS_CSV_PATH))

    return {"ok": True, "alarm_id": alarm_id, "correlation_id": corr}


def _clear_interface_down_alarm_in_csv(*, node: str, interface: str, correlation_id: str = "") -> bool:
    if not os.path.exists(ALARMS_CSV_PATH):
        return False
    df = pd.read_csv(ALARMS_CSV_PATH)

    col_node = "Network_Element"; col_id = "Alarm_ID"; col_type = "Alarm_Type"
    col_stat = "Status"; col_cts = "ClearTimeStamp"; col_corr = "CorrelationID"

    if not all(c in df.columns for c in [col_node, col_id, col_type, col_stat]):
        return False

    m = ((df[col_node].astype(str).str.strip() == str(node).strip()) &
         (df[col_type].astype(str).str.strip() == "Interface Down") &
         (df[col_id].astype(str).str.strip() == f"IF-{interface}"))
    if correlation_id:
        m = m & (df[col_corr].astype(str).str.strip() == str(correlation_id).strip())

    if not m.any():
        return False

    df.loc[m, col_stat] = "Cleared"
    df.loc[m, col_cts] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    tmp = ALARMS_CSV_PATH + f".tmp-{uuid.uuid4().hex}.csv"
    df.to_csv(tmp, index=False); os.replace(tmp, ALARMS_CSV_PATH)
    df.to_csv(tmp, index=False)
    os.replace(tmp, ALARMS_CSV_PATH)
    print(f"[alarms] Row appended; CSV updated:", os.path.abspath(ALARMS_CSV_PATH))

    ProcessFlow.agent("cisco_cfg_agent", "clear_alarm",
                      node=node, interface=interface, correlation_id=correlation_id)
    ProcessFlow.log(6, "Interface Down alarm cleared",
                    node=node, interface=interface, correlation_id=correlation_id)
    return True


# def run_cfg_request(cfg_text: str, request: str, *, node: str = "", site_id: str = "", correlation_id: str = "") -> Dict[str, Any]:
#     """
#     Handle:
#       - 'show interface <IF>'
#       - 'Shut Interface <IF>'                 --> add 'shutdown' under interface block + ingest Active alarm
#       - 'no shutdown Interface <IF>'          --> remove 'shutdown' + clear alarm
#     Works on the provided cfg_text (file content) and returns a structured dict.
#     """
#     req = (request or "").strip()
#     node = (node or "").strip() or "unknown-node"

#     def _extract_if(cmd: str) -> str:
#         m = re.search(r"(?:show\s+interface|Shut\s+Interface|no\s+shutdown\s+Interface)\s+(\S+)", cmd, re.IGNORECASE)
#         return m.group(1) if m else ""

#     # SHOW
#     if req.lower().startswith("show interface "):
#         iface = _extract_if(req)
#         ProcessFlow.agent("cisco_cfg_agent", "show_interface", node=node, interface=iface)
#         # naive block find inside config text (replace with device output if you have it)
#         block_re = re.compile(rf"(?m)^interface\s+{re.escape(iface)}\b.*?(?=^interface\s+|\Z)", re.IGNORECASE | re.DOTALL)
#         block = block_re.search(cfg_text or "")
#         found = bool(block)
#         ProcessFlow.log(0, "Show Interface processed", node=node, interface=iface, found=found)
#         return {"ok": True, "interface": iface, "found": found}

#     # SHUT
#     if req.startswith("Shut Interface "):
#         iface = _extract_if(req)
#         print(f"Shut Interface {iface}")   # exact message
#         ProcessFlow.log(0, f"Shut Interface {iface}", node=node, interface=iface)

#         lines = (cfg_text or "").splitlines()
#         start = next((i for i, ln in enumerate(lines) if ln.strip().lower().startswith(f"interface {iface}".lower())), -1)
#         if start < 0:
#             return {"ok": False, "error": f"interface {iface} not found in config"}
#         # find end of block
#         end = len(lines)
#         for j in range(start + 1, len(lines)):
#             if lines[j].strip().lower().startswith("interface "):
#                 end = j; break
#         block = lines[start:end]
#         if not any(b.strip().lower() == "shutdown" for b in block):
#             indent = ""
#             for b in block[1:]:
#                 if b.strip():
#                     indent = b[:-len(b.lstrip())]; break
#             block = block[:1] + [*block[1:], f"{indent}shutdown"]
#         new_lines = lines[:start] + block + lines[end:]

#         inj = _inject_interface_down_alarm(node=node, interface=iface, site_id=site_id, correlation_id=(correlation_id or ""))
#         return {"ok": True, "interface": iface, "changed_cfg": True, "alarm": inj, "new_cfg_text": "\n".join(new_lines)}

    # # NO SHUT
    # if req.startswith("no shutdown Interface "):
    #     iface = _extract_if(req)
    #     print(f"no shutdown Interface {iface}")  # exact message
    #     ProcessFlow.log(0, f"no shutdown Interface {iface}", node=node, interface=iface)

    #     lines = (cfg_text or "").splitlines()
    #     start = next((i for i, ln in enumerate(lines) if ln.strip().lower().startswith(f"interface {iface}".lower())), -1)
    #     if start < 0:
    #         return {"ok": False, "error": f"interface {iface} not found in config"}
    #     end = len(lines)
    #     for j in range(start + 1, len(lines)):
    #         if lines[j].strip().lower().startswith("interface "):
    #             end = j; break
    #     block = [b for b in lines[start:end] if b.strip().lower() != "shutdown"]
    #     new_lines = lines[:start] + block + lines[end:]

    #     _ = _clear_interface_down_alarm_in_csv(node=node, interface=iface, correlation_id=(correlation_id or ""))
    #     return {"ok": True, "interface": iface, "changed_cfg": True, "cleared": True, "new_cfg_text": "\n".join(new_lines)}

    # # Unknown
    # ProcessFlow.log(7, "run_cfg_request: unsupported", node=node, request=req)


def _find_interface_block(lines: List[str], interface: str) -> tuple[int, int]:
    """
    Find 'interface <name>' block boundaries (start, end).
    'end' is the next 'interface ' line or end-of-file.
    Returns (start_idx, end_idx) or (-1, -1) if not found.
    """
    start = -1
    target = f"interface {interface}".lower()
    for i, ln in enumerate(lines):
        if ln.strip().lower().startswith(target):
            start = i
            break
    if start < 0:
        return -1, -1
    end = len(lines)
    for j in range(start + 1, len(lines)):
        if lines[j].strip().lower().startswith("interface "):
            end = j
            break
    return start, end

# def _insert_shutdown_in_block(block: List[str]) -> List[str]:
#     """Add 'shutdown' (with indentation) if missing."""
#     has_shutdown = any(b.strip().lower() == "shutdown" for b in block)
#     if has_shutdown:
#         return block
#     indent = ""
#     for b in block[1:]:
#         if b.strip():
#             indent = b[:-len(b.lstrip())]
#             break
#     return block[:1] + [*block[1:], f"{indent}shutdown"]

# def _remove_shutdown_in_block(block: List[str]) -> List[str]:
#     """Remove any 'shutdown' line from the block."""


# --- Helper: add 'shutdown' if missing --------------------------------------
def _insert_shutdown_in_block(block: list[str]) -> tuple[list[str], bool]:
    """
    Return (new_block, changed) where 'changed' is True if 'shutdown' was added.
    Preserves indentation based on the first non-header line in the block.
    """
    if block is None:
        return [], False
    has_shutdown = any(b.strip().lower() == "shutdown" for b in block)
    if has_shutdown:
        return block, False
    # detect indentation
    indent = ""
    for b in block[1:]:
        if b.strip():
            indent = b[:-len(b.lstrip())]
            break
    new_block = block[:1] + [*block[1:], f"{indent}shutdown"]
    return new_block, True


# --- Helper: remove 'shutdown' if present ------------------------------------
def _remove_shutdown_in_block(block: list[str]) -> tuple[list[str], bool]:
    """
    Return (new_block, changed) where 'changed' is True if a 'shutdown' line was removed.
    """
    if block is None:
        return [], False
    changed = False
    out = []
    for b in block:
        if b.strip().lower() == "shutdown":
            changed = True
            continue
        out.append(b)
    # Ensure we never return None
    return out, changed
