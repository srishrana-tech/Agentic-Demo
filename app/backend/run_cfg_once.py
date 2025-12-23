
# # # # app/backend/run_cfg_once.py
# # # from cisco_cfg_agent import run_cfg_request

# # # cfg_path = "configs/pe-mum-core1.cfg"  # adjust if your path differs

# # # with open(cfg_path, "r", encoding="utf-8") as f:
# # #     cfg_text = f.read()

# # # # 1) Telenet (Loopback0 IP -> "Telenet <ip>")
# # # print(run_cfg_request(cfg_text, "telenet"))

# # # # 2) Show interface TenGigabitEthernet0/0/0

# # # app/backend/run_cfg_once.py
# # from app.backend.cisco_cfg_agent import run_cfg_request

# # cfg_path = "configs\pe-mum-core1.cfg"
# # with open(cfg_path, "r", encoding="utf-8") as f:
# #     cfg_text = f.read()

# # print(run_cfg_request(cfg_text, "telenet"))
# # print(run_cfg_request(cfg_text, "show interface TenGigabitEthernet0/0/0"))

# # app/backend/run_cfg_once.py
# from pathlib import Path
# from cisco_cfg_agent import run_cfg_request

# # Resolve repo root (two levels up: app/backend -> app -> repo root)
# REPO_ROOT = Path(__file__).resolve().parents[2]

# CFG_PATH = REPO_ROOT /"app" / "backend" / "configs" / "pe-mum-core1.cfg"

# # Helpful diagnostics
# print("Repo root:", REPO_ROOT)
# print("Config path:", CFG_PATH)
# print("Config exists?", CFG_PATH.exists())

# # Read config (this will raise if missing, with a clearer message)
# try:
#     cfg_text = CFG_PATH.read_text(encoding="utf-8")
# except FileNotFoundError as e:
#     raise FileNotFoundError(
#         f"Cannot find cfg file at {CFG_PATH}. "
#         f"Current working dir: {Path.cwd()}. "
#         f"Hint: run from repo root: "
#         f"'python -m app.backend.run_cfg_once' "
#         f"and ensure configs\\pe-mum-core1.cfg exists."
#     ) from e

# print(run_cfg_request(cfg_text, "telenet"))
# print(run_cfg_request(cfg_text, "show interface TenGigabitEthernet0/0/0"))


# #NEW: Shut -> ingest Active alarm
# res_shut = run_cfg_request(cfg_text, "Shut Interface TenGigabitEthernet0/0/0")
# print(res_shut)

# # Persist the modified config (optional but recommended for local test)
# if res_shut.get("new_cfg_text"):
#     CFG_PATH.write_text(res_shut["new_cfg_text"], encoding="utf-8")

# # Use modified text for the no-shutdown step
# cfg_text2 = res_shut.get("new_cfg_text", cfg_text)

# # --- NEW: no shutdown -> clear alarm
# res_noshut = run_cfg_request(cfg_text2, "no shutdown Interface TenGigabitEthernet0/0/0")
# print(res_noshut)




from pathlib import Path
from typing import Dict, Any
from cisco_cfg_agent import run_cfg_request

def run_cfg_sequence(
    cfg_path: Path,
    interface: str,
    *,
    do_telenet: bool = True,
    do_show: bool = True,
    do_shut: bool = True,
    do_persist: bool = True,
    do_no_shutdown: bool = False,
) -> Dict[str, Any]:
    """Run a configurable sequence of Cisco cfg actions using cisco_cfg_agent.

    Steps (enabled via flags):
      1) telenet                 -> derive Telenet <Loopback0-IP>
      2) show interface <IF>     -> structured show output
      3) Shut Interface <IF>     -> add 'shutdown' + inject 'Interface Down' alarm
      4) persist                 -> write new cfg back to disk (if changed)
      5) no shutdown Interface   -> remove 'shutdown' + clear alarm

    Returns a dict with sub-results for each step.
    """
    out: Dict[str, Any] = {"cfg_path": str(cfg_path), "interface": interface}

    if not cfg_path or not str(cfg_path).strip():
        raise FileNotFoundError("run_cfg_sequence: cfg_path is required")

    p = Path(cfg_path)
    if not p.exists():
        raise FileNotFoundError(f"run_cfg_sequence: cfg file not found at {p}")

    cfg_text = p.read_text(encoding='utf-8')

    # 1) telenet
    if do_telenet:
        out['telenet'] = run_cfg_request(cfg_text, 'telenet')

    # 2) show interface
    if do_show:
        out['show'] = run_cfg_request(cfg_text, f'Show Interface {interface}')

    # 3) shut interface -> inject alarm
    new_text = cfg_text
    if do_shut:
        shut_res = run_cfg_request(cfg_text, f'Shut Interface {interface}')
        out['shut'] = shut_res
        if isinstance(shut_res, dict) and shut_res.get('new_cfg_text'):
            new_text = shut_res['new_cfg_text']
            # 4) persist
            if do_persist:
                p.write_text(new_text, encoding='utf-8')
                out['written_to'] = str(p)
    else:
        out['shut'] = {"skipped": True}

    # 5) no shutdown (optional) -> clear alarm
    if do_no_shutdown:
        noshut_res = run_cfg_request(new_text, f'no shutdown Interface {interface}')
        out['no_shutdown'] = noshut_res
    else:
        out['no_shutdown'] = {"skipped": True}

    return out

# --- Preserve original standalone behavior for testing ---
if __name__ == '__main__':
    # Original top-level sequence (diagnostics + telenet + show + shut + persist + no_shutdown)
    # Adjust paths if needed for your repo layout.
    try:
        REPO_ROOT = Path(__file__).resolve().parents[2]
    except Exception:
        REPO_ROOT = Path.cwd()
    CFG_PATH = REPO_ROOT / 'app' / 'backend' / 'configs' / 'pe-mum-core1.cfg'
    IFACE = 'TenGigabitEthernet0/0/0'

    print('Repo root:', REPO_ROOT)
    print('Config path:', CFG_PATH)
    print('Config exists?', CFG_PATH.exists())

    try:
        result = run_cfg_sequence(
            cfg_path=CFG_PATH,
            interface=IFACE,
            do_telenet=True,
            do_show=True,
            do_shut=True,
            do_persist=True,
            do_no_shutdown=True,
        )
        print(result)
    except FileNotFoundError as e:
        raise FileNotFoundError(
            f"Cannot find cfg file at {CFG_PATH}. Current working dir: {Path.cwd()}. "
            f"Hint: ensure configs/pe-mum-core1.cfg exists or pass a different path."
        ) from e
