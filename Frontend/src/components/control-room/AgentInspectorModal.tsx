'use client';

import React, { useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { AgentNode } from '@/types/research';
import {
  X,
  Clock,
  Database,
  Terminal,
  AlertTriangle,
  FileText,
  Activity,
  Layers,
  CheckCircle2,
  Cpu,
  ArrowRight,
} from 'lucide-react';

interface AgentInspectorProps {
  agent: AgentNode | undefined;
  onClose: () => void;
}

export const AgentInspectorModal: React.FC<AgentInspectorProps> = ({ agent, onClose }) => {
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [onClose]);

  if (!agent) return null;

  return (
    <AnimatePresence>
      <motion.div
        role="dialog"
        aria-modal="true"
        aria-labelledby="agent-inspector-title"
        className="fixed inset-0 z-50 bg-slate-950/30 backdrop-blur-sm flex items-center justify-center p-4 sm:p-6"
        onClick={onClose}
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        transition={{ duration: 0.18 }}
      >
        <motion.div
          className="bg-white rounded-2xl border border-slate-200/90 shadow-floating max-w-2xl w-full overflow-hidden flex flex-col max-h-[88vh]"
          onClick={(e) => e.stopPropagation()}
          initial={{ opacity: 0, y: 16, scale: 0.98 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          exit={{ opacity: 0, y: 12, scale: 0.98 }}
          transition={{ duration: 0.22, ease: [0.16, 1, 0.3, 1] }}
        >
          {/* Header Bar */}
          <div className="p-6 border-b border-slate-100 flex items-start justify-between bg-gradient-to-r from-slate-50/80 via-white to-slate-50/50">
            <div className="flex items-start gap-3.5">
              <div className="w-10 h-10 rounded-xl bg-blue-600 text-white flex items-center justify-center shadow-xs shrink-0 mt-0.5">
                <Cpu className="w-5 h-5" />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs px-2 py-0.5 rounded bg-blue-50 text-blue-700 font-bold border border-blue-200/70">
                    {agent.id}
                  </span>
                  <span
                    className={`text-xs px-2.5 py-0.5 rounded-full font-medium capitalize border ${
                      agent.status === 'completed'
                        ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                        : agent.status === 'running'
                        ? 'bg-blue-50 text-blue-700 border-blue-200 animate-pulse'
                        : 'bg-slate-100 text-slate-600 border-slate-200'
                    }`}
                  >
                    {agent.status}
                  </span>
                  <span className="text-xs text-slate-400 font-mono hidden sm:inline">&bull; {agent.stage.replace('_', ' ')}</span>
                </div>
                <h3 id="agent-inspector-title" className="text-base font-bold text-slate-900 mt-1">
                  {agent.name}
                </h3>
                <p className="text-xs text-slate-500 font-medium">{agent.role}</p>
              </div>
            </div>

            <button
              onClick={onClose}
              aria-label="Close inspector dossier"
              className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Dossier Body */}
          <div className="p-6 overflow-y-auto space-y-5 text-xs text-slate-700 divide-y divide-slate-100">
            {/* Task Directive */}
            <div className="space-y-1.5 pt-1">
              <div className="text-[11px] font-mono uppercase tracking-wider text-slate-400 font-semibold flex items-center gap-1.5">
                <Activity className="w-3.5 h-3.5 text-blue-600" /> Assigned Directive & Scope
              </div>
              <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200/70 text-slate-900 font-medium leading-relaxed">
                {agent.task}
              </div>
            </div>

            {/* Execution Findings Summary */}
            <div className="pt-4 space-y-1.5">
              <div className="text-[11px] font-mono uppercase tracking-wider text-slate-400 font-semibold flex items-center gap-1.5">
                <FileText className="w-3.5 h-3.5 text-indigo-600" /> Synthesis & Analytical Findings
              </div>
              <div className="p-3.5 rounded-xl bg-indigo-50/30 border border-indigo-100 text-slate-800 leading-relaxed font-normal">
                {agent.summary || 'Agent is actively synthesizing retrieved evidence packets...'}
              </div>
            </div>

            {/* Performance Telemetry */}
            <div className="pt-4 grid grid-cols-2 gap-3">
              <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200/70 flex items-center gap-3">
                <div className="w-8 h-8 rounded-lg bg-white border border-slate-200 flex items-center justify-center text-slate-500">
                  <Clock className="w-4 h-4" />
                </div>
                <div>
                  <div className="text-[10px] text-slate-400 uppercase font-mono font-medium">Duration</div>
                  <div className="font-mono text-xs font-bold text-slate-900 mt-0.5">
                    {agent.durationMs > 0 ? `${(agent.durationMs / 1000).toFixed(1)}s` : 'Active'}
                  </div>
                </div>
              </div>

              <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200/70 flex items-center gap-3">
                <div className="w-8 h-8 rounded-lg bg-white border border-slate-200 flex items-center justify-center text-slate-500">
                  <Database className="w-4 h-4" />
                </div>
                <div>
                  <div className="text-[10px] text-slate-400 uppercase font-mono font-medium">Evidence Yield</div>
                  <div className="font-mono text-xs font-bold text-slate-900 mt-0.5">
                    {agent.evidenceProduced?.length || 0} source records
                  </div>
                </div>
              </div>
            </div>

            {/* Tool Executions Trace */}
            {agent.toolCalls && agent.toolCalls.length > 0 && (
              <div className="pt-4 space-y-2">
                <div className="text-[11px] font-mono uppercase tracking-wider text-slate-400 font-semibold flex items-center justify-between">
                  <span className="flex items-center gap-1.5">
                    <Terminal className="w-3.5 h-3.5 text-slate-500" /> Tool Calls & Query Traces
                  </span>
                  <span className="text-[10px] text-blue-600 bg-blue-50 px-2 py-0.5 rounded font-bold border border-blue-200/60">
                    {agent.toolCalls.length} Executed
                  </span>
                </div>
                <div className="space-y-2 max-h-48 overflow-y-auto">
                  {agent.toolCalls.map((tc, idx) => (
                    <div
                      key={idx}
                      className="p-3 rounded-xl border border-slate-200 bg-slate-50/70 font-mono text-[11px]"
                    >
                      <div className="flex items-center justify-between text-blue-700 font-bold mb-1">
                        <span>{tc.tool}</span>
                        <span className="text-slate-500 font-normal text-[10px]">
                          {tc.resultsFound} records parsed
                        </span>
                      </div>
                      <div className="text-slate-600 text-[10.5px]">
                        Query: &quot;{tc.query}&quot;
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Declared Limitations */}
            {agent.limitations && (
              <div className="pt-4 space-y-1.5">
                <div className="text-[11px] font-mono uppercase tracking-wider text-amber-700 font-semibold flex items-center gap-1.5">
                  <AlertTriangle className="w-3.5 h-3.5 text-amber-600" /> Declared Limitations & Scope Constraints
                </div>
                <div className="p-3 rounded-xl bg-amber-50/60 border border-amber-200 text-amber-900 text-[11px] leading-relaxed">
                  {agent.limitations}
                </div>
              </div>
            )}
          </div>

          {/* Footer */}
          <div className="p-4 px-6 border-t border-slate-100 bg-slate-50/50 flex items-center justify-between">
            <span className="text-[11px] text-slate-400 font-mono">
              Press <kbd className="px-1.5 py-0.5 bg-white border border-slate-200 rounded text-slate-600 font-mono text-[10px]">Esc</kbd> to close
            </span>
            <button
              onClick={onClose}
              className="px-4 py-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold transition-colors"
            >
              Done Inspecting
            </button>
          </div>
        </motion.div>
      </motion.div>
    </AnimatePresence>
  );
};
