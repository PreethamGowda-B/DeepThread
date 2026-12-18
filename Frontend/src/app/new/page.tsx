'use client';

import React, { useState } from 'react';
import { useRouter } from 'next/navigation';
import { useResearch } from '@/context/ResearchContext';
import {
  Sparkles,
  ArrowRight,
  AlertCircle,
  Cpu,
  CheckCircle2,
} from 'lucide-react';

const PRESET_TOPICS = [
  {
    title: 'GraphRAG vs Vector RAG',
    question:
      'Comparative evaluation of GraphRAG vs dense vector retrieval for multi-hop legal and scientific reasoning',
    domain: 'Information Retrieval & Multi-Hop Reasoning',
  },
  {
    title: 'Test-Time Compute vs Agent Tool Loops',
    question:
      'Test-time compute scaling (o1-style) vs agentic tool loops in complex multi-step mathematical proofs',
    domain: 'LLM Reasoning & Test-Time Optimization',
  },
  {
    title: 'Adversarial Self-Correction',
    question:
      'Adversarial self-correction and hallucination mitigation in multi-agent consensus workflows',
    domain: 'Multi-Agent Systems & Verification',
  },
];

const PIPELINE_STAGES = [
  { key: 'planning', label: 'Planning' },
  { key: 'parallel_research', label: 'Parallel Research' },
  { key: 'analysis', label: 'Dual Analysis' },
  { key: 'rag_indexing', label: 'Hybrid RAG' },
  { key: 'debate', label: 'Debate' },
  { key: 'final_review', label: 'Final Review' },
];

