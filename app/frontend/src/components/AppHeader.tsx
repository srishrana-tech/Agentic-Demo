import React from "react";
import { motion } from "framer-motion";
import { Card } from "@/components/ui/card";
import {Badge} from "@/components/ui/badge";
import { LogOut, Wrench, Bell, Network, LayoutDashboard } from "lucide-react";
import { Button } from "./ui/button";
import { Avatar, AvatarFallback } from "./ui/avatar";
import { Wifi } from "lucide-react";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { useNavigate } from "react-router-dom";

type User = {
  username: string;
  signedInAt: number;
  isAdmin:boolean;
};
 
type Props = {
  className?: string;
  user: User | null;
  onSignOut: () => void;
};
 
export default function AppHeader({ className = "", user, onSignOut }: Props) {
  const navigate = useNavigate();
  const isOnDashboard = location.pathname === "/dashboard";

  
  // Animation variants for the new nav buttons
  const navContainerVariants = {
    hidden: {},
    visible: {
      transition: {
        staggerChildren: 0.15,
        delayChildren: 1.0, // Delay to start after title animation
      },
    },
  };
 
  const navItemVariants = {
    hidden: { y: -20, opacity: 0 },
    visible: {
      y: 0,
      opacity: 1,
      transition: { duration: 0.4 },
    },
  };
 
  return (
    <motion.header
      className={`relative ${className} !mt-0`}
      initial={{ opacity: 0, y: -50 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.6, ease: "easeOut" }}
    >
      <Card className="relative overflow-hidden bg-gradient-to-r from-slate-900/40 via-blue-900/30 to-slate-900/40 backdrop-blur-xl border-blue-500/30 shadow-2xl shadow-blue-500/20 rounded-none border-x-0 border-t-0">
        {/* Animated background glow */}
        <motion.div
          className="absolute inset-0 bg-gradient-to-r from-blue-600/10 via-cyan-500/10 to-blue-600/10"
          animate={{
            opacity: [0, 0.6, 0.8, 0.6, 0],
            scale: [0.9, 1.05, 1.18, 1.05, 0.9],
          }}
          transition={{
            duration: 3,
            repeat: Infinity,
            ease: "easeInOut",
          }}
        />
 
        {/* Content */}
        <div className="relative px-2 sm:px-3 lg:px-4 py-2">
          <div className="w-full flex justify-between items-center">
            {/* Left cluster: logo + title */}
            <a href="/" className="flex items-center gap-1.5 hover:opacity-80 transition-opacity">
              <motion.img
                src="/CTSH.svg"
                alt="Cognizant logo"
                className="h-8 w-auto select-none pointer-events-none"
                initial={{ opacity: 0, y: -8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.6, delay: 0.6, ease: "easeOut" }}
              />
              <motion.h1
                className="text-xl sm:text-2xl font-bold bg-gradient-to-r from-blue-400 via-blue-300 to-blue-500 bg-clip-text text-transparent drop-shadow-2xl"
                initial={{ opacity: 0, y: -20, filter: "blur(8px)" }}
                animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
                transition={{ duration: 0.8, ease: [0.25, 0.46, 0.45, 0.94] }}
                style={{
                  filter: "drop-shadow(0 0 10px rgba(59, 130, 246, 0.3))",
                }}
              >
                <span className="flex items-center gap-0">
                  Multi-System Agentic Network
                </span>
              </motion.h1>
            </a>
 
            {/* Center cluster: Nav Buttons */}
            {user &&
              <motion.div
              className="hidden lg:flex items-center gap-2"
              initial="hidden"
              animate="visible"
              variants={navContainerVariants}
            >
              <motion.a
                href="https://cognizantdemo8.service-now.com/"
                target="_blank"
                rel="noopener noreferrer"
                variants={navItemVariants}
                whileHover={{ y: -2 }}
              >
                <Button
                  variant="ghost"
                  className="text-slate-300 hover:bg-sky-500/20 hover:text-sky-200"
                >
                  <Wrench className="h-4 w-4 " />
                  FixIT
                </Button>
              </motion.a>
              <motion.a
                href="https://accounts.google.com/AccountChooser?service=mail&continue=https://mail.google.com/mail/"
                target="_blank"
                rel="noopener noreferrer"
                variants={navItemVariants}
                whileHover={{ y: -2 }}
              >
                <Button
                  variant="ghost"
                  className="text-slate-300 hover:bg-sky-500/20 hover:text-sky-200"
                >
                  <Bell className="h-4 w-4 " />
                  Notifications
                </Button>
              </motion.a>
              {user.isAdmin
  &&
  <motion.a
    href="http://localhost:9300/index.html?api=http://localhost:9550"
    target="_blank"
    rel="noopener noreferrer"
    variants={navItemVariants}
    whileHover={{ y: -2 }}
  >
    <Button
      variant="ghost"
      className="text-slate-300 hover:bg-sky-500/20 hover:text-sky-200"
    >
      {/* Add network icon here */}
      <span className="flex items-center space-x-1"> {/* Wrapper to align text and badge */}
        <Wifi className="h-4 w-4" />
        <span>Ingest Alarm</span>
      </span>
    </Button>
  </motion.a>

}
              </motion.div>
 
            }
            {/* Right cluster: user info + dropdown menu */}
            {user ? (
              <DropdownMenu>
                <DropdownMenuTrigger className="focus:outline-none" asChild>
                  <div className="flex items-center gap-1.5 rounded-lg hover:bg-slate-700/30 transition-colors p-1.5 cursor-pointer">
                    <Avatar className="h-8 w-8 ring-1 ring-sky-400/30 shadow-md shadow-sky-500/10">
                      <AvatarFallback className="bg-sky-700/40 text-sky-200">
                        {user.username?.charAt(0).toUpperCase() ?? "?"}
                      </AvatarFallback>
                    </Avatar>

                    <div className="hidden sm:flex flex-col items-start leading-tight">
                      <span className="text-blue-100 text-xs capitalize">
                        {user.username}
                      </span>
                      <Badge variant="secondary" className="px-0 py-0 text-[0.5rem]">
                        {user.isAdmin ? "ADMIN" : "USER"}
                      </Badge>
                    </div>
                  </div>
                </DropdownMenuTrigger>
                   <DropdownMenuContent align="end" className="w-48 bg-slate-900/95 border border-slate-700 rounded-lg">
                  {/* <DropdownMenuItem
                    onClick={() => navigate("/dashboard")}
                    disabled={isOnDashboard}
                    className={`cursor-pointer flex items-center gap-2 ${
                      isOnDashboard
                        ? "text-slate-500 opacity-50 cursor-not-allowed"
                        : "text-slate-100 hover:bg-slate-700/50 hover:text-slate-50"
                    }`}
                  >
                    <LayoutDashboard className="h-4 w-4" />
                    Dashboard
                  </DropdownMenuItem> 
                 <DropdownMenuSeparator className="bg-slate-700/50" /> */}
                  <DropdownMenuItem
                    onClick={onSignOut}
                    className="cursor-pointer text-red-400 hover:bg-red-950/30 hover:text-red-300 flex items-center gap-2"
                  >
                    <LogOut className="h-4 w-4" />
                    Sign out
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            ) : null}
          </div>
        </div>
      </Card>
    </motion.header>
  );
}


