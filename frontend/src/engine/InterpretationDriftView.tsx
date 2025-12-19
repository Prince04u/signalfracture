import React, { useState, useEffect, useCallback } from 'react';
import {
  Box, Paper, Typography, Grid, Card, CardContent, Button,
  Slider, FormControlLabel, Switch, CircularProgress, Alert
} from '@mui/material';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  ResponsiveContainer, ScatterChart, Scatter, ReferenceLine
} from 'recharts';
import { TrendingUp, TrendingDown, Warning, Info } from '@mui/icons-material';
import { apiClient } from '../services/apiClient';

interface DriftData {
  step: number;
  confidence: number;
  drift: number;
  timestamp: string;
}

interface DriftAnalysis {
  trend: 'increasing' | 'decreasing' | 'stable';
  severity: 'low' | 'moderate' | 'high' | 'critical';
  rate: number;
  prediction: number;
}

export const InterpretationDriftView: React.FC = () => {
  const [driftData, setDriftData] = useState<DriftData[]>([]);
  const [analysis, setAnalysis] = useState<DriftAnalysis | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [autoRefresh, setAutoRefresh] = useState<boolean>(true);
  const [refreshInterval, setRefreshInterval] = useState<number>(3000);
  const [showTrendline, setShowTrendline] = useState<boolean>(true);
  const [alertThreshold, setAlertThreshold] = useState<number>(0.7);

  // Fetch drift data
  const fetchDriftData = useCallback(async () => {
    try {
      setIsLoading(true);

      // Simulate fetching interpretation data and calculating drift
      // In a real implementation, this would come from the backend
      const mockData: DriftData[] = [];
      const baseTime = Date.now() - (100 * 5000); // 100 steps, 5 seconds each

      for (let i = 0; i < 100; i++) {
        // Simulate realistic drift patterns
        baseConfidence = 0.8;
        driftFactor = Math.sin(i * 0.1) * 0.2 + Math.random() * 0.1;
        driftValue = Math.max(0, Math.min(1, 0.1 + i * 0.005 + driftFactor));

        mockData.push({
          step: i,
          confidence: Math.max(0.1, baseConfidence - driftValue * 0.3),
          drift: driftValue,
          timestamp: new Date(baseTime + i * 5000).toISOString()
        });
      }

      setDriftData(mockData);
      setAnalysis(analyzeDrift(mockData));

    } catch (error) {
      console.error('Failed to fetch drift data:', error);
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Analyze drift patterns
  const analyzeDrift = useCallback((data: DriftData[]): DriftAnalysis => {
    if (data.length < 10) {
      return {
        trend: 'stable',
        severity: 'low',
        rate: 0,
        prediction: 0.5
      };
    }

    // Calculate trend using linear regression
    const steps = data.map(d => d.step);
    const drifts = data.map(d => d.drift);

    // Simple linear regression
    const n = steps.length;
    const sumX = steps.reduce((a, b) => a + b, 0);
    const sumY = drifts.reduce((a, b) => a + b, 0);
    const sumXY = steps.reduce((sum, x, i) => sum + x * drifts[i], 0);
    const sumXX = steps.reduce((sum, x) => sum + x * x, 0);

    const slope = (n * sumXY - sumX * sumY) / (n * sumXX - sumX * sumX);
    const intercept = (sumY - slope * sumX) / n;

    // Determine trend
    let trend: 'increasing' | 'decreasing' | 'stable' = 'stable';
    if (slope > 0.001) trend = 'increasing';
    else if (slope < -0.001) trend = 'decreasing';

    // Determine severity
    const avgDrift = drifts.reduce((a, b) => a + b, 0) / drifts.length;
    let severity: 'low' | 'moderate' | 'high' | 'critical' = 'low';
    if (avgDrift > 0.8) severity = 'critical';
    else if (avgDrift > 0.6) severity = 'high';
    else if (avgDrift > 0.4) severity = 'moderate';

    // Predict next value
    const nextStep = Math.max(...steps) + 1;
    const prediction = Math.max(0, Math.min(1, slope * nextStep + intercept));

    return {
      trend,
      severity,
      rate: slope,
      prediction
    };
  }, []);

  // Auto-refresh effect
  useEffect(() => {
    if (autoRefresh) {
      const interval = setInterval(fetchDriftData, refreshInterval);
      return () => clearInterval(interval);
    }
  }, [autoRefresh, refreshInterval, fetchDriftData]);

  // Initial data fetch
  useEffect(() => {
    fetchDriftData();
  }, [fetchDriftData]);

  // Get severity color
  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'critical': return 'error';
      case 'high': return 'warning';
      case 'moderate': return 'info';
      default: return 'success';
    }
  };

  // Get trend icon
  const getTrendIcon = (trend: string) => {
    switch (trend) {
      case 'increasing': return <TrendingUp color="error" />;
      case 'decreasing': return <TrendingDown color="success" />;
      default: return <Info color="info" />;
    }
  };

  if (isLoading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress size={60} />
        <Typography variant="h6" sx={{ ml: 2 }}>
          Analyzing Interpretation Drift...
        </Typography>
      </Box>
    );
  }

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      <Paper sx={{ p: 2, mb: 2 }}>
        <Typography variant="h5" component="h1" gutterBottom>
          Interpretation Drift Analysis
        </Typography>
        <Typography variant="body2" color="text.secondary" paragraph>
          Monitor how interpretations deviate from original intent over time.
          Track semantic drift patterns and predict future misalignment.
        </Typography>

        {/* Controls */}
        <Grid container spacing={2} alignItems="center">
          <Grid item>
            <Button
              variant="outlined"
              onClick={fetchDriftData}
              disabled={isLoading}
            >
              Refresh Analysis
            </Button>
          </Grid>

          <Grid item>
            <FormControlLabel
              control={
                <Switch
                  checked={autoRefresh}
                  onChange={(e) => setAutoRefresh(e.target.checked)}
                />
              }
              label="Auto-refresh"
            />
          </Grid>

          <Grid item>
            <FormControlLabel
              control={
                <Switch
                  checked={showTrendline}
                  onChange={(e) => setShowTrendline(e.target.checked)}
                />
              }
              label="Show Trendline"
            />
          </Grid>

          {autoRefresh && (
            <Grid item xs={12} sm={3}>
              <Typography variant="caption" display="block" gutterBottom>
                Refresh Interval: {refreshInterval}ms
              </Typography>
              <Slider
                value={refreshInterval}
                onChange={(_e, value) => setRefreshInterval(value as number)}
                min={1000}
                max={10000}
                step={500}
                valueLabelDisplay="auto"
              />
            </Grid>
          )}
        </Grid>
      </Paper>

      {/* Alert for high drift */}
      {analysis && analysis.severity === 'critical' && (
        <Alert severity="error" sx={{ mb: 2 }} icon={<Warning />}>
          <Typography variant="body2">
            <strong>Critical Drift Detected:</strong> Semantic drift has reached dangerous levels.
            Consider intervention to restore alignment.
          </Typography>
        </Alert>
      )}

      {/* Analysis Summary */}
      {analysis && (
        <Grid container spacing={2} sx={{ mb: 2 }}>
          <Grid item xs={12} md={3}>
            <Card>
              <CardContent>
                <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                  {getTrendIcon(analysis.trend)}
                  <Typography variant="subtitle2" sx={{ ml: 1 }}>
                    Drift Trend
                  </Typography>
                </Box>
                <Typography variant="h6" color="primary">
                  {analysis.trend.toUpperCase()}
                </Typography>
                <Typography variant="caption">
                  Rate: {(analysis.rate * 1000).toFixed(3)} per step
                </Typography>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={3}>
            <Card>
              <CardContent>
                <Typography variant="subtitle2" gutterBottom>
                  Drift Severity
                </Typography>
                <Typography
                  variant="h6"
                  color={`${getSeverityColor(analysis.severity)}.main`}
                >
                  {analysis.severity.toUpperCase()}
                </Typography>
                <Typography variant="caption">
                  Current risk level
                </Typography>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={3}>
            <Card>
              <CardContent>
                <Typography variant="subtitle2" gutterBottom>
                  Average Drift
                </Typography>
                <Typography variant="h6">
                  {(driftData.reduce((sum, d) => sum + d.drift, 0) / driftData.length * 100).toFixed(1)}%
                </Typography>
                <Typography variant="caption">
                  Across all steps
                </Typography>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={3}>
            <Card>
              <CardContent>
                <Typography variant="subtitle2" gutterBottom>
                  Next Prediction
                </Typography>
                <Typography variant="h6">
                  {(analysis.prediction * 100).toFixed(1)}%
                </Typography>
                <Typography variant="caption">
                  Projected drift value
                </Typography>
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      )}

      {/* Charts */}
      <Grid container spacing={2} sx={{ flex: 1 }}>
        <Grid item xs={12} lg={8}>
          <Paper sx={{ p: 2, height: '400px' }}>
            <Typography variant="h6" gutterBottom>
              Drift Over Time
            </Typography>
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={driftData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis
                  dataKey="step"
                  label={{ value: 'Simulation Step', position: 'insideBottom', offset: -5 }}
                />
                <YAxis
                  label={{ value: 'Drift / Confidence', angle: -90, position: 'insideLeft' }}
                  domain={[0, 1]}
                />
                <Tooltip
                  labelFormatter={(step) => `Step ${step}`}
                  formatter={(value: number, name: string) => [
                    `${(value * 100).toFixed(1)}%`,
                    name === 'drift' ? 'Semantic Drift' : 'Confidence'
                  ]}
                />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="drift"
                  stroke="#ff6b6b"
                  strokeWidth={2}
                  name="drift"
                  dot={{ r: 3 }}
                />
                <Line
                  type="monotone"
                  dataKey="confidence"
                  stroke="#4ecdc4"
                  strokeWidth={2}
                  name="confidence"
                  dot={{ r: 3 }}
                />
                {showTrendline && analysis && (
                  <Line
                    type="monotone"
                    dataKey={(data) => analysis.rate * data.step + (driftData[0]?.drift || 0) - analysis.rate * 0}
                    stroke="#ffe66d"
                    strokeWidth={1}
                    strokeDasharray="5 5"
                    name="trend"
                    dot={false}
                  />
                )}
              </LineChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>

        <Grid item xs={12} lg={4}>
          <Paper sx={{ p: 2, height: '400px' }}>
            <Typography variant="h6" gutterBottom>
              Drift vs Confidence
            </Typography>
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart data={driftData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis
                  dataKey="drift"
                  label={{ value: 'Semantic Drift', position: 'insideBottom', offset: -5 }}
                  domain={[0, 1]}
                />
                <YAxis
                  dataKey="confidence"
                  label={{ value: 'Confidence', angle: -90, position: 'insideLeft' }}
                  domain={[0, 1]}
                />
                <Tooltip
                  formatter={(value: number, name: string) => [
                    `${(value * 100).toFixed(1)}%`,
                    name === 'drift' ? 'Semantic Drift' : 'Confidence'
                  ]}
                />
                <Scatter
                  dataKey="confidence"
                  fill="#4ecdc4"
                  name="confidence"
                />
                <ReferenceLine x={alertThreshold} stroke="#ff6b6b" strokeDasharray="3 3" />
              </ScatterChart>
            </ResponsiveContainer>
          </Paper>

          {/* Alert threshold control */}
          <Box sx={{ mt: 2 }}>
            <Typography variant="caption" display="block" gutterBottom>
              Alert Threshold: {(alertThreshold * 100).toFixed(0)}%
            </Typography>
            <Slider
              value={alertThreshold}
              onChange={(_e, value) => setAlertThreshold(value as number)}
              min={0.1}
              max={0.9}
              step={0.1}
              valueLabelDisplay="auto"
            />
          </Box>
        </Grid>
      </Grid>
    </Box>
  );
};
