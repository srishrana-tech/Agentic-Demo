import React, { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Cpu, Network, Database, Activity, CheckCircle, AlertCircle, Info, XCircle, ChevronDown } from "lucide-react";

type LogLevel = "info" | "warning" | "error" | "success" | "debug";
type LogCategory = "orchestrator" | "agent" | "system" | "network" | "database";

type OrchestratorLogEntry = {
  id: string;
  timestamp: string;
  level: LogLevel;
  category: LogCategory;
  source: string;
  message: string;
  details?: string;
  duration?: number;
  requestId?: string;
};

type Props = {
  className?: string;
  logs?: OrchestratorLogEntry[];
};

const levelColors = {
  info: "bg-blue-500/20 text-blue-300 border-blue-400/50",
  warning: "bg-yellow-500/20 text-yellow-300 border-yellow-400/50",
  error: "bg-red-500/20 text-red-300 border-red-400/50",
  success: "bg-green-500/20 text-green-300 border-green-400/50",
  debug: "bg-purple-500/20 text-purple-300 border-purple-400/50",
};

const levelIcons = {
  info: <Info className="w-4 h-4" />,
  warning: <AlertCircle className="w-4 h-4" />,
  error: <XCircle className="w-4 h-4" />,
  success: <CheckCircle className="w-4 h-4" />,
  debug: <Activity className="w-4 h-4" />,
};

const agentBadgeColors = {
  "Flow Manager": "bg-cyan-500/20 text-cyan-300 border-cyan-400/50",
  "Decision Engine": "bg-purple-500/20 text-purple-300 border-purple-400/50",
  "fault_agent": "bg-orange-500/20 text-orange-300 border-orange-400/50",
  "performance_agent": "bg-green-500/20 text-green-300 border-green-400/50",
  "Resource Monitor": "bg-yellow-500/20 text-yellow-300 border-yellow-400/50",
  "Connection Pool": "bg-red-500/20 text-red-300 border-red-400/50",
  "Session Manager": "bg-blue-500/20 text-blue-300 border-blue-400/50",
  "WebSocket Handler": "bg-indigo-500/20 text-indigo-300 border-indigo-400/50",
  "System Monitor": "bg-slate-500/20 text-slate-300 border-slate-400/50",
};

// Mock orchestrator logs - replace with real data
const mockOrchestratorLogs: OrchestratorLogEntry[] = [
  {
    id: "ORC-001",
    timestamp: new Date(Date.now() - 30000).toLocaleTimeString(),
    level: "info",
    category: "orchestrator",
    source: "Flow Manager",
    message: "New query received from user",
    details: "Query: What are the current network alarms?",
    requestId: "req_20241218_001"
  },
  {
    id: "ORC-002",
    timestamp: new Date(Date.now() - 35000).toLocaleTimeString(),
    level: "success",
    category: "orchestrator",
    source: "Decision Engine",
    message: "Selected agents for query processing",
    details: "Agents: fault_agent, performance_agent",
    duration: 45,
    requestId: "req_20241218_001"
  },
  {
    id: "ORC-003",
    timestamp: new Date(Date.now() - 40000).toLocaleTimeString(),
    level: "info",
    category: "agent",
    source: "fault_agent",
    message: "Agent execution started",
    requestId: "req_20241218_001"
  },
  {
    id: "ORC-004",
    timestamp: new Date(Date.now() - 43000).toLocaleTimeString(),
    level: "success",
    category: "agent",
    source: "fault_agent",
    message: "Agent execution completed successfully",
    duration: 234,
    details: "Processed 15 alarm records",
    requestId: "req_20241218_001"
  },
  {
    id: "ORC-005",
    timestamp: new Date(Date.now() - 50000).toLocaleTimeString(),
    level: "warning",
    category: "system",
    source: "Resource Monitor",
    message: "High memory usage detected",
    details: "Memory usage: 87%, Threshold: 85%"
  },
  {
    id: "ORC-006",
    timestamp: new Date(Date.now() - 60000).toLocaleTimeString(),
    level: "error",
    category: "database",
    source: "Connection Pool",
    message: "Database connection timeout",
    details: "Connection attempt failed after 30s timeout"
  },
  {
    id: "ORC-007",
    timestamp: new Date(Date.now() - 90000).toLocaleTimeString(),
    level: "info",
    category: "orchestrator",
    source: "Session Manager",
    message: "User session established",
    details: "Session ID: web_session_abc123"
  },
  {
    id: "ORC-008",
    timestamp: new Date(Date.now() - 120000).toLocaleTimeString(),
    level: "debug",
    category: "network",
    source: "WebSocket Handler",
    message: "Client connected",
    details: "Connection established from 192.168.1.100"
  }
];

