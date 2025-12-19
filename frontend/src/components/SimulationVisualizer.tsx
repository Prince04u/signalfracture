import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  Box, Paper, Typography, Grid, Card, CardContent, Button,
  LinearProgress, Chip, Alert, Tabs, Tab, CircularProgress,
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow,
  Slider, Switch, FormControlLabel
} from '@mui/material';
import {
  PlayArrow, Pause, Stop, Refresh, TrendingUp, TrendingDown,
  Timeline, BarChart, ScatterPlot, ShowChart
} from '@mui/icons-material';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  ResponsiveContainer, BarChart as RechartsBarChart, Bar,
  ScatterChart, Scatter, Area, AreaChart
} from 'recharts';
import { apiClient } from '../services/apiClient';

interface SimulationState {
  simulation_id: number;
  current_step: number;
  total_steps: number;
  progress: number;
  convergence_score: number;
  system_state: {
    global_alignment: number;
    system_coherence: number;
    emergence_potential: number;
    fracture_risk: number;
    learning_progress: number;
  };
  active_entities: {
    emitters: any[];
    receivers: any[];
    signals: any[];
    interpretations: any[];
  };
}

interface SimulationMetrics {
  misalignment_index: Array<{ step_number: number; value: number; timestamp: string }>;
  semantic_entropy: Array<{ step_number: number; value: number; timestamp: string }>;
  fracture_depth: Array<{ step_number: number; value: number; timestamp: string }>;
  alignment_half_life: Array<{ step_number: number; value: number; timestamp: string }>;
}

interface SimulationVisualizerProps {
  simulationId: number | null;
  onStop?: () => void;
}

