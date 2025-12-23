import React, { useMemo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Wrench, MapPin, IdCard, Users } from "lucide-react";

type ManualInterventionNotification = {
  type: "manual_intervention";
  status?: "manual";
  priority?: number;
  node: string;            // e.g., "eNodeB_452"
  site_id?: string;        // can be empty
  incident_id: string;
  assigned_group: string;
  message: string;
  ts?: string;
};

type Props = {
  notifications: ManualInterventionNotification[];
};

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.1, delayChildren: 0.1 },
  },
};

const itemVariants = {
  hidden: { opacity: 0, y: 20, scale: 0.95 },
  visible: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: { type: "spring" as const, stiffness: 300, damping: 30 },
  },
};

const formatTimestamp = (ts?: string): string => {
  try {
    return ts ? new Date(ts).toLocaleTimeString() : "";
  } catch {
    return ts ?? "";
  }
};

const normalizeNodeId = (node?: string): string => {
  // follow the same convention used in Alarm notifications
  // (strip the 'eNodeB_' prefix to show just the numeric id)
  return (node ?? "").replace("eNodeB_", "");
};

function ManualInterventionNotifications({ notifications }: Props) {
  const list = useMemo(() => notifications ?? [], [notifications]);

  if (!list.length) {
    return (
      <motion.div
        className="flex items-center justify-center h-full text-blue-300/60 text-sm"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.2 }}
      >
        <div className="text-center">
          <Wrench className="w-8 h-8 mx-auto mb-2 opacity-50" />
          <p>No manual interventions</p>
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
        {list.map((n, idx) => (
          <motion.div
            key={`${n.incident_id}-${idx}`}
            variants={itemVariants}
            className="relative"
            whileHover={{
              background:
                "linear-gradient(135deg, rgba(245, 158, 11, 0.09) 0%, rgba(59, 130, 246, 0.09) 100%)",
            }}
            transition={{ duration: 0.3 }}
          >
            <Card className="p-3 bg-slate-800/60 border border-amber-500/30 hover:border-amber-400/50 transition-all duration-300 relative overflow-hidden group">
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: 0.1 }}
                className="space-y-3"
              >
                {/* Header */}
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Wrench className="w-4 h-4 text-amber-300" />
                    <h3 className="text-sm font-medium text-amber-200">
                      Manual Intervention
                    </h3>
                  </div>
                  <Badge
                    variant="outline"
                    className="text-[10px] bg-amber-500/20 text-amber-200 border-amber-500/30"
                  >
                    {String(n.status ?? "MANUAL").toUpperCase()}
                  </Badge>
                </div>

                {/* Primary: message */}
                <div className="text-[13px] text-blue-100/90 leading-5 break-words">
                  {n.message ?? "—"}
                </div>

                {/* Secondary: node id + site id */}
                <div className="flex items-center gap-4 text-[11px] text-blue-300/80 flex-wrap">
                  <div className="flex items-center gap-1">
                    <Users className="w-3 h-3 text-cyan-300" />
                    <span className="text-blue-200 font-medium">eNodeB:</span>
                    <Badge
                      variant="outline"
                      className="text-xs bg-blue-500/20 text-blue-300 border-blue-500/30"
                    >
                      {normalizeNodeId(n.node) || "—"}
                    </Badge>
                  </div>
                  <div className="flex items-center gap-1">
                    <MapPin className="w-3 h-3 text-cyan-300" />
                    <span className="text-blue-200 font-medium">Site ID:</span>
                    <Badge
                      variant="outline"
                      className="text-xs bg-blue-500/20 text-blue-300 border-blue-500/30"
                    >
                      {n.site_id || "—"}
                    </Badge>
                  </div>
                </div>

                {/* Tertiary: incident id + assigned group */}
                <div className="flex items-center gap-3 text-[10px] text-blue-300/80 flex-wrap">
                  <div className="inline-flex items-center gap-1">
                    <IdCard className="w-3 h-3 opacity-70" />
                    <span className="text-blue-200/90">Incident:</span>
                    <Badge
                      variant="outline"
                      className="text-[10px] border-emerald-400/30 text-emerald-200 bg-emerald-500/10 px-2 py-0.5"
                    >
                      {n.incident_id || "—"}
                    </Badge>
                  </div>
                  <div className="inline-flex items-center gap-1">
                    <span className="text-blue-200/90">Assigned Group:</span>
                    <Badge
                      variant="outline"
                      className="text-[10px] border-indigo-400/30 text-indigo-200 bg-indigo-500/10 px-2 py-0.5"
                    >
                      {n.assigned_group || "—"}
                    </Badge>
                  </div>
                </div>

                {/* Timestamp (optional) */}
                {n.ts && (
                  <div className="text-xs text-amber-200/60 text-right">
                    {formatTimestamp(n.ts)}
                  </div>
                )}
              </motion.div>
            </Card>
          </motion.div>
        ))}
      </AnimatePresence>
    </motion.div>
  );
}

export default React.memo(ManualInterventionNotifications);