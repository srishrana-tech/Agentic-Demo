```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__(<p>__start__</p>)
	intent(intent)
	extract_nodes(extract_nodes)
	orchestrator(orchestrator)
	fault_agent(fault_agent)
	performance_agent(performance_agent)
	inventory_agent(inventory_agent)
	data_flow_agent(data_flow_agent)
	customer_agent(customer_agent)
	ticketing_agent(ticketing_agent)
	finalize(finalize)
	fallback(fallback)
	__end__(<p>__end__</p>)
	__start__ --> intent;
	extract_nodes --> orchestrator;
	intent --> extract_nodes;
	orchestrator --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc

```