'use client';

import React from 'react';
import Link from 'next/link';
import { useResearch } from '@/context/ResearchContext';
import { BookOpen, ExternalLink, Search } from 'lucide-react';

export default function SpecialistFindingsPage() {
  const { activeRun } = useResearch();
  const findings = activeRun?.agents.filter((agent) => agent.role === 'Parallel Research Specialist') || [];

  if (!activeRun) {
    return (
      <div className="mx-auto my-12 max-w-lg rounded-2xl border border-slate-200 bg-white p-12 text-center shadow-card">
        <Search className="mx-auto mb-3 h-8 w-8 text-slate-300" />
        <h1 className="text-sm font-bold text-slate-900">No research selected</h1>
        <p className="mt-1.5 text-xs text-slate-500">Start a real research run to see the findings from its three specialists.</p>
        <Link href="/new" className="mt-5 inline-flex rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700">Start research</Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <header className="rounded-2xl border border-slate-200 bg-white p-6 shadow-card">
        <div className="flex items-center gap-2 text-xs font-mono font-bold uppercase tracking-wider text-blue-600"><BookOpen className="h-4 w-4" /> Three parallel specialists</div>
        <h1 className="mt-2 text-xl font-bold text-slate-900">Research findings</h1>
        <p className="mt-1 text-xs text-slate-500">Each specialist investigates one part of the question and returns source-backed findings.</p>
        <p className="mt-3 border-t border-slate-100 pt-3 text-sm text-slate-700">{activeRun.question}</p>
      </header>

      {findings.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">This run has no specialist findings.</div>
      ) : findings.map((agent, index) => (
        <article key={agent.id} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-card">
          <div className="flex items-start justify-between gap-4 border-b border-slate-100 pb-4">
            <div>
              <div className="font-mono text-[10px] font-bold uppercase tracking-wider text-blue-600">Specialist 0{index + 1} · {agent.id}</div>
              <h2 className="mt-1 text-base font-bold text-slate-900">{agent.name}</h2>
              <p className="mt-1 text-xs text-slate-500">{agent.task}</p>
            </div>
            <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-[10px] font-semibold text-emerald-700">{agent.status}</span>
          </div>
          <p className="mt-4 text-sm leading-relaxed text-slate-700">{agent.summary}</p>
          {agent.findings?.length ? <ul className="mt-4 list-disc space-y-2 pl-5 text-xs leading-relaxed text-slate-700">{agent.findings.map((finding, findingIndex) => <li key={`${agent.id}-${findingIndex}`}>{finding}</li>)}</ul> : null}
          <ul className="mt-4 space-y-2">
            {agent.evidenceProduced.map((evidenceId) => {
              const item = activeRun.evidence.find((evidence) => evidence.id === evidenceId);
              return item ? <li key={evidenceId} className="rounded-xl bg-slate-50 p-3 text-xs text-slate-700"><span className="mr-2 font-mono text-[10px] text-blue-600">{evidenceId}</span>{item.passage}</li> : null;
            })}
          </ul>
          {agent.limitations && <p className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs leading-relaxed text-amber-900"><strong>Assumptions and uncertainty:</strong> {agent.limitations}</p>}
          <div className="mt-4 flex flex-wrap gap-2">
            {agent.evidenceProduced.map((evidenceId) => {
              const item = activeRun.evidence.find((evidence) => evidence.id === evidenceId);
              return item ? <a key={evidenceId} href={item.originalUrl} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-2.5 py-1.5 text-[11px] font-medium text-slate-600 hover:border-blue-300 hover:text-blue-700">{item.sourceTitle}<ExternalLink className="h-3 w-3" /></a> : null;
            })}
          </div>
        </article>
      ))}
    </div>
  );
}
