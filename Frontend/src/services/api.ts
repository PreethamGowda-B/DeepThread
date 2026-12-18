import {
  AgentNode,
  EvidenceItem,
  FinalReport,
  PipelineStage,
  ResearchRun,
} from '@/types/research';

export interface CreateResearchRunPayload {
  question: string;
  targetDomain?: string;
  sources?: { arxiv: boolean; semanticScholar: boolean; web: boolean; qdrantArchive: boolean };
  rigorLevel?: 'standard' | 'deep' | 'exhaustive';
  maxEvidenceCount?: number;
  useMock?: boolean;
}

export interface ResearchRunSummary {
  id: string;
  question: string;
  targetDomain: string;
  createdAt: string;
  status: 'completed' | 'in_progress' | 'failed' | 'cancelled';
  evidenceCount: number;
  conflictsCount: number;
  executionTimeSeconds: number;
  summary: string;
}

export interface BackendHealth {
  status: string;
  service: string;
  version: string;
  provider: string;
  search_provider: string;
  reports_directory: string;
  use_mock_llm: boolean;
}

export interface StreamProgressEvent {
  runId: string;
  node: string;
  stage: string;
  progressPercent: number;
  message: string;
}

interface LegacyBackendSource {
  title: string;
  url: string;
  content: string;
  score?: number | null;
}

interface LegacyBackendFinding {
  specialist_id: string;
  focus: string;
  summary: string;
  findings: string[];
  assumptions: string[];
  uncertainties: string[];
  sources: LegacyBackendSource[];
}

interface LegacyBackendReport {
  question: string;
  summary: string;
  key_findings: string[];
  specialist_findings: LegacyBackendFinding[];
  critic_review: {
    unsupported_claims: string[];
    contradictions: string[];
    missing_evidence: string[];
    weak_reasoning: string[];
    uncertainties: string[];
    assessment: string;
  };
  limitations: string[];
  sources: LegacyBackendSource[];
  created_at: string;
}

interface LegacyBackendRun {
  id: string;
  status: 'completed' | 'failed';
  report: LegacyBackendReport | null;
  error?: string | null;
}

