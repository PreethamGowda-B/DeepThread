'use client';

import React, { useState } from 'react';
import { useResearch } from '@/context/ResearchContext';
import { EvidenceItem } from '@/types/research';
import {
  FileSearch,
  Search,
  Filter,
  ExternalLink,
  Copy,
  Check,
  Download,
  Database,
  Tag,
  BookOpen,
  Calendar,
  Layers,
  X,
  Sparkles,
  ArrowUpDown,
} from 'lucide-react';

export default function EvidenceExplorerPage() {
  const { activeRun, showToast } = useResearch();

  const [searchQuery, setSearchQuery] = useState('');
  const [selectedType, setSelectedType] = useState<string>('all');
  const [selectedAgent, setSelectedAgent] = useState<string>('all');
  const [originalOnly, setOriginalOnly] = useState<boolean>(false);
  const [sortBy, setSortBy] = useState<'relevance' | 'year' | 'id'>('relevance');
  const [inspectEvidence, setInspectEvidence] = useState<EvidenceItem | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const evidenceList = activeRun?.evidence || [];

  // Filter evidence
  const filteredEvidence = evidenceList.filter((item) => {
    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      const matchTitle = item.sourceTitle.toLowerCase().includes(q);
      const matchPassage = item.passage.toLowerCase().includes(q);
      const matchPublisher = item.publisher.toLowerCase().includes(q);
      const matchId = item.id.toLowerCase().includes(q);
      if (!matchTitle && !matchPassage && !matchPublisher && !matchId) return false;
    }

    if (selectedType !== 'all' && item.sourceType !== selectedType) {
      return false;
    }

    if (selectedAgent !== 'all' && item.retrievingAgentId !== selectedAgent) {
      return false;
    }

    if (originalOnly && !item.isOriginalSource) {
      return false;
    }

    return true;
  });

  // Sort evidence
  const sortedEvidence = [...filteredEvidence].sort((a, b) => {
    if (sortBy === 'relevance') {
      return (b.relevanceScore || 0) - (a.relevanceScore || 0);
    }
    if (sortBy === 'year') {
      return (b.publicationYear || 0) - (a.publicationYear || 0);
    }
    return a.id.localeCompare(b.id);
  });

  const handleCopyCitation = (item: EvidenceItem) => {
    const citation = `[${item.id}] ${item.sourceTitle}. ${item.publisher} (${item.publicationYear || 'n.d.'}). ${item.originalUrl || ''}`;
    navigator.clipboard.writeText(citation);
    setCopiedId(item.id);
    showToast(`Citation copied for ${item.id}`, 'info');
    setTimeout(() => setCopiedId(null), 2000);
  };

  const handleExportJSON = () => {
    const dataStr = 'data:text/json;charset=utf-8,' + encodeURIComponent(JSON.stringify(sortedEvidence, null, 2));
    const downloadAnchor = document.createElement('a');
    downloadAnchor.setAttribute('href', dataStr);
    downloadAnchor.setAttribute('download', `evidence_${activeRun?.id || 'export'}.json`);
    document.body.appendChild(downloadAnchor);
    downloadAnchor.click();
    downloadAnchor.remove();
    showToast('Evidence corpus downloaded as JSON.', 'success');
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white border border-slate-200/90 rounded-2xl p-6 shadow-card flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="font-mono text-xs px-2.5 py-0.5 rounded-md bg-blue-50 text-blue-700 font-bold border border-blue-200/70">
              STAGE 01 EVIDENCE CORPUS
            </span>
          </div>
          <h1 className="text-xl font-bold text-slate-900 mt-1 flex items-center gap-2">
            <FileSearch className="w-5 h-5 text-blue-600" />
            Evidence Reading & Provenance Workspace
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Public web sources and retrieved passages collected by the three parallel research specialists.
          </p>
        </div>

        <button
          onClick={handleExportJSON}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold transition-colors"
        >
          <Download className="w-3.5 h-3.5" />
          <span>Export Corpus JSON</span>
        </button>
      </div>

      {/* Search & Filter Toolbar */}
      <div className="bg-white border border-slate-200/90 rounded-2xl p-4 shadow-card space-y-3">
        <div className="flex flex-wrap items-center gap-3">
          {/* Search Box */}
          <div className="relative flex-1 min-w-[240px]">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Filter by title, passage, publisher, or ID..."
              className="w-full pl-10 pr-4 py-2 text-xs rounded-xl border border-slate-200 bg-slate-50/50 text-slate-900 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 transition-all"
            />
            {searchQuery && (
              <button
                onClick={() => setSearchQuery('')}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            )}
          </div>

          {/* Type Filter */}
          <select
            value={selectedType}
            onChange={(e) => setSelectedType(e.target.value)}
            className="text-xs py-2 px-3 rounded-xl border border-slate-200 bg-slate-50/50 text-slate-700 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/20 transition-all cursor-pointer font-medium"
          >
            <option value="all">All Source Types</option>
            <option value="Peer-reviewed Paper">Peer-reviewed Paper</option>
            <option value="Technical Report">Technical Report</option>
            <option value="Benchmark Dataset">Benchmark Dataset</option>
            <option value="Preprint">Preprint</option>
            <option value="Academic Conference">Academic Conference</option>
          </select>

          {/* Sort By */}
          <div className="flex items-center gap-1.5 text-xs text-slate-500 font-medium">
            <ArrowUpDown className="w-3.5 h-3.5 text-slate-400" />
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as any)}
              className="text-xs py-2 px-3 rounded-xl border border-slate-200 bg-slate-50/50 text-slate-700 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/20 transition-all cursor-pointer font-medium"
            >
              <option value="relevance">Sort: Relevance Score</option>
              <option value="year">Sort: Publication Year</option>
              <option value="id">Sort: Evidence ID</option>
            </select>
          </div>

          {/* Original Source Checkbox */}
          <label className="flex items-center gap-2 text-xs text-slate-600 cursor-pointer select-none px-2">
            <input
              type="checkbox"
              checked={originalOnly}
              onChange={(e) => setOriginalOnly(e.target.checked)}
              className="rounded border-slate-300 text-blue-600 focus:ring-blue-500"
            />
            <span className="font-medium">Original Sources Only</span>
          </label>
        </div>

        {/* Results Counter */}
        <div className="flex items-center justify-between text-[11px] text-slate-500 font-mono pt-2 border-t border-slate-100">
          <span>Showing {sortedEvidence.length} of {evidenceList.length} indexed passages</span>
          <span>Corpus ID: {activeRun?.id || 'N/A'}</span>
        </div>
      </div>

      {/* Evidence Cards Grid */}
      <div className="space-y-4">
        {sortedEvidence.length === 0 ? (
          <div className="bg-white border border-slate-200/90 rounded-2xl p-12 text-center shadow-card">
            <Database className="w-8 h-8 text-slate-300 mx-auto mb-2" />
            <h3 className="text-sm font-bold text-slate-800">No Evidence Matches Query</h3>
            <p className="text-xs text-slate-500 mt-1">Try relaxing filters or search terms.</p>
          </div>
        ) : (
          sortedEvidence.map((item) => {
            const isCopied = copiedId === item.id;
            const relevancePct = Math.round((item.relevanceScore || 0) * 100);

            return (
              <div
                key={item.id}
                className="bg-white border border-slate-200/90 hover:border-slate-300 rounded-2xl p-6 shadow-card hover:shadow-elevated transition-all space-y-4"
              >
                {/* Card Top Row */}
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2.5 flex-wrap">
                      <span className="font-mono text-xs px-2.5 py-0.5 rounded-md bg-blue-50 text-blue-700 font-bold border border-blue-200/70">
                        {item.id}
                      </span>
                      <span className="text-xs px-2.5 py-0.5 rounded-full font-mono uppercase bg-slate-100 text-slate-700 border border-slate-200">
                        {item.sourceType}
                      </span>
                      {item.isOriginalSource && (
                        <span className="text-[10px] px-2 py-0.5 rounded-full font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                          Source record
                        </span>
                      )}
                      <span className="text-xs text-slate-400 font-mono">
                        via <strong className="text-slate-600 font-semibold">{item.retrievingAgentId}</strong>
                      </span>
                    </div>

                    <h2 className="text-base font-bold text-slate-900 mt-1 leading-snug">
                      {item.sourceTitle}
                    </h2>
                  </div>

                  {/* Actions & Relevance */}
                  <div className="flex items-center gap-2">
                    <div className="px-3 py-1 rounded-lg bg-slate-50 border border-slate-200/70 text-right">
                      <div className="text-[9px] font-mono uppercase text-slate-400 font-semibold">Relevance</div>
                      <div className="font-mono text-xs font-bold text-blue-600">{relevancePct}%</div>
                    </div>

                    <button
                      onClick={() => handleCopyCitation(item)}
                      title="Copy citation"
                      className="p-2 rounded-xl text-slate-400 hover:text-slate-700 hover:bg-slate-100 border border-slate-200 transition-colors"
                    >
                      {isCopied ? <Check className="w-4 h-4 text-emerald-600" /> : <Copy className="w-4 h-4" />}
                    </button>

                    {item.originalUrl && (
                      <a
                        href={item.originalUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        title="Open original source"
                        className="p-2 rounded-xl text-slate-400 hover:text-blue-600 hover:bg-blue-50 border border-slate-200 transition-colors"
                      >
                        <ExternalLink className="w-4 h-4" />
                      </a>
                    )}
                  </div>
                </div>

                {/* Evidence Passage */}
                <div className="p-4 rounded-xl bg-slate-50/80 border border-slate-200/60 text-slate-800 text-xs leading-relaxed font-normal">
                  &ldquo;{item.passage}&rdquo;
                </div>

                {/* Associated Claims if present */}
                {item.associatedClaimIds && item.associatedClaimIds.length > 0 && (
                  <div className="flex items-center gap-2 flex-wrap font-mono text-[10px] text-slate-400">
                    <span>Associated Claims:</span>
                    {item.associatedClaimIds.map((cid) => (
                      <span key={cid} className="px-2 py-0.5 rounded bg-blue-50 text-blue-700 font-bold border border-blue-200/60">
                        {cid}
                      </span>
                    ))}
                  </div>
                )}

                {/* Metadata Footer */}
                <div className="flex flex-wrap items-center justify-between gap-2 pt-3 border-t border-slate-100 text-[11px] text-slate-500 font-mono">
                  <div className="flex items-center gap-3">
                    <span>Publisher: <strong className="text-slate-700 font-semibold">{item.publisher}</strong></span>
                    <span>&bull;</span>
                    <span>Year: <strong className="text-slate-700 font-semibold">{item.publicationYear || 'N/A'}</strong></span>
                  </div>

                  <button
                    onClick={() => setInspectEvidence(item)}
                    className="text-blue-600 hover:text-blue-700 font-bold flex items-center gap-1"
                  >
                    View Full Provenance Dossier &rarr;
                  </button>
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* Deep Provenance Modal Drawer */}
      {inspectEvidence && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 bg-slate-950/30 backdrop-blur-sm flex items-center justify-center p-4 sm:p-6"
          onClick={() => setInspectEvidence(null)}
        >
          <div
            className="bg-white rounded-2xl border border-slate-200/90 shadow-floating max-w-2xl w-full p-6 space-y-4 max-h-[85vh] overflow-y-auto"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-start justify-between pb-4 border-b border-slate-100">
              <div>
                <span className="font-mono text-xs px-2.5 py-0.5 rounded-md bg-blue-50 text-blue-700 font-bold border border-blue-200/70">
                  {inspectEvidence.id}
                </span>
                <h3 className="text-base font-bold text-slate-900 mt-1">
                  {inspectEvidence.sourceTitle}
                </h3>
              </div>
              <button
                onClick={() => setInspectEvidence(null)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <div className="text-[10px] font-mono uppercase text-slate-400 font-semibold mb-1">
                  Full Passage Content
                </div>
                <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 text-slate-900 leading-relaxed">
                  {inspectEvidence.passage}
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div className="p-3 rounded-xl bg-slate-50 border border-slate-200">
                  <div className="text-[10px] font-mono text-slate-400 uppercase font-semibold">Retrieving Specialist</div>
                  <div className="font-mono font-bold text-slate-900 mt-0.5">{inspectEvidence.retrievingAgentId}</div>
                </div>

                <div className="p-3 rounded-xl bg-slate-50 border border-slate-200">
                  <div className="text-[10px] font-mono text-slate-400 uppercase font-semibold">Publisher & Citation</div>
                  <div className="font-medium text-slate-900 mt-0.5">{inspectEvidence.publisher} ({inspectEvidence.publicationYear || 'N/A'})</div>
                </div>
              </div>

              {inspectEvidence.originalUrl && (
                <div>
                  <div className="text-[10px] font-mono uppercase text-slate-400 font-semibold mb-1">
                    Canonical Source URI / DOI
                  </div>
                  <a
                    href={inspectEvidence.originalUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-blue-600 hover:underline font-mono text-xs break-all"
                  >
                    {inspectEvidence.originalUrl}
                  </a>
                </div>
              )}
            </div>

            <div className="pt-4 border-t border-slate-100 flex justify-end">
              <button
                onClick={() => setInspectEvidence(null)}
                className="px-4 py-2 rounded-xl bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800"
              >
                Close Provenance View
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
