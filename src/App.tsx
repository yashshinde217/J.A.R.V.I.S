// src/App.tsx
// J.A.R.V.I.S. Kinetic Core HUD — Main Orchestrator

import { useState, useEffect, useCallback, useRef } from "react";
import { Canvas } from "@react-three/fiber";
import { motion } from "framer-motion";

import { KineticOrb } from "./components/KineticOrb";
import { InputBar } from "./components/InputBar";
import { HoloLog } from "./components/HoloLog";
import { useJarvisAPI } from "./hooks/useJarvisAPI";

// Only use Tauri APIs when running inside the Tauri window
const IS_TAURI = typeof window !== "undefined" && "__TAURI_INTERNALS__" in window;

function isShellCommand(input: string): boolean {
  const cmdPatterns = /^(dir|ls|cd |mkdir|python|node|npm|pip|git|echo|type|cat|del |rm |move|copy|Get-|Set-|New-|Remove-|Invoke-|Write-)/i;
  return cmdPatterns.test(input.trim());
}

export default function App() {
  const [summoned, setSummoned] = useState(false);
  const chatHistory = useRef<{ user: string; assistant: string }[]>([]);

  const { orbState, logs, pendingApproval, sendChat, executeCommand, approveCommand, denyCommand } =
    useJarvisAPI();

  const triggerIgnoreCursor = useCallback((ignore: boolean) => {
    if (!IS_TAURI) return;
    import("@tauri-apps/api/core")
      .then(({ invoke }) => invoke("set_ignore_cursor_events", { ignore }))
      .catch(() => {});
  }, []);

  // Tauri hotkey event listener
  useEffect(() => {
    if (!IS_TAURI) return;
    let cleanup: (() => void) | null = null;
    import("@tauri-apps/api/event").then(({ listen }) => {
      listen("toggle-summon", () => {
        setSummoned((prev) => {
          triggerIgnoreCursor(prev); // if was summoned, now ignore; if dismissed, now capture
          return !prev;
        });
      }).then((fn) => { cleanup = fn; });
    });
    return () => { cleanup?.(); };
  }, [triggerIgnoreCursor]);

  // Browser fallback hotkey: Ctrl+Shift+J
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if ((IS_TAURI && e.ctrlKey && e.shiftKey && e.key === "J") ||
          (!IS_TAURI && e.ctrlKey && e.shiftKey && e.key === "J")) {
        setSummoned((prev) => !prev);
      }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, []);

  const handleSubmit = useCallback(async (input: string) => {
    setSummoned(false);
    triggerIgnoreCursor(true);
    if (isShellCommand(input)) {
      await executeCommand(input);
    } else {
      const reply = await sendChat(input, chatHistory.current);
      if (reply) {
        chatHistory.current = [...chatHistory.current.slice(-9), { user: input, assistant: reply }];
      }
    }
  }, [executeCommand, sendChat, triggerIgnoreCursor]);

  const handleDismiss = useCallback(() => {
    setSummoned(false);
    triggerIgnoreCursor(true);
  }, [triggerIgnoreCursor]);

  const isProcessing = orbState === "thinking" || orbState === "executing";

  return (
    <div
      className="fixed inset-0 overflow-hidden"
      style={{ background: IS_TAURI ? "transparent" : "#080c10", pointerEvents: "none" }}
    >
      <HoloLog logs={logs} visible={logs.length > 0} />

      <motion.div
        className="absolute"
        animate={{
          right: summoned ? "18%" : "3%",
          bottom: summoned ? "48%" : "5%",
        }}
        transition={{ type: "spring", stiffness: 140, damping: 22 }}
        style={{ width: 160, height: 160, pointerEvents: summoned ? "auto" : "none" }}
      >
        <motion.div
          className="absolute -top-6 left-1/2 -translate-x-1/2 text-[9px]
                     tracking-[0.25em] uppercase font-mono whitespace-nowrap"
          style={{ color: STATE_COLORS[orbState], opacity: 0.7 }}
        >
          {orbState}
        </motion.div>

        <Canvas
          camera={{ position: [0, 0, 3.2], fov: 45 }}
          gl={{ alpha: true, antialias: true }}
          style={{ background: "transparent" }}
        >
          <ambientLight intensity={0.15} />
          <pointLight position={[3, 3, 3]} intensity={1.2} />
          <pointLight position={[-3, -2, 2]} intensity={0.5} />
          <KineticOrb state={orbState} radius={1} />
        </Canvas>

        {!summoned && (
          <motion.div
            className="absolute inset-0 rounded-full cursor-pointer"
            style={{ pointerEvents: "auto" }}
            whileHover={{ scale: 1.06 }}
            whileTap={{ scale: 0.96 }}
            onClick={() => { setSummoned(true); triggerIgnoreCursor(false); }}
          />
        )}
      </motion.div>

      <div style={{ pointerEvents: summoned ? "auto" : "none" }}>
        <InputBar
          visible={summoned}
          onSubmit={handleSubmit}
          onDismiss={handleDismiss}
          pendingApproval={pendingApproval}
          onApprove={approveCommand}
          onDeny={denyCommand}
          isProcessing={isProcessing}
        />
      </div>

      {!IS_TAURI && (
        <p className="absolute bottom-3 left-1/2 -translate-x-1/2 text-white/25
                      text-[9px] tracking-widest uppercase font-mono pointer-events-none">
          Browser preview · Ctrl+Shift+J to summon · or click the orb
        </p>
      )}
    </div>
  );
}

const STATE_COLORS: Record<string, string> = {
  idle: "#00e5ff", listening: "#ffffff", thinking: "#ffc400",
  executing: "#00e676", alert: "#ff1744",
};
