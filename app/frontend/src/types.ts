import { type Node, type Edge, type NodeChange, type EdgeChange, type OnEdgesChange, type OnNodesChange } from "@xyflow/react";

export type NodeTypes = "orchestrator" | "fault_agent" | "performance_agent" | "inventory_agent" | "configuration_agent" | "customer_agent" | "ticketing_agent" | "notification_agent";

export type NodeStatus = "orchestrator" | "idle" | "queued" | "running" | "success" | "failed";

export type EdgeStatus = "idle" | "enqueued" | "started" | "finished" | "failed";

export type NodeData = {
    label: string;
    status: NodeStatus;
    type:NodeTypes;
};

export type AgenticNode = Node<NodeData,'agent'>;

export type EdgeData = {
    status: EdgeStatus;
    reason?: string;
    elapsed_ms?: number;
    produced?: string[];
}

export type NodeUpdate = {
    nodeId: string;
    status: NodeStatus;
};
  
export type EdgeUpdate = {
    from: string;
    to: string;
    status: EdgeStatus;
    reason?: string;
    elapsed_ms?: number;
    produced?: string[];
};

export type AgenticEdge = Edge<EdgeData,'agent'>

export type AppState = {
    nodes: AgenticNode[];
    edges: AgenticEdge[];
    onNodesChange: OnNodesChange;
    onEdgesChange: OnEdgesChange;
    setNodes: (nodes: AgenticNode[]) => void;
    setEdges: (edges: AgenticEdge[]) => void;
    updateNodeStatus: (nodeId: string, status: NodeStatus) => void;
    updateEdgeData: (edgeId: string, data: EdgeData) => void;
    resetDiagram: ()=>void;
}




