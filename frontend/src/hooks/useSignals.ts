import { useState, useEffect, useCallback } from 'react';
import { apiClient } from '../services/apiClient';

interface Signal {
  id: number;
  name: string;
  emitter_id: number;
  intent: number;
  ambiguity: number;
  compression: number;
  distortion: number;
  created_at: string;
  updated_at: string;
}

export const useSignals = () => {
  const [signals, setSignals] = useState<Signal[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const fetchSignals = useCallback(async () => {
    try {
      setIsLoading(true);
      setError(null);
      const response = await apiClient.get('/signals');
      setSignals(response.data);
    } catch (err) {
      setError('Failed to fetch signals');
      console.error('Failed to fetch signals:', err);
    } finally {
      setIsLoading(false);
    }
  }, []);

  const createSignal = useCallback(async (signalData: Omit<Signal, 'id' | 'created_at' | 'updated_at'>) => {
    try {
      await apiClient.post('/signals', signalData);
      await fetchSignals();
    } catch (err) {
      console.error('Failed to create signal:', err);
      throw err;
    }
  }, [fetchSignals]);

  const updateSignal = useCallback(async (id: number, signalData: Partial<Signal>) => {
    try {
      await apiClient.put(`/signals/${id}`, signalData);
      await fetchSignals();
    } catch (err) {
      console.error('Failed to update signal:', err);
      throw err;
    }
  }, [fetchSignals]);

  const deleteSignal = useCallback(async (id: number) => {
    try {
      await apiClient.delete(`/signals/${id}`);
      await fetchSignals();
    } catch (err) {
      console.error('Failed to delete signal:', err);
      throw err;
    }
  }, [fetchSignals]);

  useEffect(() => {
    fetchSignals();
  }, [fetchSignals]);

  return {
    signals,
    isLoading,
    error,
    fetchSignals,
    createSignal,
    updateSignal,
    deleteSignal
  };
};
