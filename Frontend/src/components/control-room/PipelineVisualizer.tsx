'use client';

import React from 'react';
import dynamic from 'next/dynamic';
import { AgentNode, PipelineStage } from '@/types/research';
import {
  Layers,
  Search,
  ShieldCheck,
  Sparkles,
  CheckCircle2,
  Terminal,
  Activity,
} from 'lucide-react';

interface PipelineVisualizerProps {
  agents: AgentNode[];
  currentStage: PipelineStage;
  selectedAgentId: string | null;
  onSelectAgent: (id: string) => void;
}

const ResearchGraph3D = dynamic(() => import('./ResearchGraph3D'), {
  ssr: false,
  loading: () => (
    <div className="w-full h-[520px] bg-slate-50 border border-slate-200 rounded-xl flex flex-col items-center justify-center text-slate-400 gap-3">
      <div className="w-8 h-8 rounded-full border-2 border-blue-500 border-t-transparent animate-spin" />
      <span className="text-xs font-mono">Initializing 3D Agent Mesh...</span>
    </div>
  ),
});

const STAGES = [
  {
    id: 'planning',
    label: 'Orchestration',
    caption: 'Question decomposition',
    icon: Layers,
    color: 'text-slate-600 bg-slate-50 border-slate-200',
    activeColor: 'ring-slate-500 bg-slate-50/80 text-slate-900 border-slate-400',
  },
  {
    id: 'parallel_research',
    label: 'Parallel Research',
    caption: '3 parallel specialists',
    icon: Search,
    color: 'text-sky-600 bg-sky-50 border-sky-200',
    activeColor: 'ring-sky-500 bg-sky-50/80 text-sky-900 border-sky-400',
  },
  {
    id: 'critic_review',
    label: 'Critic Review',
    caption: 'Evidence gaps & uncertainty',
    icon: ShieldCheck,
    color: 'text-violet-600 bg-violet-50 border-violet-200',
    activeColor: 'ring-violet-500 bg-violet-50/80 text-violet-900 border-violet-400',
  },
  {
    id: 'final_synthesis',
    label: 'Final Synthesis',
    caption: 'Cited research report',
    icon: Sparkles,
    color: 'text-emerald-600 bg-emerald-50 border-emerald-200',
    activeColor: 'ring-emerald-500 bg-emerald-50/80 text-emerald-900 border-emerald-400',
  },
] as const;

const stageOrder: Record<PipelineStage, number> = {
  idle: 0,
  planning: 1,
  parallel_research: 2,
  critic_review: 3,
  final_synthesis: 4,
  completed: 5,
  cancelled: -1,
};

export const PipelineVisualizer: React.FC<PipelineVisualizerProps> = ({
  agents,
  currentStage,
  selectedAgentId,
  onSelectAgent,
}) => {
  const currentLevel = stageOrder[currentStage] ?? 0;

  return (
    <div className="bg-white border border-slate-200/90 rounded-2xl shadow-elevated overflow-hidden">
      {/* Header bar */}
      <div className="px-6 py-4 border-b border-slate-100 flex flex-wrap items-center justify-between gap-4 bg-slate-50/50">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-blue-600 text-white flex items-center justify-center shadow-xs">
            <Layers className="w-4 h-4" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-slate-900 tracking-tight flex items-center gap-2">
              Multi-Agent Research Topology
              <span className="font-mono text-[10px] font-semibold px-2 py-0.5 rounded-full bg-blue-50 text-blue-700 border border-blue-200/60">
                Interactive 3D Graph
              </span>
            </h3>
            <p className="text-xs text-slate-500">
              Three parallel specialists feed one critic, then the orchestrator writes the report.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 text-xs font-mono">
          <span className="text-slate-400">STATUS:</span>
          <span
            className={`px-2.5 py-1 rounded-md font-semibold capitalize border ${
              currentStage === 'completed'
                ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                : 'bg-blue-50 text-blue-700 border-blue-200 animate-subtle-pulse'
            }`}
          >
            {currentStage.replace('_', ' ')}
          </span>
        </div>
      </div>

      {/* Flagship 3D Graph */}
      <div className="p-4 md:p-6 bg-slate-50/30">
        <ResearchGraph3D
          agents={agents}
          currentStage={currentStage}
          selectedAgentId={selectedAgentId}
          onSelectAgent={onSelectAgent}
        />
      </div>

      {/* Stage Progression Rail */}
      <div className="border-t border-slate-200/80 p-4 md:p-5 bg-white">
        <div className="flex items-center justify-between text-xs text-slate-500 mb-3 font-semibold uppercase tracking-wider font-mono">
          <span>Workflow Execution Progression</span>
          <span className="text-blue-600 font-bold">Stage {Math.min(currentLevel, 4)} of 4</span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {STAGES.map((s, idx) => {
            const isFinished = currentLevel > idx + 1 || currentStage === 'completed';
            const isCurrent = currentLevel === idx + 1;
            const Icon = isFinished ? CheckCircle2 : s.icon;

            return (
              <div
                key={s.id}
                className={`relative p-3.5 rounded-xl border transition-all duration-200 flex items-start gap-3 ${
                  isCurrent
                    ? 'border-blue-500 bg-blue-50/40 shadow-xs ring-1 ring-blue-500/30'
                    : isFinished
                    ? 'border-slate-200 bg-slate-50/40'
                    : 'border-slate-100 bg-white opacity-60'
                }`}
              >
                <div
                  className={`w-7 h-7 rounded-lg flex items-center justify-center shrink-0 border ${
                    isFinished
                      ? 'bg-emerald-50 text-emerald-600 border-emerald-200'
                      : isCurrent
                      ? 'bg-blue-600 text-white border-blue-600'
                      : 'bg-slate-100 text-slate-400 border-slate-200'
                  }`}
                >
                  <Icon className="w-3.5 h-3.5" />
                </div>

                <div className="min-w-0">
                  <div className="text-[10px] font-mono text-slate-400 font-medium">0{idx + 1}</div>
                  <div className="text-xs font-bold text-slate-900 truncate">{s.label}</div>
                  <div className="text-[10px] text-slate-500 truncate">{s.caption}</div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Agent Roster Quick Selector */}
      <div className="border-t border-slate-200/80 px-6 py-4 bg-slate-50/60 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-2 text-xs text-slate-600 font-medium">
          <Terminal className="w-4 h-4 text-slate-400" />
          <span>Active Agent Roster:</span>
          <span className="text-slate-400 font-mono">({agents.length} Nodes)</span>
        </div>

        <div className="flex items-center flex-wrap gap-2">
          {agents.map((agent) => {
            const isSelected = selectedAgentId === agent.id;
            return (
              <button
                key={agent.id}
                onClick={() => onSelectAgent(agent.id)}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-all flex items-center gap-2 ${
                  isSelected
                    ? 'bg-blue-600 text-white border-blue-600 shadow-xs'
                    : 'bg-white text-slate-700 border-slate-200 hover:border-slate-300 hover:bg-slate-50'
                }`}
              >
                <span
                  className={`w-1.5 h-1.5 rounded-full ${
                    agent.status === 'completed'
                      ? isSelected
                        ? 'bg-white'
                        : 'bg-emerald-500'
                      : 'bg-blue-500 animate-pulse'
                  }`}
                />
                <span className="font-mono text-[11px] font-semibold">{agent.id}</span>
                <span className="hidden sm:inline text-slate-500 truncate max-w-[120px] text-[11px]">
                  {agent.name.split(':')[1] || agent.name}
                </span>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
};
