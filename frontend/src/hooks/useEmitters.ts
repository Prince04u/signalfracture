import { useState, useEffect, useCallback } from 'react';
import { apiClient } from '../services/apiClient';

interface Emitter {
  id: number;
  name: string;
  expressiveness: number;
  bias_sensitivity: number;
  contextual_awareness: number;
  intent_clarity: number;
  created_at: string;
  updated_at: string;
}

export const useEmitters = () => {
  const [emitters, setEmitters] = useState<Emitter[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const fetchEmitters = useCallback(async () => {
    try {
      setIsLoading(true);
      setError(null);
      const response = await apiClient.get('/emitters');
      setEmitters(response.data);
    } catch (err) {
      setError('Failed to fetch emitters');
      console.error('Failed to fetch emitters:', err);
    } finally {
      setIsLoading(false);
    }
  }, []);

  const createEmitter = useCallback(async (emitterData: Omit<Emitter, 'id' | 'created_at' | 'updated_at'>) => {
    try {
      await apiClient.post('/emitters', emitterData);
      await fetchEmitters(); // Refresh the list
    } catch (err) {
      console.error('Failed to create emitter:', err);
      throw err;
    }
  }, [fetchEmitters]);

  const updateEmitter = useCallback(async (id: number, emitterData: Partial<Emitter>) => {
    try {
      await apiClient.put(`/emitters/${id}`, emitterData);
      await fetchEmitters(); // Refresh the list
    } catch (err) {
      console.error('Failed to update emitter:', err);
      throw err;
    }
  }, [fetchEmitters]);

  const deleteEmitter = useCallback(async (id: number) => {
    try {
      await apiClient.delete(`/emitters/${id}`);
      await fetchEmitters(); // Refresh the list
    } catch (err) {
      console.error('Failed to delete emitter:', err);
      throw err;
    }
  }, [fetchEmitters]);

  useEffect(() => {
    fetchEmitters();
  }, [fetchEmitters]);

  return {
    emitters,
    isLoading,
    error,
    fetchEmitters,
    createEmitter,
    updateEmitter,
    deleteEmitter
  };
};
