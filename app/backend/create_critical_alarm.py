# #!/usr/bin/env python3
# """
# create_critical_alarm.py

# Create ONE Critical alarm for a node using the same CSV schema, ID style ("SIM<id>"),
# and JSON event format as ran_realtime_simulator.py, then write it to ran_network_alarms.csv.

# Enhancements:
# - Accept user-specific inputs: Network Element (node), Site_ID, Alarm_Type (validated choices),
#   Description, and IP_Address (validated IPv4 or fallback to random).
# - Optional interactive mode (-i/--interactive) to prompt for any missing inputs.
# """
# import argparse
# import json
# import re
# import sys
# import ipaddress
# from pathlib import Path
# from datetime import datetime

# from ran_realtime_simulator import (
#     load_performance_csv,
#     load_alarms_csv,
#     save_alarms_csv,
#     Alarm,
#     Severity,
#     random_ip,
# )

# # Curated options for Alarm_Type (extend as needed)
# ALARM_TYPE_CHOICES = [
#     "Cell Down",
#     "Power Failure",
#     "Link Down",
#     "License Expiry",
#     "Backhaul Failure",
#     "Transmission Failure",
#     "Clock Sync Lost",
#     "Over Temperature",
#     "Fan Failure",
#     "PIM Detected",
# ]

# def pick_node(nodes, ne_name=None):
#     if ne_name:
#         for n in nodes:
#             if (n.network_element or "").strip() == ne_name:
#                 return n
#         return None  # Let the caller decide how to handle a non-existent NE
#     if not nodes:
#         raise SystemExit("No nodes found in performance CSV")
#     return nodes[0]

# def next_sim_alarm_id(existing):
#     # Generate the next "SIM<number>" ID to preserve the sim's ID style
#     max_id = 19999
#     for a in existing:
#         m = re.fullmatch(r"SIM(\d+)", (a.alarm_id or "").strip())
#         if m:
#             max_id = max(max_id, int(m.group(1)))
#     return f"SIM{max_id + 1}"

# def validate_or_random_ip(ip_str: str | None) -> str:
#     if ip_str:
#         try:
#             ipaddress.IPv4Address(ip_str)
#             return ip_str
#         except Exception:
#             raise SystemExit(f"Invalid IPv4 address: {ip_str}")
#     return random_ip()

# def select_from_list_interactive(title: str, options: list[str]) -> str:
#     print(f"\n{title}")
#     for i, opt in enumerate(options, start=1):
#         print(f"  {i}. {opt}")
#     while True:
#         sel = input("Enter choice number: ").strip()
#         if sel.isdigit() and 1 <= int(sel) <= len(options):
#             return options[int(sel) - 1]
#         print("Invalid choice. Please try again.")

# def resolve_ne_and_site(nodes, arg_ne: str | None, arg_site: str | None, interactive: bool):
#     """
#     Returns (network_element, site_id, picked_node_or_None)
#     Strategy:
#       - If both provided -> trust the pair (even if not in perf CSV).
#       - If only NE provided -> derive Site_ID from perf CSV if possible.
#       - If only Site_ID provided -> pick NE from perf CSV (interactive choose if multiple).
#       - If neither -> fall back to first node or interactive pick (if requested).
#     """
#     # Indexes for quick lookup
#     by_ne = { (n.network_element or "").strip(): n for n in nodes if (n.network_element or "").strip() }
#     by_site = {}
#     for n in nodes:
#         s = (n.site_id or "").strip()
#         if s:
#             by_site.setdefault(s, []).append(n)

#     # Both provided: trust them
#     if arg_ne and arg_site:
#         n = by_ne.get(arg_ne)
#         # Warn (non-fatal) if mismatch/unseen
#         if n and (n.site_id or "").strip() != arg_site:
#             print(f"Warning: Provided Site_ID '{arg_site}' differs from perf data '{(n.site_id or '').strip()}' for NE '{arg_ne}'. Using your values.", file=sys.stderr)
#         return arg_ne, arg_site, n

#     # Only NE provided
#     if arg_ne:
#         n = by_ne.get(arg_ne)
#         if n:
#             return arg_ne, (n.site_id or "UNKNOWN"), n
#         # NE not found in perf; allow creating anyway with UNKNOWN or interactive site
#         if interactive:
#             use_site = input("Site_ID not found for this NE. Enter Site_ID (or leave blank for UNKNOWN): ").strip() or "UNKNOWN"
#             return arg_ne, use_site, None
#         return arg_ne, "UNKNOWN", None

