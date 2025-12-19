import { useState, useEffect, useCallback } from 'react';
import { apiClient } from '../services/apiClient';

interface Simulation {
  id: number;
  scenario_id: number;
  status: 'running' | 'paused' | 'completed' | 'failed';
  current_step: number;
  total_steps: number;
  start_time: string;
  end_time?: string;
  progress_percentage: number;
}

interface Scenario {
  id: number;
  name: string;
  description: string;
}

export const useSimulation = () => {
  const [simulations, setSimulations] = useState<Simulation[]>([]);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const fetchSimulations = useCallback(async () => {
    try {
      setIsLoading(true);
      setError(null);
      const response = await apiClient.get('/simulations');
      setSimulations(response.data);
    } catch (err) {
      setError('Failed to fetch simulations');
      console.error('Failed to fetch simulations:', err);
    } finally {
      setIsLoading(false);
    }
  }, []);

  const fetchScenarios = useCallback(async () => {
    try {
      const response = await apiClient.get('/scenarios');
      setScenarios(response.data);
    } catch (err) {
      console.error('Failed to fetch scenarios:', err);
    }
  }, []);

  const runScenario = useCallback(async (scenarioId: number) => {
    try {
      await apiClient.post('/scenario/run', { scenario_id: scenarioId });
      // Refresh simulations after starting
      setTimeout(() => fetchSimulations(), 1000);
    } catch (err) {
      console.error('Failed to run scenario:', err);
      throw err;
    }
  }, [fetchSimulations]);

  const getSimulationState = useCallback(async (simulationId: number, step: number) => {
    try {
      const response = await apiClient.get(`/scenario/state/${simulationId}/${step}`);
      return response.data;
    } catch (err) {
      console.error('Failed to get simulation state:', err);
      throw err;
    }
  }, []);

  useEffect(() => {
    fetchSimulations();
    fetchScenarios();
  }, [fetchSimulations, fetchScenarios]);

  return {
    simulations,
    scenarios,
    isLoading,
    error,
    fetchSimulations,
    fetchScenarios,
    runScenario,
    getSimulationState
  };
};
