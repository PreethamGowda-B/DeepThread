'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useResearch } from '@/context/ResearchContext';
import { apiClient, BackendHealth } from '@/services/api';
import {
  LayoutDashboard,
  PlusCircle,
  Activity,
  FileSearch,
  BookOpen,
  FileText,
  History,
  Layers,
  ChevronRight,
  ShieldCheck,
} from 'lucide-react';

export const NAV_ITEMS = [
  { href: '/', label: 'Dashboard', icon: LayoutDashboard },
  { href: '/new', label: 'New Research', icon: PlusCircle },
  { href: '/control-room', label: 'Research Control Room', icon: Activity },
  { href: '/evidence', label: 'Evidence Explorer', icon: FileSearch },
  { href: '/analysis', label: 'Specialist Findings', icon: BookOpen },
  { href: '/debate', label: 'Critic Review', icon: ShieldCheck },
  { href: '/report', label: 'Final Report', icon: FileText },
  { href: '/history', label: 'Research History', icon: History },
];

export const SidebarNavigation: React.FC = () => {
  const pathname = usePathname();
  const { runs, activeRunId, setActiveRunId, activeRun } = useResearch();
  const [health, setHealth] = useState<BackendHealth | null>(null);

  useEffect(() => {
    let mounted = true;
    apiClient.checkHealth().then((res) => {
      if (mounted) setHealth(res);
    });
    return () => {
      mounted = false;
    };
  }, []);

  return (
    <div className="w-[272px] h-full flex flex-col bg-slate-950 text-slate-200 border-r border-white/10 overflow-hidden select-none">
      {/* Brand Header */}
      <div className="px-5 py-5 border-b border-white/10 flex items-center justify-between shrink-0">
        <Link href="/" prefetch={true} className="flex items-center gap-3 group">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-blue-500 to-indigo-600 flex items-center justify-center text-white font-bold shadow-lg shadow-blue-600/25 group-hover:scale-105 transition-transform">
            <Layers className="w-4.5 h-4.5" />
          </div>
          <div>
            <div className="font-bold text-white text-sm tracking-tight flex items-center gap-2">
              DeepThread
              <span className="text-[9.5px] font-mono uppercase px-1.5 py-0.5 bg-indigo-500/20 text-indigo-300 border border-indigo-400/30 rounded-md font-semibold">
                AI
              </span>
            </div>
            <div className="text-[11px] text-slate-400 font-mono">Multi-Agent Studio</div>
          </div>
        </Link>
      </div>

      {/* Active Run Selector */}
      <div className="p-4 border-b border-white/10 bg-white/[0.02] shrink-0">
        <div className="flex items-center justify-between text-[10px] font-mono uppercase tracking-wider font-semibold text-slate-400 mb-2">
          <span>Active Investigation</span>
          <span className="px-1.5 py-0.5 rounded bg-white/5 text-slate-300">{runs.length} Runs</span>
        </div>
        <select
          value={activeRunId}
          onChange={(e) => setActiveRunId(e.target.value)}
          aria-label="Select active research run"
          className="w-full text-xs font-mono bg-slate-900 border border-white/15 rounded-xl py-2 px-3 text-slate-100 focus:outline-none focus:ring-2 focus:ring-indigo-500/40 focus:border-indigo-400 transition-all cursor-pointer font-medium"
        >
          {runs.length === 0 && <option value="">No active runs yet</option>}
          {runs.map((run) => (
            <option key={run.id} value={run.id} className="bg-slate-900 text-slate-100">
              {run.id} &bull; {run.question.slice(0, 24)}...
            </option>
          ))}
        </select>

        {activeRun && (
          <div className="mt-2.5 text-[11px] text-slate-400 flex items-center justify-between">
            <span className="capitalize flex items-center gap-2 text-slate-300">
              <span
                className={`w-2 h-2 rounded-full ${
                  activeRun.status === 'completed'
                    ? 'bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.7)]'
                    : activeRun.status === 'in_progress'
                    ? 'bg-blue-400 animate-pulse'
                    : 'bg-amber-400'
                }`}
              />
              {activeRun.currentStage.replace(/_/g, ' ')}
            </span>
            <span className="font-mono text-slate-300 font-semibold">{activeRun.progressPercent}%</span>
          </div>
        )}
      </div>

      {/* Primary Navigation Links */}
      <nav className="p-3 flex-1 space-y-1 overflow-y-auto" aria-label="Main Navigation">
        {NAV_ITEMS.map((item) => {
          const isActive = pathname === item.href;
          const Icon = item.icon;

          return (
            <Link
              key={item.href}
              href={item.href}
              prefetch={true}
              className={`flex items-center justify-between px-3.5 py-2.5 rounded-xl text-xs font-medium transition-all group ${
                isActive
                  ? 'bg-gradient-to-r from-blue-600/20 to-indigo-600/20 text-white font-semibold border border-indigo-400/30 shadow-sm'
                  : 'text-slate-400 hover:text-white hover:bg-white/[0.05] border border-transparent'
              }`}
            >
              <div className="flex items-center gap-3">
                <Icon
                  className={`w-4 h-4 transition-colors ${
                    isActive ? 'text-indigo-400' : 'text-slate-500 group-hover:text-slate-300'
                  }`}
                />
                <span>{item.label}</span>
              </div>
              {isActive && <ChevronRight className="w-3.5 h-3.5 text-indigo-400" />}
            </Link>
          );
        })}
      </nav>

      {/* Live Backend Status & Architecture Footer */}
      <div className="p-4 border-t border-white/10 bg-white/[0.02] text-[11px] text-slate-400 space-y-2.5 shrink-0">
        <div className="flex items-center justify-between px-2.5 py-1.5 rounded-lg bg-slate-900/90 border border-white/10">
          <span className="flex items-center gap-2 font-mono text-[10.5px]">
            <span
              className={`w-2 h-2 rounded-full ${
                health?.status === 'ok'
                  ? 'bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.7)]'
                  : 'bg-amber-400 animate-pulse'
              }`}
            />
            {health?.status === 'ok' ? 'API Connected' : 'Connecting...'}
          </span>
          {health?.provider && (
            <span className="text-[10px] font-mono text-indigo-300 truncate max-w-[95px]">
              {health.provider}
            </span>
          )}
        </div>
        <p className="leading-relaxed text-[10.5px] text-slate-500 font-mono">
          LangGraph &rarr; Hybrid RAG &rarr; Debate
        </p>
      </div>
    </div>
  );
};