#     # Only Site provided
#     if arg_site:
#         candidates = by_site.get(arg_site, [])
#         if not candidates:
#             # Unknown site; allow anyway
#             if interactive:
#                 ne_input = input("No node found for this Site_ID. Enter Network_Element name: ").strip() or f"NE_{arg_site}"
#                 return ne_input, arg_site, None
#             return f"NE_{arg_site}", arg_site, None
#         if len(candidates) == 1 or not interactive:
#             chosen = candidates[0]
#             return (chosen.network_element or f"NE_{arg_site}"), arg_site, chosen
#         # Multiple choices — let user pick
#         options = [c.network_element for c in candidates if c.network_element]
#         chosen_ne = select_from_list_interactive(f"Multiple nodes found for Site_ID '{arg_site}'. Choose Network_Element:", options)
#         chosen = by_ne.get(chosen_ne)
#         return chosen_ne, arg_site, chosen

#     # Neither provided
#     if interactive:
#         # Offer a small menu of distinct NEs from perf
#         options = sorted({(n.network_element or "").strip() for n in nodes if (n.network_element or "").strip()})
#         if options:
#             chosen_ne = select_from_list_interactive("Choose a Network_Element:", options)
#             n = by_ne.get(chosen_ne)
#             return chosen_ne, (n.site_id or "UNKNOWN") if n else "UNKNOWN", n
#         # No options in perf; ask user
#         manual_ne = input("Enter Network_Element: ").strip() or "NE_UNKNOWN"
#         manual_site = input("Enter Site_ID (blank for UNKNOWN): ").strip() or "UNKNOWN"
#         return manual_ne, manual_site, None

#     # Non-interactive fallback: use first node if available
#     n = pick_node(nodes, None)
#     ne = n.network_element or (f"NE_{n.site_id}" if n.site_id else "NE_UNKNOWN")
#     site = n.site_id or "UNKNOWN"
#     return ne, site, n

# def main():
#     p = argparse.ArgumentParser(
#         description="Create one Critical alarm (ALARM_EVENT) and append to ran_network_alarms.csv."
#     )
#     p.add_argument(
#         "--data-dir", type=Path, default=Path("data"),
#         help="Folder with ran_network_performance.csv and ran_network_alarms.csv"
#     )
#     p.add_argument("--node", help="Exact Network_Element to target (e.g., eNodeB_181)")
#     p.add_argument("--site", dest="site_id", help="Site_ID to use (e.g., Site_42)")
#     p.add_argument(
#         "--alarm-type",
#         choices=ALARM_TYPE_CHOICES,
#         help=f"Alarm_Type to use. Choices: {', '.join(ALARM_TYPE_CHOICES)}",
#     )
#     p.add_argument("--description", help="Alarm description")
#     p.add_argument("--ip", dest="ip_address", help="IPv4 address to set for the alarm")
#     p.add_argument("--id", dest="alarm_id", help='Optional explicit Alarm_ID (default: next "SIM<nnnnn>")')
#     p.add_argument("--interactive", "-i", action="store_true", help="Prompt for any missing inputs")
#     p.add_argument("--no-save", action="store_true", help="Do not write the alarms CSV back (print only)")
#     args = p.parse_args()

#     perf_csv = args.data_dir / "ran_network_performance.csv"
#     alarm_csv = args.data_dir / "ran_network_alarms.csv"

#     nodes = load_performance_csv(perf_csv)
#     alarms = load_alarms_csv(alarm_csv)

#     # Resolve NE & Site_ID with our enhanced logic
#     ne, site, _resolved_node = resolve_ne_and_site(nodes, args.node, args.site_id, args.interactive)

#     # Alarm Type (choice or interactive picker)
#     alarm_type = args.alarm_type
#     if not alarm_type and args.interactive:
#         alarm_type = select_from_list_interactive("Choose an Alarm_Type:", ALARM_TYPE_CHOICES)
#     if not alarm_type:
#         # Non-interactive default (keep your previous default behavior aligned with the sim usage)
#         alarm_type = "Cell Down"

#     # Description
#     description = args.description
#     if not description and args.interactive:
#         description = input("Enter Description: ").strip() or "Manual critical event"
#     if not description:
#         description = "Manual critical event"

#     # IP address (validated or random)
#     ip_addr = validate_or_random_ip(args.ip_address)

#     alarm_id = args.alarm_id or next_sim_alarm_id(alarms)

#     alarm = Alarm(
#         alarm_id=alarm_id,
#         severity=Severity.Critical,   # keep as Critical per your current script
#         network_element=ne,
#         site_id=site,
#         alarm_type=alarm_type,
#         description=description,
#         status="Active",
#         ip_address=ip_addr,
#         timestamp=datetime.now(),     # same style used by the simulator
#     )

