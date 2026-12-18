import { afterEach, describe, expect, it, vi } from 'vitest';
import { apiClient } from '../src/services/api';

const source = (index: number) => ({
  title: `Research source ${index}`,
  url: `https://example.com/source-${index}`,
  content: `Source passage ${index} with evidence for the research question.`,
  score: 0.9,
});

const responseBody = {
  id: 'RUN-0123456789',
  status: 'completed',
  report: {
    question: 'How do retrieval systems improve scientific research workflows?',
    summary: 'The report summarizes the collected evidence.',
    key_findings: ['Retrieval can provide useful context.'],
    specialist_findings: [1, 2, 3].map((index) => ({
      specialist_id: `SPECIALIST-0${index}`,
      focus: `Research angle ${index}`,
      summary: `Summary from specialist ${index}.`,
      findings: [`Finding from specialist ${index}.`],
      assumptions: [],
      uncertainties: [],
      sources: [source(index)],
    })),
    critic_review: {
      unsupported_claims: [],
      contradictions: ['One comparison needs additional support.'],
      missing_evidence: [],
      weak_reasoning: [],
      uncertainties: ['Coverage may be incomplete.'],
      assessment: 'The report is useful but has limits.',
    },
    limitations: ['Search coverage is limited to retrieved web pages.'],
    sources: [source(1), source(2), source(3)],
    created_at: '2026-10-29T12:00:00Z',
  },
};

const response = (body: unknown, status = 200) => ({
  ok: status >= 200 && status < 300,
  status,
  json: async () => body,
}) as Response;

afterEach(() => vi.unstubAllGlobals());

describe('DeepThread backend API client', () => {
  it('posts a question and maps three specialists, one critic, evidence, and report data', async () => {
    const fetchMock = vi.fn().mockResolvedValue(response(responseBody));
    vi.stubGlobal('fetch', fetchMock);

    const run = await apiClient.createRun({
      question: responseBody.report.question,
      targetDomain: 'Computer Science',
      maxEvidenceCount: 12,
    });

    expect(fetchMock).toHaveBeenCalledOnce();
    const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toContain('/api/research');
    expect(JSON.parse(String(options.body))).toEqual({
      question: responseBody.report.question,
      target_domain: 'Computer Science',
      max_sources_per_specialist: 4,
    });
    expect(run.status).toBe('completed');
    expect(run.agents.filter((agent) => agent.role === 'Parallel Research Specialist')).toHaveLength(3);
    expect(run.agents.filter((agent) => agent.role === 'Critic Agent')).toHaveLength(1);
    expect(run.criticReview?.contradictions).toHaveLength(1);
    expect(run.evidence).toHaveLength(3);
    expect(run.finalReport?.references).toHaveLength(3);
  });

  it('surfaces backend errors to the user', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response({ detail: 'Research run failed: TimeoutError' }, 502)));

    await expect(apiClient.createRun({ question: responseBody.report.question })).rejects.toThrow('Research run failed: TimeoutError');
  });
});
