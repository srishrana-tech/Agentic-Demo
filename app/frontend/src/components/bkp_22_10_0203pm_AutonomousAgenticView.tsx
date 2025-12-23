
import React, { useMemo, memo } from "react";
import { motion } from "framer-motion";
import OrchestratorLogs from "@/components/OrchestratorLogs";
import AlarmNotifications from "@/components/notifications/AlarmNotifications";
import PerformanceNotifications from "@/components/notifications/PerformanceNotifications";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Badge } from "@/components/ui/badge";
import {
  AlertTriangle,
  CheckCircle,
  TrendingUp,
  Users,
  MapPin,
  Wrench,
  IdCard,
} from "lucide-react";
import SimpleAgentDiagram from "@/components/diagram/SimpleAgentDiagram";

/* ---------- Types ---------- */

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
};

/* ---------- Helpers ---------- */

const TypeIcon = ({ t }: { t?: string }) => {
  if (t === "incident") return <AlertTriangle className="w-3.5 h-3.5 text-red-300" />;
  if (t === "resolution") return <CheckCircle className="w-3.5 h-3.5 text-emerald-300" />;
  if (t === "manual_intervention") return <Wrench className="w-3.5 h-3.5 text-amber-300" />;
  return <TrendingUp className="w-3.5 h-3.5 text-yellow-300" />; // performance / improvement
};

// memoized cache (persists across renders)
const memoizedCache = new Map();
const getUsersNotified = (n: any) => {
  const key = n.message;
  if (memoizedCache.has(key)) return memoizedCache.get(key);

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
  memoizedCache.set(key, result);
  return result;
};

/* ---------- Component ---------- */

