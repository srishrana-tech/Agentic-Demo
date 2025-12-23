import { create } from "zustand";
import {applyEdgeChanges, applyNodeChanges,type Edge,type NodeChange,type EdgeChange } from "@xyflow/react";
import { AppState, AgenticNode, NodeStatus, AgenticEdge, EdgeStatus, EdgeData } from "@/types";

const useStore = create<AppState>((set,get) => ({
    nodes: [],
    edges: [],
    onNodesChange: (changes: NodeChange[]) => set({ nodes: applyNodeChanges(changes, get().nodes) as AgenticNode[]}),
    onEdgesChange: (changes: EdgeChange[]) => set({ edges: applyEdgeChanges(changes, get().edges) as AgenticEdge[] }),
    setNodes: (nodes: AgenticNode[]) => set({ nodes}),
    setEdges: (edges: AgenticEdge[]) => set({ edges }),
    updateNodeStatus: (nodeId: string, status: NodeStatus) => set((state) => ({
        nodes: state.nodes.map((n) => {
            if (n.id === nodeId) {
                const node = n as AgenticNode;
                return { 
                    ...node, 
                    data: { 
                        ...node.data, 
                        status 
                    } 
                };
            }
            return n;
        }),
    })),
    updateEdgeData: (edgeId: string, data:EdgeData) => set((state) => ({
        edges: state.edges.map((edge) => 
            edge.id === edgeId 
        ? {
            ...edge, 
            data: {...edge.data,...data} 
          } 
            :
        edge),
    })),
    
resetDiagram: () => {
    console.log("RESETTING THE DIAGRAM");
    set(state => ({
      nodes: state.nodes.map(n => ({
        ...n,
        data: { ...n.data, status: "idle" }
      })),
      edges: state.edges.map(e => ({
        ...e,
        data: { status: "idle", elapsed_ms: 0, reason: "", produced: [] }
      }))
    }));
  },


}));

export default useStore;