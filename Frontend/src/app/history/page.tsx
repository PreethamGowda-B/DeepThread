'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { useResearch } from '@/context/ResearchContext';
import {
  History,
  Search,
  Filter,
  Activity,
  FileText,
  FileSearch,
  Calendar,
  Clock,
  ShieldCheck,
  CheckCircle2,
  AlertCircle,
  Download,
  Check,
  ChevronRight,
  Database,
  ArrowRight,
} from 'lucide-react';

export default function ResearchHistoryPage() {
  const { runs, activeRunId, setActiveRunId, showToast, refreshRuns } = useResearch();

  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<'all' | 'completed' | 'in_progress' | 'cancelled'>('all');

  const filteredRuns = runs.filter((run) => {
    if (statusFilter !== 'all' && run.status !== statusFilter) {
      return false;
    }
    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      const matchQ = run.question.toLowerCase().includes(q);
      const matchDomain = run.targetDomain.toLowerCase().includes(q);
      const matchId = run.id.toLowerCase().includes(q);
      if (!matchQ && !matchDomain && !matchId) return false;
    }
    return true;
  });

  const handleExportAll = () => {
    const dataStr = 'data:text/json;charset=utf-8,' + encodeURIComponent(JSON.stringify(runs, null, 2));
    const downloadAnchor = document.createElement('a');
    downloadAnchor.setAttribute('href', dataStr);
    downloadAnchor.setAttribute('download', 'deepthread_history.json');
    document.body.appendChild(downloadAnchor);
    downloadAnchor.click();
    downloadAnchor.remove();
    showToast('Complete research history exported as JSON.', 'success');
  };

  const totalCompleted = runs.filter((r) => r.status === 'completed').length;
  const totalInProgress = runs.filter((r) => r.status === 'in_progress').length;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white border border-slate-200/90 rounded-2xl p-6 shadow-card flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900 flex items-center gap-2">
            <History className="w-5 h-5 text-blue-600" />
            Research History & Audit Sessions
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Research reports saved in this browser, with specialist findings, source links, and critic review notes.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={refreshRuns}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-700 text-xs font-semibold transition-colors shadow-xs"
          >
            <Database className="w-3.5 h-3.5 text-blue-600" />
            <span>Sync from Server Archive</span>
          </button>
          <button
            onClick={handleExportAll}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold transition-colors"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Export Archive JSON</span>
          </button>
        </div>
      </div>

      {/* Aggregate Stats Bar */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-white border border-slate-200/90 rounded-2xl p-4 shadow-card">
          <div className="text-[10px] font-mono uppercase text-slate-400 font-semibold">Total Sessions</div>
          <div className="text-2xl font-bold text-slate-900 font-mono mt-1">{runs.length}</div>
        </div>

        <div className="bg-white border border-slate-200/90 rounded-2xl p-4 shadow-card">
          <div className="text-[10px] font-mono uppercase text-emerald-600 font-semibold">Completed Runs</div>
          <div className="text-2xl font-bold text-emerald-800 font-mono mt-1">{totalCompleted}</div>
        </div>

        <div className="bg-white border border-slate-200/90 rounded-2xl p-4 shadow-card">
          <div className="text-[10px] font-mono uppercase text-blue-600 font-semibold">Active In-Progress</div>
          <div className="text-2xl font-bold text-blue-800 font-mono mt-1">{totalInProgress}</div>
        </div>

        <div className="bg-white border border-slate-200/90 rounded-2xl p-4 shadow-card">
          <div className="text-[10px] font-mono uppercase text-slate-400 font-semibold">Active Session</div>
          <div className="text-sm font-bold text-slate-900 font-mono mt-2 truncate">
            {activeRunId || 'None selected'}
          </div>
        </div>
      </div>

      {/* Search & Filter Bar */}
      <div className="bg-white border border-slate-200/90 rounded-2xl p-4 shadow-card flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-1.5 text-xs font-mono">
          <span className="text-slate-400 mr-1 text-[11px] font-semibold">STATUS:</span>
          {(['all', 'completed', 'in_progress', 'cancelled'] as const).map((st) => (
            <button
              key={st}
              onClick={() => setStatusFilter(st)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold capitalize transition-all border ${
                statusFilter === st
                  ? 'bg-blue-600 text-white border-blue-600 shadow-xs'
                  : 'bg-slate-50 text-slate-600 border-slate-200 hover:bg-slate-100'
              }`}
            >
              {st.replace('_', ' ')}
            </button>
          ))}
        </div>

        <div className="relative min-w-[260px]">
          <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search by ID, question, or domain..."
            className="w-full pl-9 pr-3 py-1.5 text-xs rounded-xl border border-slate-200 bg-slate-50/50 text-slate-900 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/20"
          />
        </div>
      </div>

      {/* High-Density Ledger Table */}
      <div className="bg-white border border-slate-200/90 rounded-2xl shadow-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-400 font-mono uppercase text-[10px] tracking-wider">
              <tr>
                <th className="py-3 px-4">Run Identifier</th>
                <th className="py-3 px-4">Research Question & Domain</th>
                <th className="py-3 px-4">Status & Stage</th>
                <th className="py-3 px-4">Duration & Time</th>
                <th className="py-3 px-4">Critic Flags</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filteredRuns.length === 0 ? (
                <tr>
                  <td colSpan={6} className="py-12 text-center text-slate-400 font-mono text-xs">
                    No research sessions match the selected criteria.
                  </td>
                </tr>
              ) : (
                filteredRuns.map((r) => {
                  const isSelected = r.id === activeRunId;
                  const review = r.criticReview;
                  const flags = review ? review.unsupportedClaims.length + review.contradictions.length + review.missingEvidence.length + review.weakReasoning.length : 0;

                  return (
                    <tr
                      key={r.id}
                      className={`hover:bg-slate-50/80 transition-colors ${
                        isSelected ? 'bg-blue-50/40' : ''
                      }`}
                    >
                      <td className="py-4 px-4 font-mono font-bold text-slate-900 whitespace-nowrap">
                        {r.id}
                        {isSelected && (
                          <span className="ml-2 text-[10px] text-blue-700 bg-blue-100 px-1.5 py-0.5 rounded font-sans font-semibold">
                            Active
                          </span>
                        )}
                      </td>

                      <td className="py-4 px-4 max-w-md">
                        <div className="text-slate-900 font-bold truncate">{r.question}</div>
                        <div className="text-[11px] text-slate-500 font-medium mt-0.5">{r.targetDomain}</div>
                      </td>

                      <td className="py-4 px-4 whitespace-nowrap">
                        <span
                          className={`inline-block px-2 py-0.5 rounded-full text-[10px] font-semibold capitalize border ${
                            r.status === 'completed'
                              ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                              : r.status === 'in_progress'
                              ? 'bg-blue-50 text-blue-700 border-blue-200'
                              : 'bg-rose-50 text-rose-700 border-rose-200'
                          }`}
                        >
                          {r.status.replace('_', ' ')}
                        </span>
                        <div className="text-[10px] font-mono text-slate-400 mt-1 capitalize">
                          {r.currentStage.replace('_', ' ')}
                        </div>
                      </td>

                      <td className="py-4 px-4 font-mono text-[11px] text-slate-600 whitespace-nowrap">
                        <div>{r.stats?.executionTimeSeconds || 0}s</div>
                        <div className="text-[10px] text-slate-400 font-sans">
                          {new Date(r.createdAt).toLocaleDateString()}
                        </div>
                      </td>

                      <td className="py-4 px-4 font-mono text-[11px] whitespace-nowrap">
                        <span className="text-violet-700 font-bold">{flags}</span>
                      </td>

                      <td className="py-4 px-4 text-right whitespace-nowrap">
                        <div className="flex items-center justify-end gap-2">
                          <button
                            onClick={() => {
                              setActiveRunId(r.id);
                              showToast(`Active session switched to ${r.id}`, 'info');
                            }}
                            className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
                              isSelected
                                ? 'bg-blue-50 text-blue-700 border border-blue-200 cursor-default'
                                : 'bg-slate-100 hover:bg-slate-200 text-slate-700'
                            }`}
                          >
                            {isSelected ? 'Active' : 'Select'}
                          </button>

                          <Link
                            href="/control-room"
                            onClick={() => setActiveRunId(r.id)}
                            className="px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold transition-colors"
                          >
                            Inspect
                          </Link>
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
