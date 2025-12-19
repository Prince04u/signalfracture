import { useState, useEffect, useCallback } from 'react';
import { apiClient } from '../services/apiClient';

interface Receiver {
  id: number;
  name: string;
  openness: number;
  bias_sensitivity: number;
  interpretation_depth: number;
  trust_threshold: number;
  created_at: string;
  updated_at: string;
}

export const useReceivers = () => {
  const [receivers, setReceivers] = useState<Receiver[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const fetchReceivers = useCallback(async () => {
    try {
      setIsLoading(true);
      setError(null);
      const response = await apiClient.get('/receivers');
      setReceivers(response.data);
    } catch (err) {
      setError('Failed to fetch receivers');
      console.error('Failed to fetch receivers:', err);
    } finally {
      setIsLoading(false);
    }
  }, []);

  const createReceiver = useCallback(async (receiverData: Omit<Receiver, 'id' | 'created_at' | 'updated_at'>) => {
    try {
      await apiClient.post('/receivers', receiverData);
      await fetchReceivers();
    } catch (err) {
      console.error('Failed to create receiver:', err);
      throw err;
    }
  }, [fetchReceivers]);

  const updateReceiver = useCallback(async (id: number, receiverData: Partial<Receiver>) => {
    try {
      await apiClient.put(`/receivers/${id}`, receiverData);
      await fetchReceivers();
    } catch (err) {
      console.error('Failed to update receiver:', err);
      throw err;
    }
  }, [fetchReceivers]);

  const deleteReceiver = useCallback(async (id: number) => {
    try {
      await apiClient.delete(`/receivers/${id}`);
      await fetchReceivers();
    } catch (err) {
      console.error('Failed to delete receiver:', err);
      throw err;
    }
  }, [fetchReceivers]);

  useEffect(() => {
    fetchReceivers();
  }, [fetchReceivers]);

  return {
    receivers,
    isLoading,
    error,
    fetchReceivers,
    createReceiver,
    updateReceiver,
    deleteReceiver
  };
};
