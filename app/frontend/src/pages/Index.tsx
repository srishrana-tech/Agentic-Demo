import React, { useEffect, useRef, useState, useCallback, useMemo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import AgenticQueryView from "@/components/AgenticQueryView";
import AutonomousAgenticView from "@/components/AutonomousAgenticView";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {toast, Toaster, ToastT} from "sonner";
import { WS_BASE, HTTP_BASE } from "@/lib/backend";
import { CheckCircle, XCircle } from "lucide-react";


const stripMarkdown = (input: string) =>
  input.replace(/[#_*`>\\-]/g, "").trim();

/* -------------------- Simple Types -------------------- */
type NodeStatus = "idle" | "queued" | "running" | "success" | "failed";
type EdgeStatus = "idle" | "enqueued" | "started" | "finished" | "failed";

type NodeUpdate = {
  nodeId: string;
  status: NodeStatus;
};

type EdgeUpdate = {
  from: string;
  to: string;
  status: EdgeStatus;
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

// Special command to reset server/CLI
const RESET_COMMAND = "/reset";

/* -------------------- Stable session id -------------------- */
const SESSION_STORAGE_KEY = "oss_session_id";
function getStableSessionId(): string {
  try {
    const existing = localStorage.getItem(SESSION_STORAGE_KEY);
    if (existing && existing.trim()) return existing;
    const fresh = "web_session_" + Math.random().toString(36).slice(2, 10);
    localStorage.setItem(SESSION_STORAGE_KEY, fresh);
    return fresh;
  } catch {
    return "web_session_" + Math.random().toString(36).slice(2, 10);
  }
}

// Log parsing regex for fallback - updated to handle configuration_agent
const AGENT_START_RX = /Calling agent:\s*([a-zA-Z_]+)\s*$/;
const AGENT_DONE_RX = /^([a-zA-Z_]+)\s*✓\s*(\d+)ms\b.*(?:keys=)?(.*)?$/;
const KEYS_NEXTLINE_RX = /^\s*keys\s*=\s*\[([^\]]*)\]/;

const Index: React.FC = () => {

  const [networkQuery, setNetworkQuery] = useState("");
  const [isProcessing, setIsProcessing] = useState(false);
  const [logs, setLogs] = useState<any[]>([]);
  const [isWsConnected, setIsWsConnected] = useState(false);

  // Assistant result
  const [assistantText, setAssistantText] = useState<string>("");
  const [isStreaming, setIsStreaming] = useState<boolean>(false);

  // Session ID
  const sessionIdRef = useRef<string>(getStableSessionId());

  // Current updates to send to AgentDiagram
  const [nodeUpdates, setNodeUpdates] = useState<NodeUpdate[]>([]);
  const [edgeUpdates, setEdgeUpdates] = useState<EdgeUpdate[]>([]);
  const [requestId, setRequestId] = useState<string | null>(null);

  // Background activity state
  const [backgroundNodeUpdates, setBackgroundNodeUpdates] = useState<
    NodeUpdate[]
  >([]);
  const [backgroundEdgeUpdates, setBackgroundEdgeUpdates] = useState<
    EdgeUpdate[]
  >([]);
  const [backgroundRequestId, setBackgroundRequestId] = useState<string>(
    "background_monitoring"
  );
  const [backgroundLogs, setBackgroundLogs] = useState<BackgroundLogEntry[]>(
    []
  );
  const [isEventsWsConnected, setIsEventsWsConnected] = useState(false);

  // Notifications state
  const [notifications, setNotifications] = useState<any[]>([]);
  const [isNotificationsWsConnected, setIsNotificationsWsConnected] =
    useState(false);

  // ---- RAN Simulator control state + API helpers ----
const [simStatus, setSimStatus] = useState<"running"|"stopped"|"error"|"unknown">("unknown");
const [simBusy, setSimBusy] = useState<boolean>(false);
const [simInfo, setSimInfo] = useState<any>(null);

const fetchSimStatus = useCallback(async () => {
  try {
    const res = await fetch(`${HTTP_BASE}/api/simulator/status`);
    const json = await res.json();
    setSimStatus((json?.status ?? "unknown") as any);
    setSimInfo(json ?? null);
  } catch {
    setSimStatus("error");
  }
}, []);

useEffect(() => {
  fetchSimStatus();
  const t = setInterval(fetchSimStatus, 10000);
  return () => clearInterval(t);
}, [fetchSimStatus]);

const startSimulator = useCallback(async (opts?: { perf?: number; alarm?: number; seed?: number }) => {
  if (simBusy) return;
  setSimBusy(true);
  try {
    const res = await fetch(`${HTTP_BASE}/api/simulator/start`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        perf_interval: opts?.perf ?? 30,
        alarm_interval: opts?.alarm ?? 60,
        seed: opts?.seed ?? null
      }),
    });
    const json = await res.json();
    setSimStatus((json?.status ?? "unknown") as any);
    setSimInfo(json ?? null);
  } catch {
    setSimStatus("error");
  } finally {
    setSimBusy(false);
  }
}, [simBusy]);

const stopSimulator = useCallback(async () => {
  if (simBusy) return;
  setSimBusy(true);
  try {
    const res = await fetch(`${HTTP_BASE}/api/simulator/stop`, { method: "POST" });
    const json = await res.json();
    setSimStatus((json?.status ?? "unknown") as any);
    setSimInfo(json ?? null);
  } catch {
    setSimStatus("error");
  } finally {
    setSimBusy(false);
  }
}, [simBusy]);

const simStatusBadge = useMemo(() => {
  const color =
    simStatus === "running" ? "bg-emerald-600/80" :
    simStatus === "stopped" ? "bg-slate-600/80" :
    simStatus === "error"   ? "bg-rose-600/80" : "bg-amber-600/80";
  const text = simStatus[0]?.toUpperCase() + simStatus.slice(1);
  return <span className={`px-2 py-0.5 rounded-md text-xs text-white ${color}`}>{text}</span>;
}, [simStatus]);

  // WebSocket control - Chat WebSocket
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectAttemptsRef = useRef(0);
  const reconnectTimerRef = useRef<any>(null);

  // WebSocket control - Events WebSocket
  const eventsWsRef = useRef<WebSocket | null>(null);
  const eventsReconnectAttemptsRef = useRef(0);
  const eventsReconnectTimerRef = useRef<any>(null);

  // WebSocket control - Notifications WebSocket
  const notificationsWsRef = useRef<WebSocket | null>(null);
  const notificationsReconnectAttemptsRef = useRef(0);
  const notificationsReconnectTimerRef = useRef<any>(null);

  // Simple state management
  const currentNodeStatusRef = useRef<Record<string, NodeStatus>>({});
  const currentEdgeStatusRef = useRef<Record<string, EdgeUpdate>>({});
  const lastAgentForKeysRef = useRef<string | null>(null);

  // Background activity state management
  const currentBgNodeStatusRef = useRef<Record<string, NodeStatus>>({});
  const currentBgEdgeStatusRef = useRef<Record<string, EdgeUpdate>>({});

  // Tab state
  const [activeTab, setActiveTab] = useState("autonomous");

  // /*-------------------- Sign out--------------------*/
  // const SignOut = useCallback(() => {
  //   try {
  //     localStorage.removeItem(AUTH_SESSION_KEY);
  //   } catch {}
  //   setUser(null);
  //   // Clean up live activity for a fresh state
  //   try {
  //     wsRef.current?.close();
  //     eventsWsRef.current?.close();
  //     notificationsWsRef.current?.close();
  //   } catch {}
  //   setIsWsConnected(false);
  //   setIsEventsWsConnected(false);
  //   setIsNotificationsWsConnected(false);
  //   setAssistantText("");
  //   setLogs([]);
  //   clearFlow();
  // }, []);

  /* -------------------- Update Publishers -------------------- */
  // Debounced publish to prevent rapid double updates
  const debouncedPublishRef = useRef<NodeJS.Timeout | null>(null);
  const debouncedBgPublishRef = useRef<NodeJS.Timeout | null>(null);

  const publishUpdates = useCallback(() => {
    // Clear any pending publish
    if (debouncedPublishRef.current) {
      clearTimeout(debouncedPublishRef.current);
    }

    // Schedule new publish after a brief delay to batch rapid calls
    debouncedPublishRef.current = setTimeout(() => {
      const nodeUpdates = Object.entries(currentNodeStatusRef.current).map(
        ([nodeId, status]) => ({
          nodeId,
          status,
        })
      );

      const edgeUpdates = Object.values(currentEdgeStatusRef.current);

      console.log("🔍 Debounced publishing updates to AgentDiagram:", {
        nodeUpdatesCount: nodeUpdates.length,
        edgeUpdatesCount: edgeUpdates.length,
        nodeUpdates,
        edgeUpdates,
      });

      setNodeUpdates(nodeUpdates);
      setEdgeUpdates(edgeUpdates);
      debouncedPublishRef.current = null;
    }, 0); // 0ms delay - just batches synchronous calls
  }, []);

  const publishBackgroundUpdates = useCallback(() => {
    // Clear any pending publish
    if (debouncedBgPublishRef.current) {
      clearTimeout(debouncedBgPublishRef.current);
    }

    // Schedule new publish after a brief delay to batch rapid calls
    debouncedBgPublishRef.current = setTimeout(() => {
      const nodeUpdates = Object.entries(currentBgNodeStatusRef.current).map(
        ([nodeId, status]) => ({
          nodeId,
          status,
        })
      );

      const edgeUpdates = Object.values(currentBgEdgeStatusRef.current);

      console.log(
        "🔍 Debounced publishing background updates to AgentDiagram:",
        {
          nodeUpdatesCount: nodeUpdates.length,
          edgeUpdatesCount: edgeUpdates.length,
          nodeUpdates,
          edgeUpdates,
        }
      );

      setBackgroundNodeUpdates(nodeUpdates);
      setBackgroundEdgeUpdates(edgeUpdates);
      debouncedBgPublishRef.current = null;
    }, 0); // 0ms delay - just batches synchronous calls
  }, []);

  const updateNodeStatus = (nodeId: string, status: NodeStatus) => {
    console.log(`🔍 updateNodeStatus called:`, {
      nodeId,
      status,
      currentStates: Object.keys(currentNodeStatusRef.current),
    });
    currentNodeStatusRef.current[nodeId] = status;
    publishUpdates();
  };

  const updateEdgeStatus = (
    from: string,
    to: string,
    status: EdgeStatus,
    extra?: Partial<EdgeUpdate>
  ) => {
    const key = `${from}->${to}`;
    console.log(`🔍 updateEdgeStatus called:`, {
      from,
      to,
      status,
      key,
      extra,
    });
    currentEdgeStatusRef.current[key] = {
      from,
      to,
      status,
      ...extra,
    };
    publishUpdates();
  };

  const updateBackgroundNodeStatus = (nodeId: string, status: NodeStatus) => {
    console.log(`🔍 updateBackgroundNodeStatus called:`, {
      nodeId,
      status,
      currentStates: Object.keys(currentBgNodeStatusRef.current),
    });
    currentBgNodeStatusRef.current[nodeId] = status;
    publishBackgroundUpdates();
  };

  const updateBackgroundEdgeStatus = (
    from: string,
    to: string,
    status: EdgeStatus,
    extra?: Partial<EdgeUpdate>
  ) => {
    const key = `${from}->${to}`;
    console.log(`🔍 updateBackgroundEdgeStatus called:`, {
      from,
      to,
      status,
      key,
      extra,
    });
    currentBgEdgeStatusRef.current[key] = {
      from,
      to,
      status,
      ...extra,
    };
    publishBackgroundUpdates();
  };

  const resetFlow = (newRequestId: string | null) => {
    console.log("🔍 resetFlow called:", {
      newRequestId,
      previousRequestId: requestId,
    });
    setRequestId(newRequestId);
    const prevNodeCount = Object.keys(currentNodeStatusRef.current).length;
    const prevEdgeCount = Object.keys(currentEdgeStatusRef.current).length;

    currentNodeStatusRef.current = {};
    currentEdgeStatusRef.current = {};

    console.log("🔍 Flow reset completed:", {
      previousNodes: prevNodeCount,
      previousEdges: prevEdgeCount,
      newRequestId,
    });

    updateNodeStatus("orchestrator", "running"); // Show planning
  };

  const clearFlow = () => {
    console.log("🔍 clearFlow called");
    const prevNodeCount = Object.keys(currentNodeStatusRef.current).length;
    const prevEdgeCount = Object.keys(currentEdgeStatusRef.current).length;

    currentNodeStatusRef.current = {};
    currentEdgeStatusRef.current = {};
    setRequestId(null);

    console.log("🔍 Flow cleared:", {
      clearedNodes: prevNodeCount,
      clearedEdges: prevEdgeCount,
    });

    publishUpdates();
  };

  /* -------------------- Flow Event Processing -------------------- */
  const applyFlowEvent = (evt: any) => {
    console.log("🔍 applyFlowEvent called:", {
      event: evt?.event,
      eventData: evt,
      currentRequestId: requestId,
      currentNodeCount: Object.keys(currentNodeStatusRef.current).length,
      currentEdgeCount: Object.keys(currentEdgeStatusRef.current).length,
    });

    if (!evt || !evt.event) {
      console.warn("⚠️ Invalid event object:", evt);
      return;
    }

    if (evt.event === "flow_started") {
      console.log("🚨 FLOW_STARTED event - resetting entire flow");
      resetFlow(evt.request_id ?? null);
      return;
    }

    if (!requestId && evt.request_id) {
      console.log("🔍 Setting requestId from event:", evt.request_id);
      setRequestId(evt.request_id);
    }

    switch (evt.event) {
      case "flow_decision": {
        const agent = String(evt.agent ?? "").trim();
        if (!agent) {
          console.warn("⚠️ flow_decision event missing agent:", evt);
          break;
        }
        console.log("🔍 FLOW_DECISION:", { agent, reason: evt.reason });
        updateNodeStatus(agent, "queued");
        updateEdgeStatus("orchestrator", agent, "enqueued", {
          reason: String(evt.reason ?? ""),
        });
        break;
      }
      case "execution_seed": {
        const agents = (evt.agents ?? []) as string[];
        console.log("🔍 EXECUTION_SEED:", { agents });
        for (const agent of agents) {
          updateNodeStatus(agent, "queued");
          updateEdgeStatus("orchestrator", agent, "enqueued", {
            reason: "seed",
          });
        }
        break;
      }
      case "agent_started": {
        const agent = String(evt.agent ?? "").trim();
        console.log("🔍 AGENT_STARTED:", { agent });
        updateNodeStatus(agent, "running");
        updateEdgeStatus("orchestrator", agent, "started");
        break;
      }
      case "agent_finished": {
        const agent = String(evt.agent ?? "").trim();
        console.log("🔍 AGENT_FINISHED:", {
          agent,
          elapsed_ms: evt.elapsed_ms,
          produced: evt.produced,
        });
        updateNodeStatus(agent, "success");
        updateEdgeStatus("orchestrator", agent, "finished", {
          elapsed_ms: evt.elapsed_ms,
          produced: Array.isArray(evt.produced) ? evt.produced : [],
        });
        break;
      }
      case "agent_failed": {
        const agent = String(evt.agent ?? "").trim();
        console.log("🔍 AGENT_FAILED:", { agent });
        updateNodeStatus(agent, "failed");
        updateEdgeStatus("orchestrator", agent, "failed");
        break;
      }
      case "answer_composed": {
        console.log("🔍 ANSWER_COMPOSED event");

        const text =
          evt.answer ??
          evt.answer_preview ??
          evt.content ??
          evt.text ??
          "";

        if (text) {
          // Preserve markdown exactly as produced

          setAssistantText(text);

          setIsStreaming(false);
        }

        break;
      }
      case "flow_finished": {
        console.log("🔍 FLOW_FINISHED event");
        updateNodeStatus("orchestrator", "success");
        setIsProcessing(false);
        setIsStreaming(false);
        break;
      }
      default: {
        console.log("🔍 Unknown event type:", evt.event, evt);
        break;
      }
    }
  };

  /* -------------------- Fallback Plain Log Parsing -------------------- */
  const applyPlainLog = (line: string) => {
    console.log("🔍 applyPlainLog called:", { line });

    const start = line.match(AGENT_START_RX);
    if (start) {
      const agent = start[1].trim();
      console.log("🔍 PLAIN LOG - Agent started:", { agent });
      updateNodeStatus(agent, "running");
      updateEdgeStatus("orchestrator", agent, "started");
      lastAgentForKeysRef.current = agent;
      return;
    }

    const done = line.match(AGENT_DONE_RX);
    if (done) {
      const agent = done[1].trim();
      const ms = Number(done[2]);
      console.log("🔍 PLAIN LOG - Agent finished:", { agent, ms });
      updateNodeStatus(agent, "success");
      updateEdgeStatus("orchestrator", agent, "finished", { elapsed_ms: ms });
      lastAgentForKeysRef.current = agent;
      return;
    }

    const k = line.match(KEYS_NEXTLINE_RX);
    if (k && lastAgentForKeysRef.current) {
      const agent = lastAgentForKeysRef.current;
      const raw = k[1] ?? "";
      const produced = raw
        .split(",")
        .map((x) => x.replace(/['"]/g, "").trim())
        .filter(Boolean);

      console.log("🔍 PLAIN LOG - Keys found:", { agent, produced });
      updateEdgeStatus("orchestrator", agent, "finished", { produced });
    }
  };

  /* -------------------- WebSocket Processing -------------------- */
  const tryParseEventFromLine = (line: string): any | null => {
    const trimmed = line.trim();
    if (trimmed.startsWith("{") && trimmed.endsWith("}")) {
      try {
        const parsed = JSON.parse(trimmed);
        console.log("🔍 Parsed JSON from line:", parsed);
        return parsed;
      } catch (e) {
        console.warn("⚠️ Failed to parse JSON from line:", {
          line: trimmed,
          error: e,
        });
      }
    }
    const start = line.indexOf("{");
    const end = line.lastIndexOf("}");
    if (start >= 0 && end > start) {
      const slice = line.slice(start, end + 1);
      try {
        const parsed = JSON.parse(slice);
        console.log("🔍 Parsed embedded JSON:", parsed);
        return parsed;
      } catch (e) {
        console.warn("⚠️ Failed to parse embedded JSON:", { slice, error: e });
      }
    }
    return null;
  };

  /* -------------------- Background Events WebSocket Processing -------------------- */
  const processEventsMessage = (data: any) => {
    console.log("🔍 processEventsMessage called:", {
      dataType: typeof data,
      preview:
        typeof data === "string" ? data.substring(0, 100) : "non-string data",
    });

    if (typeof data === "string") {
      try {
        const msg = JSON.parse(data);
        console.log("🔍 Events WebSocket JSON message:", {
          type: msg.type,
          fullMessage: msg,
        });

        if (msg.type === "graph") {
          // Handle graph updates
          const graphData = msg.data;
          if (graphData?.requestId) {
            setBackgroundRequestId(graphData.requestId);
          }

          // Apply node updates
          if (graphData?.nodeUpdates) {
            for (const nodeUpdate of graphData.nodeUpdates) {
              updateBackgroundNodeStatus(nodeUpdate.nodeId, nodeUpdate.status);
            }
          }

          // Apply edge updates
          if (graphData?.edgeUpdates) {
            for (const edgeUpdate of graphData.edgeUpdates) {
              updateBackgroundEdgeStatus(
                edgeUpdate.from,
                edgeUpdate.to,
                edgeUpdate.status,
                {
                  reason: edgeUpdate.reason,
                  elapsed_ms: edgeUpdate.elapsed_ms,
                  produced: edgeUpdate.produced,
                }
              );
            }
          }
          return;
        }

        if (msg.type === "log") {
          // Handle log entries
          const logData = msg.data;
          const newLogEntry: BackgroundLogEntry = {
            id: logData.id || Date.now().toString(),
            timestamp: logData.timestamp || new Date().toLocaleTimeString(),
            level: logData.level || "info",
            category: logData.category || "system",
            source: logData.source || "Background",
            message: logData.message || "",
            details: logData.details,
            duration: logData.duration,
            requestId: logData.requestId,
          };

          setBackgroundLogs((prev) => [newLogEntry, ...prev.slice(0, 99)]); // Keep only last 100 logs
          return;
        }

        console.log("🔍 Unhandled events WebSocket message type:", msg.type);
      } catch (e) {
        console.warn("⚠️ Failed to parse events WebSocket JSON:", e);
      }
    }
  };

  /* -------------------- Notifications WebSocket Processing -------------------- */
  const processNotificationsMessage = (data: any) => {
    console.log("🔍 processNotificationsMessage called:", {
      dataType: typeof data,
      preview:
        typeof data === "string" ? data.substring(0, 100) : "non-string data",
    });

    const notification = JSON.parse(data);

// ⬇️ Add this guard to ignore start/stop
if (notification?.type === "SIMULATOR_START" || notification?.type === "SIMULATOR_STOP") {
  return; // do not add to notifications state
}

// Add notification to the list (newest first)
setNotifications((prev) => [notification, ...prev.slice(0, 99)]);

    if (typeof data === "string") {
      try {
        const notification = JSON.parse(data);
        console.log("🔍 Notifications WebSocket JSON message:", {
          type: notification.type,
          fullMessage: notification,
        });

        // Add notification to the list (newest first)
        setNotifications((prev) => [notification, ...prev.slice(0, 99)]); // Keep only last 100 notifications
      } catch (e) {
        console.warn("⚠️ Failed to parse notifications WebSocket JSON:", e);
      }
    }
  };

  const processRawText = (raw: string) => {
    if (!raw) return;

    console.log("🔍 processRawText called:", {
      rawLength: raw.length,
      preview: raw.substring(0, 100),
    });

    const lines = raw.split(/\r?\n/).filter((l) => l.length > 0);
    console.log("🔍 Processing", lines.length, "lines from raw text");

    for (const line of lines) {
      setLogs((prev) => [
        ...prev,
        {
          id: Date.now().toString() + Math.random().toString(36).slice(2, 6),
          timestamp: new Date().toLocaleTimeString(),
          level: "info",
          source: "Server",
          message: line,
        },
      ]);

      const evt = tryParseEventFromLine(line);
      if (evt?.event) {
        console.log("🔍 Found event in raw text:", evt.event);
        applyFlowEvent(evt);
        continue;
      }

      applyPlainLog(line);
    }

    // Inline "✅ Result:" capture
    const idx = raw.indexOf("✅ Result:");
    if (idx >= 0) {
      const rest = raw.slice(idx + "✅ Result:".length).trim();
      if (rest) {
        console.log("🔍 Found inline result:", rest.substring(0, 50) + "...");
        setAssistantText(rest);
        setIsStreaming(false);
      }
    }
  };


  // Complete replacement
  const processWsFrame = (data: any) => {
    console.log("🔍 processWsFrame called:", {
      dataType: typeof data,
      isString: typeof data === "string",
      preview: typeof data === "string" ? data.substring(0, 120) : "non-string data",
    });
    // -- STRING FRAMES ---------------------------------------------------------
    if (typeof data === "string") {
      try {
        const msg = JSON.parse(data);
        console.log("🔍 WebSocket JSON message:", {
          event: msg.event,
          hasPayload: !!msg.payload,
          fullMessage: msg,
        });
        // Wrapper: log
        if (msg.event === "log") {
          setLogs((prev) => [
            ...prev,
            {
              id: Date.now().toString(),
              timestamp: new Date().toLocaleTimeString(),
              level: msg.level ?? "info",
              source: msg.source ?? "Server",
              message: msg.line ?? "",
            },
          ]);
          if (typeof msg.line === "string") applyPlainLog(msg.line);
          return;
        }
        // Wrapper: flow
        if (msg.event === "flow" && msg.data) {
          applyFlowEvent(msg.data);
          return;
        }
        // Wrapper: agent_flow -> synthesize plain log lines so existing parsing works
        if (msg.event === "agent_flow" && msg.data) {
          const d = msg.data;
          if (d?.kind === "started" && d.agent) {
            applyPlainLog(`Calling agent: ${String(d.agent)}`);
          } else if (d?.kind === "finished" && d.agent) {
            const keysPart =
              Array.isArray(d.produced) && d.produced.length
                ? ` keys=[${d.produced.join(", ")}]`
                : "";
            applyPlainLog(`${String(d.agent)} ✓ ${Number(d.elapsed_ms) || 0}ms${keysPart}`);
          }
          return;
        }
        // Streaming chunks (keep appending)
        if (msg.event === "chunk" || msg.event === "delta" || msg.event === "assistant_chunk") {
          const text = msg.text ?? msg.delta ?? "";
          if (text) {
            setIsStreaming(true);
            setAssistantText((t) => (t ? t + text : text));
          }
          return;
        }
        // Final results (handle both new payload and legacy fields)
        if (
          msg.event === "result" ||
          msg.event === "answer" ||
          msg.event === "assistant_final" ||
          msg.event === "final"
        ) {
          console.log("🔍 Final result message:", msg.event, msg);
          let finalText: string | null = null;
          // NEW SHAPE: msg.payload { answer_markdown?, output?{ result?{ markdown|answer|text|content } } }
          if (msg.payload && typeof msg.payload === "object") {
            finalText = extractAnswerFromFinalPayload(msg.payload);
          }
          // LEGACY fallback: top-level text/answer/content
          if (!finalText || !finalText.trim()) {
            const legacy = msg.text ?? msg.answer ?? msg.content;
            if (typeof legacy === "string" && legacy.trim()) finalText = legacy;
          }
          if (finalText && finalText.trim()) {
            setAssistantText(stripMarkdown(finalText));// Preserve markdown exactly
          } else {
            // As a last resort, dump payload/output so we can see what's arriving
            try {
              const fallback = msg?.payload?.output ?? msg?.payload ?? msg;
              setAssistantText(stripMarkdown(JSON.stringify(fallback, null, 2)));
            } catch {
              setAssistantText(String(msg?.payload ?? msg));
            }
          }
          setIsStreaming(false);
          setIsProcessing(false);
          return;
        }
        // Server-side error event (optional)
        if (msg.event === "error") {
          const m = typeof msg.message === "string" ? msg.message : "Unknown error";
          setLogs((prev) => [
            ...prev,
            {
              id: Date.now().toString(),
              timestamp: new Date().toLocaleTimeString(),
              level: "error",
              source: msg.source ?? "Server",
              message: m,
            },
          ]);
          setIsStreaming(false);
          setIsProcessing(false);
          return;
        }
        // Bare JSON events (no wrapper): try to treat them as flow events
        if (msg.event) {
          applyFlowEvent(msg);
          return;
        }
        // Unknown JSON shape -> fallback to raw text handling so nothing is lost
        console.log("🔍 Unhandled JSON message, falling back to raw text processing");
        processRawText(data);
        return;
      } catch (e) {
        console.log("🔍 Failed to parse as JSON, processing as raw text:", e);
        processRawText(data);
        return;
      }
    }
    // -- NON-STRING FRAMES (Blob/ArrayBuffer) ----------------------------------
    try {
      // Browser WS messages can be Blob or ArrayBuffer
      if (typeof Blob !== "undefined" && data instanceof Blob) {
        data
          .text()
          .then((t: string) => {
            console.log("🔍 Converted Blob to text:", t.substring(0, 120));
            processWsFrame(t);
          })
          .catch((e: any) => {
            console.warn("⚠️ Failed to read Blob text:", e);
          });
        return;
      }
      if (data instanceof ArrayBuffer) {
        const text = new TextDecoder("utf-8").decode(data);
        console.log("🔍 Decoded ArrayBuffer to text:", text.substring(0, 120));
        processWsFrame(text);
        return;
      }
    } catch (e) {
      console.error("🚨 Failed to process non-string WebSocket data:", e);
    }
    // Last fallback: stringify and try as raw text
    try {
      const text = String(data ?? "");
      if (text) {
        processRawText(text);
      }
    } catch {
      // swallow
    }
  };
  

  /* -------------------- WebSocket Connection -------------------- */
  const scheduleReconnect = () => {
    if (reconnectTimerRef.current) {
      clearTimeout(reconnectTimerRef.current);
      reconnectTimerRef.current = null;
    }
    const attempt = reconnectAttemptsRef.current;
    const delay = Math.min(1000 * 2 ** attempt, 10000);
    reconnectTimerRef.current = setTimeout(() => {
      reconnectAttemptsRef.current += 1;
      connectWS();
    }, delay);
  };

  const scheduleEventsReconnect = () => {
    if (eventsReconnectTimerRef.current) {
      clearTimeout(eventsReconnectTimerRef.current);
      eventsReconnectTimerRef.current = null;
    }
    const attempt = eventsReconnectAttemptsRef.current;
    const delay = Math.min(1000 * 2 ** attempt, 10000);
    eventsReconnectTimerRef.current = setTimeout(() => {
      eventsReconnectAttemptsRef.current += 1;
      connectEventsWS();
    }, delay);
  };

  const scheduleNotificationsReconnect = () => {
    if (notificationsReconnectTimerRef.current) {
      clearTimeout(notificationsReconnectTimerRef.current);
      notificationsReconnectTimerRef.current = null;
    }
    const attempt = notificationsReconnectAttemptsRef.current;
    const delay = Math.min(1000 * 2 ** attempt, 10000);
    notificationsReconnectTimerRef.current = setTimeout(() => {
      notificationsReconnectAttemptsRef.current += 1;
      connectNotificationsWS();
    }, delay);
  };

  const connectWS = () => {
    if (
      wsRef.current &&
      (wsRef.current.readyState === WebSocket.OPEN ||
        wsRef.current.readyState === WebSocket.CONNECTING)
    )
      return;

    const ws = new WebSocket(`${WS_BASE}/ws/chat`);
    wsRef.current = ws;

    ws.onopen = () => {
      setIsWsConnected(true);
      reconnectAttemptsRef.current = 0;
      if (reconnectTimerRef.current) {
        clearTimeout(reconnectTimerRef.current);
        reconnectTimerRef.current = null;
      }
    };
    ws.onclose = () => {
      setIsWsConnected(false);
      scheduleReconnect();
    };
    ws.onerror = () => {
      setIsWsConnected(false);
      scheduleReconnect();
    };
    ws.onmessage = (ev) => {
      processWsFrame(ev.data);
    };
  };

  const connectEventsWS = () => {
    if (
      eventsWsRef.current &&
      (eventsWsRef.current.readyState === WebSocket.OPEN ||
        eventsWsRef.current.readyState === WebSocket.CONNECTING)
    )
      return;

    const eventsWs = new WebSocket(`${WS_BASE}/ws/events?channel=all`);
    eventsWsRef.current = eventsWs;

    eventsWs.onopen = () => {
      setIsEventsWsConnected(true);
      eventsReconnectAttemptsRef.current = 0;
      if (eventsReconnectTimerRef.current) {
        clearTimeout(eventsReconnectTimerRef.current);
        eventsReconnectTimerRef.current = null;
      }
      console.log("🔍 Events WebSocket connected");
    };
    eventsWs.onclose = () => {
      setIsEventsWsConnected(false);
      scheduleEventsReconnect();
      console.log("🔍 Events WebSocket disconnected");
    };
    eventsWs.onerror = () => {
      setIsEventsWsConnected(false);
      scheduleEventsReconnect();
      console.log("🔍 Events WebSocket error");
    };
    eventsWs.onmessage = (ev) => {
      processEventsMessage(ev.data);
    };
  };

  const connectNotificationsWS = () => {
    if (
      notificationsWsRef.current &&
      (notificationsWsRef.current.readyState === WebSocket.OPEN ||
        notificationsWsRef.current.readyState === WebSocket.CONNECTING)
    )
      return;

    const notificationsWs = new WebSocket(
      `${WS_BASE}/ws/notifications?format=json&limit=50`
    );
    notificationsWsRef.current = notificationsWs;

    notificationsWs.onopen = () => {
      setIsNotificationsWsConnected(true);
      notificationsReconnectAttemptsRef.current = 0;
      if (notificationsReconnectTimerRef.current) {
        clearTimeout(notificationsReconnectTimerRef.current);
        notificationsReconnectTimerRef.current = null;
      }
      console.log("🔍 Notifications WebSocket connected");
    };
    notificationsWs.onclose = () => {
      setIsNotificationsWsConnected(false);
      scheduleNotificationsReconnect();
      console.log("🔍 Notifications WebSocket disconnected");
    };
    notificationsWs.onerror = () => {
      setIsNotificationsWsConnected(false);
      scheduleNotificationsReconnect();
      console.log("🔍 Notifications WebSocket error");
    };
    notificationsWs.onmessage = (ev) => {
      processNotificationsMessage(ev.data);
    };
  };

  useEffect(() => {
    connectWS();
    connectEventsWS();
    connectNotificationsWS();
    return () => {
      try {
        wsRef.current?.close();
        eventsWsRef.current?.close();
        notificationsWsRef.current?.close();
      } catch {}
      if (reconnectTimerRef.current) {
        clearTimeout(reconnectTimerRef.current);
        reconnectTimerRef.current = null;
      }
      if (eventsReconnectTimerRef.current) {
        clearTimeout(eventsReconnectTimerRef.current);
        eventsReconnectTimerRef.current = null;
      }
      if (notificationsReconnectTimerRef.current) {
        clearTimeout(notificationsReconnectTimerRef.current);
        notificationsReconnectTimerRef.current = null;
      }
      // Clean up debounced publish timeouts
      if (debouncedPublishRef.current) {
        clearTimeout(debouncedPublishRef.current);
        debouncedPublishRef.current = null;
      }
      if (debouncedBgPublishRef.current) {
        clearTimeout(debouncedBgPublishRef.current);
        debouncedBgPublishRef.current = null;
      }
    };
  }, []);

  /* -------------------- Reset Helpers -------------------- */
  // --- Robust answer extractor for 'final' WS messages (new + legacy shapes) ---
  // function extractAnswerFromFinalPayload(payload: any): string | null {
  //   if (!payload || typeof payload !== "object") return null;
  //   // 1) Preferred convenience field from the server patch
  //   const am = (payload as any).answer_markdown;
  //   if (typeof am === "string" && am.trim()) return am;
  //   // 2) Sometimes servers return string output directly
  //   const out = (payload as any).output;
  //   if (typeof out === "string" && out.trim()) return out;
  //   // 3) If output is an object, check nested 'result' (string or dict)
  //   if (out && typeof out === "object") {
  //     const res = (out as any).result;
  //     if (typeof res === "string" && res.trim()) return res;
  //     if (res && typeof res === "object") {
  //       for (const k of ["markdown", "answer", "text", "content"]) {
  //         const v = (res as any)[k];
  //         if (typeof v === "string" && v.trim()) return v;
  //       }
  //     }
  //     // 4) Fallback to common top-level keys inside output
  //     for (const k of ["markdown", "answer", "text", "content"]) {
  //       const v = (out as any)[k];
  //       if (typeof v === "string" && v.trim()) return v;
  //     }
  //   }
  //   return null;
  // }


  function extractAnswerFromFinalPayload(payload: any): string | null {
  if (!payload || typeof payload !== "object") return null;
  const out = (payload as any).output;
  if (typeof out === "string" && out.trim()) return out;
  if (out && typeof out === "object") {
    const res = (out as any).result;
    if (typeof res === "string" && res.trim()) return res;
    if (res && typeof res === "object") {
      for (const k of ["answer", "text", "content"]) {
        const v = (res as any)[k];
        if (typeof v === "string" && v.trim()) return v;
      }
    }
    for (const k of ["answer", "text", "content"]) {
      const v = (out as any)[k];
      if (typeof v === "string" && v.trim()) return v;
    }
  }
  return null;
}
  

  const resetSessionId = () => {
    try {
      localStorage.removeItem(SESSION_STORAGE_KEY);
    } catch {}
    sessionIdRef.current = getStableSessionId();
  };

  const handleResetCommand = async () => {
    setLogs((prev) => [
      ...prev,
      {
        id: Date.now().toString(),
        timestamp: new Date().toLocaleTimeString(),
        level: "info",
        source: "Client",
        message: "Reset requested by user",
      },
    ]);

    setAssistantText("");
    setIsStreaming(false);
    setLogs([]);
    clearFlow();
    setIsProcessing(false);
    resetSessionId();

    try {
      if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
        connectWS();
        await new Promise((r) => setTimeout(r, 150));
      }
      // wsRef.current?.send(JSON.stringify({ session_id: sessionIdRef.current, user_input: RESET_COMMAND }));
    } catch {}
  };

  /* -------------------- Send Query -------------------- */
  const handleSendQuery = async () => {
    const q = networkQuery.trim();
    if (!q) return;
    setNetworkQuery("");

    if (q.toLowerCase() === RESET_COMMAND) {
      await handleResetCommand();
      return;
    }

    setLogs((prev) => [
      ...prev,
      {
        id: Date.now().toString(),
        timestamp: new Date().toLocaleTimeString(),
        level: "info",
        source: "User",
        message: `Query: ${q}`,
      },
    ]);

    setIsProcessing(true);
    setIsStreaming(false);
    setAssistantText("");
    resetFlow(null);

    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
      connectWS();
      await new Promise((r) => setTimeout(r, 150));
    }

    try {
      wsRef.current?.send(
        JSON.stringify({ session_id: sessionIdRef.current, user_input: q })
      );
    } catch {
      setLogs((prev) => [
        ...prev,
        {
          id: Date.now().toString(),
          timestamp: new Date().toLocaleTimeString(),
          level: "error",
          source: "System",
          message: "Failed to send query over WebSocket.",
        },
      ]);
      setIsProcessing(false);
      setIsStreaming(false);
    }
  };

  // --- Server call to clear chat history for the current session ---
const clearChatHistoryServer = useCallback(async (): Promise<boolean> => {
  try {
    const res = await fetch(`${HTTP_BASE}/history/reset`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionIdRef.current }),
    });
    const json = await res.json();
    if (json?.ok) {
      setLogs(prev => [
        ...prev,
        {
          id: Date.now().toString(),
          timestamp: new Date().toLocaleTimeString(),
          level: "success",
          source: "Client",
          message: `Chat history cleared for session: ${json.session_id}`,
        },
      ]);
      return true;
    }
    setLogs(prev => [
      ...prev,
      {
        id: Date.now().toString(),
        timestamp: new Date().toLocaleTimeString(),
        level: "error",
        source: "System",
        message: `Failed to clear chat history: ${json?.error || res.statusText}`,
      },
    ]);
    return false;
  } catch (e: any) {
    setLogs(prev => [
      ...prev,
      {
        id: Date.now().toString(),
        timestamp: new Date().toLocaleTimeString(),
        level: "error",
        source: "System",
        message: `Clear history request failed: ${String(e)}`,
      },
    ]);
    return false;
  }
}, []);

