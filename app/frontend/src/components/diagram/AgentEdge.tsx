// AgentEdge.tsx
import {
    BaseEdge,
    EdgeLabelRenderer,
    EdgeProps,
    getBezierPath,
    getStraightPath,
  } from "@xyflow/react";
 
  import { AgenticEdge, EdgeData, EdgeStatus } from "@/types";
 
  const edgeColors: Record<EdgeStatus | "finished", string> = {
    idle: "#ffffff", // white
    enqueued: "#3b82f6", // blue-500
    started: "#f59e0b", // amber-500
    finished: "#10b981", // emerald-500
    failed: "#ef4444",
  };
 
  const getEdgeLabel = (data: EdgeData): string => {
    if (data.status === "idle") return "idle";
    if (data.status === "enqueued")
      return data.reason ? `enqueued: ${data.reason}` : "enqueued";
    if (data.status === "started") return "started";
    if (data.status === "failed") return "failed";
    if (data.elapsed_ms != null) return `${data.elapsed_ms} ms`;
    return "";
  };
 
  const getEdgeStyle = (status: EdgeStatus) => ({
    stroke: edgeColors[status] || edgeColors.finished,
    strokeWidth: 2.25,
    ...(status === "idle" ? { strokeDasharray: "4 4" } : {}),
    ...(status === "enqueued" ? { strokeDasharray: "6 3" } : {}),
    transition: "stroke 120ms ease",
  });
 
  export default function AgentEdge({
    sourceX,
    sourceY,
    targetX,
    targetY,
    data,
    markerEnd,
  }: EdgeProps<AgenticEdge>) {
    // getStraightPath gives you: [svgPath, labelX, labelY]
    const [edgePath, labelX, labelY] = getStraightPath({
      sourceX,
      sourceY,
      targetX,
      targetY,
    });
 
    const pathStyle = getEdgeStyle(data?.status ?? "idle");
    const labelText = data ? getEdgeLabel(data) : "Loading...";
 
    return (
      <>
        <BaseEdge path={edgePath} markerEnd={markerEnd} style={pathStyle} />
 
        {/* Render label as HTML positioned over the SVG via EdgeLabelRenderer */}
        {labelText && (
          <EdgeLabelRenderer>
            <div
              className="nodrag nopan"
              style={{
                position: "absolute",
                transform: `translate(-50%, -50%) translate(${labelX}px, ${labelY}px)`,
                fontSize: "13px",
                fontWeight: 600,
                backgroundColor: "#f8fafc",
                color: "#334155",
                padding: "2px 6px",
                borderRadius: "4px",
                boxShadow: "0 1px 2px rgba(0,0,0,0.08)",
                pointerEvents: "none", // let edge/mouse events pass through
                whiteSpace: "nowrap",
              }}
            >
              {labelText}
            </div>
          </EdgeLabelRenderer>
        )}
      </>
    );
  }
 
 