export default function OrchestratorLogs({ className = "", logs: externalLogs }: Props) {
  const [logs, setLogs] = useState<OrchestratorLogEntry[]>(externalLogs || mockOrchestratorLogs);
  const [sourceFilter, setSourceFilter] = useState<string>("all");

  useEffect(() => {
    if (externalLogs && externalLogs.length > 0) {
      setLogs(externalLogs);
      return;
    }

    if (externalLogs) return; // If externalLogs is provided but empty, do nothing

    const interval = setInterval(() => {
      const newLogTypes = [
        { level: "info" as LogLevel, category: "orchestrator" as LogCategory, message: "Heartbeat check completed" },
        { level: "success" as LogLevel, category: "agent" as LogCategory, message: "Agent health check passed" },
      ];

      if (Math.random() > 0.6) {
        const randomLog = newLogTypes[Math.floor(Math.random() * newLogTypes.length)];
        const newLog: OrchestratorLogEntry = {
          id: `ORC-${Date.now()}`,
          timestamp: new Date().toLocaleTimeString(),
          level: randomLog.level,
          category: randomLog.category,
          source: "System Monitor",
          message: randomLog.message,
          details: `Generated at ${new Date().toISOString()}`
        };
        setLogs(prev => [newLog, ...prev.slice(0, 49)]);
      }
    }, 5000);

    return () => clearInterval(interval);
  }, [externalLogs]);

  const uniqueSources = ["all", ...Array.from(new Set(logs.map(log => log.source)))];

  const filteredLogs = sourceFilter === "all" 
    ? logs 
    : logs.filter(log => log.source === sourceFilter);

  return (
    <Card className={`bg-slate-800/40 backdrop-blur-xl border-blue-500/30 shadow-2xl shadow-blue-500/20 ${className}`}>
      <CardHeader className="pb-2 px-4 pt-4">
        <div className="flex items-center justify-between">
          <CardTitle className="text-xl font-medium text-cyan-300 drop-shadow-md">
            Logs
          </CardTitle>
        </div>
      </CardHeader>
      <CardContent className="px-4 pb-4">
        <div className="flex gap-2 mb-3">
          <div className="relative">
            <select
              value={sourceFilter}
              onChange={(e) => setSourceFilter(e.target.value)}
              className="bg-slate-700/50 border border-slate-600/50 text-slate-300 px-3 py-1 rounded text-xs font-medium appearance-none pr-8 hover:bg-slate-600/50 focus:outline-none focus:border-cyan-400/50 transition-all duration-200"
            >
              {uniqueSources.map((source) => (
                <option key={source} value={source}>
                  {source === "all" ? "All Agents" : source}
                </option>
              ))} 
            </select>
            <ChevronDown className="w-4 h-4 absolute right-2 top-1/2 transform -translate-y-1/2 text-slate-400 pointer-events-none" />
          </div>
        </div>

        <div className="rounded-lg border border-blue-400/40 bg-slate-900/60 h-[400px] overflow-auto shadow-inner">
          <div className="p-3 flex flex-col-reverse gap-1">
            {[...filteredLogs].reverse().map((log) => (
              <div
                key={log.id}
                className="bg-slate-800/60 rounded-lg p-3 border border-slate-600/30 hover:border-blue-400/50 transition-all duration-200"
              >
                <div className="flex items-center justify-between gap-3">
                  <div className="flex items-center gap-3 min-w-0 flex-shrink-0">
                    <Badge className={levelColors[log.level]} title={`Level: ${log.level}`}>
                      {levelIcons[log.level]}
                    </Badge>
                    
                    <Badge 
                      className={agentBadgeColors[log.source] || "bg-slate-500/20 text-slate-300 border-slate-400/50"}
                      title={`Source: ${log.source}`}
                    >
                      {log.source}
                    </Badge>
                  </div>
                  
                  <div className="flex-1 min-w-0 px-2">
                    <span className="text-sm text-blue-100 block truncate">
                      {log.message}
                    </span>
                  </div>
                  
                  <div className="flex items-center gap-3 flex-shrink-0 text-xs">
                    {log.duration && (
                      <span className="text-green-400 font-medium">
                        {log.duration}ms
                      </span>
                    )}
                    <span className="text-slate-400 font-mono">
                      {log.timestamp}
                    </span>
                  </div>
                </div>
              </div>
            ))}
            {filteredLogs.length === 0 && (
              <div className="text-sm text-blue-300/60 text-center py-8">
                No logs found for the selected source.
              </div>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