// --- Click handler that clears server + local UI (keeps session id) ---
const handleClearChatClick = useCallback(async () => {
  if (isProcessing) return; // avoid clearing mid-run
  const ok = await clearChatHistoryServer();
  if (ok) {
    setAssistantText("");
    setIsStreaming(false);
    setLogs([]);
    clearFlow();         // your existing helper to clear diagram state
    setIsProcessing(false);
      toast.success("Chat history cleared successfully.",{
        icon: <CheckCircle className="w-5 h-5 text-green-500" />  
      });
  }
  else{
    toast.error("Failed to clear chat history. See logs for details.",
      {
        icon: <XCircle className="w-5 h-5 text-red-500" />,
      }
    );
  }
}, [clearChatHistoryServer, isProcessing, clearFlow]);

  /* -------------------- Render -------------------- */
  return (
    <motion.div
      className="min-h-screen flex flex-col space-y-2 relative overflow-hidden bg-gradient-to-br from-slate-900 via-sky-950 to-blue-950 w-full"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.8, ease: "easeOut" }}
    >

      {/* Animated Glow Effect Layer */}
      <motion.div
        className="fixed inset-0 z-0 opacity-50 bg-radial-gradient-blue pointer-events-none"
        initial={{ scale: 1 }}
        animate={{ scale: 1.05 }}
        transition={{
          repeat: Infinity,
          repeatType: "reverse",
          duration: 10,
          ease: "easeInOut",
        }}
        style={{
          background:
            "radial-gradient(circle at center, rgba(14, 165, 233, 0.2), transparent 50%)",
        }}
      />
      {/* Main Content with Tabs */}
      <motion.main
        className="flex-1 mt-2 px-2 relative z-10"
        initial={{ y: 50, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        transition={{ duration: 0.8, delay: 0.8, ease: "easeOut" }}
      >
          <Tabs
            value={activeTab}
            onValueChange={setActiveTab}
            className="w-full h-full"
          >
            <motion.div
              initial={{ scale: 0.9, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              transition={{ duration: 0.6, delay: 1.0 }}
              className="mb-8"
            >
              <TabsList className="grid w-full grid-cols-2 bg-blue-950/20 backdrop-blur-md border-blue-500/30 px-2 gap-2 rounded-xl shadow-2xl shadow-blue-500/10">
                <TabsTrigger
                  value="autonomous"
                  className="relative group data-[state=active]:bg-sky-500/20 data-[state=active]:text-sky-300 text-blue-200/80 hover:text-blue-100 text-lg font-semibold rounded-lg transition-all duration-300 p-2 overflow-hidden"
                >
                  <motion.span
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                    transition={{ duration: 0.2 }}
                    className="relative z-10"
                  >
                    X-Agentic Service Operations
                  </motion.span>

                  {/* Neon hover effect */}
                  <motion.div
                    className="absolute bottom-0 left-0 right-0 h-0.5 bg-gradient-to-r from-transparent via-sky-400 to-transparent"
                    initial={{ scaleX: 0, opacity: 0 }}
                    whileHover={{ scaleX: 1, opacity: 1 }}
                    transition={{ duration: 0.3, ease: "easeInOut" }}
                  />

                  {/* Silver underline for active state */}
                  {activeTab === "autonomous" && (
                    <motion.div
                      className="absolute bottom-0 left-0 right-0 h-0.5 bg-gradient-to-r from-transparent via-slate-300 to-transparent"
                      initial={{ scaleX: 0 }}
                      animate={{ scaleX: 1 }}
                      exit={{ scaleX: 0 }}
                      transition={{ duration: 0.4, ease: "easeInOut" }}
                    />
                  )}

                  {/* Glow effect on hover */}
                  <motion.div
                    className="absolute inset-0 bg-gradient-to-r from-sky-500/10 via-sky-400/20 to-sky-500/10 rounded-lg"
                    initial={{ opacity: 0 }}
                    whileHover={{ opacity: 1 }}
                    transition={{ duration: 0.3 }}
                  />

                  {/* Active state glow */}
                  {activeTab === "autonomous" && (
                    <motion.div
                      className="absolute inset-0 bg-gradient-to-r from-sky-500/20 via-sky-400/30 to-sky-500/20 rounded-lg"
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      exit={{ opacity: 0 }}
                      transition={{ duration: 0.3 }}
                    />
                  )}
                </TabsTrigger>

                <TabsTrigger
                  value="agentic"
                  className="relative group data-[state=active]:bg-sky-500/20 data-[state=active]:text-sky-300 text-blue-200/80 hover:text-blue-100 text-lg font-semibold rounded-lg transition-all duration-300 p-2 overflow-hidden"
                >
                  <motion.span
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                    transition={{ duration: 0.2 }}
                    className="relative z-10"
                  >
                    X-Agentic Service Operations - User Prompt
                  </motion.span>

                  {/* Neon hover effect */}
                  <motion.div
                    className="absolute bottom-0 left-0 right-0 h-0.5 bg-gradient-to-r from-transparent via-sky-400 to-transparent"
                    initial={{ scaleX: 0, opacity: 0 }}
                    whileHover={{ scaleX: 1, opacity: 1 }}
                    transition={{ duration: 0.3, ease: "easeInOut" }}
                  />

                  {/* Silver underline for active state */}
                  {activeTab === "agentic" && (
                    <motion.div
                      className="absolute bottom-0 left-0 right-0 h-0.5 bg-gradient-to-r from-transparent via-slate-300 to-transparent"
                      initial={{ scaleX: 0 }}
                      animate={{ scaleX: 1 }}
                      exit={{ scaleX: 0 }}
                      transition={{ duration: 0.4, ease: "easeInOut" }}
                    />
                  )}

                  {/* Glow effect on hover */}
                  <motion.div
                    className="absolute inset-0 bg-gradient-to-r from-sky-500/10 via-sky-400/20 to-sky-500/10 rounded-lg"
                    initial={{ opacity: 0 }}
                    whileHover={{ opacity: 1 }}
                    transition={{ duration: 0.3 }}
                  />

                  {/* Active state glow */}
                  {activeTab === "agentic" && (
                    <motion.div
                      className="absolute inset-0 bg-gradient-to-r from-sky-500/20 via-sky-400/30 to-sky-500/20 rounded-lg"
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      exit={{ opacity: 0 }}
                      transition={{ duration: 0.3 }}
                    />
                  )}
                </TabsTrigger>
              </TabsList>
            </motion.div>

            <TabsContent
              value="autonomous"
              className="h-full relative top-[-20px]"
            >
              <motion.div
                key="autonomous"
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -20 }}
                transition={{ duration: 0.5, ease: "easeInOut" }}
              >

                <AutonomousAgenticView
                  nodeUpdates={backgroundNodeUpdates}
                  edgeUpdates={backgroundEdgeUpdates}
                  requestId={backgroundRequestId}
                  logs={backgroundLogs}
                  notifications={notifications}
                  simInfo={simInfo}
                  simBusy={simBusy}
                  simStatus={simStatus}
                  setSimInfo={setSimInfo}
                  setSimStatus={setSimStatus}
                  setSimBusy={setSimBusy}
                  startSimulator={startSimulator}
                  stopSimulator={stopSimulator}
                  fetchSimStatus={fetchSimStatus}
                />
              </motion.div>
            </TabsContent>

            <TabsContent value="agentic" className="h-full relative top-[-20px]">
  <motion.div
    key="agentic"
    initial={{ opacity: 0, y: 20 }}
    animate={{ opacity: 1, y: 0 }}
    exit={{ opacity: 0, y: -20 }}
    transition={{ duration: 0.5, ease: "easeInOut" }}
  >

    <AgenticQueryView
      networkQuery={networkQuery}
      setNetworkQuery={setNetworkQuery}
      isProcessing={isProcessing}
      handleClearChatClick={handleClearChatClick}
      handleSendQuery={handleSendQuery}
      nodeUpdates={nodeUpdates}
      edgeUpdates={edgeUpdates}
      requestId={requestId}
      assistantText={assistantText}
      setAssistantText={setAssistantText}
      isStreaming={isStreaming}
      logs={logs}
    />
  </motion.div>
</TabsContent>
          </Tabs>
    
      </motion.main>
    </motion.div>
  );
};

export default Index;