const API_URL = (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000').replace(/\/$/, '');

function convertLegacyBackendRun(data: LegacyBackendRun, domain?: string): ResearchRun {
  if (!data.report) throw new Error(data.error || 'The backend returned no research report.');
  const report = data.report;
  const evidenceByUrl = new Map<string, string>();
  const evidence: EvidenceItem[] = report.sources.map((source, index) => {
    const id = `EVD-${String(index + 1).padStart(3, '0')}`;
    evidenceByUrl.set(source.url, id);
    const finding = report.specialist_findings.find((item) =>
      item.sources.some((candidate) => candidate.url === source.url)
    );
    return {
      id,
      runId: data.id,
      question: report.question,
      sourceTitle: source.title,
      originalUrl: source.url,
      publisher: (() => {
        try {
          return new URL(source.url).hostname;
        } catch {
          return 'Web source';
        }
      })(),
      publicationYear: 0,
      passage: source.content,
      relevanceScore: source.score ?? 0,
      retrievingAgentId: finding?.specialist_id || 'ORCHESTRATOR',
      retrievingAgentName: finding?.focus || 'Research source',
      retrievedAt: report.created_at,
      sourceType: 'Web source',
      isOriginalSource: false,
      associatedClaimIds: [],
    };
  });

  const agents: AgentNode[] = report.specialist_findings.map((finding) => ({
    id: finding.specialist_id,
    name: finding.focus,
    role: 'Parallel Research Specialist',
    stage: 'parallel_research',
    status: 'completed',
    task: finding.focus,
    summary: finding.summary,
    findings: finding.findings,
    durationMs: 0,
    evidenceProduced: finding.sources
      .map((source) => evidenceByUrl.get(source.url))
      .filter((id): id is string => Boolean(id)),
    toolCalls: [{ tool: 'Web Search', query: report.question, resultsFound: finding.sources.length }],
    limitations: [...finding.assumptions, ...finding.uncertainties].join(' '),
  }));

  agents.push({
    id: 'CRITIC-01',
    name: 'Research Critic',
    role: 'Critic Agent',
    stage: 'critic_review',
    status: 'completed',
    task: 'Evaluate all three specialist findings for unsupported claims, contradictions, evidence gaps, reasoning weaknesses, and uncertainty.',
    summary: report.critic_review.assessment,
    durationMs: 0,
    evidenceProduced: [],
    toolCalls: [],
    limitations: report.critic_review.uncertainties.join(' '),
  });

  const finalReport: FinalReport = {
    title: `Research report: ${report.question}`,
    researchQuestion: report.question,
    scope: domain || 'Scope was defined by the three specialist tasks generated for this question.',
    executiveSummary: report.summary,
    methodology:
      'The orchestrator decomposed the question into three distinct tasks. Three research specialists ran in parallel using web search and Qdrant retrieval. One critic reviewed their findings before the orchestrator synthesized this report.',
    tasksPerformed: report.specialist_findings.map((finding) => finding.focus),
    keyFindings: report.key_findings.map((content, index) => ({
      heading: `Finding ${index + 1}`,
      content,
      evidenceIds: evidence.map((item) => item.id),
    })),
    contradictionsAndGaps: [
      ...report.critic_review.contradictions.map((contradiction) => ({
        area: 'Contradiction identified by critic',
        contradiction,
        missingEvidence: '',
      })),
      ...report.critic_review.missing_evidence.map((missingEvidence) => ({
        area: 'Evidence gap identified by critic',
        contradiction: '',
        missingEvidence,
      })),
      ...report.critic_review.unsupported_claims.map((claim) => ({
        area: 'Unsupported claim identified by critic',
        contradiction: claim,
        missingEvidence: 'Additional primary-source support is required.',
      })),
    ],
    calibratedConclusion: report.critic_review.assessment,
    references: report.sources.map((source, index) => ({
      id: evidenceByUrl.get(source.url) || `EVD-${String(index + 1).padStart(3, '0')}`,
      citation: source.title,
      url: source.url,
    })),
    generatedAt: report.created_at,
  };

  const timestamp = new Date(report.created_at).toLocaleTimeString();
  const eventLogs: ResearchRun['eventLogs'] = [
    {
      id: `${data.id}-orchestrated`,
      timestamp,
      stage: 'planning',
      message: 'Orchestrator decomposed the question into three distinct specialist tasks.',
      level: 'success',
    },
    ...agents
      .filter((agent) => agent.role === 'Parallel Research Specialist')
      .map((agent) => ({
        id: `${data.id}-${agent.id}`,
        timestamp,
        stage: 'parallel_research' as PipelineStage,
        agentId: agent.id,
        message: `${agent.name} completed research with ${agent.evidenceProduced.length} cited sources.`,
        level: 'success' as const,
      })),
    {
      id: `${data.id}-critic`,
      timestamp,
      stage: 'critic_review',
      agentId: 'CRITIC-01',
      message: 'The critic reviewed all three specialist findings and identified uncertainty and evidence gaps.',
      level: 'info',
    },
    {
      id: `${data.id}-synthesized`,
      timestamp,
      stage: 'final_synthesis',
      message: 'Orchestrator synthesized the final report using specialist evidence and critic feedback.',
      level: 'success',
    },
  ];

  return {
    id: data.id,
    question: report.question,
    targetDomain: domain || 'General research',
    createdAt: report.created_at,
    completedAt: report.created_at,
    currentStage: 'completed',
    progressPercent: 100,
    status: 'completed',
    agents,
    criticReview: {
      unsupportedClaims: report.critic_review.unsupported_claims,
      contradictions: report.critic_review.contradictions,
      missingEvidence: report.critic_review.missing_evidence,
      weakReasoning: report.critic_review.weak_reasoning,
      uncertainties: report.critic_review.uncertainties,
      assessment: report.critic_review.assessment,
    },
    evidence,
    finalReport,
    stats: {
      totalEvidenceCount: evidence.length,
      conflictsIdentified: report.critic_review.contradictions.length,
      executionTimeSeconds: 0,
      activeAgentsCount: 0,
    },
    eventLogs,
  };
}

export const apiClient = {
  /**
   * Ping backend to check service readiness, active provider, and search tools.
   */
  async checkHealth(): Promise<BackendHealth | null> {
    try {
      const response = await fetch(`${API_URL}/health`, {
        method: 'GET',
        headers: { Accept: 'application/json' },
        cache: 'no-store',
      });
      if (!response.ok) return null;
      return (await response.json()) as BackendHealth;
    } catch {
      return null;
    }
  },

  /**
   * Submits a research question to the multi-agent backend orchestrator.
   */
  async createRun(payload: CreateResearchRunPayload): Promise<ResearchRun> {
    let response: Response;
    const requestBody: Record<string, unknown> = {
      question: payload.question,
      target_domain: payload.targetDomain,
      max_sources_per_specialist: Math.max(1, Math.min(10, Math.ceil((payload.maxEvidenceCount || 12) / 3))),
    };
    if (payload.useMock !== undefined) {
      requestBody.use_mock = payload.useMock;
    }

    try {
      response = await fetch(`${API_URL}/api/research`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(requestBody),
      });
    } catch (networkError) {
      throw new Error(
        `Unable to reach DeepThread Backend at ${API_URL}. Please ensure the backend is running (run 'python run_backend.py' or 'start_backend.bat').`
      );
    }

    const body = await response.json().catch(() => null);

    if (!response.ok) {
      // Handle orchestrator strict refusal (HTTP 400 with detail)
      if (response.status === 400 && body?.detail) {
        throw new Error(body.detail);
      }
      // Handle input validation error (HTTP 422)
      if (response.status === 422 && body?.detail) {
        const detailMsg = Array.isArray(body.detail)
          ? body.detail.map((item: { msg?: string }) => item.msg).filter(Boolean).join('; ')
          : body.detail;
        throw new Error(`Validation Error: ${detailMsg || 'Invalid research input.'}`);
      }
      throw new Error(body?.detail || `Research request failed with status code ${response.status}.`);
    }

    // Direct match with new multi-agent backend schema
    if (body && Array.isArray(body.agents) && Array.isArray(body.evidence) && body.finalReport) {
      return body as ResearchRun;
    }

    // Fallback for legacy prototype schema if encountered
    return convertLegacyBackendRun(body as LegacyBackendRun, payload.targetDomain);
  },

  /**
   * Streams real-time LangGraph stage progress via SSE, resolving with the completed ResearchRun.
   * Falls back to synchronous createRun() if the stream endpoint is unavailable.
   */
  async createRunStream(
    payload: CreateResearchRunPayload,
    onProgress?: (event: StreamProgressEvent) => void
  ): Promise<ResearchRun> {
    const requestBody: Record<string, unknown> = {
      question: payload.question,
      target_domain: payload.targetDomain,
      max_sources_per_specialist: Math.max(1, Math.min(10, Math.ceil((payload.maxEvidenceCount || 12) / 3))),
    };
    if (payload.useMock !== undefined) {
      requestBody.use_mock = payload.useMock;
    }

    let response: Response;
    try {
      response = await fetch(`${API_URL}/api/research/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
        body: JSON.stringify(requestBody),
      });
    } catch {
      throw new Error(
        `Unable to reach DeepThread Backend at ${API_URL}. Please ensure the backend is running.`
      );
    }

    if (response.status === 404 || response.status === 405) {
      return this.createRun(payload);
    }

    if (!response.ok || !response.body) {
      const body = await response.json().catch(() => null);
      throw new Error(body?.detail || `Streaming research request failed (${response.status}).`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    let completedRun: ResearchRun | null = null;

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      const chunks = buffer.split('\n\n');
      buffer = chunks.pop() ?? '';

      for (const chunk of chunks) {
        const lines = chunk.split('\n');
        let eventName = 'message';
        const dataLines: string[] = [];
        for (const line of lines) {
          if (line.startsWith('event:')) eventName = line.slice(6).trim();
          else if (line.startsWith('data:')) dataLines.push(line.slice(5).trim());
        }
        if (!dataLines.length) continue;
        const parsed = JSON.parse(dataLines.join('\n'));
        if (eventName === 'progress' && onProgress) {
          onProgress(parsed as StreamProgressEvent);
        } else if (eventName === 'error') {
          throw new Error(parsed?.detail || 'Research workflow failed.');
        } else if (eventName === 'complete') {
          completedRun = parsed as ResearchRun;
        }
      }
    }

    if (!completedRun) {
      throw new Error('Research stream ended before delivering a completed report.');
    }
    return completedRun;
  },

  /**
   * Lists saved historical research runs from the backend.
   */
  async listRuns(): Promise<ResearchRunSummary[]> {
    try {
      const response = await fetch(`${API_URL}/api/research`, {
        method: 'GET',
        headers: { Accept: 'application/json' },
        cache: 'no-store',
      });
      if (!response.ok) return [];
      const list = await response.json().catch(() => []);
      return Array.isArray(list) ? (list as ResearchRunSummary[]) : [];
    } catch {
      return [];
    }
  },

  /**
   * Retrieves full details for a saved research run.
   */
  async getRun(runId: string): Promise<ResearchRun> {
    const response = await fetch(`${API_URL}/api/research/${encodeURIComponent(runId)}`, {
      method: 'GET',
      headers: { Accept: 'application/json' },
    });
    const body = await response.json().catch(() => null);
    if (!response.ok) {
      throw new Error(body?.detail || `Failed to retrieve run ${runId} (${response.status}).`);
    }
    return body as ResearchRun;
  },

  /**
   * Downloads raw synthesized Markdown report for a run.
   */
  async getMarkdownReport(runId: string): Promise<string> {
    const response = await fetch(
      `${API_URL}/api/research/${encodeURIComponent(runId)}/report.md`,
      { method: 'GET' }
    );
    if (!response.ok) throw new Error(`Report for ${runId} not found.`);
    return await response.text();
  },

  /**
   * Downloads raw Post-Debate Review Markdown for a run.
   */
  async getMarkdownReview(runId: string): Promise<string> {
    const response = await fetch(
      `${API_URL}/api/research/${encodeURIComponent(runId)}/review.md`,
      { method: 'GET' }
    );
    if (!response.ok) throw new Error(`Review for ${runId} not found.`);
    return await response.text();
  },
};
