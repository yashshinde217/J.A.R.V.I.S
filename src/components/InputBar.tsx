// src/components/InputBar.tsx
// Minimalist borderless input bar — fades in above the Orb on summon

import { useRef, useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";

interface InputBarProps {
  visible: boolean;
  onSubmit: (value: string) => void;
  onDismiss: () => void;
  pendingApproval: string | null;
  onApprove: () => void;
  onDeny: () => void;
  isProcessing: boolean;
}

export function InputBar({
  visible,
  onSubmit,
  onDismiss,
  pendingApproval,
  onApprove,
  onDeny,
  isProcessing,
}: InputBarProps) {
  const [value, setValue] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (visible) {
      setTimeout(() => inputRef.current?.focus(), 200);
    } else {
      setValue("");
    }
  }, [visible]);

  const handleKey = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && value.trim() && !isProcessing) {
      onSubmit(value.trim());
      setValue("");
    }
    if (e.key === "Escape") {
      onDismiss();
    }
  };

  return (
    <AnimatePresence>
      {visible && (
        <motion.div
          initial={{ opacity: 0, y: 12, scale: 0.97 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          exit={{ opacity: 0, y: 8, scale: 0.97 }}
          transition={{ duration: 0.3, ease: [0.16, 1, 0.3, 1] }}
          className="absolute"
          style={{
            bottom: "calc(50% - 80px)",
            right: "calc(10% - 10px)",
            width: "360px",
            transform: "translateX(-50%)",
          }}
        >
          {/* Approval gate UI */}
          <AnimatePresence>
            {pendingApproval && (
              <motion.div
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                className="mb-3 rounded-lg border border-red-500/50 bg-black/70
                           backdrop-blur-md p-3"
              >
                <p className="text-red-400 text-[10px] tracking-widest uppercase mb-1">
                  ⚠️ Destructive Command
                </p>
                <p className="text-white/70 text-[11px] font-mono mb-3 break-all">
                  {pendingApproval}
                </p>
                <div className="flex gap-2">
                  <button
                    onClick={onApprove}
                    className="flex-1 py-1.5 rounded bg-red-600/80 hover:bg-red-500
                               text-white text-[11px] font-bold tracking-widest
                               border border-red-400/40 transition-colors"
                  >
                    APPROVE
                  </button>
                  <button
                    onClick={onDeny}
                    className="flex-1 py-1.5 rounded bg-white/5 hover:bg-white/10
                               text-white/60 text-[11px] tracking-widest
                               border border-white/10 transition-colors"
                  >
                    DENY
                  </button>
                </div>
              </motion.div>
            )}
          </AnimatePresence>

          {/* Main input */}
          <div
            className="flex items-center gap-3 rounded-xl px-4 py-3
                       border border-cyan-500/25 bg-black/55 backdrop-blur-xl
                       shadow-[0_0_30px_rgba(0,229,255,0.08)]"
          >
            {/* Animated prompt indicator */}
            <motion.div
              animate={{ opacity: isProcessing ? [1, 0.2, 1] : 1 }}
              transition={{ repeat: Infinity, duration: 1.2, ease: "easeInOut" }}
              className="w-1.5 h-4 rounded-sm bg-cyan-400 flex-shrink-0"
            />

            <input
              ref={inputRef}
              value={value}
              onChange={(e) => setValue(e.target.value)}
              onKeyDown={handleKey}
              disabled={isProcessing || !!pendingApproval}
              placeholder={isProcessing ? "Processing…" : "Command or ask J.A.R.V.I.S."}
              className="flex-1 bg-transparent text-[13px] text-white/90
                         placeholder:text-white/25 outline-none
                         font-mono tracking-wide caret-cyan-400
                         disabled:opacity-40"
              spellCheck={false}
              autoComplete="off"
            />

            {value && (
              <motion.span
                initial={{ opacity: 0, scale: 0.8 }}
                animate={{ opacity: 1, scale: 1 }}
                className="text-white/25 text-[10px] select-none"
              >
                ↵
              </motion.span>
            )}
          </div>

          {/* Hint */}
          <p className="text-center text-white/20 text-[9px] tracking-widest mt-2 uppercase">
            Alt+Space to dismiss · Esc to close
          </p>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