#     # Append and output one ALARM_EVENT JSON
#     alarms.append(alarm)
#     print(json.dumps(alarm.to_event()))

#     if not args.no_save:
#         save_alarms_csv(alarm_csv, alarms)

# if __name__ == "__main__":
#     main()


# #!/usr/bin/env python3
# """
# create_critical_alarm.py

# Create ONE Critical alarm for a node using the same CSV schema, ID style ("SIM<id>"),
# and JSON event format as ran_realtime_simulator.py, then write it to ran_network_alarms.csv.

# Enhancements:
# - Accept user-specific inputs: Network Element (node), Site_ID, Alarm_Type (validated choices),
#   Description, and IP_Address (validated IPv4 or fallback to random).
# - Optional interactive mode (-i/--interactive) to prompt for any missing inputs.
# """
import argparse
import json
import re
import sys
import ipaddress
from pathlib import Path
from datetime import datetime

from ran_realtime_simulator import (
    load_performance_csv,
    load_alarms_csv,
    save_alarms_csv,
    Alarm,
    Severity,
    random_ip,
)

# Curated options for Alarm_Type (extend as needed)
ALARM_TYPE_CHOICES = [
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
    "Interface Down",
    "Node Down"
]

def pick_node(nodes, ne_name=None):
    if ne_name:
        for n in nodes:
            if (n.network_element or "").strip() == ne_name:
                return n
        return None  # Let the caller decide how to handle a non-existent NE
    if not nodes:
        raise SystemExit("No nodes found in performance CSV")
    return nodes[0]

def next_sim_alarm_id(existing):
    # Generate the next "SIM<number>" ID to preserve the sim's ID style
    max_id = 19999
    for a in existing:
        m = re.fullmatch(r"SIM(\d+)", (a.alarm_id or "").strip())
        if m:
            max_id = max(max_id, int(m.group(1)))
    return f"SIM{max_id + 1}"

def validate_or_random_ip(ip_str: str | None) -> str:
    if ip_str:
        try:
            ipaddress.IPv4Address(ip_str)
            return ip_str
        except Exception:
            raise SystemExit(f"Invalid IPv4 address: {ip_str}")
    return random_ip()

def select_from_list_interactive(title: str, options: list[str]) -> str:
    print(f"\n{title}")
    for i, opt in enumerate(options, start=1):
        print(f"  {i}. {opt}")
    while True:
        sel = input("Enter choice number: ").strip()
        if sel.isdigit() and 1 <= int(sel) <= len(options):
            return options[int(sel) - 1]
        print("Invalid choice. Please try again.")

def resolve_ne_and_site(nodes, arg_ne: str | None, arg_site: str | None, interactive: bool):
    """
    Returns (network_element, site_id, picked_node_or_None)
    Strategy:
      - If both provided -> trust the pair (even if not in perf CSV).
      - If only NE provided -> derive Site_ID from perf CSV if possible.
      - If only Site_ID provided -> pick NE from perf CSV (interactive choose if multiple).
      - If neither -> fall back to first node or interactive pick (if requested).
    """
    # Indexes for quick lookup
    by_ne = { (n.network_element or "").strip(): n for n in nodes if (n.network_element or "").strip() }
    by_site = {}
    for n in nodes:
        s = (n.site_id or "").strip()
        if s:
            by_site.setdefault(s, []).append(n)

    # Both provided: trust them
    if arg_ne and arg_site:
        n = by_ne.get(arg_ne)
        # Warn (non-fatal) if mismatch/unseen
        if n and (n.site_id or "").strip() != arg_site:
            print(f"Warning: Provided Site_ID '{arg_site}' differs from perf data '{(n.site_id or '').strip()}' for NE '{arg_ne}'. Using your values.", file=sys.stderr)
        return arg_ne, arg_site, n

    # Only NE provided
    if arg_ne:
        n = by_ne.get(arg_ne)
        if n:
            return arg_ne, (n.site_id or "UNKNOWN"), n
        # NE not found in perf; allow creating anyway with UNKNOWN or interactive site
        if interactive:
            use_site = input("Site_ID not found for this NE. Enter Site_ID (or leave blank for UNKNOWN): ").strip() or "UNKNOWN"
            return arg_ne, use_site, None
        return arg_ne, "UNKNOWN", None

    # Only Site provided
    if arg_site:
        candidates = by_site.get(arg_site, [])
        if not candidates:
            # Unknown site; allow anyway
            if interactive:
                ne_input = input("No node found for this Site_ID. Enter Network_Element name: ").strip() or f"NE_{arg_site}"
                return ne_input, arg_site, None
            return f"NE_{arg_site}", arg_site, None
        if len(candidates) == 1 or not interactive:
            chosen = candidates[0]
            return (chosen.network_element or f"NE_{arg_site}"), arg_site, chosen
        # Multiple choices — let user pick
        options = [c.network_element for c in candidates if c.network_element]
        chosen_ne = select_from_list_interactive(f"Multiple nodes found for Site_ID '{arg_site}'. Choose Network_Element:", options)
        chosen = by_ne.get(chosen_ne)
        return chosen_ne, arg_site, chosen

    # Neither provided
    if interactive:
        # Offer a small menu of distinct NEs from perf
        options = sorted({(n.network_element or "").strip() for n in nodes if (n.network_element or "").strip()})
        if options:
            chosen_ne = select_from_list_interactive("Choose a Network_Element:", options)
            n = by_ne.get(chosen_ne)
            return chosen_ne, (n.site_id or "UNKNOWN") if n else "UNKNOWN", n
        # No options in perf; ask user
        manual_ne = input("Enter Network_Element: ").strip() or "NE_UNKNOWN"
        manual_site = input("Enter Site_ID (blank for UNKNOWN): ").strip() or "UNKNOWN"
        return manual_ne, manual_site, None

    # Non-interactive fallback: use first node if available
    n = pick_node(nodes, None)
    ne = n.network_element or (f"NE_{n.site_id}" if n.site_id else "NE_UNKNOWN")
    site = n.site_id or "UNKNOWN"
    return ne, site, n

