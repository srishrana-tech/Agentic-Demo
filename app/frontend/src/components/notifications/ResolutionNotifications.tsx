import React from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { CheckCircle, MapPin, Clock } from "lucide-react";

type ResolutionNotification = {
  type: "resolution";
  node: string;
  regions: string[];
  alarm_type: string;
  correlation_id: string;
  message: string;
  ts: string;
};

type Props = {
  notifications: ResolutionNotification[];
};

const formatTimestamp = (ts: string) => {
  try {
    return new Date(ts).toLocaleTimeString();
  } catch {
    return ts;
  }
};

export default function ResolutionNotifications({ notifications }: Props) {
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

  if (notifications.length === 0) {
    return (
      <motion.div 
        className="flex items-center justify-center h-full text-blue-300/60 text-sm"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.2 }}
      >
        <div className="text-center">
          <CheckCircle className="w-8 h-8 mx-auto mb-2 opacity-50" />
          <p>No resolutions yet</p>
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
        {notifications.map((resolution, index) => (
          <motion.div
            key={`${resolution.correlation_id}-${index}`}
            variants={itemVariants}
            className="relative"
            whileHover={{
              background: "linear-gradient(135deg, rgba(34, 197, 94, 0.1) 0%, rgba(59, 130, 246, 0.1) 100%)"
            }}
            transition={{ duration: 0.3 }}
          >
            <Card className="p-3 bg-slate-800/60 border border-green-500/30 hover:bg-slate-700/60 hover:border-green-400/40 transition-all duration-200">
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: 0.1 }}
                className="space-y-3"
              >
                {/* Header: Alarm Type + Resolved */}
                <div className="flex items-center gap-2">
                  <CheckCircle className="w-4 h-4 text-green-400" />
                  <h3 className="text-sm font-medium text-green-300">
                    Resolved: {resolution.alarm_type=='performance' ? 'Low Performance' : resolution.alarm_type=='Temperature High' ? 'High Temperature' : resolution.alarm_type.replace(/_/g, ' ')}
                  </h3>
                </div>

                {/* Node and Regions in single line */}
                <div className="flex items-center gap-4 text-xs flex-wrap">
                  <div className="flex items-center gap-1">
                    <MapPin className="w-3 h-3 text-cyan-400" />
                    <span className="text-blue-200 font-medium">eNodeB:</span>
                    <span className="text-blue-100">{resolution.node.replace('eNodeB_', '')}</span>
                  </div>
                  
                  <div className="flex items-center gap-1">
                    <span className="text-blue-200 font-medium">Regions:</span>
                    <div className="flex gap-1">
                      {resolution.regions.map((region, idx) => (
                        <Badge 
                          key={idx}
                          variant="outline" 
                          className="text-xs bg-green-500/20 text-green-300 border-green-500/30"
                        >
                          {region}
                        </Badge>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Timestamp */}
                <div className="flex items-center justify-end gap-1 text-xs text-green-300/60">
                  <Clock className="w-3 h-3" />
                  {formatTimestamp(resolution.ts)}
                </div>
              </motion.div>
            </Card>
          </motion.div>
        ))}
      </AnimatePresence>
    </motion.div>
  );
} 