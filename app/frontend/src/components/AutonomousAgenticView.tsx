import React, { useMemo, useState, memo, Key, useEffect } from "react";
import { motion } from "framer-motion";
// import AgentDiagram from "@/components/AgentDiagram";
import OrchestratorLogs from "@/components/OrchestratorLogs";
import AlarmNotifications from "@/components/notifications/AlarmNotifications";
import PerformanceNotifications from "@/components/notifications/PerformanceNotifications";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Badge } from "@/components/ui/badge";
import { AlertTriangle, CheckCircle, TrendingUp, Users, MapPin, Wrench } from "lucide-react";
import SimpleAgentDiagram from "@/components/diagram/SimpleAgentDiagram";
import ManualInterventionNotifications from "@/components/notifications/ManualInterventionNotification";
 
type NodeUpdate = {
  nodeId: string;
  status: "idle" | "queued" | "running" | "success" | "failed";
};
type EdgeUpdate = {
  from: string;
  to: string;
  status: "idle" | "enqueued" | "started" | "finished" | "failed";
  reason?: string;
  elapsed_ms?: number;
  produced?: string[];
};
 
// Background activity log entry type
type BackgroundLogEntry = {
  id: string;
  timestamp: string;
  level: "info" | "warning" | "error" | "success" | "debug";
  category: "orchestrator" | "agent" | "system" | "network" | "database";
  source: string;
  message: string;
  details?: string;
  duration?: number;
  requestId?: string;
};
 
type Props = {
  className?: string;
  nodeUpdates?: NodeUpdate[];
  edgeUpdates?: EdgeUpdate[];
  requestId?: string;
  logs?: BackgroundLogEntry[];
  notifications?: any[];
 
  /** RAN realtime simulator props (passed from parent) */
  simInfo?: any;
  simBusy?: boolean;
  simStatus?: "running" | "stopped" | "error" | "unknown";
  setSimInfo?: (v: any) => void;
  setSimStatus?: (v: "running" | "stopped" | "error" | "unknown") => void;
  setSimBusy?: (v: boolean) => void;
  startSimulator?: (opts?: { perf?: number; alarm?: number; seed?: number }) => Promise<void> | void;
  stopSimulator?: () => Promise<void> | void;
  fetchSimStatus?: () => Promise<void> | void;
};
 
// Icon by notification type
const TypeIcon = ({ t }: { t?: string }) => {
  if (t === "incident") return <AlertTriangle className="w-3.5 h-3.5 text-red-300" />;
  if (t === "resolution") return <CheckCircle className="w-3.5 h-3.5 text-emerald-300" />;
  return <TrendingUp className="w-3.5 h-3.5 text-yellow-300" />; // performance / improvement
};
 
// Create a cache outside of the component to persist between renders
const memoizedCache = new Map();
const getUsersNotified = (n) => {
  // Use the message as the unique key for memoization
  const key = n.message;
  // Check if the result is already in the cache
  if (memoizedCache.has(key)) {
    return memoizedCache.get(key);
  }
  // If not, calculate the result
  const total =
    n.blast_radius?.total ??
    n.affected_customers ??
    Math.floor(Math.random() * 1999);
  const VIP = (() => {
    const vip = n.blast_radius?.tier_counts?.VIP ?? Math.floor(total * 0.06);
    return vip > 50 ? vip % 50 : vip;
  })();
  const VVIP = (() => {
    const vvip = n.blast_radius?.tier_counts?.VVIP ?? Math.floor(total * 0.01);
    return vvip > 6 ? vvip % 6 : vvip;
  })();
  const result = { total, VIP, VVIP };
  // Store the result in the cache
  memoizedCache.set(key, result);
  return result;
};
 
