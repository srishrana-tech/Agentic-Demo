
#!/usr/bin/env python3
"""
create_network_alarm_sync.py
Synchronously remove parameters and immediately inject a Critical "Site Not Reachable" alarm.
"""

import json
from agents_core import ProcessFlow
from background_orchestrator import (
    Configurationagent,
    _inject_network_alarm,
    _resolve_site_id
)

def create_network_alarm(
    *,
    node: str,
    params: list[str],
    site_id: str = "",
    from_file: str = "current",
    description: str = "Parameters removed from device configuration; site connectivity lost."
) -> dict:
    # 1) Remove params
    ProcessFlow.agent("ConfigurationAgent", "remove_parameters",
                      node=node, site_id=site_id, from_file=from_file, params=params)
    remove_res = Configurationagent.remove_parameters(node, params, from_file=from_file)
    ProcessFlow.log(2, "Parameters removed from config",
                    node=node, removed_count=remove_res.get("removed_count", 0),
                    from_file=from_file)

    # 2) Resolve site_id if not provided
    site_id = site_id or _resolve_site_id(node)

    # 3) Inject Critical network alarm
    inj = _inject_network_alarm(
        node=node,
        site_id=site_id,
        description=description,
        severity="Critical"
    )
    ProcessFlow.log(3, "Network alarm injected",
                    node=node, correlation_id=inj.get("correlation_id", ""),
                    alarm_id=inj.get("alarm_id", ""), alarm_type=inj.get("alarm_type", ""))

    return {"removed": remove_res, "alarm": inj}

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="Remove params + inject network alarm (sync)")
    p.add_argument("--node", required=True)
    p.add_argument("--params", required=True)
    p.add_argument("--site-id", default="")
    p.add_argument("--from-file", default="current", choices=["current", "backup"])
    p.add_argument("--description", default="Parameters removed; site connectivity lost.")
    args = p.parse_args()

    tokens = [t.strip() for t in args.params.split(",") if t.strip()]
    result = create_network_alarm(
        node=args.node, params=tokens, site_id=args.site_id,
        from_file=args.from_file, description=args.description
    )
    print(json.dumps(result, indent=2))
