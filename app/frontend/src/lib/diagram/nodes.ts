import { type Node } from "@xyflow/react";
import AgentNode from "@/components/diagram/AgentNode";
import { AgenticNode, NodeTypes } from "@/types";

const AGENT_LABELS: Record<string, string> = {
    orchestrator: "X-Agentic Agent",
    fault_agent: "Outage-Guard Agent",
    performance_agent: "Network-Aware Agent",
    inventory_agent: "Service-Aware Agent",
    configuration_agent: "Remediate Agent",
    customer_agent: "Action IQ Agent",
    ticketing_agent: "FixIt Agent",
    notification_agent: "Care-Connect Agent", // For background mode
  };

 export const PROMPT_AGENTS = [
    "orchestrator",
    "fault_agent",
    "performance_agent", 
    "inventory_agent",
    "data_flow_agent",
    "customer_agent",
    "ticketing_agent",
  ];
  
// Background mode agents (includes notification_agent, keeps data_flow_agent)
export const BACKGROUND_AGENTS = [
"orchestrator",
"fault_agent",
"performance_agent", 
"inventory_agent",
"configuration_agent",
"customer_agent",
"ticketing_agent",
"notification_agent", // Additional agent for background mode
];
        
// Symmetric: 4 on top, 3 on bottom (centered), orchestrator at (0,0)
export const STATIC_POSITIONS: Record<string, { x: number; y: number }> = {
    orchestrator: { x: 0, y: 0 }, // center
  
    // TOP ROW (left -> right): 4 nodes, centered
    ticketing_agent:      { x: -300, y: -90 },
    configuration_agent:  { x: -130, y: -260 },
    performance_agent:    { x:  130, y: -260 },
    fault_agent:          { x:  300, y: -90 },
  
    // BOTTOM ROW (left -> right): 3 nodes, centered
    customer_agent:       { x: -260, y:  260 },
    inventory_agent:      { x:    0, y:  260 },
    notification_agent:   { x:  260, y:  260 },
  };
  
  

const InitialPromptNodes = PROMPT_AGENTS.map((agentName:NodeTypes)=>{
    const nodeData:AgenticNode = {
        id:`node-${agentName}`,
        type:"agent",
        data:{
            label:AGENT_LABELS[agentName],
            status:"idle",
            type:agentName
        },
        position:STATIC_POSITIONS[agentName]
    }
    return nodeData;
})

const InitialBackgroundNodes = BACKGROUND_AGENTS.map((agentName:NodeTypes)=>{
    const nodeData:AgenticNode = {
        id:`node-${agentName}`,
        type:"agent",
        data:{
            label:AGENT_LABELS[agentName],
            status:"idle",
            type:agentName
        },
        position:STATIC_POSITIONS[agentName]
    }
    return nodeData;
})

export { InitialPromptNodes, InitialBackgroundNodes};