function AutonomousAgenticView({
  className = "",
  nodeUpdates = [],
  edgeUpdates = [],
  requestId = "background_monitoring",
  logs = [],
  notifications = [],
}: Props) {
  const liveNotifications = useMemo(() => notifications ?? [], [notifications]);

  const alarmNotifications = useMemo(() => {
    return liveNotifications.filter((n) => n.type === "incident");
  }, [liveNotifications]);

  const performanceNotifications = useMemo(() => {
    return liveNotifications.filter(
      (n) =>
        n.type === "performance" ||
        n.type === "performance_improvement" ||
        n.type === "PERF_NOTIFICATION"
    );
  }, [liveNotifications]);

  return (
    <motion.div
      className={`flex-1 flex flex-col gap-4 mx-auto min-h-[calc(100vh-180px)] ${className}`}
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.25 }}
    >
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
                <motion.div initial={{ opacity: 0, x: -24 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: 0.35 }}>
                  <CardTitle className="text-xl font-semibold text-cyan-300 drop-shadow-md">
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
                    boxShadow: "0 25px 50px -12px rgba(59, 130, 246, 0.25)",
                  }}
                >
                  <SimpleAgentDiagram
                    type="background"
                    nodeUpdates={nodeUpdates}
                    edgeUpdates={edgeUpdates}
                    // requestId={requestId}
                    // isBackgroundMode={true}
                  />
                </motion.div>
              </CardContent>
            </Card>
          </motion.div>

          {/* RIGHT: Live Notifications (40%) */}
          <motion.div
            className="w-full lg:basis-[45%] lg:flex-none"
            whileHover={{ scale: 1.004 }}
            transition={{ duration: 0.2 }}
          >
            <Card className="h-full bg-slate-800/40 backdrop-blur-xl border-blue-500/30 shadow-2xl shadow-blue-500/20">
              <CardHeader className="pb-2 px-4 pt-4">
                <motion.div initial={{ opacity: 0, x: 24 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: 0.35 }}>
                  <CardTitle className="text-xl font-semibold text-cyan-300 drop-shadow-md">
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
                        const isManual = n?.type === "manual_intervention";
                        const usersNotified = !isManual ? getUsersNotified(n) : null;

                        return (
                          <motion.div
                            key={`${n?.ts ?? idx}-${idx}`}
                            initial={{ opacity: 0, x: 14 }}
                            animate={{ opacity: 1, x: 0 }}
                            transition={{ duration: 0.25, delay: 0.03 * Math.min(idx, 10) }}
                          >
                            <Card
                              className={`${
                                isManual
                                  ? "bg-amber-500/10 border-amber-500/30"
                                  : n?.type === "incident"
                                  ? "bg-red-500/10 border-red-500/30"
                                  : n?.type === "resolution"
                                  ? "bg-emerald-500/10 border-emerald-500/30"
                                  : "bg-yellow-500/10 border-yellow-500/30"
                              } rounded-lg`}
                            >
                              <CardContent className="p-3">
                                <div className="flex items-start gap-3">
                                  {/* icon */}
                                  <div className="flex-shrink-0 mt-0.5">
                                    <TypeIcon t={n?.type} />
                                  </div>

                                  {/* content */}
                                  <div className="flex-1 min-w-0 space-y-2">
                                    {/* Primary: message */}
                                    <div className="text-[13px] text-blue-100/90 leading-5 break-words">
                                      {n?.message ?? "—"}
                                    </div>

                                    {/* ===== Manual-intervention special layout ===== */}
                                    {isManual ? (
                                      <>
                                        {/* Secondary: node id + site id */}
                                        <div className="flex flex-wrap items-center gap-2 text-[11px] text-blue-300/70">
                                          <Badge
                                            variant="outline"
                                            className="border-blue-400/30 text-blue-200 bg-slate-800/60"
                                          >
                                            {/* normalize node id (strip eNodeB_) */}
                                            {n?.node
                                              ? `eNodeB:${(n.node ?? "").replace("eNodeB_", "")}`
                                              : "node-?"}
                                          </Badge>
                                          <span className="inline-flex items-center gap-1">
                                            <MapPin className="w-3 h-3 opacity-70" />
                                            <span className="text-blue-200/80">Site:</span>
                                            <Badge
                                              variant="outline"
                                              className="border-blue-400/30 text-blue-200 bg-slate-800/60"
                                            >
                                              {n?.site_id ?? "—"}
                                            </Badge>
                                          </span>
                                        </div>

                                        {/* Tertiary: incident id + assigned group */}
                                        <div className="flex flex-wrap items-center gap-2 text-[10px] text-blue-300/70">
                                          <span className="inline-flex items-center gap-1">
                                            <IdCard className="w-3 h-3 opacity-70" />
                                            <span className="text-blue-200/80">Incident:</span>
                                            <Badge
                                              variant="outline"
                                              className="border-emerald-400/30 text-emerald-200 bg-emerald-500/10 text-[10px] px-2 py-0.5"
                                            >
                                              {n?.incident_id ?? "—"}
                                            </Badge>
                                          </span>
                                          <span className="inline-flex items-center gap-1">
                                            <Users className="w-3 h-3 opacity-70" />
                                            <span className="text-blue-200/80">Assigned Group:</span>
                                            <Badge
                                              variant="outline"
                                              className="border-indigo-400/30 text-indigo-200 bg-indigo-500/10 text-[10px] px-2 py-0.5"
                                            >
                                              {n?.assigned_group ?? "—"}
                                            </Badge>
                                          </span>
                                        </div>
                                      </>
                                    ) : (
                                      <>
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
                                              <span>Total: {usersNotified!.total.toLocaleString()}</span>
                                              <span className="text-green-200/80">
                                                VIP: {usersNotified!.VIP.toLocaleString()}
                                              </span>
                                              <span className="text-green-200/80">
                                                VVIP: {usersNotified!.VVIP.toLocaleString()}
                                              </span>
                                            </Badge>
                                          </div>
                                        </div>
                                      </>
                                    )}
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
            <OrchestratorLogs logs={logs} />
          </motion.div>
        </motion.div>

        {/* Right: Notifications Panel */}
        <motion.div whileHover={{ scale: 1.004 }} transition={{ duration: 0.2 }}>
          <Card className="bg-slate-800/40 backdrop-blur-xl border-blue-500/30 shadow-2xl shadow-blue-500/20">
            <CardHeader className="pb-2 px-4 pt-4">
              <motion.div initial={{ opacity: 0, x: 24 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: 0.35 }}>
                <CardTitle className="text-xl font-semibold text-cyan-300 drop-shadow-md">Live Alerts</CardTitle>
              </motion.div>
            </CardHeader>
            <CardContent className="px-4 pb-4">
              <Tabs defaultValue="performance" className="w-full ">
                <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.25 }}>
                  <TabsList className="grid w-full grid-cols-2 bg-slate-900/60 border-blue-400/40">
                    <TabsTrigger
                      value="performance"
                      className="data-[state=active]:bg-yellow-500/30 data-[state=active]:text-yellow-300 text-blue-200/80 hover:text-blue-100 text-xs"
                    >
                      <TrendingUp className="w-3 h-3 mr-1" />
                      Performance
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
                <motion.div
                  className="mt-2 h-[380px] rounded-lg border border-blue-400/40 bg-slate-900/60 shadow-inner shadow-blue-500/10 overflow-y-auto"
                  initial={{ opacity: 0, scale: 0.97 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ duration: 0.3 }}
                >
                  <TabsContent value="alarms" className="h-full p-3 m-0">
                    <AlarmNotifications notifications={alarmNotifications} />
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