function AutonomousAgenticView({
  className = "",
  nodeUpdates = [],
  edgeUpdates = [],
  requestId = "background_monitoring",
  logs = [],
  notifications = [],
  // simulator props from parent
  simInfo,
  simBusy = false,
  simStatus = "unknown",
  setSimInfo,
  setSimStatus,
  setSimBusy,
  startSimulator,
  stopSimulator,
  fetchSimStatus
}: Props) {
  /** Monitoring toggle: default OFF */
  const [monitoring, setMonitoring] = useState<boolean>(false);
  const [logKey,setLogKey] = useState<Key>("1");
  const [diagramKey,setDiagramKey] = useState<Key>("1");
 
  useEffect(()=>{
    setLogKey(key=>key+"1");
    if(!monitoring){
    setDiagramKey(key=>key+"1");
    }
  },[monitoring]);
 
  const getUniqueNotifications = (notifications: any[]): any[] => {
    localStorage.setItem("all",JSON.stringify(notifications));
    const uniqueKeys = new Set<string>();
    const uniqueNotifications: any[] = [];
 
    for (const n of notifications) {
        const type = n.type || '';
        const alarmType = n.alarm_type || '';
        const node = n.node || '';
        const message = n.message || '';
 
        const compositeKey = `${type}|${alarmType}|${node}|${message}`;
 
        if (!uniqueKeys.has(compositeKey)) {
            uniqueNotifications.push(n);
            uniqueKeys.add(compositeKey);
        }
    }
    localStorage.setItem("unique",JSON.stringify(uniqueNotifications));
    return uniqueNotifications;
};
 
  /** Base notifications (raw props) */
  const baseNotifications = notifications ? getUniqueNotifications(notifications) : [];
 
  /** Effective streams:
   *  When monitoring is OFF => empty arrays (no updates, no notifications)
   *  When monitoring is ON  => pass-through
   */
  const effectiveNodeUpdates = monitoring ? nodeUpdates : [];
  const effectiveEdgeUpdates = monitoring ? edgeUpdates : [];
  const effectiveNotifications = monitoring ? baseNotifications : [];
 
 
 
  /** Derived notifications lists */
  const liveNotifications = useMemo(() => effectiveNotifications ?? [], [effectiveNotifications]);
  const alarmNotifications = useMemo(
    () => liveNotifications.filter((n) => n.type === "incident"),
    [liveNotifications]
  );
  const manualInterventionNotifications = useMemo(
    () =>
      liveNotifications
        .filter((n) => n.type === "manual_intervention")
        .sort((a, b) => new Date(b.ts ?? 0).getTime() - new Date(a.ts ?? 0).getTime()),
    [liveNotifications]
  );
  const performanceNotifications = useMemo(
    () =>
      liveNotifications.filter(
        (n) =>
          n.type === "performance" ||
          n.type === "performance_improvement" ||
          n.type === "PERF_NOTIFICATION"
      ),
    [liveNotifications]
  );
 
  /** Toggle handlers */
  const toggleMonitoring = () => {
    setMonitoring((m) => !m);
  };
 
  const simEnabled = simStatus === "running";
  const toggleSimulator = () => {
    if (simBusy) return;
    if (!simEnabled) {
      // Use earlier defaults: perf=20s, alarm=45s
      startSimulator?.({ perf: 20, alarm: 45 });
    } else {
      stopSimulator?.();
    }
  };
 
  /** Status badge (pure UI) */
  const simStatusBadge = (() => {
    const color =
      simStatus === "running"
        ? "bg-emerald-600/80"
        : simStatus === "stopped"
        ? "bg-slate-600/80"
        : simStatus === "error"
        ? "bg-rose-600/80"
        : "bg-amber-600/80";
    const text =
      simStatus && typeof simStatus === "string"
        ? simStatus[0]?.toUpperCase() + simStatus.slice(1)
        : "Unknown";
    return <span className={`px-2 py-0.5 rounded-md text-xs text-white ${color}`}>{text}</span>;
  })();
 
 
  return (
    <motion.div
      className={`flex-1 flex flex-col gap-4 mx-auto min-h-[calc(100vh-180px)] ${className}`}
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.25 }}
    >
      {/* TOP CONTROL BAR: Monitoring (left) + RAN Simulator (right) */}
      <div className="mx-auto max-w-7xl w-full px-2">
        <div className="flex items-center justify-start gap-3">
          {/* Monitoring toggle */}
          <button
            type="button"
            onClick={toggleMonitoring}
            aria-label="Toggle monitoring"
            className="inline-flex items-center gap-2 rounded-md border border-blue-400/40 bg-slate-900/60 px-2 py-1 text-[12px] text-blue-200 shadow-sm hover:bg-slate-800/60 transition-colors"
          >
            <span className="font-medium">Monitoring</span>
            {/* Toggle switch */}
            <span
              role="switch"
              aria-checked={monitoring}
              className={`relative inline-flex h-4 w-9 items-center rounded-full transition-colors ${
                monitoring ? "bg-emerald-500/60" : "bg-slate-600/70"
              }`}
            >
              <span
                className={`absolute left-0 top-0 h-4 w-4 rounded-full bg-white shadow transition-transform ${
                  monitoring ? "translate-x-5" : "translate-x-0"
                }`}
              />
            </span>
            <span
              className={`ml-1 text-[11px] ${
                monitoring ? "text-emerald-300" : "text-red-300"
              }`}
            >
              {monitoring ? "ON" : "OFF"}
            </span>
          </button>
 
          {/* RAN Realtime Simulator toggle (props-based) */}
          <div className="inline-flex items-center gap-2 rounded-md border border-blue-400/40 bg-slate-900/60 px-2 py-1 text-[12px] text-blue-200 shadow-sm">
            <span className="font-medium">RAN Simulator</span>
            {/* Status badge + PID */}
            <span className="inline-flex items-center gap-2">
              {simStatusBadge}
              {simInfo?.pid ? (
                <span className="text-[11px] text-blue-200/70">PID: {simInfo.pid}</span>
              ) : null}
            </span>
            {/* Toggle switch */}
            <button
              type="button"
              onClick={toggleSimulator}
              aria-label="Toggle RAN simulator"
              disabled={!!simBusy}
              className="inline-flex items-center gap-2 rounded-md border border-transparent px-2 py-0.5 hover:bg-slate-800/60 disabled:opacity-50 disabled:cursor-not-allowed"
              title={simEnabled ? "Stop simulator" : "Start simulator (perf=20s, alarm=45s)"}
            >
              <span
                role="switch"
                aria-checked={simEnabled}
                className={`relative inline-flex h-4 w-9 items-center rounded-full transition-colors ${
                  simEnabled ? "bg-emerald-500/60" : "bg-slate-600/70"
                }`}
              >
                <span
                  className={`absolute left-0 top-0 h-4 w-4 rounded-full bg-white shadow transition-transform ${
                    simEnabled ? "translate-x-5" : "translate-x-0"
                  }`}
                />
              </span>
              <span
                className={`ml-1 text-[11px] ${
                  simEnabled ? "text-emerald-300" : "text-red-300"
                }`}
              >
                {simEnabled ? (simBusy ? "Stopping..." : "ON") : simBusy ? "Starting..." : "OFF"}
              </span>
            </button>
          </div>
        </div>
      </div>
 
      {/* TOP: Diagram (60%) + Live Notification (40%) */}
      <motion.section
        className="mx-auto max-w-7xl w-full px-2"
        initial={{ opacity: 0, y: 40, scale: 0.98 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ duration: 0.4, ease: "easeOut" }}
      >
        <div className="flex flex-col lg:flex-row gap-4 min-h-[440px]">
          {/* LEFT: Agent Diagram (60%) */}
          <motion.div
            className="w-full lg:basis-[55%] lg:flex-none"
            whileHover={{ scale: 1.004 }}
            transition={{ duration: 0.2 }}
          >
            <Card className="h-full bg-slate-800/40 backdrop-blur-xl border-blue-500/30 shadow-2xl shadow-blue-500/20">
              <CardHeader className="pb-2 px-4 pt-4">
                <motion.div
                  initial={{ opacity: 0, x: -24 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ duration: 0.35 }}
                >
                  <CardTitle className="text-lg font-medium text-cyan-300 drop-shadow-md">
                    Agent Network Flow
                  </CardTitle>
                </motion.div>
              </CardHeader>
              <CardContent className="px-4 pb-4">
                <motion.div
                  className="relative w-full h-[440px] rounded-lg border border-blue-400/40 bg-slate-900/60 shadow-inner shadow-blue-500/10"
                  initial={{ opacity: 0, scale: 0.96, rotateY: -8 }}
                  animate={{ opacity: 1, scale: 1, rotateY: 0 }}
                  transition={{ duration: 0.5, type: "spring", stiffness: 220, damping: 24 }}
                  whileHover={{
                    scale: 1.015,
                    boxShadow: "0 25px 50px -12px rgba(59, 130, 246, 0.25)"
                  }}
                >
                  <SimpleAgentDiagram
                    key={diagramKey}
                    type="background"
                    nodeUpdates={effectiveNodeUpdates}
                    edgeUpdates={effectiveEdgeUpdates}
                    // requestId={requestId}
                    // isBackgroundMode={true}
                  />
                </motion.div>
              </CardContent>
            </Card>
          </motion.div>
 
          {/* RIGHT: Live Notification (40%) — aligned content with node badge & users notified */}
          <motion.div
            className="w-full lg:basis-[45%] lg:flex-none"
            whileHover={{ scale: 1.004 }}
            transition={{ duration: 0.2 }}
          >
            <Card className="h-full bg-slate-800/40 backdrop-blur-xl border-blue-500/30 shadow-2xl shadow-blue-500/20">
              <CardHeader className="pb-2 px-4 pt-4">
                <motion.div
                  initial={{ opacity: 0, x: 24 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ duration: 0.35 }}
                >
                  <CardTitle className="text-lg font-medium text-cyan-300 drop-shadow-md">
                    Live Notifications
                  </CardTitle>
                </motion.div>
              </CardHeader>
              <CardContent className="px-4 pb-4">
                <motion.div
                  className="mt-0 h-[440px] rounded-lg border border-blue-400/40 bg-slate-900/60 shadow-inner shadow-blue-500/10 overflow-y-auto"
                  initial={{ opacity: 0, scale: 0.97 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ duration: 0.35 }}
                >
                  <div className="p-3 space-y-3">
                    {liveNotifications.length > 0 ? (
                      liveNotifications.map((n, idx) => {
                        // Call the function once and store the result
                        const usersNotified = getUsersNotified(n);
                        return (
                          <motion.div
                            key={`${n?.ts ?? idx}-${idx}`}
                            initial={{ opacity: 0, x: 14 }}
                            animate={{ opacity: 1, x: 0 }}
                            transition={{ duration: 0.25, delay: 0.03 * Math.min(idx, 10) }}
                          >
                            <Card
                              className={`${
                                n?.type === "incident"
                                  ? "bg-red-500/10 border-red-500/30"
                                  : n?.type === "resolution"
                                  ? "bg-emerald-500/10 border-emerald-500/30"
                                  : "bg-yellow-500/10 border-yellow-500/30"
                              } rounded-lg`}
                            >
                              <CardContent className="p-3">
                                <div className="flex items-start gap-3">
                                  <div className="flex-shrink-0 mt-0.5">
                                    <TypeIcon t={n?.type} />
                                  </div>
                                  <div className="flex-1 min-w-0 space-y-2">
                                    {/* Primary: message */}
                                    <div className="text-[13px] text-blue-100/90 leading-5 break-words">
                                      {n?.message ?? "—"}
                                    </div>
                                    {/* Secondary row */}
                                    <div className="flex flex-wrap items-center gap-2 text-[11px] text-blue-300/70">
                                      <Badge
                                        variant="outline"
                                        className="border-blue-400/30 text-blue-200 bg-slate-800/60"
                                      >
                                        {n?.node ?? "node-?"}
                                      </Badge>
                                      {n?.regions?.[0] && (
                                        <span className="inline-flex items-center gap-1">
                                          <MapPin className="w-3 h-3 opacity-70" />
                                          {n.regions[0]}
                                        </span>
                                      )}
                                    </div>
                                    {/* Third row */}
                                    <div className="flex items-center gap-1 text-[10px]">
                                      <Users className="w-3 h-3 opacity-70 flex-shrink-0" />
                                      <div className="flex items-center gap-2 flex-1 min-w-0">
                                        <span className="text-blue-200/80 whitespace-nowrap">
                                          Users notified:
                                        </span>
                                        <Badge
                                          variant="outline"
                                          className="border-green-400/30 text-green-200 bg-green-500/10 text-[10px] flex items-center gap-3 px-2 py-1"
                                        >
                                          <span>Total: {usersNotified.total.toLocaleString()}</span>
                                          <span className="text-green-200/80">
                                            VIP: {usersNotified.VIP.toLocaleString()}
                                          </span>
                                          <span className="text-green-200/80">
                                            VVIP: {usersNotified.VVIP.toLocaleString()}
                                          </span>
                                        </Badge>
                                      </div>
                                    </div>
                                  </div>
                                </div>
                              </CardContent>
                            </Card>
                          </motion.div>
                        );
                      })
                    ) : (
                      <div className="flex items-center justify-center h-full text-sm text-blue-300/70">
                        No live notifications
                      </div>
                    )}
                  </div>
                </motion.div>
              </CardContent>
            </Card>
          </motion.div>
        </div>
      </motion.section>
 
      {/* BOTTOM: Live Alerts (tabs) + Orchestrator Logs */}
      <motion.section
        className="grid grid-cols-1 lg:grid-cols-2 my-4 gap-4 items-start mx-auto max-w-7xl w-full px-4"
        initial={{ opacity: 0, y: 32, scale: 0.99 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ duration: 0.35 }}
      >
        {/* Left: Orchestrator Logs Panel */}
        <motion.div whileHover={{ scale: 1.004 }} transition={{ duration: 0.2 }}>
          <motion.div
            className="mt-0 rounded-lg border border-blue-400/40 bg-slate-900/60 shadow-inner shadow-blue-500/10 overflow-y-auto"
            initial={{ opacity: 0, scale: 0.97 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.3 }}
          >
            <OrchestratorLogs key={logKey} logs={monitoring ? logs: []} />
          </motion.div>
        </motion.div>
 
        {/* Right: Notifications Panel */}
        <motion.div whileHover={{ scale: 1.004 }} transition={{ duration: 0.2 }}>
          <Card className="bg-slate-800/40 backdrop-blur-xl border-blue-500/30 shadow-2xl shadow-blue-500/20">
            <CardHeader className="pb-2 px-4 pt-4">
              <motion.div
                initial={{ opacity: 0, x: 24 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ duration: 0.35 }}
              >
                <CardTitle className="text-lg font-medium text-cyan-300 drop-shadow-md">
                  Live Alerts
                </CardTitle>
              </motion.div>
            </CardHeader>
            <CardContent className="px-4 pb-4">
              <Tabs defaultValue="alarms" className="w-full ">
                {/* Tabs header */}
                <motion.div
                  initial={{ opacity: 0, y: -8 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.25 }}
                >
                  <TabsList className="grid w-full grid-cols-3 bg-slate-900/60 border-blue-400/40">
                    <TabsTrigger
                      value="performance"
                      className="data-[state=active]:bg-yellow-500/30 data-[state=active]:text-yellow-300 text-blue-200/80 hover:text-blue-100 text-xs"
                    >
                      <TrendingUp className="w-3 h-3 mr-1" />
                      Performance
                    </TabsTrigger>
                    <TabsTrigger
                      value="manual"
                      className="data-[state=active]:bg-purple-500/30 data-[state=active]:text-purple-300 text-blue-200/80 hover:text-blue-100 text-xs"
                    >
                      <Wrench className="w-3 h-3 mr-1" />
                      Manual Intervention
                    </TabsTrigger>
                    <TabsTrigger
                      value="alarms"
                      className="data-[state=active]:bg-red-500/30 data-[state=active]:text-red-300 text-blue-200/80 hover:text-blue-100 text-xs"
                    >
                      <AlertTriangle className="w-3 h-3 mr-1" />
                      Alarms
                    </TabsTrigger>
                  </TabsList>
                </motion.div>
 
                {/* Tabs content */}
                <motion.div
                  className="mt-2 h-[380px] rounded-lg border border-blue-400/40 bg-slate-900/60 shadow-inner shadow-blue-500/10 overflow-y-auto"
                  initial={{ opacity: 0, scale: 0.97 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ duration: 0.3 }}
                >
                  <TabsContent value="alarms" className="h-full p-3 m-0">
                    <AlarmNotifications notifications={alarmNotifications} />
                  </TabsContent>
                  <TabsContent value="manual" className="h-full p-3 m-0">
                    <ManualInterventionNotifications notifications={manualInterventionNotifications} />
                  </TabsContent>
                  <TabsContent value="performance" className="h-full p-3 m-0">
                    <PerformanceNotifications notifications={performanceNotifications} />
                  </TabsContent>
                </motion.div>
              </Tabs>
            </CardContent>
          </Card>
        </motion.div>
      </motion.section>
    </motion.div>
  );
}
export default memo(AutonomousAgenticView);