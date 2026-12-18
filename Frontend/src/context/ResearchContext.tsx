'use client';

import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { AgentNode, ResearchRun } from '@/types/research';
import { apiClient, CreateResearchRunPayload, StreamProgressEvent } from '@/services/api';

interface ToastState {
  id: string;
  message: string;
  type: 'success' | 'info' | 'error';
}

interface ResearchContextType {
  runs: ResearchRun[];
  activeRunId: string;
  activeRun: ResearchRun | undefined;
  selectedAgentId: string | null;
  selectedAgent: AgentNode | undefined;
  isLoading: boolean;
  streamProgress: StreamProgressEvent | null;
  toasts: ToastState[];
  setActiveRunId: (id: string) => void;
  setSelectedAgentId: (agentId: string | null) => void;
  createNewRun: (payload: CreateResearchRunPayload) => Promise<ResearchRun | null>;
  showToast: (message: string, type?: ToastState['type']) => void;
  removeToast: (id: string) => void;
  refreshRuns: () => Promise<void>;
}

const ResearchContext = createContext<ResearchContextType | undefined>(undefined);
const RUNS_KEY = 'deepthread_research_runs_v1';
const ACTIVE_KEY = 'deepthread_active_run_id';

export const ResearchProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [runs, setRuns] = useState<ResearchRun[]>([]);
  const [activeRunId, setActiveRunIdState] = useState('');
  const [selectedAgentId, setSelectedAgentId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [streamProgress, setStreamProgress] = useState<StreamProgressEvent | null>(null);
  const [toasts, setToasts] = useState<ToastState[]>([]);
  const [hydrated, setHydrated] = useState(false);

  // 1. Initial hydration from localStorage
  useEffect(() => {
    try {
      const savedRuns = localStorage.getItem(RUNS_KEY);
      const savedActive = localStorage.getItem(ACTIVE_KEY) || '';
      const restoredRuns = savedRuns ? (JSON.parse(savedRuns) as ResearchRun[]) : [];
      const realRuns = restoredRuns.filter(
        (run) =>
          run &&
          !('isDemoData' in run && run.isDemoData) &&
          run.status === 'completed' &&
          Boolean(run.finalReport)
      );
      setRuns(realRuns);
      setActiveRunIdState(
        realRuns.some((run) => run.id === savedActive) ? savedActive : realRuns[0]?.id || ''
      );
    } catch {
      localStorage.removeItem(RUNS_KEY);
      localStorage.removeItem(ACTIVE_KEY);
    } finally {
      setHydrated(true);
    }
  }, []);

  // 2. Sync to localStorage whenever runs state changes
  useEffect(() => {
    if (!hydrated) return;
    if (runs.length) localStorage.setItem(RUNS_KEY, JSON.stringify(runs));
    else localStorage.removeItem(RUNS_KEY);
  }, [runs, hydrated]);

  // 3. Sync with backend server's saved archive on mount
  useEffect(() => {
    if (!hydrated) return;
    let isCancelled = false;

    const syncWithBackend = async () => {
      try {
        const summaries = await apiClient.listRuns();
        if (isCancelled || !summaries.length) return;

        // If client has no local runs, hydrate with the latest historical run from backend
        setRuns((currentRuns) => {
          if (currentRuns.length === 0 && summaries[0]) {
            apiClient
              .getRun(summaries[0].id)
              .then((fullRun) => {
                if (!isCancelled && fullRun) {
                  setRuns([fullRun]);
                  setActiveRunIdState(fullRun.id);
                  setSelectedAgentId(fullRun.agents[0]?.id || null);
                }
              })
              .catch(() => {});
          }
          return currentRuns;
        });
      } catch {
        // Backend offline or unreachable
      }
    };

    syncWithBackend();
    return () => {
      isCancelled = true;
    };
  }, [hydrated]);

  const showToast = useCallback((message: string, type: ToastState['type'] = 'info') => {
    const id = `toast-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    setToasts((previous) => [...previous, { id, message, type }]);
    window.setTimeout(() => setToasts((previous) => previous.filter((toast) => toast.id !== id)), 5000);
  }, []);

  const removeToast = useCallback(
    (id: string) => setToasts((previous) => previous.filter((toast) => toast.id !== id)),
    []
  );

  const setActiveRunId = useCallback(
    async (id: string) => {
      setActiveRunIdState(id);
      localStorage.setItem(ACTIVE_KEY, id);

      // If the target run is not fully loaded in memory, fetch it from backend
      const existing = runs.find((r) => r.id === id);
      if (!existing || !existing.finalReport) {
        try {
          const fullRun = await apiClient.getRun(id);
          if (fullRun) {
            setRuns((prev) => [fullRun, ...prev.filter((r) => r.id !== fullRun.id)]);
          }
        } catch {
          // If offline, preserve whatever is in memory
        }
      }
    },
    [runs]
  );

  const refreshRuns = useCallback(async () => {
    try {
      const summaries = await apiClient.listRuns();
      if (!summaries.length) return;
      showToast(`Synchronized ${summaries.length} research archive sessions from backend.`, 'info');
    } catch {
      showToast('Backend unavailable for history sync.', 'error');
    }
  }, [showToast]);

  const activeRun = useMemo(() => runs.find((run) => run.id === activeRunId), [runs, activeRunId]);
  const selectedAgent = activeRun?.agents.find((agent) => agent.id === selectedAgentId);

  const createNewRun = async (payload: CreateResearchRunPayload): Promise<ResearchRun | null> => {
    setIsLoading(true);
    setStreamProgress({
      runId: 'pending',
      node: 'initializing',
      stage: 'planning',
      progressPercent: 5,
      message: 'Connecting to DeepThread multi-agent orchestrator...',
    });
    const startedAt = performance.now();
    try {
      const responseRun = await apiClient.createRunStream(payload, (progressEvent) => {
        setStreamProgress(progressEvent);
      });
      const executionTime =
        responseRun.stats.executionTimeSeconds > 0
          ? responseRun.stats.executionTimeSeconds
          : Math.max(1, Math.round((performance.now() - startedAt) / 1000));

      const run: ResearchRun = {
        ...responseRun,
        stats: {
          ...responseRun.stats,
          executionTimeSeconds: executionTime,
        },
      };

      setRuns((previous) => [run, ...previous.filter((item) => item.id !== run.id)]);
      setActiveRunId(run.id);
      setSelectedAgentId(run.agents[0]?.id || null);
      showToast(`Multi-agent research run ${run.id} completed successfully.`, 'success');
      return run;
    } catch (error) {
      showToast(
        error instanceof Error
          ? error.message
          : 'Research request failed. Please check that the backend is running.',
        'error'
      );
      return null;
    } finally {
      setIsLoading(false);
      setStreamProgress(null);
    }
  };

  return (
    <ResearchContext.Provider
      value={{
        runs,
        activeRunId,
        activeRun,
        selectedAgentId,
        selectedAgent,
        isLoading,
        streamProgress,
        toasts,
        setActiveRunId,
        setSelectedAgentId,
        createNewRun,
        showToast,
        removeToast,
        refreshRuns,
      }}
    >
      {children}
    </ResearchContext.Provider>
  );
};

export const useResearch = () => {
  const context = useContext(ResearchContext);
  if (!context) throw new Error('useResearch must be used within a ResearchProvider');
  return context;
};