const SimulationVisualizer: React.FC<SimulationVisualizerProps> = ({
  simulationId,
  onStop
}) => {
  const [simulationState, setSimulationState] = useState<SimulationState | null>(null);
  const [metrics, setMetrics] = useState<SimulationMetrics | null>(null);
  const [isPlaying, setIsPlaying] = useState<boolean>(false);
  const [currentStep, setCurrentStep] = useState<number>(0);
  const [autoRefresh, setAutoRefresh] = useState<boolean>(true);
  const [refreshInterval, setRefreshInterval] = useState<number>(1000); // 1 second
  const [selectedTab, setSelectedTab] = useState<number>(0);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const intervalRef = useRef<NodeJS.Timeout | null>(null);

  // Fetch simulation state
  const fetchSimulationState = useCallback(async () => {
    if (!simulationId) return;

    try {
      setIsLoading(true);
      const response = await apiClient.getScenarioState(simulationId, currentStep);

      if (response.status === 200) {
        setSimulationState(response.data);
      }
    } catch (error) {
      console.error('Failed to fetch simulation state:', error);
    } finally {
      setIsLoading(false);
    }
  }, [simulationId, currentStep]);

  // Fetch simulation metrics
  const fetchSimulationMetrics = useCallback(async () => {
    if (!simulationId) return;

    try {
      const response = await apiClient.getScenarioAnalytics(simulationId);

      if (response.status === 200) {
        setMetrics(response.data);
      }
    } catch (error) {
      console.error('Failed to fetch simulation metrics:', error);
    }
  }, [simulationId]);

  // Auto-refresh effect
  useEffect(() => {
    if (autoRefresh && simulationId && isPlaying) {
      intervalRef.current = setInterval(() => {
        fetchSimulationState();
        fetchSimulationMetrics();
      }, refreshInterval);
    } else {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
    }

    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
      }
    };
  }, [autoRefresh, simulationId, isPlaying, refreshInterval, fetchSimulationState, fetchSimulationMetrics]);

  // Initial data fetch
  useEffect(() => {
    if (simulationId) {
      fetchSimulationState();
      fetchSimulationMetrics();
    }
  }, [simulationId, fetchSimulationState, fetchSimulationMetrics]);

  // Control functions
  const handlePlay = () => {
    setIsPlaying(true);
  };

  const handlePause = () => {
    setIsPlaying(false);
  };

  const handleStop = () => {
    setIsPlaying(false);
    if (onStop) onStop();
  };

  const handleRefresh = () => {
    fetchSimulationState();
    fetchSimulationMetrics();
  };

  const handleStepChange = (_event: Event, newValue: number | number[]) => {
    setCurrentStep(newValue as number);
  };

  // Format data for charts
  const formatMetricsForChart = (metricData: any[]) => {
    return metricData.map(point => ({
      step: point.step_number,
      value: point.value,
      timestamp: new Date(point.timestamp).toLocaleTimeString()
    }));
  };

  // System state indicators
  const SystemStateIndicators = () => {
    if (!simulationState) return null;

    const { system_state } = simulationState;

    const indicators = [
      {
        label: 'Global Alignment',
        value: system_state.global_alignment,
        color: system_state.global_alignment > 0.7 ? 'success' :
               system_state.global_alignment > 0.4 ? 'warning' : 'error',
        icon: system_state.global_alignment > 0.5 ? TrendingUp : TrendingDown
      },
      {
        label: 'System Coherence',
        value: system_state.system_coherence,
        color: system_state.system_coherence > 0.7 ? 'success' :
               system_state.system_coherence > 0.4 ? 'warning' : 'error',
        icon: ScatterPlot
      },
      {
        label: 'Emergence Potential',
        value: system_state.emergence_potential,
        color: system_state.emergence_potential > 0.6 ? 'warning' :
               system_state.emergence_potential > 0.3 ? 'info' : 'success',
        icon: BarChart
      },
      {
        label: 'Fracture Risk',
        value: system_state.fracture_risk,
        color: system_state.fracture_risk > 0.7 ? 'error' :
               system_state.fracture_risk > 0.4 ? 'warning' : 'success',
        icon: ShowChart
      }
    ];

    return (
      <Grid container spacing={2}>
        {indicators.map((indicator, index) => (
          <Grid item xs={12} sm={6} md={3} key={index}>
            <Card>
              <CardContent>
                <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                  <indicator.icon sx={{ mr: 1 }} />
                  <Typography variant="subtitle2">
                    {indicator.label}
                  </Typography>
                </Box>
                <Typography variant="h4" color={`${indicator.color}.main`}>
                  {(indicator.value * 100).toFixed(1)}%
                </Typography>
                <LinearProgress
                  variant="determinate"
                  value={indicator.value * 100}
                  color={indicator.color as any}
                  sx={{ mt: 1 }}
                />
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>
    );
  };

  // Metrics visualization tabs
  const MetricsTabs = () => {
    if (!metrics) return null;

    const tabData = [
      {
        label: 'Misalignment Index',
        data: formatMetricsForChart(metrics.misalignment_index),
        color: '#8884d8',
        description: 'Measures signal-interpretation misalignment over time'
      },
      {
        label: 'Semantic Entropy',
        data: formatMetricsForChart(metrics.semantic_entropy),
        color: '#82ca9d',
        description: 'Quantifies information disorder in semantic content'
      },
      {
        label: 'Fracture Depth',
        data: formatMetricsForChart(metrics.fracture_depth),
        color: '#ffc658',
        description: 'Depth of meaning collapse and fracture severity'
      },
      {
        label: 'Alignment Half-Life',
        data: formatMetricsForChart(metrics.alignment_half_life),
        color: '#ff7c7c',
        description: 'Time until alignment drops to 50% of initial value'
      }
    ];

    return (
      <Tabs
        value={selectedTab}
        onChange={(_event, newValue) => setSelectedTab(newValue)}
        sx={{ mb: 2 }}
      >
        {tabData.map((tab, index) => (
          <Tab key={index} label={tab.label} />
        ))}
      </Tabs>
    );
  };

  // Metrics chart
  const MetricsChart = () => {
    if (!metrics) return null;

    const chartData = [
      formatMetricsForChart(metrics.misalignment_index),
      formatMetricsForChart(metrics.semantic_entropy),
      formatMetricsForChart(metrics.fracture_depth),
      formatMetricsForChart(metrics.alignment_half_life)
    ];

    const currentData = chartData[selectedTab];
    const chartTitles = [
      'Misalignment Index Over Time',
      'Semantic Entropy Over Time',
      'Fracture Depth Over Time',
      'Alignment Half-Life Over Time'
    ];

    return (
      <Paper sx={{ p: 2, height: 400 }}>
        <Typography variant="h6" gutterBottom>
          {chartTitles[selectedTab]}
        </Typography>
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={currentData}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis
              dataKey="step"
              label={{ value: 'Simulation Step', position: 'insideBottom', offset: -5 }}
            />
            <YAxis
              label={{ value: 'Value', angle: -90, position: 'insideLeft' }}
            />
            <Tooltip
              labelFormatter={(step) => `Step ${step}`}
              formatter={(value: number) => [value.toFixed(3), 'Value']}
            />
            <Legend />
            <Line
              type="monotone"
              dataKey="value"
              stroke="#8884d8"
              strokeWidth={2}
              dot={{ r: 4 }}
              activeDot={{ r: 6 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </Paper>
    );
  };

  // Entity status table
  const EntityStatusTable = () => {
    if (!simulationState) return null;

    const { active_entities } = simulationState;

    const entityTypes = [
      { name: 'Emitters', data: active_entities.emitters, icon: '📡' },
      { name: 'Receivers', data: active_entities.receivers, icon: '📻' },
      { name: 'Signals', data: active_entities.signals, icon: '📊' },
      { name: 'Interpretations', data: active_entities.interpretations, icon: '🧠' }
    ];

    return (
      <Grid container spacing={2}>
        {entityTypes.map((entityType, index) => (
          <Grid item xs={12} md={6} key={index}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  {entityType.icon} {entityType.name} ({entityType.data.length})
                </Typography>
                <TableContainer>
                  <Table size="small">
                    <TableHead>
                      <TableRow>
                        <TableCell>ID</TableCell>
                        <TableCell>Name</TableCell>
                        <TableCell>Status</TableCell>
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {entityType.data.slice(0, 5).map((entity: any, idx: number) => (
                        <TableRow key={idx}>
                          <TableCell>{entity.id || idx + 1}</TableCell>
                          <TableCell>{entity.name || `Entity ${idx + 1}`}</TableCell>
                          <TableCell>
                            <Chip
                              label="Active"
                              color="success"
                              size="small"
                            />
                          </TableCell>
                        </TableRow>
                      ))}
                      {entityType.data.length > 5 && (
                        <TableRow>
                          <TableCell colSpan={3} sx={{ textAlign: 'center', fontStyle: 'italic' }}>
                            ... and {entityType.data.length - 5} more
                          </TableCell>
                        </TableRow>
                      )}
                    </TableBody>
                  </Table>
                </TableContainer>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>
    );
  };

  if (!simulationId) {
    return (
      <Box sx={{ p: 4, textAlign: 'center' }}>
        <Typography variant="h6" color="text.secondary">
          No active simulation. Create and run an SFL script to visualize results.
        </Typography>
      </Box>
    );
  }

  return (
    <Box sx={{ height: '100vh', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      <Paper sx={{ p: 2, mb: 2 }}>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Box>
            <Typography variant="h5" component="h1" gutterBottom>
              <Timeline sx={{ mr: 1, verticalAlign: 'middle' }} />
              Simulation Visualizer
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Real-time monitoring and analysis of signal interpretation simulations
            </Typography>
          </Box>

          <Box sx={{ display: 'flex', gap: 1 }}>
            <Button
              variant="outlined"
              startIcon={<Refresh />}
              onClick={handleRefresh}
              disabled={isLoading}
            >
              Refresh
            </Button>

            {!isPlaying ? (
              <Button
                variant="contained"
                color="success"
                startIcon={<PlayArrow />}
                onClick={handlePlay}
              >
                Play
              </Button>
            ) : (
              <Button
                variant="contained"
                color="warning"
                startIcon={<Pause />}
                onClick={handlePause}
              >
                Pause
              </Button>
            )}

            <Button
              variant="contained"
              color="error"
              startIcon={<Stop />}
              onClick={handleStop}
            >
              Stop
            </Button>
          </Box>
        </Box>
      </Paper>

      {/* Controls */}
      <Paper sx={{ p: 2, mb: 2 }}>
        <Grid container spacing={2} alignItems="center">
          <Grid item xs={12} md={6}>
            <Typography variant="subtitle2" gutterBottom>
              Simulation Progress
            </Typography>
            {simulationState && (
              <Box>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                  <Typography variant="body2">
                    Step {simulationState.current_step} of {simulationState.total_steps}
                  </Typography>
                  <Typography variant="body2">
                    {(simulationState.progress * 100).toFixed(1)}%
                  </Typography>
                </Box>
                <LinearProgress
                  variant="determinate"
                  value={simulationState.progress * 100}
                  sx={{ height: 8, borderRadius: 4 }}
                />
              </Box>
            )}
          </Grid>

          <Grid item xs={12} md={6}>
            <Box sx={{ display: 'flex', gap: 2, alignItems: 'center' }}>
              <FormControlLabel
                control={
                  <Switch
                    checked={autoRefresh}
                    onChange={(e) => setAutoRefresh(e.target.checked)}
                  />
                }
                label="Auto-refresh"
              />

              <Box sx={{ minWidth: 150 }}>
                <Typography variant="caption" display="block" gutterBottom>
                  Refresh Interval (ms)
                </Typography>
                <Slider
                  value={refreshInterval}
                  onChange={(_e, value) => setRefreshInterval(value as number)}
                  min={500}
                  max={5000}
                  step={500}
                  valueLabelDisplay="auto"
                  disabled={!autoRefresh}
                />
              </Box>
            </Box>
          </Grid>
        </Grid>
      </Paper>

      {/* System State Indicators */}
      <Box sx={{ mb: 2 }}>
        <SystemStateIndicators />
      </Box>

      {/* Main content tabs */}
      <Box sx={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
        <MetricsTabs />

        <Grid container spacing={2} sx={{ flex: 1 }}>
          {/* Metrics Chart */}
          <Grid item xs={12} lg={8}>
            <MetricsChart />
          </Grid>

          {/* Side panel */}
          <Grid item xs={12} lg={4}>
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
              {/* Convergence Score */}
              {simulationState && (
                <Card>
                  <CardContent>
                    <Typography variant="h6" gutterBottom>
                      Convergence Score
                    </Typography>
                    <Typography variant="h3" color="primary">
                      {(simulationState.convergence_score * 100).toFixed(1)}%
                    </Typography>
                    <LinearProgress
                      variant="determinate"
                      value={simulationState.convergence_score * 100}
                      sx={{ mt: 1, height: 8, borderRadius: 4 }}
                    />
                  </CardContent>
                </Card>
              )}

              {/* Step Control */}
              {simulationState && (
                <Card>
                  <CardContent>
                    <Typography variant="h6" gutterBottom>
                      Step Control
                    </Typography>
                    <Slider
                      value={currentStep}
                      onChange={handleStepChange}
                      min={0}
                      max={simulationState.total_steps}
                      step={1}
                      valueLabelDisplay="auto"
                      sx={{ mt: 2 }}
                    />
                    <Typography variant="caption" display="block" sx={{ mt: 1 }}>
                      Manually control which step to visualize
                    </Typography>
                  </CardContent>
                </Card>
              )}
            </Box>
          </Grid>
        </Grid>

        {/* Entity Status */}
        <Box sx={{ mt: 2 }}>
          <Typography variant="h6" gutterBottom sx={{ mt: 2 }}>
            Entity Status
          </Typography>
          <EntityStatusTable />
        </Box>
      </Box>

      {/* Loading overlay */}
      {isLoading && (
        <Box
          sx={{
            position: 'fixed',
            top: 0,
            left: 0,
            width: '100%',
            height: '100%',
            backgroundColor: 'rgba(255, 255, 255, 0.7)',
            display: 'flex',
            justifyContent: 'center',
            alignItems: 'center',
            zIndex: 9999
          }}
        >
          <CircularProgress size={60} />
        </Box>
      )}
    </Box>
  );
};

export default SimulationVisualizer;