def main():
    p = argparse.ArgumentParser(
        description="Create one Critical alarm (ALARM_EVENT) and append to ran_network_alarms.csv."
    )
    p.add_argument(
        "--data-dir", type=Path, default=Path("data"),
        help="Folder with ran_network_performance.csv and ran_network_alarms.csv"
    )
    p.add_argument("--node", help="Exact Network_Element to target (e.g., eNodeB_181)")
    p.add_argument("--site", dest="site_id", help="Site_ID to use (e.g., Site_42)")
    p.add_argument(
        "--alarm-type",
        choices=ALARM_TYPE_CHOICES,
        help=f"Alarm_Type to use. Choices: {', '.join(ALARM_TYPE_CHOICES)}",
    )
    p.add_argument("--description", help="Alarm description")
    p.add_argument("--ip", dest="ip_address", help="IPv4 address to set for the alarm")
    p.add_argument("--id", dest="alarm_id", help='Optional explicit Alarm_ID (default: next "SIM<nnnnn>")')
    p.add_argument("--interactive", "-i", action="store_true", help="Prompt for any missing inputs")
    p.add_argument("--no-save", action="store_true", help="Do not write the alarms CSV back (print only)")
    args = p.parse_args()

    perf_csv = args.data_dir / "ran_network_performance.csv"
    alarm_csv = args.data_dir / "ran_network_alarms.csv"

    nodes = load_performance_csv(perf_csv)
    alarms = load_alarms_csv(alarm_csv)

    # Resolve NE & Site_ID with our enhanced logic
    ne, site, _resolved_node = resolve_ne_and_site(nodes, args.node, args.site_id, args.interactive)

    # Alarm Type (choice or interactive picker)
    alarm_type = args.alarm_type
    if not alarm_type and args.interactive:
        alarm_type = select_from_list_interactive("Choose an Alarm_Type:", ALARM_TYPE_CHOICES)
    if not alarm_type:
        # Non-interactive default (keep your previous default behavior aligned with the sim usage)
        alarm_type = "Cell Down"

    # Description
    description = args.description
    if not description and args.interactive:
        description = input("Enter Description: ").strip() or "Manual critical event"
    if not description:
        description = "Manual critical event"

    # IP address (validated or random)
    ip_addr = validate_or_random_ip(args.ip_address)

    alarm_id = args.alarm_id or next_sim_alarm_id(alarms)

    alarm = Alarm(
        alarm_id=alarm_id,
        severity=Severity.Critical,   # keep as Critical per your current script
        network_element=ne,
        site_id=site,
        alarm_type=alarm_type,
        description=description,
        status="Active",
        ip_address=ip_addr,
        timestamp=datetime.now(),     # same style used by the simulator
    )

    # Append and output one ALARM_EVENT JSON
    alarms.append(alarm)
    print(json.dumps(alarm.to_event()))

    if not args.no_save:
        save_alarms_csv(alarm_csv, alarms)

if __name__ == "__main__":
    main()
