// src/hooks/useJarvisAPI.ts
// Connects the HUD to the J.A.R.V.I.S. FastAPI Local Agent

import { useState, useCallback } from "react";

const AGENT_URL = "http://127.0.0.1:8000";
const TOKEN = "jarvis-dev-token"; // matches AGENT_SECRET_TOKEN in .env

export type OrbState = "idle" | "listening" | "thinking" | "executing" | "alert";

export interface LogEntry {
  id: number;
  type: "input" | "output" | "error" | "system";
  text: string;
  timestamp: string;
}

let logCounter = 0;
const makeLog = (type: LogEntry["type"], text: string): LogEntry => ({
  id: ++logCounter,
  type,
  text,
  timestamp: new Date().toLocaleTimeString("en-US", { hour12: false }),
});

export function useJarvisAPI() {
  const [orbState, setOrbState] = useState<OrbState>("idle");
  const [logs, setLogs] = useState<LogEntry[]>([
    makeLog("system", "J.A.R.V.I.S. KINETIC CORE ONLINE"),
    makeLog("system", "Neural bridge established — awaiting input"),
  ]);
  const [pendingApproval, setPendingApproval] = useState<string | null>(null);

  const addLog = useCallback((type: LogEntry["type"], text: string) => {
    setLogs((prev) => [...prev.slice(-49), makeLog(type, text)]);
  }, []);

  const headers = {
    Authorization: `Bearer ${TOKEN}`,
    "Content-Type": "application/json",
  };

  /** Send a chat message to the Brain */
  const sendChat = useCallback(
    async (message: string, history: { user: string; assistant: string }[] = []) => {
      setOrbState("thinking");
      addLog("input", `> ${message}`);
      try {
        const res = await fetch(`${AGENT_URL}/chat`, {
          method: "POST",
          headers,
          body: JSON.stringify({ message, history }),
        });
        const data = await res.json();
        const reply = data.reply ?? "No response";
        addLog("output", reply);
        setOrbState("idle");
        return reply;
      } catch (e) {
        addLog("error", `Network error: ${e}`);
        setOrbState("alert");
        setTimeout(() => setOrbState("idle"), 3000);
        return null;
      }
    },
    [addLog]
  );

  /** Execute a terminal command via the Local Agent */
  const executeCommand = useCallback(
    async (command: string, selfCorrect = true) => {
      // Check for destructive pattern first — show alert state
      const destructive = /\b(del |rm |rmdir|format |shutdown|reg delete)\b/i.test(command);
      if (destructive) {
        setOrbState("alert");
        addLog("system", `⚠️ DESTRUCTIVE COMMAND: ${command}`);
        setPendingApproval(command);
        return null; // UI must call approveCommand() or denyCommand()
      }

      setOrbState("thinking");
      addLog("input", `$ ${command}`);

      try {
        const res = await fetch(`${AGENT_URL}/execute`, {
          method: "POST",
          headers,
          body: JSON.stringify({
            command,
            self_correct: selfCorrect,
            context: command,
          }),
        });
        const data = await res.json();

        setOrbState("executing");
        if (data.stdout) addLog("output", data.stdout);
        if (data.stderr && !data.success) addLog("error", data.stderr);
        if (data.corrections?.length) {
          addLog("system", `🔄 Self-corrected in ${data.corrections.length} attempt(s)`);
        }

        setTimeout(() => setOrbState("idle"), 1500);
        return data;
      } catch (e) {
        addLog("error", `Agent unreachable: ${e}`);
        setOrbState("alert");
        setTimeout(() => setOrbState("idle"), 3000);
        return null;
      }
    },
    [addLog]
  );

  /** Approve a pending destructive command */
  const approveCommand = useCallback(async () => {
    if (!pendingApproval) return;
    const cmd = pendingApproval;
    setPendingApproval(null);
    setOrbState("executing");
    addLog("system", `✅ Approved: ${cmd}`);
    try {
      const res = await fetch(`${AGENT_URL}/execute`, {
        method: "POST",
        headers,
        body: JSON.stringify({ command: cmd, require_approval: true }),
      });
      const data = await res.json();
      if (data.stdout) addLog("output", data.stdout);
      if (data.stderr) addLog("error", data.stderr);
    } catch (e) {
      addLog("error", `Execution failed: ${e}`);
    }
    setTimeout(() => setOrbState("idle"), 1500);
  }, [pendingApproval, addLog]);

  const denyCommand = useCallback(() => {
    addLog("system", `❌ Denied: ${pendingApproval}`);
    setPendingApproval(null);
    setOrbState("idle");
  }, [pendingApproval, addLog]);

  /** Execute a registered skill */
  const executeSkill = useCallback(
    async (skillName: string, kwargs: Record<string, unknown> = {}) => {
      setOrbState("thinking");
      addLog("input", `[skill] ${skillName}`);
      try {
        const res = await fetch(`${AGENT_URL}/skills/execute`, {
          method: "POST",
          headers,
          body: JSON.stringify({ skill_name: skillName, kwargs }),
        });
        const data = await res.json();
        setOrbState("executing");
        addLog("output", JSON.stringify(data.result, null, 2));
        setTimeout(() => setOrbState("idle"), 1500);
        return data;
      } catch (e) {
        addLog("error", `Skill error: ${e}`);
        setOrbState("alert");
        setTimeout(() => setOrbState("idle"), 3000);
        return null;
      }
    },
    [addLog]
  );

  return {
    orbState,
    setOrbState,
    logs,
    addLog,
    pendingApproval,
    sendChat,
    executeCommand,
    approveCommand,
    denyCommand,
    executeSkill,
  };
}
