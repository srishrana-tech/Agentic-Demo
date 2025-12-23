import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import { Activity, Cpu, AlertTriangle, Network } from "lucide-react";
import { motion } from "framer-motion";

export interface Agent {
  id: string;
  name: string;
  type: string;
  status: "active" | "processing" | "idle" | "error";
  description: string;
  lastActivity: string;
  metrics: {
    requests: number;
    success: number;
    errors: number;
  };
}

interface AgentCardProps {
  agent: Agent;
  isSelected: boolean;
  onSelect: (agent: Agent) => void;
}

const statusConfig = {
  active: {
    color: "text-agent-active",
    bgColor: "bg-agent-active/20",
    borderColor: "border-agent-active",
    icon: Activity,
    label: "Active"
  },
  processing: {
    color: "text-agent-processing",
    bgColor: "bg-agent-processing/20",
    borderColor: "border-agent-processing",
    icon: Cpu,
    label: "Processing"
  },
  idle: {
    color: "text-agent-idle",
    bgColor: "bg-agent-idle/20",
    borderColor: "border-agent-idle",
    icon: Network,
    label: "Idle"
  },
  error: {
    color: "text-agent-error",
    bgColor: "bg-agent-error/20",
    borderColor: "border-agent-error",
    icon: AlertTriangle,
    label: "Error"
  }
};

export function AgentCard({ agent, isSelected, onSelect }: AgentCardProps) {
  const config = statusConfig[agent.status];
  const StatusIcon = config.icon;

  return (
    <motion.div
      layout
      initial={{ opacity: 0, y: 20, scale: 0.9 }}
      animate={{ 
        opacity: 1, 
        y: 0, 
        scale: 1,
        transition: {
          type: "spring",
          stiffness: 300,
          damping: 30
        }
      }}
      whileHover={{ 
        scale: 1.02,
        y: -2,
        transition: { duration: 0.2, ease: "easeOut" }
      }}
      whileTap={{ 
        scale: 0.98,
        transition: { duration: 0.1 }
      }}
    >
      <Card
        className={cn(
          "p-4 cursor-pointer transition-all duration-200 border-2",
          "bg-gradient-secondary shadow-card hover:shadow-lg",
          config.borderColor,
          isSelected && "border-primary shadow-glow bg-gradient-primary/10",
          agent.status === "processing" && "animate-pulse"
        )}
        onClick={() => onSelect(agent)}
      >
        <motion.div 
          className="flex items-start justify-between mb-3"
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.1, duration: 0.3 }}
        >
          <div className="flex items-center gap-2">
            <motion.div
              animate={{
                rotate: agent.status === "processing" ? 360 : 0,
                scale: agent.status === "active" ? [1, 1.2, 1] : 1
              }}
              transition={{
                rotate: { 
                  duration: 2, 
                  repeat: agent.status === "processing" ? Infinity : 0,
                  ease: "linear"
                },
                scale: {
                  duration: 1.5,
                  repeat: agent.status === "active" ? Infinity : 0,
                  ease: "easeInOut"
                }
              }}
            >
              <StatusIcon className={cn("h-4 w-4", config.color)} />
            </motion.div>
            <motion.h3 
              className="font-semibold text-sm"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.2 }}
            >
              {agent.name}
            </motion.h3>
          </div>
          <motion.div
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: 0.15, duration: 0.2 }}
          >
            <Badge 
              variant="secondary" 
              className={cn("text-xs", config.bgColor, config.color)}
            >
              {config.label}
            </Badge>
          </motion.div>
        </motion.div>
        
        <motion.p 
          className="text-xs text-muted-foreground mb-3 line-clamp-2"
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.25, duration: 0.3 }}
        >
          {agent.description}
        </motion.p>
        
        <motion.div 
          className="grid grid-cols-3 gap-2 text-xs"
          initial={{ opacity: 0, y: 15 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3, duration: 0.3 }}
        >
          <motion.div 
            className="text-center"
            whileHover={{ scale: 1.05 }}
            transition={{ duration: 0.2 }}
          >
            <motion.div 
              className="font-medium text-foreground"
              animate={{ 
                color: agent.metrics.requests > 10 ? "#3b82f6" : "inherit" 
              }}
            >
              {agent.metrics.requests}
            </motion.div>
            <div className="text-muted-foreground">Requests</div>
          </motion.div>
          <motion.div 
            className="text-center"
            whileHover={{ scale: 1.05 }}
            transition={{ duration: 0.2 }}
          >
            <motion.div 
              className="font-medium text-success"
              animate={{ 
                scale: agent.metrics.success > agent.metrics.errors ? [1, 1.1, 1] : 1 
              }}
              transition={{ duration: 0.5 }}
            >
              {agent.metrics.success}
            </motion.div>
            <div className="text-muted-foreground">Success</div>
          </motion.div>
          <motion.div 
            className="text-center"
            whileHover={{ scale: 1.05 }}
            transition={{ duration: 0.2 }}
          >
            <motion.div 
              className="font-medium text-destructive"
              animate={{ 
                scale: agent.metrics.errors > 0 ? [1, 1.15, 1] : 1,
                color: agent.metrics.errors > 5 ? "#ef4444" : "inherit"
              }}
              transition={{ duration: 0.6, repeat: agent.metrics.errors > 5 ? Infinity : 0 }}
            >
              {agent.metrics.errors}
            </motion.div>
            <div className="text-muted-foreground">Errors</div>
          </motion.div>
        </motion.div>
        
        <motion.div 
          className="mt-3 pt-3 border-t border-border"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.4, duration: 0.3 }}
        >
          <div className="text-xs text-muted-foreground">
            Last activity: {agent.lastActivity}
          </div>
        </motion.div>
      </Card>
    </motion.div>
  );
}