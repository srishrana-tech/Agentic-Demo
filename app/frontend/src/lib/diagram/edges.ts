import { AgenticEdge } from "@/types";
import { BACKGROUND_AGENTS, PROMPT_AGENTS,STATIC_POSITIONS } from "./nodes";

const InitialBackgroundEdges:AgenticEdge[] = BACKGROUND_AGENTS
.filter((agentName)=>agentName!=='orchestrator')
.map((agentName)=>{
    const edge = {
        id:`edge-orchestrator-to-${agentName}`,
        source:"node-orchestrator",
        target:`node-${agentName}`,
        type:'agent',
        sourceHandle:STATIC_POSITIONS[agentName].y>0 ? "b" : "a",
        targetHandle:STATIC_POSITIONS[agentName].y>0 ? "a" : "b",
        data:{
            status:"idle"
        }
    } as AgenticEdge;
    return edge;
});

const InitialPromptEdges:AgenticEdge[] = PROMPT_AGENTS
.filter((agentName)=>agentName!=='orchestrator')
.map((agentName)=>{
    const edge = {
        id:`edge-orchestrator-to-${agentName}`,
        source:"node-orchestrator",
        target:`node-${agentName}`,
        type:'agent',
        data:{
            status:"idle"
        }
    } as AgenticEdge;
    return edge;
});

export {InitialBackgroundEdges,InitialPromptEdges};
