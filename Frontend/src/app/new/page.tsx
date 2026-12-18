'use client';

import React, { useState } from 'react';
import { useRouter } from 'next/navigation';
import { useResearch } from '@/context/ResearchContext';
import {
  Sparkles,
  ArrowRight,
  AlertCircle,
} from 'lucide-react';

const PRESET_TOPICS = [
  {
    title: 'GraphRAG vs Vector RAG',
    question: 'Comparative evaluation of GraphRAG vs dense vector retrieval for multi-hop legal and scientific reasoning',
    domain: 'Information Retrieval & Multi-Hop Reasoning',
  },
  {
    title: 'Test-Time Compute vs Agent Tool Loops',
    question: 'Test-time compute scaling (o1-style) vs agentic tool loops in complex multi-step mathematical proofs',
    domain: 'LLM Reasoning & Test-Time Optimization',
  },
  {
    title: 'Adversarial Self-Correction',
    question: 'Adversarial self-correction and hallucination mitigation in multi-agent consensus workflows',
    domain: 'Multi-Agent Systems & Verification',
  },
];

export default function NewResearchPage() {
  const router = useRouter();
  const { createNewRun, isLoading, streamProgress } = useResearch();

  const [question, setQuestion] = useState('');
  const [domain, setDomain] = useState('Computer Science & AI');
  const [maxEvidence, setMaxEvidence] = useState(12);
  const [validationError, setValidationError] = useState<string | null>(null);

  const handleApplyPreset = (preset: typeof PRESET_TOPICS[0]) => {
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
      setValidationError('Research question is too short. Please provide a detailed question (at least 12 characters).');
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
    <div className="max-w-4xl mx-auto space-y-8">
      {/* Header */}
      <div className="bg-white border border-slate-200/90 rounded-2xl p-6 md:p-8 shadow-card">
        <div className="flex items-center gap-2 text-xs font-mono font-bold text-blue-600 uppercase tracking-wider mb-2">
          <Sparkles className="w-4 h-4" /> Multi-Agent Research Formulation
        </div>
        <h1 className="text-2xl font-bold text-slate-900 tracking-tight">
          Initialize Multi-Agent Investigation
        </h1>
        <p className="text-sm text-slate-600 mt-1.5 leading-relaxed max-w-2xl">
          The backend orchestrator decomposes your problem statement into parallel research specialists, conducts dual independent analyses, indexes evidence into hybrid RAG, executes adversarial debate cross-examination, and synthesizes a calibrated report.
        </p>

        {/* Preset Hypotheses */}
        <div className="mt-6 pt-5 border-t border-slate-100 space-y-2.5">
          <div className="text-xs font-mono font-semibold text-slate-400 uppercase tracking-wider">
            Curated Benchmark Formulations:
          </div>
          <div className="flex flex-wrap gap-2">
            {PRESET_TOPICS.map((p, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => handleApplyPreset(p)}
                className="text-xs px-3 py-1.5 rounded-lg border border-slate-200 bg-slate-50/70 hover:bg-blue-50/50 hover:border-blue-300 text-slate-700 transition-colors text-left"
              >
                &bull; <strong className="font-semibold text-slate-900">{p.title}</strong>
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Main Research Formulation Form */}
      <form onSubmit={handleSubmit} className="bg-white border border-slate-200/90 rounded-2xl p-6 md:p-8 shadow-card space-y-6">
        {/* Research Question Input */}
        <div className="space-y-2">
          <div className="flex items-center justify-between text-xs">
            <label htmlFor="research-question" className="font-bold text-slate-900">
              Investigation Prompt / Hypothesis
            </label>
            <span className="font-mono text-slate-400 text-[11px]">
              {question.length} characters &bull; Min 12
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
            className="w-full text-sm p-4 rounded-xl border border-slate-200 bg-slate-50/40 text-slate-900 placeholder:text-slate-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 transition-all font-normal leading-relaxed resize-none"
          />
        </div>

        {/* Domain & Field */}
        <div className="grid grid-cols-1 gap-5">
          <div className="space-y-2">
            <label htmlFor="research-domain" className="text-xs font-bold text-slate-900 block">
              Knowledge Domain
            </label>
            <input
              id="research-domain"
              type="text"
              value={domain}
              onChange={(e) => setDomain(e.target.value)}
              placeholder="e.g., Computer Science, Healthcare, Macroeconomics"
              className="w-full text-xs p-3 rounded-xl border border-slate-200 bg-slate-50/40 text-slate-900 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 transition-all"
            />
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4 flex flex-wrap gap-x-8 gap-y-3 text-xs">
          <div><span className="block text-[10px] uppercase tracking-wider text-slate-400 font-bold">Web research</span><strong className="mt-1 block text-slate-800">Tavily Search</strong></div>
          <div><span className="block text-[10px] uppercase tracking-wider text-slate-400 font-bold">Research memory</span><strong className="mt-1 block text-slate-800">Local Qdrant + Gemini embeddings</strong></div>
          <div><span className="block text-[10px] uppercase tracking-wider text-slate-400 font-bold">Workflow</span><strong className="mt-1 block text-slate-800">3 parallel specialists → 1 critic → report</strong></div>
        </div>

        {/* Max Evidence Passages */}
        <div className="space-y-2 pt-3 border-t border-slate-100">
          <div className="flex items-center justify-between text-xs">
            <label htmlFor="max-evidence" className="font-bold text-slate-900">
              Maximum Evidence Passages to Index
            </label>
            <span className="font-mono text-blue-600 font-bold">{maxEvidence} Passages</span>
          </div>
          <input
            id="max-evidence"
            type="range"
            min={4}
            max={24}
            step={2}
            value={maxEvidence}
            onChange={(e) => setMaxEvidence(Number(e.target.value))}
            className="w-full accent-blue-600 cursor-pointer"
          />
          <div className="flex justify-between text-[10px] font-mono text-slate-400">
            <span>4 Passages (Fast)</span>
            <span>12 Passages (Recommended)</span>
            <span>24 Passages (Comprehensive)</span>
          </div>
        </div>

        {/* Validation Error Banner */}
        {validationError && (
          <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-xs flex items-center gap-2.5">
            <AlertCircle className="w-4 h-4 shrink-0 text-rose-600" />
            <span>{validationError}</span>
          </div>
        )}

        {isLoading && streamProgress && (
          <div className="rounded-xl border border-blue-200 bg-blue-50/70 p-4 space-y-2">
            <div className="flex items-center justify-between text-xs font-semibold text-blue-900">
              <span>Stage: {streamProgress.stage.replace(/_/g, ' ')}</span>
              <span>{streamProgress.progressPercent}%</span>
            </div>
            <div className="w-full h-2 rounded-full bg-blue-100 overflow-hidden">
              <div
                className="h-full bg-blue-600 transition-all duration-300"
                style={{ width: `${Math.min(100, Math.max(5, streamProgress.progressPercent))}%` }}
              />
            </div>
            <p className="text-xs text-blue-800">{streamProgress.message}</p>
          </div>
        )}

        {/* Submit Action */}
        <div className="pt-4 flex items-center justify-end gap-3">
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
            className="inline-flex items-center gap-2 px-6 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-xs font-bold transition-all shadow-xs"
          >
            {isLoading ? (
              <>
                <div className="w-3.5 h-3.5 rounded-full border-2 border-white border-t-transparent animate-spin" />
                <span>
                  {streamProgress ? `${streamProgress.progressPercent}% — Running pipeline...` : 'Running multi-agent research...'}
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