export default function NewResearchPage() {
  const router = useRouter();
  const { createNewRun, isLoading, streamProgress } = useResearch();

  const [question, setQuestion] = useState('');
  const [domain, setDomain] = useState('Computer Science & AI');
  const [maxEvidence, setMaxEvidence] = useState(12);
  const [validationError, setValidationError] = useState<string | null>(null);

  const handleApplyPreset = (preset: (typeof PRESET_TOPICS)[0]) => {
    setQuestion(preset.question);
    setDomain(preset.domain);
    setValidationError(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!question.trim()) {
      setValidationError('Please enter a research question or hypothesis before proceeding.');
      return;
    }

    if (question.trim().length < 12) {
      setValidationError(
        'Research question is too short. Please provide a detailed question (at least 12 characters).'
      );
      return;
    }

    setValidationError(null);

    const run = await createNewRun({
      question: question.trim(),
      targetDomain: domain,
      maxEvidenceCount: maxEvidence,
    });

    if (run) router.push('/control-room');
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Executive Formulation Header */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-slate-950 via-slate-900 to-indigo-950 border border-slate-800 p-6 md:p-8 text-white shadow-elevated">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -top-20 -right-20 h-60 w-60 rounded-full bg-indigo-500/20 blur-3xl"
        />
        <div className="relative z-10 space-y-3">
          <div className="inline-flex items-center gap-2 text-[11px] font-mono font-semibold text-indigo-300 uppercase tracking-wider">
            <Sparkles className="w-3.5 h-3.5" /> Multi-Agent Research Formulation
          </div>
          <h1 className="text-2xl md:text-3xl font-bold tracking-tight">
            Initialize Multi-Agent Investigation
          </h1>
          <p className="text-sm text-slate-300 leading-relaxed max-w-2xl">
            The orchestrator decomposes your prompt into parallel specialist tasks, indexes evidence into Qdrant + BM25 hybrid retrieval, executes adversarial debate cross-examination, and synthesizes a cited report.
          </p>

          <div className="pt-4 border-t border-white/10 space-y-2.5">
            <div className="text-[10.5px] font-mono font-semibold text-slate-400 uppercase tracking-wider">
              Curated Benchmark Formulations
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
              {PRESET_TOPICS.map((p, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => handleApplyPreset(p)}
                  className="p-3 rounded-xl border border-white/10 bg-white/[0.04] hover:bg-white/[0.09] hover:border-indigo-400/50 text-left transition-all group"
                >
                  <div className="text-xs font-semibold text-white group-hover:text-indigo-200 transition-colors">
                    {p.title}
                  </div>
                  <div className="text-[11px] text-slate-400 mt-1 line-clamp-1">{p.domain}</div>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Main Research Formulation Form */}
      <form
        onSubmit={handleSubmit}
        className="bg-white border border-slate-200/80 rounded-2xl p-6 md:p-8 shadow-card space-y-6"
      >
        <div className="space-y-2">
          <div className="flex items-center justify-between text-xs">
            <label htmlFor="research-question" className="font-semibold text-slate-900">
              Investigation Prompt / Hypothesis
            </label>
            <span className="font-mono text-slate-400 text-[11px]">
              {question.length} chars &bull; Min 12
            </span>
          </div>
          <textarea
            id="research-question"
            rows={4}
            value={question}
            onChange={(e) => {
              setQuestion(e.target.value);
              if (validationError) setValidationError(null);
            }}
            placeholder="e.g., Comparative evaluation of GraphRAG vs dense vector retrieval for multi-hop legal and scientific QA under high-distraction contexts..."
            className="w-full text-sm p-4 rounded-xl border border-slate-200 bg-slate-50/50 text-slate-900 placeholder:text-slate-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 transition-all leading-relaxed resize-none"
          />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          <div className="space-y-2">
            <label htmlFor="research-domain" className="text-xs font-semibold text-slate-900 block">
              Knowledge Domain
            </label>
            <input
              id="research-domain"
              type="text"
              value={domain}
              onChange={(e) => setDomain(e.target.value)}
              placeholder="e.g., Computer Science, Healthcare, Macroeconomics"
              className="w-full text-xs p-3 rounded-xl border border-slate-200 bg-slate-50/50 text-slate-900 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 transition-all"
            />
          </div>

          <div className="space-y-2">
            <div className="flex items-center justify-between text-xs">
              <label htmlFor="max-evidence" className="font-semibold text-slate-900">
                Maximum Evidence Passages
              </label>
              <span className="font-mono font-semibold text-indigo-600">{maxEvidence} Passages</span>
            </div>
            <div className="pt-2">
              <input
                id="max-evidence"
                type="range"
                min={6}
                max={30}
                step={3}
                value={maxEvidence}
                onChange={(e) => setMaxEvidence(Number(e.target.value))}
                className="w-full accent-indigo-600 cursor-pointer"
              />
              <div className="flex justify-between text-[10px] font-mono text-slate-400 mt-1">
                <span>6 (Fast)</span>
                <span>18 (Balanced)</span>
                <span>30 (Deep)</span>
              </div>
            </div>
          </div>
        </div>

        {validationError && (
          <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs flex items-center gap-2.5 font-medium">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{validationError}</span>
          </div>
        )}

        {/* Live Multi-Stage SSE Progress Tracker */}
        {isLoading && streamProgress && (
          <div className="rounded-xl border border-indigo-200 bg-indigo-50/60 p-5 space-y-3.5">
            <div className="flex items-center justify-between text-xs font-semibold text-indigo-950">
              <span className="flex items-center gap-2">
                <Cpu className="w-4 h-4 text-indigo-600 animate-pulse" />
                <span className="capitalize">
                  Stage: {streamProgress.stage.replace(/_/g, ' ')}
                </span>
              </span>
              <span className="font-mono text-indigo-700">{streamProgress.progressPercent}%</span>
            </div>

            <div className="w-full h-2 rounded-full bg-indigo-100 overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-blue-600 to-indigo-600 transition-all duration-300"
                style={{ width: `${Math.min(100, Math.max(5, streamProgress.progressPercent))}%` }}
              />
            </div>

            <p className="text-xs text-indigo-900">{streamProgress.message}</p>

            <div className="grid grid-cols-3 sm:grid-cols-6 gap-1.5 pt-1">
              {PIPELINE_STAGES.map((st) => {
                const active = streamProgress.stage === st.key;
                return (
                  <div
                    key={st.key}
                    className={`px-2 py-1.5 rounded-lg text-[10px] font-mono text-center border transition-colors ${
                      active
                        ? 'bg-indigo-600 text-white border-indigo-600 font-semibold'
                        : 'bg-white/80 text-slate-500 border-indigo-100'
                    }`}
                  >
                    {active && <CheckCircle2 className="w-3 h-3 inline mr-1" />}
                    {st.label}
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Submit Action */}
        <div className="pt-4 border-t border-slate-100 flex items-center justify-end gap-3">
          <button
            type="button"
            onClick={() => router.push('/')}
            className="px-4 py-2.5 rounded-xl text-xs font-medium text-slate-600 hover:text-slate-900 hover:bg-slate-100 transition-colors"
          >
            Cancel
          </button>

          <button
            type="submit"
            disabled={isLoading}
            className="inline-flex items-center gap-2 px-6 py-2.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 disabled:opacity-60 text-white text-xs font-semibold transition-all shadow-sm shadow-indigo-600/20"
          >
            {isLoading ? (
              <>
                <div className="w-3.5 h-3.5 rounded-full border-2 border-white border-t-transparent animate-spin" />
                <span>
                  {streamProgress
                    ? `${streamProgress.progressPercent}% — Running pipeline...`
                    : 'Running multi-agent research...'}
                </span>
              </>
            ) : (
              <>
                <span>Start Research</span>
                <ArrowRight className="w-4 h-4" />
              </>
            )}
          </button>
        </div>
      </form>
    </div>
  );
}
