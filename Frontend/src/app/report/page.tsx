'use client';

import React, { useState } from 'react';
import { useResearch } from '@/context/ResearchContext';
import {
  FileText,
  Copy,
  Download,
  Printer,
  ExternalLink,
  BookOpen,
  AlertTriangle,
  Sparkles,
  Check,
} from 'lucide-react';

export default function FinalReportPage() {
  const { activeRun, showToast } = useResearch();
  const [copied, setCopied] = useState(false);

  const report = activeRun?.finalReport;

  if (!report || !activeRun) {
    return (
      <div className="bg-white border border-slate-200/90 rounded-2xl p-12 text-center shadow-card max-w-lg mx-auto my-12">
        <FileText className="w-8 h-8 text-slate-300 mx-auto mb-3" />
        <h3 className="text-sm font-bold text-slate-900">Final Report Not Ready</h3>
        <p className="text-xs text-slate-500 mt-1.5 leading-relaxed">
          Start a research run to generate a verified, cited multi-agent research report.
        </p>
      </div>
    );
  }

  const handleCopyMarkdown = () => {
    const md = `# ${report.title}
**Research Run ID:** ${activeRun.id}
**Domain:** ${activeRun.targetDomain}
**Generated:** ${new Date(report.generatedAt).toLocaleString()}

## Executive Summary
${report.executiveSummary}

## Scope & Problem Statement
${report.scope}

## Methodology
${report.methodology}

## Key Findings
${report.keyFindings.map((kf) => `### ${kf.heading}\n${kf.content}\n*Citations:* ${kf.evidenceIds.join(', ')}`).join('\n\n')}

## Critic Review
${activeRun.criticReview?.assessment || 'No critic assessment returned.'}
${activeRun.criticReview ? Object.entries({ 'Unsupported claims': activeRun.criticReview.unsupportedClaims, 'Contradictions': activeRun.criticReview.contradictions, 'Missing evidence': activeRun.criticReview.missingEvidence, 'Weak reasoning': activeRun.criticReview.weakReasoning, 'Uncertainties': activeRun.criticReview.uncertainties }).map(([heading, entries]) => `### ${heading}\n${entries.length ? entries.map((entry) => `* ${entry}`).join('\n') : '* None identified.'}`).join('\n\n') : ''}

## Contradictions and Evidence Gaps
${report.contradictionsAndGaps.map((cg) => `* **${cg.area}:** ${cg.contradiction}\n  *Missing Evidence:* ${cg.missingEvidence}`).join('\n\n')}

## Formal References
${report.references.map((r) => `* [${r.id}] ${r.citation} ${r.url || ''}`).join('\n')}

## Calibrated Conclusion
${report.calibratedConclusion}
`;

    navigator.clipboard.writeText(md);
    setCopied(true);
    showToast('Publication Markdown copied to clipboard.', 'success');
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownloadJSON = () => {
    const dataStr = 'data:text/json;charset=utf-8,' + encodeURIComponent(JSON.stringify({ ...report, criticReview: activeRun.criticReview }, null, 2));
    const downloadAnchor = document.createElement('a');
    downloadAnchor.setAttribute('href', dataStr);
    downloadAnchor.setAttribute('download', `report_${activeRun.id}.json`);
    document.body.appendChild(downloadAnchor);
    downloadAnchor.click();
    downloadAnchor.remove();
    showToast('Publication JSON downloaded.', 'success');
  };

  const handlePrint = () => {
    window.print();
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Top Action Bar */}
      <div className="bg-white border border-slate-200/90 rounded-2xl p-4 shadow-card flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <span className="font-mono text-xs px-2.5 py-0.5 rounded-md bg-emerald-50 text-emerald-800 font-bold border border-emerald-200">
            COMPLETED RESEARCH REPORT
          </span>
          <span className="text-xs text-slate-400 font-mono">ID: {activeRun.id}</span>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={handleCopyMarkdown}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold transition-colors"
          >
            {copied ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
            <span>Copy Markdown</span>
          </button>

          <button
            onClick={handleDownloadJSON}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold transition-colors"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Export JSON</span>
          </button>

          <button
            onClick={handlePrint}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold transition-colors"
          >
            <Printer className="w-3.5 h-3.5" />
            <span>Print / PDF</span>
          </button>
        </div>
      </div>

      {/* Main Publication Document Container */}
      <article className="bg-white border border-slate-200/90 rounded-2xl p-8 md:p-12 shadow-elevated space-y-8 font-sans">
        {/* Document Header */}
        <header className="space-y-4 pb-8 border-b border-slate-200">
          <div className="flex items-center gap-2 text-xs font-mono text-indigo-600 font-bold uppercase tracking-wider">
            <Sparkles className="w-4 h-4" /> Verified Research Synthesis Paper
          </div>

          <h1 className="font-editorial-headline text-3xl sm:text-4xl md:text-[42px] font-semibold text-slate-950 leading-[1.15]">
            {report.title}
          </h1>

          <div className="flex flex-wrap items-center gap-4 text-xs font-mono text-slate-500 pt-2">
            <span>RUN: <strong className="text-slate-800 font-bold">{activeRun.id}</strong></span>
            <span>&bull;</span>
            <span>DOMAIN: <strong className="text-slate-800 font-bold">{activeRun.targetDomain}</strong></span>
            <span>&bull;</span>
            <span>SYNTHESIZED: <strong className="text-slate-800 font-bold">{new Date(report.generatedAt).toLocaleString()}</strong></span>
          </div>
        </header>

        {/* Executive Summary */}
        <section className="space-y-3">
          <h2 className="text-sm font-mono uppercase tracking-wider text-slate-400 font-bold">
            01. Executive Summary
          </h2>
          <div className="p-6 rounded-2xl bg-gradient-to-br from-slate-50 to-indigo-50/40 border border-slate-200/90 text-slate-900 text-sm sm:text-base leading-relaxed font-normal">
            {report.executiveSummary}
          </div>
        </section>

        {/* Scope & Methodology Grid */}
        <section className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="space-y-2 p-5 rounded-xl border border-slate-200 bg-white shadow-xs">
            <h2 className="text-xs font-mono uppercase tracking-wider text-slate-500 font-bold">
              02. Scope & Problem Statement
            </h2>
            <p className="text-xs text-slate-700 leading-relaxed font-normal">{report.scope}</p>
          </div>

          <div className="space-y-2 p-5 rounded-xl border border-slate-200 bg-white shadow-xs">
            <h2 className="text-xs font-mono uppercase tracking-wider text-slate-500 font-bold">
              03. Methodological Protocol
            </h2>
            <p className="text-xs text-slate-700 leading-relaxed font-normal">{report.methodology}</p>
          </div>
        </section>

        {/* Key Findings */}
        <section className="space-y-5">
          <h2 className="text-sm font-mono uppercase tracking-wider text-slate-400 font-bold">
            04. Calibrated Key Findings
          </h2>

          <div className="space-y-4">
            {report.keyFindings.map((kf, idx) => (
              <div key={idx} className="p-6 rounded-2xl border border-slate-200/90 bg-slate-50/30 space-y-3">
                <h3 className="text-base font-bold text-slate-900 leading-snug">
                  4.{idx + 1} &bull; {kf.heading}
                </h3>
                <p className="text-xs text-slate-700 leading-relaxed font-normal">
                  {kf.content}
                </p>
                {kf.evidenceIds && kf.evidenceIds.length > 0 && (
                  <div className="flex flex-wrap items-center gap-2 pt-1 font-mono text-[11px] text-slate-400">
                    <span>Grounding Citations:</span>
                    {kf.evidenceIds.map((id) => (
                      <span key={id} className="px-2 py-0.5 rounded bg-indigo-50 text-indigo-700 font-bold border border-indigo-200/60">
                        {id}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </section>

        {/* Critic Review */}
        {activeRun.criticReview && (
          <section className="space-y-4">
            <h2 className="text-sm font-mono uppercase tracking-wider text-slate-400 font-bold">05. Critic Review</h2>
            <p className="rounded-xl border border-violet-100 bg-violet-50/60 p-4 text-xs leading-relaxed text-slate-700">{activeRun.criticReview.assessment}</p>
            <div className="grid gap-3 sm:grid-cols-2">
              {[
                ['Unsupported claims', activeRun.criticReview.unsupportedClaims],
                ['Contradictions', activeRun.criticReview.contradictions],
                ['Missing evidence', activeRun.criticReview.missingEvidence],
                ['Weak reasoning', activeRun.criticReview.weakReasoning],
                ['Uncertainties', activeRun.criticReview.uncertainties],
              ].map(([heading, entries]) => (
                <div key={heading as string} className="rounded-xl border border-slate-200 p-4">
                  <h3 className="text-xs font-bold text-slate-900">{heading as string}</h3>
                  <ul className="mt-2 list-disc space-y-1 pl-4 text-xs leading-relaxed text-slate-600">
                    {(entries as string[]).length ? (entries as string[]).map((entry, index) => <li key={`${heading}-${index}`}>{entry}</li>) : <li>None identified.</li>}
                  </ul>
                </div>
              ))}
            </div>
          </section>
        )}

        {/* Contradictions & Evidence Gaps */}
        <section className="space-y-4">
          <h2 className="text-sm font-mono uppercase tracking-wider text-slate-400 font-bold">
            06. Contradictions & Unresolved Evidence Gaps
          </h2>

          <div className="space-y-3">
            {report.contradictionsAndGaps.map((cg, idx) => (
              <div key={idx} className="p-4 rounded-xl border border-amber-200 bg-amber-50/40 space-y-1.5 text-xs">
                <div className="font-bold text-amber-900">{cg.area}</div>
                <p className="text-amber-800 leading-relaxed font-normal">{cg.contradiction}</p>
                <div className="text-[11px] font-mono text-amber-700 pt-1">
                  <strong>Missing Empirical Data:</strong> {cg.missingEvidence}
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Formal Bibliography References */}
        <section className="space-y-4 pt-4 border-t border-slate-200">
          <h2 className="text-sm font-mono uppercase tracking-wider text-slate-400 font-bold">
            07. Research References
          </h2>

          <div className="space-y-2 font-mono text-xs">
            {report.references.map((ref) => (
              <div key={ref.id} className="p-3 rounded-lg border border-slate-100 bg-slate-50/50 flex items-start justify-between gap-3">
                <div className="space-y-0.5">
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-blue-600">[{ref.id}]</span>
                    <span className="font-sans font-semibold text-slate-900">{ref.citation}</span>
                  </div>
                </div>

                {ref.url && (
                  <a
                    href={ref.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-slate-400 hover:text-blue-600 p-1"
                  >
                    <ExternalLink className="w-3.5 h-3.5" />
                  </a>
                )}
              </div>
            ))}
          </div>
        </section>

        {/* Calibrated Conclusion */}
        {report.calibratedConclusion && (
          <section className="space-y-2 pt-4 border-t border-slate-200 text-xs">
            <h2 className="font-mono uppercase tracking-wider text-slate-400 font-bold">
              08. Calibrated Conclusion & Verification Takeaways
            </h2>
            <div className="p-5 rounded-2xl bg-slate-50 border border-slate-200 text-slate-800 leading-relaxed">
              {report.calibratedConclusion}
            </div>
          </section>
        )}
      </article>
    </div>
  );
}
