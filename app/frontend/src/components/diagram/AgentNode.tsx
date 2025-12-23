import { NodeProps, Handle, Position } from "@xyflow/react";
import { AgenticNode, NodeStatus, NodeTypes } from "@/types";
import React from 'react';

export default function AgentNode({ id, data }: NodeProps<AgenticNode>) {
    const status: NodeStatus = (data as any).status || "idle"; 
    const isOrchestrator = data.type === 'orchestrator';

    const statusColors = {
        orchestrator: "#06b6d4", // cyan-500
        idle: "#64748b",         // slate-500
        queued: "#3b82f6",       // blue-500 
        running: "#f59e0b",      // amber-500
        success: "#10b981",      // emerald-500
        failed: "#ef4444",       // red-500
    };

    const glow = (c: string): React.CSSProperties => ({
        boxShadow: `0 0 0 2px ${c}44, 0 0 0 8px ${c}22, 0 0 18px 3px ${c}66`,
        transition: "box-shadow 120ms ease, border-color 120ms ease",
    });

    const getNodeStyle = (status: NodeStatus, nodeType: NodeTypes): React.CSSProperties => {
        const color =
            nodeType === "orchestrator" ? statusColors.orchestrator :
            status === "failed" ? statusColors.failed :
            status === "running" ? statusColors.running :
            status === "queued" ? statusColors.queued :
            status === "success" ? statusColors.success :
            statusColors.idle;

        const background =
            nodeType === "orchestrator" ? "linear-gradient(135deg, rgba(30, 41, 59, 0.9), rgba(51, 65, 85, 0.9))" :
            status === "failed" ? "rgba(127, 29, 29, 0.8)" :
            status === "running" ? "rgba(120, 53, 15, 0.8)" :
            status === "queued" ? "rgba(30, 58, 138, 0.8)" :
            status === "success" ? "rgba(6, 78, 59, 0.8)" :
            "rgba(51, 65, 85, 0.8)";

        const baseStyle: React.CSSProperties = {
            padding: 12,
            borderRadius: 14,
            border: `2px solid ${color}`,
            background,
            fontWeight: 600,
            color: "#f1f5f9",
            minWidth: 150, // Applying min-width from previous tailwind style
            maxWidth: 250, // Applying max-width from previous tailwind style
            transition: "background-color 120ms ease, border-color 120ms ease, transform 120ms ease, box-shadow 120ms ease",
        };

        if (nodeType === "orchestrator") {
            return {
                ...baseStyle,
                background: "linear-gradient(135deg, rgba(8, 145, 178, 0.2), rgba(6, 182, 212, 0.3))",
                border: `2px solid ${statusColors.orchestrator}`,
                boxShadow: "0 0 0 1px rgba(6, 182, 212, 0.3), 0 0 20px rgba(6, 182, 212, 0.2)",
                ...(status === "running" ? glow(statusColors.orchestrator) : {}),
            };
        }

        if (status === "running") {
            return { ...baseStyle, ...glow(color) };
        }

        return baseStyle;
    };

    const nodeStyle = getNodeStyle(status, data.type);

    // Common Handle Style (simplified, the color will change based on the node's style)
    const handleStyle = {
        width: 8,
        height: 8,
        border: `2px solid ${typeof nodeStyle.border==="string" ? nodeStyle.border.split(' ')[2] : ""}`, // Extracting the color from the dynamic border style
        backgroundColor: 'transparent',
        borderRadius: '50%',
    };

    return (
        <div 
            style={nodeStyle} 
            className="relative" // Need relative positioning for Handles
        >
            <Handle
                type={isOrchestrator ? "source" : "target"}
                position={Position.Top}
                id="a"
                isConnectable={false}
                style={handleStyle}
            />
            <h1 className="
                text-lg 
                font-normal 
                text-center
                select-none
            ">
                {data.label}
            </h1>
            <Handle
                type={isOrchestrator ? "source" : "target"}
                position={Position.Bottom}
                id="b"
                isConnectable={false}
                style={handleStyle}
            />
        </div>
    );
}