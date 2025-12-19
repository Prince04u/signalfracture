import { useState, useEffect, useCallback } from 'react';
import { apiClient } from '../services/apiClient';

interface SimulationAnalytics {
  simulation_id: number;
  scenario_name: string;
  total_steps: number;
  metrics_over_time: {
    step: number;
    misalignment_index: number;
    semantic_entropy: number;
    fracture_depth: number;
    alignment_half_life: number;
    timestamp: string;
  }[];
  summary_metrics: {
    avg_misalignment: number;
    max_misalignment: number;
    avg_entropy: number;
    max_entropy: number;
    avg_fracture_depth: number;
    max_fracture_depth: number;
    final_alignment_half_life: number;
    total_events: number;
  };
  key_events: {
    step: number;
    type: string;
    severity: string;
    description: string;
    impact: number;
  }[];
}

export const useAnalytics = () => {
  const [analytics, setAnalytics] = useState<SimulationAnalytics | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const fetchAnalytics = useCallback(async (simulationId: number) => {
    try {
      setIsLoading(true);
      setError(null);
      const response = await apiClient.get(`/scenario/analytics/${simulationId}`);
      setAnalytics(response.data);
    } catch (err) {
      setError('Failed to fetch analytics');
      setAnalytics(null);
      console.error('Failed to fetch analytics:', err);
      throw err;
    } finally {
      setIsLoading(false);
    }
  }, []);

  const clearAnalytics = useCallback(() => {
    setAnalytics(null);
    setError(null);
  }, []);

  return {
    analytics,
    isLoading,
    error,
    fetchAnalytics,
    clearAnalytics
  };
};
