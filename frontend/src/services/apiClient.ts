import axios, { AxiosInstance, AxiosRequestConfig, AxiosResponse } from 'axios';

// SIGNALFRACTURE API Client
// Ultra-high complexity HTTP client with full backend integration

class ApiClient {
  private client: AxiosInstance;
  private baseURL: string;

  constructor() {
    this.baseURL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

    this.client = axios.create({
      baseURL: this.baseURL,
      timeout: 30000, // 30 seconds
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
      },
    });

    this.setupInterceptors();
  }

  private setupInterceptors() {
    // Request interceptor for authentication and logging
    this.client.interceptors.request.use(
      (config: AxiosRequestConfig) => {
        // Add timestamp for performance monitoring
        (config as any).startTime = Date.now();

        // Log requests in development
        if (process.env.NODE_ENV === 'development') {
          console.log(`API Request: ${config.method?.toUpperCase()} ${config.url}`, config);
        }

        return config;
      },
      (error) => {
        console.error('API Request Error:', error);
        return Promise.reject(error);
      }
    );

    // Response interceptor for error handling and logging
    this.client.interceptors.response.use(
      (response: AxiosResponse) => {
        // Calculate response time
        const duration = Date.now() - (response.config as any).startTime;

        // Log responses in development
        if (process.env.NODE_ENV === 'development') {
          console.log(`API Response: ${response.status} ${response.config.method?.toUpperCase()} ${response.config.url} (${duration}ms)`, response.data);
        }

        return response;
      },
      (error) => {
        // Enhanced error handling
        if (error.response) {
          // Server responded with error status
          const { status, data } = error.response;
          console.error(`API Error ${status}:`, data);

          // Handle specific error codes
          switch (status) {
            case 400:
              throw new Error(`Validation Error: ${data.error || 'Invalid request'}`);
            case 401:
              throw new Error('Authentication required');
            case 403:
              throw new Error('Access forbidden');
            case 404:
              throw new Error(`Resource not found: ${error.config.url}`);
            case 429:
              throw new Error('Rate limit exceeded');
            case 500:
              throw new Error('Internal server error');
            default:
              throw new Error(`API Error ${status}: ${data.error || 'Unknown error'}`);
          }
        } else if (error.request) {
          // Network error
          console.error('Network Error:', error.request);
          throw new Error('Network connection failed');
        } else {
          // Other error
          console.error('Request Error:', error.message);
          throw new Error(`Request failed: ${error.message}`);
        }
      }
    );
  }

  // Generic HTTP methods
  async get<T = any>(url: string, config?: AxiosRequestConfig): Promise<AxiosResponse<T>> {
    return this.client.get(url, config);
  }

  async post<T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<AxiosResponse<T>> {
    return this.client.post(url, data, config);
  }

  async put<T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<AxiosResponse<T>> {
    return this.client.put(url, data, config);
  }

  async patch<T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<AxiosResponse<T>> {
    return this.client.patch(url, data, config);
  }

  async delete<T = any>(url: string, config?: AxiosRequestConfig): Promise<AxiosResponse<T>> {
    return this.client.delete(url, config);
  }

  // Health check
  async healthCheck(): Promise<AxiosResponse<any>> {
    return this.get('/health');
  }

  // Emitter endpoints
  async getEmitters(params?: { page?: number; page_size?: number; search?: string; type_filter?: string }): Promise<AxiosResponse<any>> {
    return this.get('/api/v1/emitters', { params });
  }

  async createEmitter(data: any): Promise<AxiosResponse<any>> {
    return this.post('/api/v1/emitters', data);
  }

  async getEmitter(id: string): Promise<AxiosResponse<any>> {
    return this.get(`/api/v1/emitters/${id}`);
  }

  async updateEmitter(id: string, data: any): Promise<AxiosResponse<any>> {
    return this.put(`/api/v1/emitters/${id}`, data);
  }

  async deleteEmitter(id: string): Promise<AxiosResponse<any>> {
    return this.delete(`/api/v1/emitters/${id}`);
  }

  // Receiver endpoints
  async getReceivers(params?: { page?: number; page_size?: number; search?: string; type_filter?: string }): Promise<AxiosResponse<any>> {
    return this.get('/api/v1/receivers', { params });
  }

  async createReceiver(data: any): Promise<AxiosResponse<any>> {
    return this.post('/api/v1/receivers', data);
  }

  async getReceiver(id: string): Promise<AxiosResponse<any>> {
    return this.get(`/api/v1/receivers/${id}`);
  }

  async updateReceiver(id: string, data: any): Promise<AxiosResponse<any>> {
    return this.put(`/api/v1/receivers/${id}`, data);
  }

  async deleteReceiver(id: string): Promise<AxiosResponse<any>> {
    return this.delete(`/api/v1/receivers/${id}`);
  }

  // Signal endpoints
  async getSignals(params?: { page?: number; page_size?: number; emitter_id?: string; signal_type?: string }): Promise<AxiosResponse<any>> {
    return this.get('/api/v1/signals', { params });
  }

  async createSignal(data: any): Promise<AxiosResponse<any>> {
    return this.post('/api/v1/signals', data);
  }

  async getSignal(id: string): Promise<AxiosResponse<any>> {
    return this.get(`/api/v1/signals/${id}`);
  }

  async updateSignal(id: string, data: any): Promise<AxiosResponse<any>> {
    return this.put(`/api/v1/signals/${id}`, data);
  }

  async deleteSignal(id: string): Promise<AxiosResponse<any>> {
    return this.delete(`/api/v1/signals/${id}`);
  }

  // Scenario endpoints
  async getScenarios(params?: { page?: number; page_size?: number; status?: string; search?: string }): Promise<AxiosResponse<any>> {
    return this.get('/api/v1/scenarios', { params });
  }

  async createScenario(data: any): Promise<AxiosResponse<any>> {
    return this.post('/api/v1/scenarios', data);
  }

  async getScenario(id: string): Promise<AxiosResponse<any>> {
    return this.get(`/api/v1/scenarios/${id}`);
  }

  async updateScenario(id: string, data: any): Promise<AxiosResponse<any>> {
    return this.put(`/api/v1/scenarios/${id}`, data);
  }

  async deleteScenario(id: string): Promise<AxiosResponse<any>> {
    return this.delete(`/api/v1/scenarios/${id}`);
  }

  // Simulation endpoints
  async runScenario(data: { scenario_id: string; steps?: number; real_time?: boolean }): Promise<AxiosResponse<any>> {
    return this.post('/api/v1/scenario/run', data);
  }

  async getScenarioState(scenarioId: string, timestep: number): Promise<AxiosResponse<any>> {
    return this.get(`/api/v1/scenario/state/${scenarioId}/${timestep}`);
  }

  // Analytics endpoints
  async getScenarioAnalytics(scenarioId: string, timestep?: number, metrics?: string[]): Promise<AxiosResponse<any>> {
    const params: any = {};
    if (timestep !== undefined) params.timestep = timestep;
    if (metrics) params.metrics = metrics.join(',');

    return this.get(`/api/v1/scenario/analytics/${scenarioId}`, { params });
  }

  // SFL endpoints
  async compileSFL(data: { source: string; validate_only?: boolean }): Promise<AxiosResponse<any>> {
    return this.post('/api/v1/sfl/compile', data);
  }

  // Bulk operations
  async bulkCreate(data: { emitters?: any[]; receivers?: any[]; signals?: any[] }): Promise<AxiosResponse<any>> {
    return this.post('/api/v1/bulk/create', data);
  }

  // Export/Import endpoints
  async exportScenario(data: { scenario_id: string; include_history?: boolean; format?: string }): Promise<AxiosResponse<any>> {
    return this.post('/api/v1/export', data);
  }

  async importScenario(data: { data: any; format?: string; validate_only?: boolean }): Promise<AxiosResponse<any>> {
    return this.post('/api/v1/import', data);
  }

  // WebSocket connections for real-time updates (placeholder)
  connectWebSocket(path: string): WebSocket | null {
    try {
      const wsUrl = this.baseURL.replace(/^http/, 'ws');
      return new WebSocket(`${wsUrl}${path}`);
    } catch (error) {
      console.error('WebSocket connection failed:', error);
      return null;
    }
  }

  // Batch operations for performance
  async batchRequests(requests: Array<{ method: string; url: string; data?: any }>): Promise<AxiosResponse<any>[]> {
    const promises = requests.map(req => {
      switch (req.method.toUpperCase()) {
        case 'GET':
          return this.get(req.url);
        case 'POST':
          return this.post(req.url, req.data);
        case 'PUT':
          return this.put(req.url, req.data);
        case 'DELETE':
          return this.delete(req.url);
        default:
          throw new Error(`Unsupported method: ${req.method}`);
      }
    });

    return Promise.all(promises);
  }

  // Caching layer for frequently accessed data
  private cache: Map<string, { data: any; timestamp: number; ttl: number }> = new Map();

  async getCached<T>(key: string, fetcher: () => Promise<AxiosResponse<T>>, ttl: number = 300000): Promise<AxiosResponse<T>> {
    const cached = this.cache.get(key);
    const now = Date.now();

    if (cached && (now - cached.timestamp) < cached.ttl) {
      return { ...cached.data, cached: true } as AxiosResponse<T>;
    }

    const response = await fetcher();
    this.cache.set(key, { data: response, timestamp: now, ttl });

    return response;
  }

  clearCache(pattern?: string): void {
    if (pattern) {
      for (const key of this.cache.keys()) {
        if (key.includes(pattern)) {
          this.cache.delete(key);
        }
      }
    } else {
      this.cache.clear();
    }
  }

  // Request deduplication to prevent duplicate requests
  private pendingRequests: Map<string, Promise<any>> = new Map();

  async deduplicatedRequest<T>(
    key: string,
    requestFn: () => Promise<AxiosResponse<T>>,
    ttl: number = 1000
  ): Promise<AxiosResponse<T>> {
    const existing = this.pendingRequests.get(key);

    if (existing) {
      return existing;
    }

    const promise = requestFn().finally(() => {
      // Clean up after TTL
      setTimeout(() => {
        this.pendingRequests.delete(key);
      }, ttl);
    });

    this.pendingRequests.set(key, promise);
    return promise;
  }
}

// Export singleton instance
export const apiClient = new ApiClient();

// Export types for TypeScript support
export interface ApiResponse<T = any> {
  data: T;
  status: number;
  statusText: string;
  headers: any;
  config: any;
}

export default apiClient;
