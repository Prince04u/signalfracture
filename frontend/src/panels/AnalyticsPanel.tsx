import React, { useState, useEffect, useCallback } from 'react';
import {
  Box, Paper, Typography, Grid, Card, CardContent, Button,
  FormControl, InputLabel, Select, MenuItem, CircularProgress,
  Alert, Chip, Divider, List, ListItem, ListItemText
} from '@mui/material';
import {
  Analytics, TrendingUp, TrendingDown, Assessment,
  Timeline, BarChart, ScatterPlot, ShowChart
} from '@mui/icons-material';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  ResponsiveContainer, BarChart as RechartsBarChart, Bar,
  ScatterChart, Scatter, Area, AreaChart
} from 'recharts';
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

interface AnalyticsSummary {
  total_simulations: number;
  avg_misalignment_across_all: number;
  highest_fracture_depth: number;
  most_common_event_type: string;
  simulation_with_most_events: number;
}

export const AnalyticsPanel: React.FC = () => {
  const [analytics, setAnalytics] = useState<SimulationAnalytics | null>(null);
  const [summary, setSummary] = useState<AnalyticsSummary | null>(null);
  const [simulations, setSimulations] = useState<any[]>([]);
  const [selectedSimulationId, setSelectedSimulationId] = useState<number | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [viewMode, setViewMode] = useState<'overview' | 'detailed'>('overview');

  // Fetch simulations
  const fetchSimulations = useCallback(async () => {
    try {
      const response = await apiClient.get('/simulations');
      setSimulations(response.data);

      // Select the most recent completed simulation
      const completedSims = response.data.filter((s: any) => s.status === 'completed');
      if (completedSims.length > 0 && !selectedSimulationId) {
        setSelectedSimulationId(completedSims[0].id);
      }
    } catch (error) {
      console.error('Failed to fetch simulations:', error);
    }
  }, [selectedSimulationId]);

  // Fetch analytics for selected simulation
  const fetchAnalytics = useCallback(async (simulationId: number) => {
    try {
      setIsLoading(true);
      const response = await apiClient.get(`/scenario/analytics/${simulationId}`);
      setAnalytics(response.data);
    } catch (error) {
      console.error('Failed to fetch analytics:', error);
      setAnalytics(null);
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Calculate summary statistics
  const calculateSummary = useCallback((sims: any[]) => {
    if (sims.length === 0) return null;

    const completedSims = sims.filter(s => s.status === 'completed');
    if (completedSims.length === 0) return null;

    // Mock summary calculation (in real implementation, this would aggregate from all simulations)
    const totalSimulations = completedSims.length;
    const avgMisalignment = 0.45; // Mock value
    const highestFractureDepth = 0.89; // Mock value
    const mostCommonEventType = 'semantic_drift'; // Mock value
    const simulationWithMostEvents = completedSims[0].id; // Mock value

    return {
      total_simulations: totalSimulations,
      avg_misalignment_across_all: avgMisalignment,
      highest_fracture_depth: highestFractureDepth,
      most_common_event_type: mostCommonEventType,
      simulation_with_most_events: simulationWithMostEvents
    };
  }, []);

  // Handle simulation selection
  const handleSimulationSelect = (simulationId: number) => {
    setSelectedSimulationId(simulationId);
    fetchAnalytics(simulationId);
  };

  // Get severity color
  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'catastrophic': return 'error';
      case 'major': return 'warning';
      case 'moderate': return 'info';
      default: return 'success';
    }
  };

  // Format metric value
  const formatMetric = (value: number, isPercentage: boolean = true) => {
    if (isPercentage) {
      return `${(value * 100).toFixed(1)}%`;
    }
    return value.toFixed(2);
  };

  // Initial fetch
  useEffect(() => {
    fetchSimulations();
  }, [fetchSimulations]);

  // Fetch analytics when simulation is selected
  useEffect(() => {
    if (selectedSimulationId) {
      fetchAnalytics(selectedSimulationId);
    }
  }, [selectedSimulationId, fetchAnalytics]);

  // Calculate summary when simulations change
  useEffect(() => {
    if (simulations.length > 0) {
      setSummary(calculateSummary(simulations));
    }
  }, [simulations, calculateSummary]);

  if (isLoading && !analytics) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress size={60} />
        <Typography variant="h6" sx={{ ml: 2 }}>
          Loading Analytics...
        </Typography>
      </Box>
    );
  }

  const completedSimulations = simulations.filter(s => s.status === 'completed');

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      <Paper sx={{ p: 2, mb: 2 }}>
        <Typography variant="h5" component="h1" gutterBottom>
          Simulation Analytics Dashboard
        </Typography>
        <Typography variant="body2" color="text.secondary" paragraph>
          Comprehensive analysis of simulation results. View metrics over time, key events,
          and comparative statistics across all completed simulations.
        </Typography>

        {/* Controls */}
        <Grid container spacing={2} alignItems="center">
          <Grid item xs={12} md={4}>
            <FormControl fullWidth>
              <InputLabel>Select Simulation</InputLabel>
              <Select
                value={selectedSimulationId || ''}
                label="Select Simulation"
                onChange={(e) => handleSimulationSelect(e.target.value as number)}
                disabled={completedSimulations.length === 0}
              >
                {completedSimulations.map((sim) => (
                  <MenuItem key={sim.id} value={sim.id}>
                    Simulation {sim.id} - {sim.scenario_name || `Scenario ${sim.scenario_id}`}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          </Grid>

          <Grid item xs={12} md={4}>
            <FormControl fullWidth>
              <InputLabel>View Mode</InputLabel>
              <Select
                value={viewMode}
                label="View Mode"
                onChange={(e) => setViewMode(e.target.value as typeof viewMode)}
              >
                <MenuItem value="overview">Overview</MenuItem>
                <MenuItem value="detailed">Detailed Analysis</MenuItem>
              </Select>
            </FormControl>
          </Grid>

          <Grid item xs={12} md={4}>
            <Typography variant="caption" color="text.secondary">
              {completedSimulations.length} completed simulation{completedSimulations.length !== 1 ? 's' : ''} available
            </Typography>
          </Grid>
        </Grid>
      </Paper>

      {/* No completed simulations */}
      {completedSimulations.length === 0 && (
        <Alert severity="info" sx={{ mb: 2 }}>
          <Typography variant="body2">
            No completed simulations available for analysis. Run some scenarios first to generate analytics data.
          </Typography>
        </Alert>
      )}

      {/* Summary Statistics */}
      {summary && viewMode === 'overview' && (
        <Grid container spacing={2} sx={{ mb: 2 }}>
          <Grid item xs={12} md={3}>
            <Card>
              <CardContent>
                <Typography variant="subtitle2" gutterBottom>
                  Total Simulations
                </Typography>
                <Typography variant="h4" color="primary">
                  {summary.total_simulations}
                </Typography>
                <Typography variant="caption">
                  Completed runs
                </Typography>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={3}>
            <Card>
              <CardContent>
                <Typography variant="subtitle2" gutterBottom>
                  Average Misalignment
                </Typography>
                <Typography variant="h4" color="warning.main">
                  {formatMetric(summary.avg_misalignment_across_all)}
                </Typography>
                <Typography variant="caption">
                  Across all simulations
                </Typography>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={3}>
            <Card>
              <CardContent>
                <Typography variant="subtitle2" gutterBottom>
                  Highest Fracture Depth
                </Typography>
                <Typography variant="h4" color="error">
                  {formatMetric(summary.highest_fracture_depth)}
                </Typography>
                <Typography variant="caption">
                  Peak observed value
                </Typography>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={3}>
            <Card>
              <CardContent>
                <Typography variant="subtitle2" gutterBottom>
                  Most Common Event
                </Typography>
                <Typography variant="h6" color="info.main">
                  {summary.most_common_event_type.replace('_', ' ')}
                </Typography>
                <Typography variant="caption">
                  Primary failure mode
                </Typography>
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      )}

      {/* Detailed Analytics */}
      {analytics && selectedSimulationId && (
        <>
          {/* Simulation Summary */}
          <Paper sx={{ p: 2, mb: 2 }}>
            <Typography variant="h6" gutterBottom>
              {analytics.scenario_name} - Simulation {analytics.simulation_id}
            </Typography>

            <Grid container spacing={2}>
              <Grid item xs={12} md={3}>
                <Typography variant="subtitle2">Average Misalignment</Typography>
                <Typography variant="h5" color="primary">
                  {formatMetric(analytics.summary_metrics.avg_misalignment)}
                </Typography>
              </Grid>

              <Grid item xs={12} md={3}>
                <Typography variant="subtitle2">Peak Misalignment</Typography>
                <Typography variant="h5" color="error">
                  {formatMetric(analytics.summary_metrics.max_misalignment)}
                </Typography>
              </Grid>

              <Grid item xs={12} md={3}>
                <Typography variant="subtitle2">Final Alignment Half-Life</Typography>
                <Typography variant="h5" color="warning.main">
                  {formatMetric(analytics.summary_metrics.final_alignment_half_life, false)} steps
                </Typography>
              </Grid>

              <Grid item xs={12} md={3}>
                <Typography variant="subtitle2">Total Events</Typography>
                <Typography variant="h5" color="info.main">
                  {analytics.summary_metrics.total_events}
                </Typography>
              </Grid>
            </Grid>
          </Paper>

          {/* Metrics Over Time Chart */}
          <Paper sx={{ p: 2, mb: 2, height: '400px' }}>
            <Typography variant="h6" gutterBottom>
              Metrics Over Time
            </Typography>
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={analytics.metrics_over_time}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis
                  dataKey="step"
                  label={{ value: 'Simulation Step', position: 'insideBottom', offset: -5 }}
                />
                <YAxis
                  label={{ value: 'Metric Value', angle: -90, position: 'insideLeft' }}
                  domain={[0, 1]}
                />
                <Tooltip
                  labelFormatter={(step) => `Step ${step}`}
                  formatter={(value: number, name: string) => [
                    `${(value * 100).toFixed(1)}%`,
                    name.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())
                  ]}
                />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="misalignment_index"
                  stroke="#ff6b6b"
                  strokeWidth={2}
                  name="Misalignment Index"
                  dot={{ r: 2 }}
                />
                <Line
                  type="monotone"
                  dataKey="semantic_entropy"
                  stroke="#4ecdc4"
                  strokeWidth={2}
                  name="Semantic Entropy"
                  dot={{ r: 2 }}
                />
                <Line
                  type="monotone"
                  dataKey="fracture_depth"
                  stroke="#ffe66d"
                  strokeWidth={2}
                  name="Fracture Depth"
                  dot={{ r: 2 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </Paper>

          {/* Key Events */}
          {analytics.key_events.length > 0 && (
            <Paper sx={{ p: 2, flex: 1, overflow: 'auto' }}>
              <Typography variant="h6" gutterBottom>
                Key Events ({analytics.key_events.length})
              </Typography>

              <List>
                {analytics.key_events.map((event, index) => (
                  <ListItem key={index} sx={{ border: '1px solid #e0e0e0', borderRadius: 1, mb: 1 }}>
                    <ListItemText
                      primary={
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                          <Typography variant="subtitle1">
                            Step {event.step}: {event.type.replace('_', ' ')}
                          </Typography>
                          <Chip
                            size="small"
                            label={event.severity.toUpperCase()}
                            color={getSeverityColor(event.severity) as any}
                          />
                        </Box>
                      }
                      secondary={
                        <Box>
                          <Typography variant="body2" gutterBottom>
                            {event.description}
                          </Typography>
                          <Typography variant="caption" color="text.secondary">
                            Impact: {formatMetric(event.impact)}
                          </Typography>
                        </Box>
                      }
                    />
                  </ListItem>
                ))}
              </List>
            </Paper>
          )}

          {analytics.key_events.length === 0 && (
            <Alert severity="info">
              <Typography variant="body2">
                No significant events recorded during this simulation.
              </Typography>
            </Alert>
          )}
        </>
      )}

      {/* Loading state for analytics */}
      {isLoading && analytics && (
        <Box display="flex" justifyContent="center" alignItems="center" minHeight="200px">
          <CircularProgress />
          <Typography variant="body1" sx={{ ml: 2 }}>
            Loading analytics data...
          </Typography>
        </Box>
      )}

      {/* No analytics selected */}
      {!analytics && selectedSimulationId && !isLoading && (
        <Alert severity="warning">
          <Typography variant="body2">
            Failed to load analytics for the selected simulation. The simulation may still be running or encountered an error.
          </Typography>
        </Alert>
      )}
    </Box>
  );
};
