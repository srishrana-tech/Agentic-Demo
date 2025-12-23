import React, { useCallback, useMemo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { AlertTriangle, Users, MapPin } from "lucide-react";
 
type AlarmNotification = {
  type: "incident";
  node: string;
  regions: string[];
  severity: string;
  alarm_type: string;
  blast_radius: {
    score: number;
    high_risk: number;
    total?: number;
    tier_counts:{
      Regular:number;
      VIP:number;
      VVIP:number;
    }
  };
  correlation_id: string;
  message: string;
  ts: string;
};
 
type Props = {
  notifications: AlarmNotification[];
};
 
const getSeverityColor = (severity: string): string => {
  switch (severity.toLowerCase()) {
    case 'critical': return 'bg-red-500/20 text-red-300 border-red-500/30';
    case 'high': return 'bg-orange-500/20 text-orange-300 border-orange-500/30';
    case 'medium': return 'bg-yellow-500/20 text-yellow-300 border-yellow-500/30';
    case 'low': return 'bg-green-500/20 text-green-300 border-green-500/30';
    default: return 'bg-blue-500/20 text-blue-300 border-blue-500/30';
  }
};
 
const formatTimestamp = (ts: string): string => {
  try {
    return new Date(ts).toLocaleTimeString();
  } catch {
    return ts;
  }
};
 
function AlarmNotifications({ notifications }: Props) {
  const containerVariants = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: {
        staggerChildren: 0.1,
        delayChildren: 0.1
      }
    }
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
        damping: 30
      }
    }
  };
 
  const memoizedNotifications = useMemo(() => {
    return notifications.map((alarm, index) => {
      // Memoize the rendered JSX for each notification
      return (
        <motion.div
          key={`${alarm.correlation_id}-${index}`}
          variants={itemVariants}
          className="relative"
          whileHover={{
            background: "linear-gradient(135deg, rgba(239, 68, 68, 0.1) 0%, rgba(59, 130, 246, 0.1) 100%)"
          }}
          transition={{ duration: 0.3 }}
        >
          <Card className="p-3 bg-slate-800/60 border border-red-500/30 hover:border-red-400/50 transition-all duration-300 relative overflow-hidden group">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.1 }}
              className="space-y-3"
            >
              {/* Header: Alarm Type + Severity */}
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4 text-red-400" />
                  <h3 className="text-sm font-medium text-red-300">
                    {alarm.alarm_type.replace(/_/g, ' ')}
                  </h3>
                </div>
                <Badge
                  variant="outline"
                  className={`text-xs ${getSeverityColor(alarm.severity)}`}
                >
                  {alarm.severity.toUpperCase()}
                </Badge>
              </div>
 
              {/* Node and Regions in single line */}
              <div className="flex items-center gap-4 text-xs flex-wrap">
                <div className="flex items-center gap-1">
                  <MapPin className="w-3 h-3 text-cyan-400" />
                  <span className="text-blue-200 font-medium">eNodeB:</span>
                  <span className="text-blue-100">{alarm.node.replace('eNodeB_', '')}</span>
                </div>
               
                <div className="flex items-center gap-1">
                  <span className="text-blue-200 font-medium">Regions:</span>
                  <div className="flex gap-1">
                    {alarm.regions.map((region, idx) => (
                      <Badge
                        key={idx}
                        variant="outline"
                        className="text-xs bg-blue-500/20 text-blue-300 border-blue-500/30"
                      >
                        {region}
                      </Badge>
                    ))}
                  </div>
                </div>
              </div>
 
              {/* Blast Radius */}
              <div className="bg-slate-900/60 rounded p-3 border-red-500/20 border">
                <div className="flex items-center gap-2 mb-2">
                  <Users className="w-3 h-3 text-red-400" />
                  <span className="text-xs text-red-300 font-medium">Customers Under Impact: </span>
                </div>
               
                <div className="grid grid-cols-3 gap-2 text-xs">
                  <div className="bg-slate-800/60 rounded p-2">
                    <div className="text-blue-200/80">Total</div>
                    <div className="text-blue-100 font-semibold">
                      {alarm.blast_radius.total || 'N/A'}
                    </div>
                  </div>
                 
                  <div className="bg-slate-800/60 rounded p-2">
                    <div className="text-red-200/80">VIP</div>
                    <div className="text-red-100 font-semibold">
                      {alarm.blast_radius.tier_counts?.VIP || 'N/A'}
                    </div>
                  </div>
                 
                  {alarm.blast_radius.tier_counts?.VVIP !== undefined && (
                    <div className="bg-slate-800/60 rounded p-2">
                      <div className="text-blue-200/80">VVIP</div>
                      <div className="text-blue-100 font-semibold">
                        {alarm.blast_radius.tier_counts?.VVIP || 'N/A'}
                      </div>
                    </div>
                  )}
                </div>
              </div>
 
              {/* Timestamp */}
              <div className="text-xs text-red-300/60 text-right">
                {formatTimestamp(alarm.ts)}
              </div>
            </motion.div>
          </Card>
        </motion.div>
      );
    });
  }, [notifications]);
 
  if (notifications.length === 0) {
    return (
      <motion.div
        className="flex items-center justify-center h-full text-blue-300/60 text-sm"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.2 }}
      >
        <div className="text-center">
          <AlertTriangle className="w-8 h-8 mx-auto mb-2 opacity-50" />
          <p>No active alarms</p>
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
        {memoizedNotifications}
      </AnimatePresence>
    </motion.div>
  );
}
 
export default React.memo(AlarmNotifications);