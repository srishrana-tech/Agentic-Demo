// src/components/notifications/PerformanceNotifications.tsx
import React from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { TrendingUp, TrendingDown, MapPin, Users, AlertCircle, Building } from "lucide-react";

/* ----------------------------- Types & Helpers ----------------------------- */

type PerformanceNotification = {
  // Supported types (your existing + simulator)
  type: "performance" | "performance_improvement" | "PERF_NOTIFICATION";
  node: string;
  site_id?: string;
  site?: string;
  regions?: string[];                // <-- make optional (simulator may not send)
  severity?: string;
  current_health?: string;           // simulator field
  change?: "HEALTHY" | "IMPROVEMENT" | "DEGRADATION" | string;
  metrics?: any;                     // legacy field
  kpis?: Record<string, number>;     // simulator field (object)
  violations?: Record<string, { dir: string; value: number; threshold: number }>; // simulator field (object)
  affected_customers?: number;
  reasons?: string[];
  message?: string;
  ts?: string;                       // legacy timestamp
  timestamp?: string;                // simulator timestamp
};

type Props = {
  notifications: PerformanceNotification[];
};

const getSeverityColor = (severity: string, isImprovement: boolean = false) => {
  if (isImprovement) {
    // For improvements, always use green regardless of severity level
    return "text-green-300 bg-green-500/20 border-green-500/30";
  }
  // For degradations, use red/orange colors to indicate problems
  switch (severity?.toLowerCase()) {
    case "critical":
    case "degraded":
    case "high":
      return "text-red-300 bg-red-500/20 border-red-500/30";
    case "medium":
      return "text-orange-300 bg-orange-500/20 border-orange-500/30";
    case "low":
      return "text-yellow-300 bg-yellow-500/20 border-yellow-500/30";
    case "healthy":
      return "text-green-300 bg-green-500/20 border-green-500/30";
    default:
      return "text-orange-300 bg-orange-500/20 border-orange-500/30";
  }
};

const getSeverityIcon = (severity: string, change?: string) => {
  if (change === "IMPROVEMENT" || change === "HEALTHY") {
    return <TrendingUp className="w-4 h-4 text-green-400" />;
  }
  if (change === "DEGRADATION" || severity?.toLowerCase() === "degraded") {
    return <TrendingDown className="w-4 h-4 text-red-400" />;
  }
  return <AlertCircle className="w-4 h-4 text-yellow-400" />;
};

const formatTimestamp = (ts?: string, timestamp?: string) => {
  const timeStr = ts ?? timestamp;
  if (!timeStr) return "N/A";
  try {
    return new Date(timeStr).toLocaleTimeString();
  } catch {
    return timeStr;
  }
};

const formatSeverity = (severity?: string, currentHealth?: string) => {
  const sev = severity ?? currentHealth ?? "unknown";
  return sev.charAt(0).toUpperCase() + sev.slice(1).toLowerCase();
};

// Normalizers for optional simulator shapes
function normalizeKpis(input: any): { kpi: string; value: number }[] {
  if (!input) return [];
  if (Array.isArray(input)) return input as any[];
  if (typeof input === "object") {
    return Object.entries(input).map(([kpi, value]) => ({ kpi, value: Number(value) }));
  }
  return [];
}

function normalizeViolations(input: any): { kpi: string; dir: string; value: number; threshold: number }[] {
  if (!input) return [];
  if (Array.isArray(input)) return input as any[];
  if (typeof input === "object") {
    return Object.entries(input).map(([kpi, v]: [string, any]) => ({
      kpi,
      dir: String(v?.dir ?? ""),
      value: Number(v?.value ?? NaN),
      threshold: Number(v?.threshold ?? NaN),
    }));
  }
  return [];
}

/* -------------------------------- Component -------------------------------- */

