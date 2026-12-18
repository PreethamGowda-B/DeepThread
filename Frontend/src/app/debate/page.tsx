'use client';

import React from 'react';
import Link from 'next/link';
import { useResearch } from '@/context/ResearchContext';
import { AlertTriangle, CheckCircle2, ShieldCheck } from 'lucide-react';

export default function CriticReviewPage() {
  const { activeRun } = useResearch();
  const critic = activeRun?.agents.find((agent) => agent.role === 'Critic Agent');
  const review = activeRun?.criticReview;

  if (!activeRun || !review) {
    return (
      <div className="mx-auto my-12 max-w-lg rounded-2xl border border-slate-200 bg-white p-12 text-center shadow-card">
        <ShieldCheck className="mx-auto mb-3 h-8 w-8 text-slate-300" />
        <h1 className="text-sm font-bold text-slate-900">No critic review available</h1>
        <p className="mt-1.5 text-xs text-slate-500">Start research to receive a critic review of evidence gaps, contradictions, and uncertainty.</p>
        <Link href="/new" className="mt-5 inline-flex rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700">Start research</Link>
      </div>
    );
  }

  const sections = [
    { title: 'Unsupported claims', entries: review.unsupportedClaims, tone: 'rose' },
    { title: 'Contradictions', entries: review.contradictions, tone: 'amber' },
    { title: 'Missing evidence', entries: review.missingEvidence, tone: 'blue' },
    { title: 'Weak reasoning', entries: review.weakReasoning, tone: 'violet' },
    { title: 'Uncertainties', entries: review.uncertainties, tone: 'slate' },
  ];

  return (
    <div className="space-y-6">
      <header className="rounded-2xl border border-slate-200 bg-white p-6 shadow-card">
        <div className="flex items-center gap-2 text-xs font-mono font-bold uppercase tracking-wider text-violet-600"><ShieldCheck className="h-4 w-4" /> Single critic review · {critic?.id || 'CRITIC-01'}</div>
        <h1 className="mt-2 text-xl font-bold text-slate-900">Evidence critique</h1>
        <p className="mt-1 text-xs text-slate-500">The critic reviews all three specialist findings before the orchestrator prepares the report.</p>
        <div className="mt-4 rounded-xl border border-violet-100 bg-violet-50/60 p-4 text-sm leading-relaxed text-slate-700">{review.assessment}</div>
      </header>

      <div className="grid gap-4 md:grid-cols-2">
        {sections.map((section) => (
          <section key={section.title} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card">
            <div className="flex items-center justify-between gap-3 border-b border-slate-100 pb-3">
              <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900"><AlertTriangle className="h-4 w-4 text-amber-500" />{section.title}</h2>
              <span className="rounded-full bg-slate-100 px-2 py-0.5 font-mono text-[10px] text-slate-600">{section.entries.length}</span>
            </div>
            {section.entries.length ? (
              <ul className="mt-3 space-y-2">{section.entries.map((entry, index) => <li key={`${section.title}-${index}`} className="rounded-xl bg-slate-50 p-3 text-xs leading-relaxed text-slate-700">{entry}</li>)}</ul>
            ) : (
              <p className="mt-3 flex items-center gap-2 text-xs text-slate-500"><CheckCircle2 className="h-4 w-4 text-emerald-500" />No items identified by the critic.</p>
            )}
          </section>
        ))}
      </div>
    </div>
  );
}
