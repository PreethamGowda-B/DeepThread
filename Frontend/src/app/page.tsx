'use client';

import React from 'react';
import Link from 'next/link';
import { useResearch } from '@/context/ResearchContext';
import {
  Activity,
  PlusCircle,
  FileSearch,
  Scale,
  ShieldAlert,
  FileText,
  Sparkles,
  Database,
  Layers,
  ChevronRight,
  ShieldCheck,
  Search,
  BookOpen,
  HelpCircle,
} from 'lucide-react';

export default function DashboardPage() {
  const { runs, activeRun, setActiveRunId } = useResearch();

  // Aggregate stats across all runs
  const totalEvidence = runs.reduce((acc, r) => acc + (r.evidence?.length || 0), 0);
  const totalCriticFlags = runs.reduce((acc, run) => {
    const review = run.criticReview;
    return acc + (review ? review.unsupportedClaims.length + review.contradictions.length + review.missingEvidence.length + review.weakReasoning.length : 0);
  }, 0);
  const totalUncertainties = runs.reduce((acc, run) => acc + (run.criticReview?.uncertainties.length || 0), 0);

  return (
    <div className="space-y-8">
      {/* Editorial Flagship Hero */}
      <div className="bg-white border border-slate-200/90 rounded-2xl p-6 md:p-8 shadow-card relative overflow-hidden">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          <div className="lg:col-span-7 space-y-4">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-50 border border-blue-200/70 text-blue-700 text-xs font-semibold">
              <Sparkles className="w-3.5 h-3.5" />
              <span>Live Research Workspace · Gemini + Tavily</span>
            </div>

            <h1 className="text-2xl sm:text-3xl lg:text-4xl font-bold text-slate-900 tracking-tight leading-tight">
              Evidence-Grounded Multi-Agent Research Platform
            </h1>

            <p className="text-sm text-slate-600 leading-relaxed max-w-xl">
              Send a question through three parallel research specialists. A single critic checks evidence gaps and uncertainty before Gemini synthesizes a cited report.
            </p>

            <div className="pt-2 flex flex-wrap items-center gap-3">
              <Link
                href="/new"
                className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold transition-all shadow-xs"
              >
                <PlusCircle className="w-4 h-4" />
                Initialize Research Run
              </Link>

              <Link
                href="/control-room"
                className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-semibold transition-colors"
              >
                <Activity className="w-4 h-4 text-blue-600" />
                Open Research Control Room
              </Link>
            </div>
          </div>

          {/* Multi-Agent Architectural Pipeline Preview */}
          <div className="lg:col-span-5 bg-slate-50/80 border border-slate-200/80 rounded-xl p-5 space-y-3">
            <div className="flex items-center justify-between text-xs font-mono uppercase tracking-wider text-slate-500 font-semibold pb-2 border-b border-slate-200/60">
              <span>Pipeline Topology</span>
              <span className="text-blue-600 font-bold">4 Pipeline Stages</span>
            </div>

            <div className="space-y-2 text-xs">
              <div className="flex items-center justify-between p-2 rounded-lg bg-white border border-slate-200/60">
                <div className="flex items-center gap-2 font-medium text-slate-800">
                  <span className="font-mono text-[10px] text-blue-600 font-bold">01</span>
                  <span>Orchestration</span>
                </div>
                <span className="text-[11px] font-mono text-slate-400">Question decomposition</span>
              </div>

              <div className="flex items-center justify-between p-2 rounded-lg bg-white border border-slate-200/60">
                <div className="flex items-center gap-2 font-medium text-slate-800">
                  <span className="font-mono text-[10px] text-indigo-600 font-bold">02</span>
                  <span>Parallel Research</span>
                </div>
                <span className="text-[11px] font-mono text-slate-400">3 Specialists</span>
              </div>

              <div className="flex items-center justify-between p-2 rounded-lg bg-white border border-slate-200/60">
                <div className="flex items-center gap-2 font-medium text-slate-800">
                  <span className="font-mono text-[10px] text-violet-600 font-bold">03</span>
                  <span>Critic Review</span>
                </div>
                <span className="text-[11px] font-mono text-slate-400">Evidence gaps & uncertainty</span>
              </div>

              <div className="flex items-center justify-between p-2 rounded-lg bg-white border border-slate-200/60">
                <div className="flex items-center gap-2 font-medium text-slate-800">
                  <span className="font-mono text-[10px] text-teal-600 font-bold">04</span>
                  <span>Final Report</span>
                </div>
                <span className="text-[11px] font-mono text-slate-400">Cited synthesis</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* High-Precision Terminal Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white border border-slate-200/90 rounded-2xl p-5 shadow-card">
          <div className="flex items-center justify-between text-slate-400 text-xs font-mono font-medium">
            <span>CRITIC FLAGS</span>
            <ShieldAlert className="w-4 h-4 text-slate-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-3xl font-bold text-slate-900 font-mono tracking-tight">{totalCriticFlags}</span>
            <span className="text-xs text-slate-400">review notes</span>
          </div>
          <div className="mt-3 flex items-center gap-2.5 text-[11px] font-medium pt-2 border-t border-slate-100">
            <span className="text-slate-500">Across {runs.length} saved research runs</span>
          </div>
        </div>

        <div className="bg-white border border-slate-200/90 rounded-2xl p-5 shadow-card">
          <div className="flex items-center justify-between text-slate-400 text-xs font-mono font-medium">
            <span>INDEXED EVIDENCE CORPUS</span>
            <Database className="w-4 h-4 text-slate-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-3xl font-bold text-slate-900 font-mono tracking-tight">{totalEvidence}</span>
            <span className="text-xs text-slate-400">research sources</span>
          </div>
          <div className="mt-3 text-[11px] text-slate-500 pt-2 border-t border-slate-100">
            Source URLs and passages are indexed for future retrieval.
          </div>
        </div>

        <div className="bg-white border border-slate-200/90 rounded-2xl p-5 shadow-card">
          <div className="flex items-center justify-between text-slate-400 text-xs font-mono font-medium">
            <span>CRITIC UNCERTAINTIES</span>
            <HelpCircle className="w-4 h-4 text-amber-500" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-3xl font-bold text-amber-800 font-mono tracking-tight">{totalUncertainties}</span>
            <span className="text-xs text-slate-400">open questions</span>
          </div>
          <div className="mt-3 text-[11px] text-slate-500 pt-2 border-t border-slate-100">
            Uncertainty is shown alongside the research findings.
          </div>
        </div>

        <div className="bg-white border border-slate-200/90 rounded-2xl p-5 shadow-card">
          <div className="flex items-center justify-between text-slate-400 text-xs font-mono font-medium">
            <span>RESEARCH SESSIONS</span>
            <Layers className="w-4 h-4 text-slate-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-3xl font-bold text-slate-900 font-mono tracking-tight">{runs.length}</span>
            <span className="text-xs text-slate-400">recorded runs</span>
          </div>
          <div className="mt-3 text-[11px] text-slate-500 pt-2 border-t border-slate-100">
            Completed reports are saved to this browser&apos;s research history.
          </div>
        </div>
      </div>

      {/* Active Research Spotlight Card */}
      {activeRun && (
        <div className="bg-white border border-slate-200/90 rounded-2xl p-6 shadow-card">
          <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-100">
            <div className="flex items-center gap-2.5">
              <span className="font-mono text-xs px-2.5 py-0.5 rounded-md bg-blue-50 text-blue-700 font-bold border border-blue-200/70">
                ACTIVE RUN &bull; {activeRun.id}
              </span>
              <span
                className={`text-xs px-2.5 py-0.5 rounded-full font-semibold capitalize border ${
                  activeRun.status === 'completed'
                    ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                    : 'bg-blue-50 text-blue-700 border-blue-200'
                }`}
              >
                {activeRun.status === 'completed' ? 'Completed' : 'Running'}
              </span>
            </div>
            <span className="text-xs text-slate-400 font-mono">
              Started {new Date(activeRun.createdAt).toLocaleString()}
            </span>
          </div>

          <div className="mt-4">
            <h3 className="text-lg font-bold text-slate-900">{activeRun.question}</h3>
            <div className="mt-1.5 text-xs text-slate-500 flex flex-wrap items-center gap-4">
              <span>Domain: <strong className="text-slate-800">{activeRun.targetDomain}</strong></span>
              <span>&bull;</span>
              <span>Stage: <strong className="text-slate-800 capitalize">{activeRun.currentStage.replace('_', ' ')}</strong></span>
            </div>
          </div>

          {/* Progress Bar */}
          <div className="mt-4">
            <div className="flex items-center justify-between text-xs text-slate-600 mb-1.5 font-medium font-mono">
              <span>PIPELINE PROGRESS</span>
              <span className="font-bold text-blue-600">{activeRun.progressPercent}%</span>
            </div>
            <div className="w-full bg-slate-100 h-2 rounded-full overflow-hidden">
              <div
                className="bg-blue-600 h-full rounded-full transition-all duration-500"
                style={{ width: `${activeRun.progressPercent}%` }}
              />
            </div>
          </div>

          {/* Quick Action Navigation Bar */}
          <div className="mt-6 pt-4 border-t border-slate-100 flex flex-wrap items-center gap-2.5">
            <Link
              href="/control-room"
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold transition-colors"
            >
              <Activity className="w-3.5 h-3.5" />
              Research Control Room
            </Link>
            <Link
              href="/evidence"
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-medium transition-colors"
            >
              <FileSearch className="w-3.5 h-3.5" />
              Evidence ({activeRun.evidence?.length || 0})
            </Link>
            <Link
              href="/analysis"
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-medium transition-colors"
            >
              <BookOpen className="w-3.5 h-3.5" />
              Specialist Findings
            </Link>
            <Link
              href="/debate"
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-medium transition-colors"
            >
              <ShieldCheck className="w-3.5 h-3.5" />
              Critic Review
            </Link>
            <Link
              href="/report"
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold transition-colors"
            >
              <FileText className="w-3.5 h-3.5" />
              Final Report
            </Link>
          </div>
        </div>
      )}

      {/* Available Runs Archive Ledger */}
      <div className="bg-white border border-slate-200/90 rounded-2xl p-6 shadow-card space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm font-bold text-slate-900">Research Sessions Index</h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Select any research run to activate it across all workstation views.
            </p>
          </div>
          <Link
            href="/history"
            className="text-xs font-semibold text-blue-600 hover:text-blue-700 flex items-center gap-1"
          >
            Full Archive Ledger <ChevronRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-400 font-mono uppercase text-[10px] tracking-wider">
                <th className="py-3 px-3">Run ID</th>
                <th className="py-3 px-3">Investigation Question</th>
                <th className="py-3 px-3">Pipeline Stage</th>
                <th className="py-3 px-3">Critic Flags</th>
                <th className="py-3 px-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {runs.map((r) => {
                const isSelected = r.id === activeRun?.id;
                const review = r.criticReview;
                const flags = review ? review.unsupportedClaims.length + review.contradictions.length + review.missingEvidence.length + review.weakReasoning.length : 0;

                return (
                  <tr
                    key={r.id}
                    className={`hover:bg-slate-50/80 transition-colors ${
                      isSelected ? 'bg-blue-50/40' : ''
                    }`}
                  >
                    <td className="py-3.5 px-3 font-mono font-bold text-slate-900">
                      {r.id}
                      {isSelected && (
                        <span className="ml-2 text-[10px] text-blue-700 bg-blue-100 px-1.5 py-0.5 rounded font-sans font-semibold">
                          Active
                        </span>
                      )}
                    </td>
                    <td className="py-3.5 px-3 text-slate-900 font-medium max-w-md truncate">
                      {r.question}
                    </td>
                    <td className="py-3.5 px-3 capitalize text-slate-600 font-medium">
                      {r.currentStage.replace('_', ' ')}
                    </td>
                    <td className="py-3.5 px-3 font-mono text-[11px]">
                      <span className="text-violet-700 font-bold">{flags}</span>
                    </td>
                    <td className="py-3.5 px-3 text-right">
                      <div className="flex items-center justify-end gap-2">
                        {!isSelected ? (
                          <button
                            onClick={() => setActiveRunId(r.id)}
                            className="px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold transition-colors"
                          >
                            Select
                          </button>
                        ) : (
                          <Link
                            href="/control-room"
                            className="px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold transition-colors"
                          >
                            Inspect
                          </Link>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
