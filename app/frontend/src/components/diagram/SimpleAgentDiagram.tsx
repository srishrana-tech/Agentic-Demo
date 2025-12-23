import React, { useEffect, useMemo, useRef, useCallback, useState } from "react";
import {
  ReactFlow,
  Background,
  Controls,
  type Node,
  type Edge,
  type ReactFlowInstance,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import useStore from "@/lib/diagramStore";
import { InitialBackgroundNodes, InitialPromptNodes} from "@/lib/diagram/nodes";
import AgentNode from "./AgentNode";
import AgentEdge from "./AgentEdge";
import { InitialBackgroundEdges, InitialPromptEdges } from "@/lib/diagram/edges";
import { EdgeData, EdgeUpdate, NodeData, NodeUpdate } from "@/types";

const controlsStyle = `
  .react-flow-controls-black .react-flow__controls-button {
    background-color: #000000 !important;
    border: 1px solid #333333 !important;
    color: #ffffff !important;
    border-radius: 4px !important;
  }
  .react-flow-controls-black .react-flow__controls-button:hover {
    background-color: #1a1a1a !important;
    border-color: #555555 !important;
  }
  .react-flow-controls-black .react-flow__controls-button svg {
    color: #ffffff !important;
    fill: #ffffff !important;
  }
`;

// Inject styles only once
let stylesInjected = false;
if (typeof document !== 'undefined' && !stylesInjected && !document.getElementById('react-flow-controls-black-style')) {
  const style = document.createElement('style');
  style.id = 'react-flow-controls-black-style';
  style.textContent = controlsStyle;
  document.head.appendChild(style);
  stylesInjected = true;
}

export default function SimpleAgentDiagram({type,nodeUpdates,edgeUpdates}: {type: "prompt" | "background",nodeUpdates:NodeUpdate[],edgeUpdates:EdgeUpdate[]}) {
  const { nodes, edges, setNodes, setEdges, onNodesChange, onEdgesChange,updateNodeStatus,updateEdgeData } = useStore();
  const nodeTypes = {agent:AgentNode}
  const edgeTypes = {agent:AgentEdge}

  const initialNodes = type === "prompt" ? InitialPromptNodes : InitialBackgroundNodes;
  const initialEdges = type === "prompt" ? InitialPromptEdges : InitialBackgroundEdges;

  useEffect(()=>{
    console.log("Setting the node updates: ",nodeUpdates);
    for(const update of nodeUpdates){
      updateNodeStatus(`node-${update.nodeId}`,update.status);
    }
  },[nodeUpdates]);

  useEffect(()=>{
    console.log("Setting the edge updates: ",edgeUpdates);
    for(const update of edgeUpdates){
      updateEdgeData(`edge-orchestrator-to-${update.to}`,
        {
        status:update.status,
        reason:update.reason,
        elapsed_ms:update.elapsed_ms,
        produced:update.produced
      } as EdgeData);
    }
  },[edgeUpdates]);

  useEffect(() => {
    setNodes(initialNodes);
    console.log("Initial nodes set:", initialNodes);
  }, [initialNodes, setNodes]);

  useEffect(() => {
    setEdges(initialEdges);
    console.log("Initial nodes set:", initialEdges);
  }, [initialEdges, setEdges]);

  return (
    <div className="w-full h-full">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={nodeTypes}
        edgeTypes={edgeTypes}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        fitView
      >
        <Background />
        <Controls 
          showInteractive={false}
          className="react-flow-controls-black"
          style={{
            backgroundColor: "#000000",
            border: "1px solid #333333",
            borderRadius: "8px",
          }}
        />
      </ReactFlow>
    </div>
  );
}