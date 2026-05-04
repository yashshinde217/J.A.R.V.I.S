// src/components/HoloLog.tsx
// Holographic terminal log — floats beside the Orb

import { useEffect, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import type { LogEntry } from "../hooks/useJarvisAPI";

interface HoloLogProps {
  logs: LogEntry[];
  visible: boolean;
}

const TYPE_STYLE: Record<LogEntry["type"], string> = {
  input:  "text-cyan-300 font-mono",
  output: "text-emerald-300 font-mono",
  error:  "text-red-400 font-mono",
  system: "text-amber-400/80 font-mono text-[10px] tracking-widest uppercase",
};

export function HoloLog({ logs, visible }: HoloLogProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [logs]);

  return (
    <AnimatePresence>
      {visible && (
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: 20 }}
          transition={{ duration: 0.35, ease: "easeOut" }}
          className="absolute right-[260px] bottom-[80px] w-[380px] max-h-[420px]
                     flex flex-col gap-[2px] overflow-hidden"
          style={{ pointerEvents: "none" }}
        >
          {/* Scan-line overlay */}
          <div
            className="absolute inset-0 pointer-events-none z-10"
            style={{
              background:
                "repeating-linear-gradient(0deg, transparent, transparent 2px, rgba(0,255,255,0.015) 2px, rgba(0,255,255,0.015) 4px)",
            }}
          />

          {/* Log entries */}
          <div className="flex flex-col gap-[3px] overflow-y-auto scrollbar-none px-3 py-3
                          rounded-lg border border-cyan-500/20
                          bg-black/40 backdrop-blur-md">
            <AnimatePresence initial={false}>
              {logs.slice(-18).map((log) => (
                <motion.div
                  key={log.id}
                  initial={{ opacity: 0, y: 6 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.2 }}
                  className={`text-[11px] leading-relaxed ${TYPE_STYLE[log.type]}`}
                >
                  <span className="text-white/25 text-[9px] mr-2 select-none">
                    {log.timestamp}
                  </span>
                  <span className="whitespace-pre-wrap break-all">{log.text}</span>
                </motion.div>
              ))}
            </AnimatePresence>
            <div ref={bottomRef} />
          </div>

          {/* Bottom fade */}
          <div className="absolute bottom-0 left-0 right-0 h-10 pointer-events-none
                          bg-gradient-to-t from-black/30 to-transparent rounded-b-lg" />
        </motion.div>
      )}
    </AnimatePresence>
  );
}
