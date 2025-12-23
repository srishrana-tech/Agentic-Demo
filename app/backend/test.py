# quick_ledger_probe.py
import json
from agents_core import ServiceNowAlarmClient as SN

path = SN.TICKETS_OPEN_PATH
data = json.load(open(path, encoding="utf-8"))
print("tickets count:", len(data))
sample = next(iter(data.values()))
print("sample keys:", list(sample.keys())[:20])
print("has 'alarm_id' field?:", 'alarm_id' in sample)
print("example alarm_id:", sample.get('alarm_id'))
