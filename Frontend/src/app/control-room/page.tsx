'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { useResearch } from '@/context/ResearchContext';
import { PipelineVisualizer } from '@/components/control-room/PipelineVisualizer';
import { AgentInspectorModal } from '@/components/control-room/AgentInspectorModal';
import {
  Activity,
  Play,
  Square,
  RotateCcw,
  FileText,
  Clock,
  Database,
  ShieldCheck,
  Filter,
  CheckCircle2,
  AlertTriangle,
  Info,
  XCircle,
  Cpu,
  Layers,
  ArrowRight,
  ExternalLink,
} from 'lucide-react';

export default function ControlRoomPage() {
  const {
    activeRun,
    selectedAgentId,
    selectedAgent,
    setSelectedAgentId,
  } = useResearch();

  const [inspectorOpen, setInspectorOpen] = useState(false);
  const [logFilter, setLogFilter] = useState<'all' | 'info' | 'success' | 'warn' | 'error'>('all');

  if (!activeRun) {
    return (
      <div className="p-12 text-center bg-white rounded-2xl border border-slate-200 shadow-card max-w-lg mx-auto my-12">
        <div className="w-12 h-12 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center mx-auto mb-4 border border-indigo-100">
          <Activity className="w-6 h-6" />
        </div>
        <h3 className="text-sm font-bold text-slate-900">No Active Research Run Selected</h3>
        <p className="text-xs text-slate-500 mt-1.5 leading-relaxed">
          Select an ongoing session from the research archive or launch a new investigation.
        </p>
        <Link
          href="/new"
          className="mt-5 inline-flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 text-white text-xs font-semibold rounded-xl transition-all shadow-sm"
        >
          Initialize New Investigation
        </Link>
      </div>
    );
  }

  const handleSelectAgent = (agentId: string) => {
    setSelectedAgentId(agentId);
    setInspectorOpen(true);
  };

  const filteredLogs = activeRun.eventLogs.filter((log) => {
    if (logFilter === 'all') return true;
    return log.level === logFilter;
  });

  return (
    <div className="space-y-6">
      {/* Research Question Command Header */}
      <div className="bg-white border border-slate-200/90 rounded-2xl p-6 shadow-card">
        <div className="flex flex-wrap items-start justify-between gap-4 pb-5 border-b border-slate-100">
          <div className="space-y-1.5 max-w-3xl">
            <div className="flex items-center gap-2.5 flex-wrap">
              <span className="font-mono text-xs px-2.5 py-0.5 rounded-lg bg-indigo-50 text-indigo-700 font-bold border border-indigo-200/70">
                {activeRun.id}
              </span>
              <span
                className={`text-xs px-2.5 py-0.5 rounded-full font-semibold capitalize border ${
                  activeRun.status === 'completed'
                    ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                    : activeRun.status === 'in_progress'
                    ? 'bg-blue-50 text-blue-700 border-blue-200 animate-pulse'
                    : 'bg-rose-50 text-rose-700 border-rose-200'
                }`}
              >
                {activeRun.status.replace('_', ' ')}
              </span>
              <span className="text-xs text-slate-400 font-medium hidden sm:inline">&bull;</span>
              <span className="text-xs font-medium text-slate-500">Domain: {activeRun.targetDomain}</span>
            </div>

            <h2 className="text-lg md:text-xl font-bold text-slate-900 tracking-tight leading-snug">
              {activeRun.question}
            </h2>
          </div>

          {/* Interactive Orchestrator Controls */}
          <div className="flex items-center flex-wrap gap-2">
            <Link
              href="/report"
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold transition-colors"
            >
              <FileText className="w-3.5 h-3.5" />
              <span>View Report</span>
            </Link>
          </div>
        </div>

        {/* High-Precision Live Telemetry Metrics */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-5">
          <div className="p-3.5 rounded-xl bg-slate-50/80 border border-slate-200/70">
            <div className="text-[10px] font-mono uppercase tracking-wider text-slate-400 font-semibold">Active Stage</div>
            <div className="text-slate-900 font-bold text-sm mt-1 capitalize flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-blue-600 animate-pulse" />
              {activeRun.currentStage.replace('_', ' ')}
            </div>
          </div>

          <div className="p-3.5 rounded-xl bg-slate-50/80 border border-slate-200/70">
            <div className="text-[10px] font-mono uppercase tracking-wider text-slate-400 font-semibold">Evidence Corpus</div>
            <div className="text-slate-900 font-bold text-sm mt-1 font-mono">
              {activeRun.evidence?.length || 0} <span className="text-xs text-slate-500 font-sans font-normal">research passages</span>
            </div>
          </div>

          <div className="p-3.5 rounded-xl bg-slate-50/80 border border-slate-200/70">
            <div className="text-[10px] font-mono uppercase tracking-wider text-slate-400 font-semibold">Critic Flags</div>
            <div className="text-slate-900 font-bold text-sm mt-1 font-mono">
              {activeRun.criticReview ? activeRun.criticReview.unsupportedClaims.length + activeRun.criticReview.contradictions.length + activeRun.criticReview.missingEvidence.length + activeRun.criticReview.weakReasoning.length : 0} <span className="text-xs text-slate-500 font-sans font-normal">review notes</span>
            </div>
          </div>

          <div className="p-3.5 rounded-xl bg-slate-50/80 border border-slate-200/70">
            <div className="text-[10px] font-mono uppercase tracking-wider text-slate-400 font-semibold">Runtime Execution</div>
            <div className="text-slate-900 font-bold text-sm mt-1 font-mono">
              {activeRun.stats?.executionTimeSeconds || 0}s <span className="text-xs text-slate-500 font-sans font-normal">elapsed</span>
            </div>
          </div>
        </div>
      </div>

      {/* Flagship Interactive Pipeline & 3D Graph */}
      <PipelineVisualizer
        agents={activeRun.agents}
        currentStage={activeRun.currentStage}
        selectedAgentId={selectedAgentId}
        onSelectAgent={handleSelectAgent}
      />

      {/* Live Timeline & Orchestrator Telemetry Feed */}
      <div className="bg-white border border-slate-200/90 rounded-2xl p-6 shadow-card space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <Activity className="w-4 h-4 text-blue-600" />
              Event Timeline & Orchestrator Execution Log
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Completed execution events from the Python LangGraph backend.
            </p>
          </div>

          {/* Filter Pills */}
          <div className="flex items-center gap-1.5 text-xs font-mono">
            <Filter className="w-3.5 h-3.5 text-slate-400 mr-1" />
            {(['all', 'info', 'success', 'warn', 'error'] as const).map((filter) => (
              <button
                key={filter}
                onClick={() => setLogFilter(filter)}
                className={`px-2.5 py-1 rounded-md text-[11px] font-semibold capitalize transition-all border ${
                  logFilter === filter
                    ? 'bg-blue-600 text-white border-blue-600 shadow-xs'
                    : 'bg-slate-50 text-slate-600 border-slate-200 hover:bg-slate-100'
                }`}
              >
                {filter}
              </button>
            ))}
          </div>
        </div>

        <div className="border border-slate-200 rounded-xl overflow-hidden divide-y divide-slate-100 max-h-80 overflow-y-auto bg-slate-50/20">
          {filteredLogs.length === 0 ? (
            <div className="p-8 text-center text-xs text-slate-400 font-mono">
              No log events matching filter &quot;{logFilter}&quot;.
            </div>
          ) : (
            filteredLogs.map((log) => {
              return (
                <div key={log.id} className="p-3.5 text-xs flex items-start gap-3.5 hover:bg-white transition-colors">
                  <span className="font-mono text-[11px] text-slate-400 shrink-0 mt-0.5">
                    {log.timestamp}
                  </span>

                  <div className="shrink-0 mt-0.5">
                    {log.level === 'success' && <CheckCircle2 className="w-4 h-4 text-emerald-600" />}
                    {log.level === 'warn' && <AlertTriangle className="w-4 h-4 text-amber-600" />}
                    {log.level === 'error' && <XCircle className="w-4 h-4 text-rose-600" />}
                    {log.level === 'info' && <Info className="w-4 h-4 text-blue-600" />}
                  </div>

                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1 flex-wrap">
                      <span className="font-mono text-[10px] uppercase font-bold text-slate-600 px-1.5 py-0.2 rounded bg-slate-100 border border-slate-200/60">
                        {log.stage.replace('_', ' ')}
                      </span>
                      {log.agentId && (
                        <button
                          onClick={() => handleSelectAgent(log.agentId!)}
                          className="font-mono text-[10px] text-blue-600 font-bold hover:underline"
                        >
                          [{log.agentId}]
                        </button>
                      )}
                    </div>
                    <p className="text-slate-800 font-normal leading-relaxed">{log.message}</p>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>

      {/* Agent Inspector Dossier Modal */}
      {inspectorOpen && (
        <AgentInspectorModal
          agent={selectedAgent}
          onClose={() => setInspectorOpen(false)}
        />
      )}
    </div>
  );
}
