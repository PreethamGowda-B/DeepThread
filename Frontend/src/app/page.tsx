'use client';

import React from 'react';
import Link from 'next/link';
import { useResearch } from '@/context/ResearchContext';
import {
  Activity,
  PlusCircle,
  FileSearch,
  ShieldAlert,
  FileText,
  Sparkles,
  Database,
  Layers,
  ChevronRight,
  ShieldCheck,
  BookOpen,
  HelpCircle,
  ArrowUpRight,
} from 'lucide-react';

export default function DashboardPage() {
  const { runs, activeRun, setActiveRunId } = useResearch();

  const totalEvidence = runs.reduce((acc, r) => acc + (r.evidence?.length || 0), 0);
  const totalCriticFlags = runs.reduce((acc, run) => {
    const review = run.criticReview;
    return (
      acc +
      (review
        ? review.unsupportedClaims.length +
          review.contradictions.length +
          review.missingEvidence.length +
          review.weakReasoning.length
        : 0)
    );
  }, 0);
  const totalUncertainties = runs.reduce(
    (acc, run) => acc + (run.criticReview?.uncertainties.length || 0),
    0
  );

  return (
    <div className="space-y-7">
      {/* Executive Flagship Hero */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-slate-950 via-slate-900 to-indigo-950 border border-slate-800 p-6 md:p-9 shadow-elevated text-white">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -top-24 -right-24 h-80 w-80 rounded-full bg-indigo-500/20 blur-3xl"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -bottom-24 -left-16 h-64 w-64 rounded-full bg-blue-500/15 blur-3xl"
        />

        <div className="relative z-10 grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          <div className="lg:col-span-7 space-y-4">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 border border-white/15 text-indigo-200 text-xs font-medium backdrop-blur-sm">
              <Sparkles className="w-3.5 h-3.5 text-indigo-300" />
              <span>LangGraph · Hybrid Qdrant + BM25 RAG · Adversarial Debate</span>
            </div>

            <h1 className="text-2xl sm:text-3xl lg:text-4xl font-bold tracking-tight leading-[1.15] text-white">
              Evidence-Grounded Multi-Agent Research Platform
            </h1>

            <p className="text-sm text-slate-300 leading-relaxed max-w-xl">
              Decompose complex questions into parallel specialist investigations, index findings into hybrid vector + lexical retrieval, cross-examine claims through adversarial debate, and synthesize cited reports in real time.
            </p>

            <div className="pt-2 flex flex-wrap items-center gap-3">
              <Link
                href="/new"
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-blue-500 to-indigo-500 hover:from-blue-600 hover:to-indigo-600 text-white text-xs font-semibold transition-all shadow-lg shadow-indigo-500/25"
              >
                <PlusCircle className="w-4 h-4" />
                Initialize Research Run
              </Link>

              <Link
                href="/control-room"
                className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-white/10 hover:bg-white/15 border border-white/15 text-white text-xs font-semibold transition-colors backdrop-blur-sm"
              >
                <Activity className="w-4 h-4 text-indigo-300" />
                Open Control Room
              </Link>
            </div>
          </div>

          {/* Frosted Glass Pipeline Topology */}
          <div className="lg:col-span-5 bg-white/[0.04] backdrop-blur-md border border-white/10 rounded-xl p-5 space-y-3">
            <div className="flex items-center justify-between text-[11px] font-mono uppercase tracking-wider text-slate-400 font-semibold pb-2.5 border-b border-white/10">
              <span>Pipeline Topology</span>
              <span className="text-indigo-300 font-semibold">4 Stages · Live SSE</span>
            </div>

            <div className="space-y-2 text-xs">
              {[
                { num: '01', name: 'Orchestration', meta: 'Task decomposition', color: 'text-blue-400' },
                { num: '02', name: 'Parallel Research', meta: '3 Specialists + Web', color: 'text-indigo-400' },
                { num: '03', name: 'Hybrid RAG & Debate', meta: 'Qdrant + BM25 Critic', color: 'text-violet-400' },
                { num: '04', name: 'Final Synthesis', meta: 'Cited Markdown report', color: 'text-emerald-400' },
              ].map((stage) => (
                <div
                  key={stage.num}
                  className="flex items-center justify-between px-3 py-2.5 rounded-lg bg-white/[0.05] border border-white/[0.08]"
                >
                  <div className="flex items-center gap-2.5 font-medium text-slate-100">
                    <span className={`font-mono text-[10.5px] font-bold ${stage.color}`}>{stage.num}</span>
                    <span>{stage.name}</span>
                  </div>
                  <span className="text-[11px] font-mono text-slate-400">{stage.meta}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Executive KPI Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white border border-slate-200/80 border-t-2 border-t-indigo-500 rounded-2xl p-5 shadow-card hover:shadow-elevated transition-shadow">
          <div className="flex items-center justify-between text-slate-400 text-[11px] font-mono font-semibold uppercase tracking-wider">
            <span>Critic Flags</span>
            <ShieldAlert className="w-4 h-4 text-indigo-500" />
          </div>
          <div className="mt-2.5 flex items-baseline gap-2">
            <span className="text-3xl font-bold text-slate-900 font-mono tracking-tight tabular-nums">
              {totalCriticFlags}
            </span>
            <span className="text-xs text-slate-500">review notes</span>
          </div>
          <div className="mt-3 text-[11px] text-slate-500 pt-2.5 border-t border-slate-100">
            Across {runs.length} saved research runs
          </div>
        </div>

        <div className="bg-white border border-slate-200/80 border-t-2 border-t-blue-500 rounded-2xl p-5 shadow-card hover:shadow-elevated transition-shadow">
          <div className="flex items-center justify-between text-slate-400 text-[11px] font-mono font-semibold uppercase tracking-wider">
            <span>Evidence Corpus</span>
            <Database className="w-4 h-4 text-blue-500" />
          </div>
          <div className="mt-2.5 flex items-baseline gap-2">
            <span className="text-3xl font-bold text-slate-900 font-mono tracking-tight tabular-nums">
              {totalEvidence}
            </span>
            <span className="text-xs text-slate-500">indexed sources</span>
          </div>
          <div className="mt-3 text-[11px] text-slate-500 pt-2.5 border-t border-slate-100">
            Vector + BM25 passages verified
          </div>
        </div>

        <div className="bg-white border border-slate-200/80 border-t-2 border-t-amber-500 rounded-2xl p-5 shadow-card hover:shadow-elevated transition-shadow">
          <div className="flex items-center justify-between text-slate-400 text-[11px] font-mono font-semibold uppercase tracking-wider">
            <span>Uncertainties</span>
            <HelpCircle className="w-4 h-4 text-amber-500" />
          </div>
          <div className="mt-2.5 flex items-baseline gap-2">
            <span className="text-3xl font-bold text-amber-700 font-mono tracking-tight tabular-nums">
              {totalUncertainties}
            </span>
            <span className="text-xs text-slate-500">open questions</span>
          </div>
          <div className="mt-3 text-[11px] text-slate-500 pt-2.5 border-t border-slate-100">
            Surfaced alongside calibrated claims
          </div>
        </div>

        <div className="bg-white border border-slate-200/80 border-t-2 border-t-emerald-500 rounded-2xl p-5 shadow-card hover:shadow-elevated transition-shadow">
          <div className="flex items-center justify-between text-slate-400 text-[11px] font-mono font-semibold uppercase tracking-wider">
            <span>Research Sessions</span>
            <Layers className="w-4 h-4 text-emerald-500" />
          </div>
          <div className="mt-2.5 flex items-baseline gap-2">
            <span className="text-3xl font-bold text-slate-900 font-mono tracking-tight tabular-nums">
              {runs.length}
            </span>
            <span className="text-xs text-slate-500">recorded runs</span>
          </div>
          <div className="mt-3 text-[11px] text-slate-500 pt-2.5 border-t border-slate-100">
            Synced with archive & local history
          </div>
        </div>
      </div>

      {/* Active Research Spotlight Card */}
      {activeRun && (
        <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-card">
          <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-100">
            <div className="flex items-center gap-2.5">
              <span className="font-mono text-xs px-2.5 py-1 rounded-lg bg-indigo-50 text-indigo-700 font-semibold border border-indigo-200/70">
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
              {new Date(activeRun.createdAt).toLocaleString()}
            </span>
          </div>

          <div className="mt-4">
            <h3 className="text-lg font-bold text-slate-900 leading-snug">{activeRun.question}</h3>
            <div className="mt-2 text-xs text-slate-500 flex flex-wrap items-center gap-3">
              <span>
                Domain: <strong className="text-slate-800">{activeRun.targetDomain}</strong>
              </span>
              <span className="text-slate-300">&bull;</span>
              <span>
                Stage:{' '}
                <strong className="text-slate-800 capitalize">
                  {activeRun.currentStage.replace(/_/g, ' ')}
                </strong>
              </span>
            </div>
          </div>

          <div className="mt-4">
            <div className="flex items-center justify-between text-xs text-slate-600 mb-1.5 font-medium font-mono">
              <span>PIPELINE PROGRESS</span>
              <span className="font-bold text-indigo-600">{activeRun.progressPercent}%</span>
            </div>
            <div className="w-full bg-slate-100 h-2 rounded-full overflow-hidden">
              <div
                className="bg-gradient-to-r from-blue-600 to-indigo-600 h-full rounded-full transition-all duration-500"
                style={{ width: `${activeRun.progressPercent}%` }}
              />
            </div>
          </div>

          <div className="mt-6 pt-4 border-t border-slate-100 flex flex-wrap items-center gap-2.5">
            <Link
              href="/control-room"
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold transition-colors"
            >
              <Activity className="w-3.5 h-3.5" />
              Control Room
            </Link>
            <Link
              href="/evidence"
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-medium transition-colors"
            >
              <FileSearch className="w-3.5 h-3.5" />
              Evidence ({activeRun.evidence?.length || 0})
            </Link>
            <Link
              href="/analysis"
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-medium transition-colors"
            >
              <BookOpen className="w-3.5 h-3.5" />
              Specialist Findings
            </Link>
            <Link
              href="/debate"
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-medium transition-colors"
            >
              <ShieldCheck className="w-3.5 h-3.5" />
              Critic Review
            </Link>
            <Link
              href="/report"
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold transition-colors"
            >
              <FileText className="w-3.5 h-3.5" />
              Final Report
              <ArrowUpRight className="w-3.5 h-3.5" />
            </Link>
          </div>
        </div>
      )}

      {/* Available Runs Archive Ledger */}
      <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-card space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm font-bold text-slate-900">Research Sessions Index</h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Select any research run to inspect across all workstation views.
            </p>
          </div>
          <Link
            href="/history"
            className="text-xs font-semibold text-indigo-600 hover:text-indigo-700 flex items-center gap-1"
          >
            Full Archive <ChevronRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        {runs.length === 0 ? (
          <div className="py-10 text-center border border-dashed border-slate-200 rounded-xl bg-slate-50/50 space-y-3">
            <p className="text-sm font-medium text-slate-700">No research investigations yet</p>
            <p className="text-xs text-slate-500 max-w-md mx-auto">
              Launch your first multi-agent investigation to see parallel specialist findings, hybrid RAG evidence, and adversarial debate logs.
            </p>
            <Link
              href="/new"
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold transition-colors"
            >
              <PlusCircle className="w-3.5 h-3.5" />
              Start First Investigation
            </Link>
          </div>
        ) : (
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
                  const flags = review
                    ? review.unsupportedClaims.length +
                      review.contradictions.length +
                      review.missingEvidence.length +
                      review.weakReasoning.length
                    : 0;

                  return (
                    <tr
                      key={r.id}
                      className={`hover:bg-slate-50/80 transition-colors ${
                        isSelected ? 'bg-indigo-50/40' : ''
                      }`}
                    >
                      <td className="py-3.5 px-3 font-mono font-bold text-slate-900 whitespace-nowrap">
                        {r.id}
                        {isSelected && (
                          <span className="ml-2 text-[10px] text-indigo-700 bg-indigo-100 px-1.5 py-0.5 rounded font-sans font-semibold">
                            Active
                          </span>
                        )}
                      </td>
                      <td className="py-3.5 px-3 text-slate-900 font-medium max-w-md truncate">
                        {r.question}
                      </td>
                      <td className="py-3.5 px-3 capitalize text-slate-600 font-medium">
                        {r.currentStage.replace(/_/g, ' ')}
                      </td>
                      <td className="py-3.5 px-3 font-mono text-[11px]">
                        <span className="text-indigo-700 font-bold">{flags}</span>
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
                              className="px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold transition-colors"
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
        )}
      </div>
    </div>
  );
}
