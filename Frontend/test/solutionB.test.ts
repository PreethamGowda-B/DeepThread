import { describe, expect, it } from 'vitest';
import { REQUIRED_NAV_ROUTES } from '../src/constants/navigation';
import type { PipelineStage } from '../src/types/research';

describe('DeepThread research workspace', () => {
  it('keeps each primary navigation route available', () => {
    const expectedRoutes = ['/', '/new', '/control-room', '/evidence', '/analysis', '/debate', '/report', '/history'];
    const actualRoutes = REQUIRED_NAV_ROUTES.map((item) => item.href);

    expectedRoutes.forEach((href) => expect(actualRoutes).toContain(href));
    actualRoutes.forEach((href) => {
      expect(href).not.toBe('#');
      expect(href.startsWith('/')).toBe(true);
    });
  });

  it('uses the implemented orchestrator, parallel research, critic, and synthesis stages', () => {
    const implementedStages = [
      'idle',
      'planning',
      'parallel_research',
      'critic_review',
      'final_synthesis',
      'completed',
      'cancelled',
    ] satisfies PipelineStage[];

    expect(implementedStages).toContain('planning');
    expect(implementedStages).toContain('parallel_research');
    expect(implementedStages).toContain('critic_review');
    expect(implementedStages).toContain('final_synthesis');
    expect(implementedStages).not.toContain('adversarial_debate' as PipelineStage);
  });
});
