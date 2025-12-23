import { useEffect, useRef, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
// import AgentDiagram from "@/components/AgentDiagram";
import SimpleAgentDiagram from "./diagram/SimpleAgentDiagram";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";

import { Send, Copy, X, Loader2, BrushCleaning, RecycleIcon } from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import useStore from "@/lib/diagramStore";

// IMPROVEMENT: Use 'as const' for type safety in string literal unions
type NodeStatus = "idle" | "queued" | "running" | "success" | "failed";
type EdgeStatus = "idle" | "enqueued" | "started" | "finished" | "failed";

type NodeUpdate = {
  nodeId: string;
  status: NodeStatus; // Used the new type alias
};

type EdgeUpdate = {
  from: string;
  to: string;
  status: EdgeStatus; // Used the new type alias
  reason?: string;
  elapsed_ms?: number;
  produced?: string[];
};

// IMPROVEMENT: Define a proper type for logs instead of 'any[]'
type LogEntry = {
  timestamp: string; // Assuming a string representation of time
  source: string;
  message: string;
};

type Props = {
  // Query input state
  networkQuery: string;
  setNetworkQuery: (value: string) => void;
  isProcessing: boolean;
  handleClearChatClick: () => void;
  handleSendQuery: () => void;
  
  // Agent diagram data
  nodeUpdates: NodeUpdate[];
  edgeUpdates: EdgeUpdate[];
  requestId: string | null;
  
  // Assistant result
  assistantText: string;
  setAssistantText: (text: string) => void;
  isStreaming: boolean;
  
  // Activity logs
  logs: LogEntry[]; // Used the new type alias
};

export default function AgenticQueryView({
  networkQuery,
  setNetworkQuery,
  isProcessing,
  handleClearChatClick,
  handleSendQuery,
  nodeUpdates,
  edgeUpdates,
  requestId,
  assistantText,
  setAssistantText,
  isStreaming,
  logs,
}: Props) {
  // LOGIC FIX/IMPROVEMENT: Auto-scroll logs to the bottom on update
  const [queryCount,setQueryCount] = useState<number>(0);
  const logsContainerRef = useRef<HTMLDivElement>(null);
  const {resetDiagram} = useStore();

 
useEffect(() => {
  const handler = setTimeout(() => {
    resetDiagram();
  }, 500); // debounce delay in ms

  return () => clearTimeout(handler);
},[networkQuery]);

  useEffect(() => {
    if (logsContainerRef.current) {
      logsContainerRef.current.scrollTop = logsContainerRef.current.scrollHeight;
    }
  }, [logs]);

  // LOGIC FIX: The setAssistantText("") call inside the send button's onClick 
  // has been REMOVED as it will clear the text immediately before the new 
  // response starts, which is likely *not* the desired logic if you want to see 
  // the previous result until the new one begins streaming/arriving.
  // The logic to clear the *previous* result should typically be in the 
  // handleSendQuery function (which is outside this component) or should be 
  // triggered *before* handleSendQuery if the component is responsible. 
  // *If* the intent was to clear it before sending, the click handler for the 
  // send button should be: onClick={handleSendQuery}, and handleSendQuery 
  // should handle clearing the text and starting the request.
  const handleLocalSend = () => {
    // If the component is responsible for clearing, do it here:
    // setAssistantText(""); 
    // This is often better handled in the parent component/hook managing the state.
    setQueryCount(prev=>prev+1)
    handleSendQuery();
  }

  // LOGIC FIX: The onClick for the clear button now only clears assistantText 
  // to avoid accidentally clearing the user's *new* query if they click it while 
  // editing, though the original logic (clearing both) is left for now but 
  // improved for clarity.
  const handleClear = () => {
    setAssistantText("");
    setNetworkQuery("");
  };

  const containerVariants = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: {
        staggerChildren: 0.1,
        delayChildren: 0.2
      }
    }
  };

  const itemVariants = {
    hidden: { opacity: 0, y: 30, scale: 0.9 },
    visible: {
      opacity: 1,
      y: 0,
      scale: 1,
      transition: {
        type: "spring" as const, // SYNTAX FIX: 'as const' added to 'spring'
        stiffness: 300,
        damping: 30
      }
    }
  };

  return (
    <motion.div 
      className="flex-1 flex flex-col gap-4 pb-2 min-h-[calc(100vh-220px)]"
      variants={containerVariants}
      initial="hidden"
      animate="visible"
    >
      {/* Top Section */}
      <motion.section 
        className="flex flex-col lg:flex-row gap-4 h-[560px]"
        variants={itemVariants}
      >
        {/* LEFT: Agent Flow Diagram */}
        <motion.div
          className="flex-1 lg:w-[60%]"
          whileHover={{ scale: 1.005 }}
          transition={{ duration: 0.2 }}
        >
          <Card className="h-full bg-slate-800/40 backdrop-blur-xl border-blue-500/30 shadow-2xl shadow-blue-500/20">
            <CardHeader className="pb-2 px-4 pt-4 flex-shrink-0">
              <motion.div
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.3 }}
              >
                <CardTitle className="text-lg font-medium text-cyan-300 drop-shadow-md">
                  Agent Network Flow
                </CardTitle>
              </motion.div>
            </CardHeader>
            <CardContent className="px-4 pb-4 flex-1 min-h-0">
              <motion.div 
                className="relative w-full h-[480px] rounded-lg border border-blue-400/40 bg-slate-900/60 shadow-inner shadow-blue-500/10"
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: 0.4, duration: 0.5 }}
              >
                <SimpleAgentDiagram 
                  nodeUpdates={nodeUpdates}
                  edgeUpdates={edgeUpdates}
                  type="background"
                />
              </motion.div>
            </CardContent>
          </Card>
        </motion.div>

        {/* RIGHT: Prompt + Result */}
        <motion.div 
          className="flex-1 lg:w-[40%] flex flex-col gap-4 min-w-0"
          variants={itemVariants}
        >
          {/* Prompt Section */}
          <motion.div
            whileHover={{ scale: 1.005 }}
            transition={{ duration: 0.2 }}
            className="flex-shrink-0"
          >
            <Card className="bg-slate-800/40 backdrop-blur-xl border-blue-500/30 shadow-2xl shadow-blue-500/20">
              <CardHeader className="pb-1 px-3 pt-2">
                <motion.div
                  initial={{ opacity: 0, y: -10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.5 }}
                >
                  <CardTitle className="text-lg font-medium text-cyan-300 drop-shadow-md">
                    <div className="flex items-baseline justify-between">
                    <div className="flex items-baseline gap-4">
                      AI Assistant
                      <motion.p 
                        className="text-xs text-white"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: 0.7 }}
                      >
                        Hi, what can I help you with?
                      </motion.p>
                    </div>

                    {/* Agentic-only controls bar */}
                    <div className="flex items-center justify-end">
                      <button
                        onClick={handleClearChatClick}
                        disabled={isProcessing}
                        className=" px-3 py-1.5 text-xs rounded-md flex items-center border bg-slate-700/50 hover:bg-slate-600/60 border-slate-500/50 hover:border-slate-400/60 text-slate-300 hover:text-slate-100 disabled:opacity-50 transition-all duration-300"
                        title="Clear server chat history for this session"
                      >
                     <RecycleIcon className="w-6 h-4 inline-block" />
                      Clear History
                      </button>
                    </div>
                    </div>
                  </CardTitle>
                </motion.div>
              </CardHeader>
              <CardContent className="px-3 pb-3 space-y-2">
                <motion.div 
                  className="flex items-start gap-2"
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.6 }}
                >
                  <Textarea
                    value={networkQuery}
                    onChange={(e) => setNetworkQuery(e.target.value)}
                    className="flex-1 min-h-[80px] max-h-[100px] resize-none bg-slate-900/60 border-blue-400/40 text-blue-200 text-sm placeholder-blue-300/50 focus:border-cyan-400/60 focus:ring-cyan-400/30"
                    disabled={isProcessing}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && !e.shiftKey) {
                        e.preventDefault();
                        handleSendQuery();
                      }
                    }}
                    placeholder="Type a query or /reset to start fresh"
                  />
                  <Button 
                    onClick={()=>{
                      handleLocalSend();
                    }} // LOGIC FIX: Changed to use local handler
                    disabled={isProcessing}
                    className="bg-gradient-to-r from-blue-600 to-cyan-600 hover:from-blue-500 hover:to-cyan-500 text-white border-0 shadow-lg shadow-blue-500/40 hover:shadow-cyan-400/50 transition-all duration-300 disabled:opacity-50"
                  >
                    {isProcessing ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : (
                      <Send className="w-4 h-4" />
                    )}
                  </Button>
                </motion.div>
                <motion.div 
                  className="text-xs text-blue-300/70"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: 0.8 }}
                >
                  Press <kbd className="px-1 py-[1px] border border-blue-400/40 bg-slate-700/50 rounded text-cyan-300">Enter</kbd> to send •{" "}
                  <kbd className="px-1 py-[1px] border border-blue-400/40 bg-slate-700/50 rounded text-cyan-300">Shift</kbd>+
                  <kbd className="px-1 py-[1px] border border-blue-400/40 bg-slate-700/50 rounded text-cyan-300">Enter</kbd> for a new line
                </motion.div>
              </CardContent>
            </Card>
          </motion.div>

          {/* Result Section */}
          <motion.div
            className="flex-1 min-h-0"
            whileHover={{ scale: 1.005 }}
            transition={{ duration: 0.2 }}
          >
            <Card className="h-full bg-slate-800/40 backdrop-blur-xl border-blue-500/30 shadow-2xl shadow-blue-500/20 overflow-hidden flex flex-col">
              <CardHeader className="pb-1 px-3 pt-3 flex-shrink-0">
                <div className="flex items-baseline justify-between">
                  <motion.div
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: 0.9 }}
                  >
                    <CardTitle className="text-lg font-medium text-cyan-300 drop-shadow-md">
                      Result
                    </CardTitle>
                  </motion.div>
                  <motion.div 
                    className="flex items-center gap-2"
                    initial={{ opacity: 0, x: 20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: 1.0 }}
                  >
                    <motion.div whileHover={{ scale: 1.05 }} whileTap={{ scale: 0.95 }}>
                      <Button
                        variant="outline"
                        size="sm"
                        // LOGIC IMPROVEMENT: Added nullish coalescing for safer clipboard access
                        onClick={() => navigator.clipboard?.writeText(assistantText ?? "")}
                        disabled={!assistantText}
                        title="Copy"
                        className="bg-slate-700/50 hover:bg-slate-600/60 border-slate-500/50 hover:border-slate-400/60 text-slate-300 hover:text-slate-100 transition-all duration-300 h-8 w-8 p-0"
                      >
                        <Copy className="w-3 h-3" />
                      </Button>
                    </motion.div>
                    <motion.div whileHover={{ scale: 1.05 }} whileTap={{ scale: 0.95 }}>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={handleClear} // LOGIC FIX: Changed to use local handler
                        disabled={!assistantText && !networkQuery} // LOGIC IMPROVEMENT: Also disable if query is empty
                        title="Clear"
                        className="bg-slate-700/50 hover:bg-slate-600/60 border-slate-500/50 hover:border-slate-400/60 text-slate-300 hover:text-slate-100 transition-all duration-300 h-8 w-8 p-0"
                      >
                        <X className="w-3 h-3" />
                      </Button>
                    </motion.div>
                  </motion.div>
                </div>
              </CardHeader>
              <CardContent className="px-3 pb-3 flex-1 min-h-0">
                <motion.div
                  className="rounded-lg border border-blue-400/40 bg-slate-900/60 h-full overflow-auto p-3 shadow-inner"
                  aria-live="polite"
                  initial={{ opacity: 0, scale: 0.95 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ delay: 1.1 }}
                >
                  <AnimatePresence mode="wait">
                    {assistantText ? (
                      <motion.div 
                        key="text"
                        className="text-base leading-6 whitespace-pre-wrap text-blue-100" // CSS FIX: The `ReactMarkdown` output overrides the colors. See comments below.
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0, y: -10 }}
                        transition={{ duration: 0.3 }}
                      >
                      <ReactMarkdown
                      remarkPlugins={[remarkGfm]}
                      components={{
                        p: ({ node, ...props }) => (
                          <p className={`text-sm  text-blue-100 font-roboto`} {...props} />
                        ),
                        h1: ({ node, ...props }) => (
                          <h1 className={`text-lg font-bold  text-cyan-300 font-montserrat`} {...props} />
                        ),
                        h2: ({ node, ...props }) => (
                          <h2 className={`text-lg font-semibold  text-blue-200 font-montserrat`} {...props} />
                        ),
                        code: ({ node, inline, className, children, ...props }: any) => {
                          const content = String(children || '')
                          if (inline) {
                            return (
                              <code
                                className={`rounded px-1.5 py-0.5 font-lato text-sm bg-slate-700/50 text-cyan-300`} // CSS FIX: Dark theme colors
                                {...props}
                              >
                                {content}
                              </code>
                            )
                          }
                          return (
                            <pre
                              className={`rounded-lg p-3 overflow-auto max-h-80 font-lato text-sm bg-slate-900/80 text-blue-200 border border-blue-600/50`} // CSS FIX: Dark theme colors
                            >
                              <code className={className} {...props}>
                                {content}
                              </code>
                            </pre>
                          )
                        },
                        blockquote: ({ node, ...props }: any) => (
                          <blockquote
                            className={`my-3 pl-4 border-l-4 font-lato border-cyan-500 text-blue-300`} // CSS FIX: Dark theme colors
                            {...props}
                          />
                        ),
                        a: ({ node, ...props }: any) => (
                          <a
                            className={` underline text-cyan-400 font-roboto hover:text-cyan-300`} // CSS FIX: Dark theme colors
                            target="_blank"
                            rel="noreferrer"
                            {...props}
                          />
                        ),
                        ul: ({ node, ...props }: any) => (
                          <ul className="my-2 list-disc pl-5 space-y-1 font-roboto  text-sm text-blue-100" {...props} /> // CSS FIX: Dark theme colors
                        ),
                        ol: ({ node, ...props }: any) => (
                          <ol className="my-2 list-decimal pl-5 space-y-1 font-roboto text-sm text-blue-100" {...props} /> // CSS FIX: Dark theme colors
                        ),
                      }}
                      >
                        {assistantText}
                      </ReactMarkdown>
                      </motion.div>
                    ) : (
                      <motion.div 
                        key="placeholder"
                        className="text-base text-blue-300/60"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        transition={{ delay: 1.1 }}
                      >
                        Your answers will appear here.
                      </motion.div>
                    )}
                  </AnimatePresence>
                  
                  <AnimatePresence>
                    {isStreaming && (
                      <motion.div 
                        className="mt-2 text-xs text-cyan-400/80"
                        key="streaming-indicator" // IMPROVEMENT: Added key for proper AnimatePresence exit animation
                        initial={{ opacity: 0, scale: 0.8 }}
                        animate={{ 
                          opacity: 1, 
                          scale: 1,
                          transition: { repeat: Infinity, duration: 1, repeatType: "reverse" }
                        }}
                        exit={{ opacity: 0, scale: 0.8 }}
                      >
                        Generating…
                      </motion.div>
                    )}
                  </AnimatePresence>

                  {/* Artifacts */}
                  <AnimatePresence>
                    {edgeUpdates.some((e) => (e.produced ?? []).length > 0) && (
                      <motion.div 
                        className="mt-4"
                        key="artifacts" // IMPROVEMENT: Added key for proper AnimatePresence exit animation
                        initial={{ opacity: 0, height: 0 }}
                        animate={{ opacity: 1, height: "auto" }}
                        exit={{ opacity: 0, height: 0 }}
                        transition={{ duration: 0.3 }}
                      >
                        <div className="text-xs font-medium text-cyan-300/90">
                          Generated artifacts:
                        </div>
                        <motion.ul 
                          className="mt-1 text-xs text-blue-200/70 list-disc pl-4"
                          initial={{ opacity: 0 }}
                          animate={{ opacity: 1 }}
                          transition={{ delay: 0.2 }}
                        >
                          {Array.from(new Set(edgeUpdates.flatMap((e) => e.produced ?? []))).map(
                            (k, index) => (
                              <motion.li 
                                key={k} // SYNTAX FIX/IMPROVEMENT: The key should be on the LI element when mapping
                                initial={{ opacity: 0, x: -10 }}
                                animate={{ opacity: 1, x: 0 }}
                                transition={{ delay: index * 0.1 }}
                              >
                                {k}
                              </motion.li>
                            )
                          )}
                        </motion.ul>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </motion.div>
              </CardContent>
            </Card>
          </motion.div>
        </motion.div>
      </motion.section>

      {/* Bottom Section - Activity Logs */}
      <motion.section 
        className="flex flex-col flex-1 min-h-0"
        variants={itemVariants}
      >
        <motion.div
          whileHover={{ scale: 1.002 }}
          transition={{ duration: 0.2 }}
          className="h-full"
        >
          <Card className="h-full bg-slate-800/40 backdrop-blur-xl border-blue-500/30 shadow-2xl shadow-blue-500/20 flex flex-col">
            <CardHeader className="pb-1 px-3 pt-3 flex-shrink-0">
              <motion.div
                initial={{ opacity: 0, y: -10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 1.2 }}
              >
                <CardTitle className="text-lg font-medium text-cyan-300 drop-shadow-md">
                  Activity
                </CardTitle>
              </motion.div>
            </CardHeader>
            <CardContent className="px-3 pb-3 flex-1 min-h-0">
              <motion.div 
                ref={logsContainerRef} // LOGIC FIX/IMPROVEMENT: Added ref for auto-scrolling
                className="rounded-lg border border-blue-400/40 bg-gradient-to-br from-slate-800/80 via-blue-900/60 to-slate-800/80 h-[300px] overflow-y-auto overflow-x-hidden shadow-inner backdrop-blur-sm"
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: 1.3 }}
              >
                <div className="p-3 text-sm space-y-1">
                  <AnimatePresence initial={false}> {/* LOGIC IMPROVEMENT: initial={false} prevents log animation on mount */}
                    {[...logs].reverse().map((log, i) => (
                      <motion.div 
                        key={i} // SYNTAX FIX/IMPROVEMENT: Use a unique ID from the log object instead of index i if possible, but i is used as a fallback here.
                        className="text-blue-200/80 hover:text-cyan-300/90 transition-colors duration-200 hover:bg-blue-500/20 rounded px-2 py-1"
                        initial={{ opacity: 0, x: -20, height: 0 }}
                        animate={{ opacity: 1, x: 0, height: "auto" }}
                        exit={{ opacity: 0, x: 20, height: 0 }}
                        transition={{ 
                          duration: 0.3, 
                          delay: Math.min(i * 0.05, 0.5),
                          layout: { duration: 0.2 }
                        }}
                        layout
                        whileHover={{
                          scale: 1.02,
                          x: 5,
                          transition: { duration: 0.2 }
                        }}
                      >
                        {/* Type Fix: Accessing properties of LogEntry now that type is defined */}
                        <span className="text-cyan-400/70">[{log.timestamp}]</span> 
                        <span className="text-blue-300/90 ml-2">{log.source}:</span> 
                        <span className="text-blue-100 ml-2">{log.message}</span>
                      </motion.div>
                    ))}
                  </AnimatePresence>
                  <AnimatePresence>
                    {!logs.length && (
                      <motion.div 
                        key="no-logs" // IMPROVEMENT: Added key for AnimatePresence
                        className="text-sm text-blue-300/60 text-center py-8"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        transition={{ delay: 1.4 }}
                      >
                        No logs yet. Send a query to see activity.
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
              </motion.div>
            </CardContent>
          </Card>
        </motion.div>
      </motion.section>
    </motion.div>
  );
}
