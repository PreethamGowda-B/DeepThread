export type PipelineStage =
  | 'idle'
  | 'planning'
  | 'parallel_research'
  | 'critic_review'
  | 'final_synthesis'
  | 'completed'
  | 'cancelled';

export type SourceType = 'Web source' | 'Peer-reviewed Paper' | 'Technical Report' | 'Benchmark Dataset' | 'Preprint' | 'Academic Conference';

export interface EvidenceItem {
  id: string; // e.g., 'EVD-001'
  runId: string;
  question: string;
  sourceTitle: string;
  originalUrl: string;
  publisher: string;
  publicationYear: number;
  passage: string;
  relevanceScore: number; // 0.0 - 1.0
  retrievingAgentId: string;
  retrievingAgentName: string;
  retrievedAt: string;
  sourceType: SourceType;
  isOriginalSource: boolean; // original-source vs AI-generated
  associatedClaimIds: string[];
}

export interface AgentNode {
  id: string;
  name: string;
  role: string;
  stage: PipelineStage;
  status: 'pending' | 'running' | 'completed' | 'failed';
  task: string;
  summary: string;
  durationMs: number;
  evidenceProduced: string[]; // Evidence IDs
  toolCalls: {
    tool: string;
    query: string;
    resultsFound: number;
  }[];
  limitations?: string;
  findings?: string[];
}

export interface CriticReviewData {
  unsupportedClaims: string[];
  contradictions: string[];
  missingEvidence: string[];
  weakReasoning: string[];
  uncertainties: string[];
  assessment: string;
}

export interface FinalReport {
  title: string;
  researchQuestion: string;
  scope: string;
  executiveSummary: string;
  methodology: string;
  tasksPerformed: string[];
  keyFindings: {
    heading: string;
    content: string;
    evidenceIds: string[];
  }[];
  contradictionsAndGaps: {
    area: string;
    contradiction: string;
    missingEvidence: string;
  }[];
  calibratedConclusion: string;
  references: {
    id: string;
    citation: string;
    url: string;
  }[];
  generatedAt: string;
}

export interface ResearchRun {
  id: string;
  question: string;
  targetDomain: string;
  createdAt: string;
  completedAt?: string;
  currentStage: PipelineStage;
  progressPercent: number; // 0 to 100
  status: 'in_progress' | 'completed' | 'cancelled' | 'failed';
  agents: AgentNode[];
  criticReview?: CriticReviewData;
  evidence: EvidenceItem[];
  finalReport?: FinalReport;
  stats: {
    totalEvidenceCount: number;
    conflictsIdentified: number;
    executionTimeSeconds: number;
    activeAgentsCount: number;
  };
  eventLogs: {
    id: string;
    timestamp: string;
    stage: PipelineStage;
    agentId?: string;
    message: string;
    level: 'info' | 'success' | 'warn' | 'error';
  }[];
}
