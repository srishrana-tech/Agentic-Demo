import { useState } from "react";
import { motion } from "framer-motion";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export type SidebarItem = {
  id: string;
  name: string;
  icon: React.ReactNode;
};

type Props = {
  items: SidebarItem[];
  selectedItem: string;
  onSelectItem: (id: string) => void;
  title?: string;
};

const DashboardSidebar: React.FC<Props> = ({
  items,
  selectedItem,
  onSelectItem,
  title = "Dashboard",
}) => {
  const [isCollapsed, setIsCollapsed] = useState(false);

  return (
    <motion.aside
      initial={{ width: 256 }}
      animate={{ width: isCollapsed ? 80 : 256 }}
      transition={{ duration: 0.3, ease: "easeInOut" }}
      className="relative h-screen bg-gradient-to-b from-slate-900 via-slate-800 to-slate-900 border-r border-slate-700/50 flex flex-col shadow-xl"
    >
      {/* Header with Logo and Toggle */}
      <div className="p-4 border-b border-slate-700/50 flex items-center justify-between">
        <motion.div
          animate={{ opacity: isCollapsed ? 0 : 1, width: isCollapsed ? 0 : "auto" }}
          transition={{ duration: 0.2 }}
          className="overflow-hidden"
        >
          <h1 className="text-lg font-bold bg-gradient-to-r from-blue-400 to-cyan-400 bg-clip-text text-transparent whitespace-nowrap">
            {title}
          </h1>
        </motion.div>
        <Button
          variant="ghost"
          size="icon"
          onClick={() => setIsCollapsed(!isCollapsed)}
          className="h-8 w-8 text-slate-400 hover:text-slate-200 hover:bg-slate-700/50 transition-all"
          aria-label={isCollapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {isCollapsed ? (
            <ChevronRight className="h-4 w-4" />
          ) : (
            <ChevronLeft className="h-4 w-4" />
          )}
        </Button>
      </div>

      {/* Navigation Items */}
      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-2">
        {items.map((item) => (
          <motion.button
            key={item.id}
            onClick={() => onSelectItem(item.id)}
            whileHover={{ x: 4 }}
            className={cn(
              "w-full flex items-center gap-3 px-3 py-3 rounded-lg transition-all duration-200",
              "relative overflow-hidden group",
              selectedItem === item.id
                ? "bg-gradient-to-r bg-blue-800/50 text-white shadow-lg shadow-blue-500/20"
                : "text-slate-300 hover:text-slate-100 hover:bg-slate-700/50"
            )}
          >
            {/* Animated background for active state */}
            {selectedItem === item.id && (
              <motion.div
                layoutId="active-nav-bg"
                className="absolute inset-0 bg-gradient-to-r bg-blue-800/80 rounded-lg -z-10"
                transition={{ duration: 0.3 }}
              />
            )}

            {/* Icon */}
            <div className="flex-shrink-0">{item.icon}</div>

            {/* Label */}
            <motion.span
              animate={{
                opacity: isCollapsed ? 0 : 1,
                width: isCollapsed ? 0 : "auto",
              }}
              transition={{ duration: 0.2 }}
              className="text-sm font-medium whitespace-nowrap overflow-hidden"
            >
              {item.name}
            </motion.span>

            {/* Animated right accent for active state */}
            {selectedItem === item.id && !isCollapsed && (
              <motion.div
                layoutId="active-nav-accent"
                className="absolute right-0 top-1/2 w-1 h-6 bg-white rounded-l-full -translate-y-1/2"
                transition={{ duration: 0.3 }}
              />
            )}
          </motion.button>
        ))}
      </nav>

      {/* Footer spacer */}
      <div className="px-3 py-4 border-t border-slate-700/50">
        <motion.div
          animate={{ opacity: isCollapsed ? 0 : 1 }}
          transition={{ duration: 0.2 }}
          className="text-xs text-slate-500 text-center"
        >
          {!isCollapsed && "v1.0"}
        </motion.div>
      </div>
    </motion.aside>
  );
};

export default DashboardSidebar;