export default function PerformanceNotifications({ notifications }: Props) {
  const containerVariants = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: {
        staggerChildren: 0.1,
        delayChildren: 0.1,
      },
    },
  };

  const itemVariants = {
    hidden: { opacity: 0, y: 20, scale: 0.95 },
    visible: {
      opacity: 1,
      y: 0,
      scale: 1,
      transition: {
        type: "spring" as const,
        stiffness: 300,
        damping: 30,
      },
    },
  };

  // ✅ Defensive normalization: never call .map on undefined
  const items: PerformanceNotification[] = Array.isArray(notifications) ? notifications : [];

  if (items.length === 0) {
    return (
      <motion.div
        className="flex items-center justify-center h-full text-blue-300/60 text-sm"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.2 }}
      >
        <div className="text-center">
          <TrendingUp className="w-8 h-8 mx-auto mb-2 opacity-50" />
          <p>No performance updates</p>
        </div>
      </motion.div>
    );
  }

  return (
    <motion.div
      className="h-full overflow-auto p-1 space-y-2"
      variants={containerVariants}
      initial="hidden"
      animate="visible"
    >
      <AnimatePresence>
        {items.map((perf, index) => {
          const isImprovement =
            perf.type === "performance_improvement" ||
            perf.change === "IMPROVEMENT" ||
            perf.change === "HEALTHY";

          const severity = formatSeverity(perf.severity, perf.current_health);
          const siteInfo = perf.site_id ?? perf.site;

          // Optional simulator sections
          const kpiRows = normalizeKpis(perf.metrics ?? perf.kpis);
          const violationRows = normalizeViolations(perf.violations);

          return (
            <motion.div
              key={`${perf.node ?? "node"}-${index}`}
              variants={itemVariants}
              className="relative"
              whileHover={{
                background: isImprovement
                  ? "linear-gradient(135deg, rgba(34, 197, 94, 0.1) 0%, rgba(59, 130, 246, 0.1) 100%)"
                  : "linear-gradient(135deg, rgba(239, 68, 68, 0.1) 0%, rgba(59, 130, 246, 0.1) 100%)",
              }}
              transition={{ duration: 0.3 }}
            >
              <Card
                className={`p-3 bg-slate-800/60 border transition-all duration-200 hover:bg-slate-700/60 ${
                  isImprovement
                    ? "border-green-500/30 hover:border-green-400/40"
                    : "border-red-500/30 hover:border-red-400/40"
                }`}
              >
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: 0.1 }}
                  className="space-y-3"
                >
                  {/* Header: Performance Type */}
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      {getSeverityIcon(severity, perf.change)}
                      <h3
                        className={`text-sm font-medium ${
                          isImprovement ? "text-green-300" : "text-red-300"
                        }`}
                      >
                        {isImprovement ? "Performance Improvement" : "Performance Degradation"}
                      </h3>
                    </div>
                    <Badge variant="outline" className={`text-xs ${getSeverityColor(severity, isImprovement)}`}>
                      {severity}
                    </Badge>
                  </div>

                  {/* Node, Site and Regions in single line */}
                  <div className="flex items-center gap-4 text-xs flex-wrap">
                    <div className="flex items-center gap-1">
                      <MapPin className="w-3 h-3 text-cyan-400" />
                      <span className="text-blue-200 font-medium">eNodeB:</span>
                      <span className="text-blue-100">
                        {(perf.node ?? "").replace("eNodeB_", "") || "-"}
                      </span>
                    </div>

                    {siteInfo && (
                      <div className="flex items-center gap-1">
                        <Building className="w-3 h-3 text-cyan-400" />
                        <span className="text-blue-200 font-medium">Site:</span>
                        <span className="text-blue-100">{String(siteInfo).replace("Site_", "")}</span>
                      </div>
                    )}

                    {/* ✅ Guarded Regions (only render if array exists) */}
                    {Array.isArray(perf.regions) && perf.regions.length > 0 && (
                      <div className="flex items-center gap-1">
                        <span className="text-blue-200 font-medium">Regions:</span>
                        <div className="flex gap-1">
                          {perf.regions.map((region, idx) => (
                            <Badge
                              key={idx}
                              variant="outline"
                              className={`text-xs ${
                                isImprovement
                                  ? "bg-green-500/20 text-green-300 border-green-500/30"
                                  : "bg-red-500/20 text-red-300 border-red-500/30"
                              }`}
                            >
                              {region}
                            </Badge>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>

                  {/* Optional KPI badges (from simulator) */}
                  {kpiRows.length > 0 && (
                    <div className="flex flex-wrap gap-1">
                      {kpiRows.map(({ kpi, value }) => (
                        <Badge
                          key={kpi}
                          variant="outline"
                          className="text-xs bg-slate-700/40 text-blue-300 border-slate-600/40"
                        >
                          <span className="font-medium">{kpi.replace(/_/g, " ")}:</span>&nbsp;
                          <span className="tabular-nums">{Number.isFinite(value) ? value.toFixed(2) : "-"}</span>
                        </Badge>
                      ))}
                    </div>
                  )}

                  {/* Affected Customers */}
                  {perf.affected_customers !== undefined && (
                    <div className="flex items-center gap-2">
                      <Users className="w-3 h-3 text-purple-400" />
                      <span className="text-xs text-blue-200 font-medium">Affected Customers:</span>
                      <Badge
                        variant="outline"
                        className="text-xs bg-purple-500/20 text-purple-300 border-purple-500/30"
                      >
                        {Number(perf.affected_customers).toLocaleString()}
                      </Badge>
                    </div>
                  )}

                  {/* Reasons (legacy) */}
                  {perf.reasons && perf.reasons.length > 0 && (
                    <div className="space-y-1">
                      <span className="text-xs text-blue-200 font-medium">Reasons:</span>
                      <div className="flex flex-wrap gap-1">
                        {perf.reasons.map((reason, idx) => (
                          <Badge
                            key={idx}
                            variant="outline"
                            className="text-xs bg-slate-700/60 text-blue-300 border-slate-600/40"
                          >
                            {reason}
                          </Badge>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Violations (from simulator) */}
                  {violationRows.length > 0 && (
                    <div className="space-y-1">
                      <span className="text-xs text-blue-200 font-medium">KPI Violations:</span>
                      <div className="flex flex-wrap gap-1">
                        {violationRows.map(({ kpi, dir, value, threshold }) => (
                          <Badge
                            key={kpi}
                            variant="outline"
                            className={`text-xs ${
                              dir === "HIGH"
                                ? "bg-red-500/20 text-red-300 border-red-500/30"
                                : "bg-yellow-500/20 text-yellow-300 border-yellow-500/30"
                            }`}
                          >
                            <span className="font-medium">{kpi.replace(/_/g, " ")}:</span>&nbsp;
                            <span className="tabular-nums">{Number.isFinite(value) ? value.toFixed(2) : "-"}</span>
                            &nbsp;/&nbsp;
                            <span className="tabular-nums">{Number.isFinite(threshold) ? threshold : "-"}</span>
                            &nbsp;({dir})
                          </Badge>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Timestamp */}
                  <div className="text-xs text-blue-300/60 text-right">
                    {formatTimestamp(perf.ts, perf.timestamp)}
                  </div>
                </motion.div>
              </Card>
            </motion.div>
          );
        })}
      </AnimatePresence>
    </motion.div>
  );
}