'use client';

import React from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useResearch } from '@/context/ResearchContext';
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

  return (
    <div className="w-64 h-full flex flex-col bg-white border-r border-slate-200/90 overflow-hidden select-none">
      {/* Brand Header */}
      <div className="p-5 border-b border-slate-100 flex items-center justify-between shrink-0">
        <Link href="/" prefetch={true} className="flex items-center gap-2.5 group">
          <div className="w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center text-white font-bold shadow-xs group-hover:bg-blue-700 transition-colors">
            <Layers className="w-4 h-4" />
          </div>
          <div>
            <div className="font-bold text-slate-900 text-sm tracking-tight flex items-center gap-1.5">
              DeepThread
              <span className="text-[10px] font-mono uppercase px-1.5 py-0.2 bg-blue-50 text-blue-700 border border-blue-200/60 rounded font-bold">
                Platform
              </span>
            </div>
            <div className="text-[10.5px] text-slate-400 font-mono">Multi-Agent Research</div>
          </div>
        </Link>
      </div>

      {/* Active Run Selector */}
      <div className="p-4 border-b border-slate-100 bg-slate-50/40 shrink-0">
        <div className="flex items-center justify-between text-[10px] font-mono uppercase tracking-wider font-semibold text-slate-400 mb-1.5">
          <span>Active Investigation</span>
          <span className="text-slate-400">{runs.length} Runs</span>
        </div>
        <select
          value={activeRunId}
          onChange={(e) => setActiveRunId(e.target.value)}
          aria-label="Select active research run"
          className="w-full text-xs font-mono bg-white border border-slate-200 rounded-lg py-1.5 px-2.5 text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 transition-all cursor-pointer font-medium"
        >
          {runs.map((run) => (
            <option key={run.id} value={run.id}>
              {run.id} &bull; {run.question.slice(0, 26)}...
            </option>
          ))}
        </select>

        {activeRun && (
          <div className="mt-2 text-[11px] text-slate-600 flex items-center justify-between">
            <span className="capitalize flex items-center gap-1.5">
              <span
                className={`w-2 h-2 rounded-full ${
                  activeRun.status === 'completed'
                    ? 'bg-emerald-500'
                    : activeRun.status === 'in_progress'
                    ? 'bg-blue-500 animate-pulse'
                    : 'bg-amber-500'
                }`}
              />
              {activeRun.currentStage.replace('_', ' ')}
            </span>
            <span className="font-mono text-slate-400 font-bold">{activeRun.progressPercent}%</span>
          </div>
        )}
      </div>

      {/* Primary Navigation Links (scrollable independently if viewport is short) */}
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
                  ? 'bg-blue-50/70 text-blue-700 font-bold border border-blue-200/60 shadow-xs'
                  : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50 border border-transparent'
              }`}
            >
              <div className="flex items-center gap-3">
                <Icon
                  className={`w-4 h-4 transition-colors ${
                    isActive ? 'text-blue-600' : 'text-slate-400 group-hover:text-slate-600'
                  }`}
                />
                <span>{item.label}</span>
              </div>
              {isActive && <ChevronRight className="w-3.5 h-3.5 text-blue-500" />}
            </Link>
          );
        })}
      </nav>

      {/* Pipeline Architecture Indicator Footer */}
      <div className="p-4 border-t border-slate-100 bg-slate-50/30 text-[11px] text-slate-500 space-y-1 shrink-0">
        <div className="text-[10px] font-mono uppercase text-slate-400 font-bold tracking-wider">
          Architecture Protocol
        </div>
        <p className="leading-relaxed">
          Orchestrator &rarr; 3 Specialists &rarr; 1 Critic &rarr; Research Report.
        </p>
      </div>
    </div>
  );
};
