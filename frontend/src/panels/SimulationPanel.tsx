import React, { useState, useEffect, useCallback } from 'react';
import {
  Box, Paper, Typography, Grid, Card, CardContent, Button,
  LinearProgress, Chip, Alert, CircularProgress, Accordion,
  AccordionSummary, AccordionDetails, List, ListItem, ListItemText,
  IconButton, Dialog, DialogTitle, DialogContent, DialogActions
} from '@mui/material';
import {
  PlayArrow, Pause, Stop, Timeline, ExpandMore,
  Analytics, Warning, CheckCircle, Error, Info
} from '@mui/icons-material';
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

interface SimulationState {
  step: number;
  timestamp: string;
  emitters: any[];
  receivers: any[];
  signals: any[];
  metrics: {
    misalignment_index: number;
    semantic_entropy: number;
    fracture_depth: number;
    alignment_half_life: number;
  };
  events: any[];
}

export const SimulationPanel: React.FC = () => {
  const [simulations, setSimulations] = useState<Simulation[]>([]);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [selectedSimulation, setSelectedSimulation] = useState<Simulation | null>(null);
  const [simulationState, setSimulationState] = useState<SimulationState | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [isRunningSimulation, setIsRunningSimulation] = useState<boolean>(false);
  const [stateDialogOpen, setStateDialogOpen] = useState<boolean>(false);

  // Fetch simulations and scenarios
  const fetchData = useCallback(async () => {
    try {
      setIsLoading(true);
      const [simulationsRes, scenariosRes] = await Promise.all([
        apiClient.get('/simulations'),
        apiClient.get('/scenarios')
      ]);
      setSimulations(simulationsRes.data);
      setScenarios(scenariosRes.data);
    } catch (error) {
      console.error('Failed to fetch data:', error);
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Get simulation state
  const fetchSimulationState = useCallback(async (simulationId: number, step: number) => {
    try {
      const response = await apiClient.get(`/scenario/state/${simulationId}/${step}`);
      setSimulationState(response.data);
    } catch (error) {
      console.error('Failed to fetch simulation state:', error);
    }
  }, []);

  // Run scenario simulation
  const runScenarioSimulation = useCallback(async (scenarioId: number) => {
    try {
      setIsRunningSimulation(true);
      const response = await apiClient.post('/scenario/run', { scenario_id: scenarioId });
      // Refresh data after starting simulation
      setTimeout(() => {
        fetchData();
        setIsRunningSimulation(false);
      }, 1000);
    } catch (error) {
      console.error('Failed to run scenario simulation:', error);
      setIsRunningSimulation(false);
    }
  }, [fetchData]);

  // Get scenario name
  const getScenarioName = (scenarioId: number) => {
    const scenario = scenarios.find(s => s.id === scenarioId);
    return scenario ? scenario.name : `Scenario ${scenarioId}`;
  };

  // Get status color and icon
  const getStatusProps = (status: string) => {
    switch (status) {
      case 'running':
        return { color: 'primary', icon: <PlayArrow />, bgColor: '#e3f2fd' };
      case 'paused':
        return { color: 'warning', icon: <Pause />, bgColor: '#fff3e0' };
      case 'completed':
        return { color: 'success', icon: <CheckCircle />, bgColor: '#e8f5e8' };
      case 'failed':
        return { color: 'error', icon: <Error />, bgColor: '#ffebee' };
      default:
        return { color: 'default', icon: <Info />, bgColor: '#f5f5f5' };
    }
  };

  // Format duration
  const formatDuration = (startTime: string, endTime?: string) => {
    const start = new Date(startTime);
    const end = endTime ? new Date(endTime) : new Date();
    const duration = Math.floor((end.getTime() - start.getTime()) / 1000);

    if (duration < 60) return `${duration}s`;
    if (duration < 3600) return `${Math.floor(duration / 60)}m ${duration % 60}s`;
    return `${Math.floor(duration / 3600)}h ${Math.floor((duration % 3600) / 60)}m`;
  };

  // Open state dialog
  const openStateDialog = (simulation: Simulation) => {
    setSelectedSimulation(simulation);
    fetchSimulationState(simulation.id, simulation.current_step);
    setStateDialogOpen(true);
  };

  // Initial fetch
  useEffect(() => {
    fetchData();

    // Set up polling for running simulations
    const interval = setInterval(() => {
      if (simulations.some(s => s.status === 'running')) {
        fetchData();
      }
    }, 2000);

    return () => clearInterval(interval);
  }, [fetchData, simulations]);

  if (isLoading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress size={60} />
        <Typography variant="h6" sx={{ ml: 2 }}>
          Loading Simulations...
        </Typography>
      </Box>
    );
  }

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      <Paper sx={{ p: 2, mb: 2 }}>
        <Typography variant="h5" component="h1" gutterBottom>
          Simulation Control Center
        </Typography>
        <Typography variant="body2" color="text.secondary" paragraph>
          Monitor and control running simulations. View real-time progress, access simulation states,
          and analyze completed simulation results.
        </Typography>

        {/* Quick Actions */}
        <Box sx={{ display: 'flex', gap: 2, flexWrap: 'wrap' }}>
          {scenarios.slice(0, 3).map((scenario) => (
            <Button
              key={scenario.id}
              variant="outlined"
              startIcon={<PlayArrow />}
              onClick={() => runScenarioSimulation(scenario.id)}
              disabled={isRunningSimulation}
            >
              Run {scenario.name}
            </Button>
          ))}
        </Box>
      </Paper>

      {/* Running Simulations Alert */}
      {simulations.filter(s => s.status === 'running').length > 0 && (
        <Alert severity="info" sx={{ mb: 2 }} icon={<Timeline />}>
          <Typography variant="body2">
            {simulations.filter(s => s.status === 'running').length} simulation(s) currently running.
            Real-time updates enabled.
          </Typography>
        </Alert>
      )}

      {/* Stats Cards */}
      <Grid container spacing={2} sx={{ mb: 2 }}>
        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <Typography variant="subtitle2" gutterBottom>
                Total Simulations
              </Typography>
              <Typography variant="h4" color="primary">
                {simulations.length}
              </Typography>
              <Typography variant="caption">
                All-time simulation runs
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <Typography variant="subtitle2" gutterBottom>
                Currently Running
              </Typography>
              <Typography variant="h4" color="primary">
                {simulations.filter(s => s.status === 'running').length}
              </Typography>
              <Typography variant="caption">
                Active simulations
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <Typography variant="subtitle2" gutterBottom>
                Completed
              </Typography>
              <Typography variant="h4" color="success.main">
                {simulations.filter(s => s.status === 'completed').length}
              </Typography>
              <Typography variant="caption">
                Successfully finished
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <Typography variant="subtitle2" gutterBottom>
                Failed
              </Typography>
              <Typography variant="h4" color="error">
                {simulations.filter(s => s.status === 'failed').length}
              </Typography>
              <Typography variant="caption">
                Encountered errors
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Simulations List */}
      <Paper sx={{ p: 2, flex: 1, overflow: 'auto' }}>
        <Typography variant="h6" gutterBottom>
          Simulations ({simulations.length})
        </Typography>

        {simulations.length === 0 ? (
          <Alert severity="info">
            <Typography variant="body2">
              No simulations have been run yet. Select a scenario above to start your first simulation.
            </Typography>
          </Alert>
        ) : (
          <List>
            {simulations.map((simulation) => {
              const statusProps = getStatusProps(simulation.status);
              const scenario = scenarios.find(s => s.id === simulation.scenario_id);

              return (
                <ListItem key={simulation.id} sx={{ mb: 1, border: '1px solid #e0e0e0', borderRadius: 1 }}>
                  <ListItemText
                    primary={
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
                        <Typography variant="h6">
                          {getScenarioName(simulation.scenario_id)}
                        </Typography>
                        <Chip
                          size="small"
                          label={simulation.status.toUpperCase()}
                          color={statusProps.color as any}
                          icon={statusProps.icon}
                        />
                        <Button
                          size="small"
                          variant="outlined"
                          startIcon={<Analytics />}
                          onClick={() => openStateDialog(simulation)}
                          disabled={simulation.status === 'failed'}
                        >
                          View State
                        </Button>
                      </Box>
                    }
                    secondary={
                      <Box>
                        <Typography variant="body2" color="text.secondary" gutterBottom>
                          {scenario?.description || 'No description available'}
                        </Typography>

                        <Grid container spacing={2} sx={{ mt: 1 }}>
                          <Grid item xs={12} sm={3}>
                            <Typography variant="caption" display="block">
                              Progress: {simulation.current_step} / {simulation.total_steps} steps
                            </Typography>
                            <LinearProgress
                              variant="determinate"
                              value={simulation.progress_percentage}
                              sx={{ mt: 0.5, height: 6, borderRadius: 3 }}
                            />
                          </Grid>

                          <Grid item xs={12} sm={3}>
                            <Typography variant="caption" display="block">
                              Duration: {formatDuration(simulation.start_time, simulation.end_time)}
                            </Typography>
                            <Typography variant="caption" color="text.secondary" display="block">
                              Started: {new Date(simulation.start_time).toLocaleString()}
                            </Typography>
                          </Grid>

                          <Grid item xs={12} sm={3}>
                            <Typography variant="caption" display="block">
                              Simulation ID: {simulation.id}
                            </Typography>
                            <Typography variant="caption" color="text.secondary" display="block">
                              Scenario ID: {simulation.scenario_id}
                            </Typography>
                          </Grid>

                          <Grid item xs={12} sm={3}>
                            {simulation.status === 'completed' && simulation.end_time && (
                              <Typography variant="caption" color="success.main" display="block">
                                Completed: {new Date(simulation.end_time).toLocaleString()}
                              </Typography>
                            )}
                            {simulation.status === 'failed' && (
                              <Typography variant="caption" color="error" display="block">
                                Failed to complete
                              </Typography>
                            )}
                          </Grid>
                        </Grid>
                      </Box>
                    }
                  />
                </ListItem>
              );
            })}
          </List>
        )}
      </Paper>

      {/* Simulation State Dialog */}
      <Dialog
        open={stateDialogOpen}
        onClose={() => setStateDialogOpen(false)}
        maxWidth="lg"
        fullWidth
      >
        <DialogTitle>
          Simulation State - {selectedSimulation && getScenarioName(selectedSimulation.scenario_id)}
          {selectedSimulation && ` (Step ${selectedSimulation.current_step})`}
        </DialogTitle>

        <DialogContent>
          {simulationState ? (
            <Box>
              <Typography variant="h6" gutterBottom>
                Current Metrics
              </Typography>
              <Grid container spacing={2} sx={{ mb: 3 }}>
                <Grid item xs={6} md={3}>
                  <Card>
                    <CardContent>
                      <Typography variant="subtitle2">Misalignment Index</Typography>
                      <Typography variant="h5" color="primary">
                        {(simulationState.metrics.misalignment_index * 100).toFixed(1)}%
                      </Typography>
                    </CardContent>
                  </Card>
                </Grid>

                <Grid item xs={6} md={3}>
                  <Card>
                    <CardContent>
                      <Typography variant="subtitle2">Semantic Entropy</Typography>
                      <Typography variant="h5" color="secondary">
                        {(simulationState.metrics.semantic_entropy * 100).toFixed(1)}%
                      </Typography>
                    </CardContent>
                  </Card>
                </Grid>

                <Grid item xs={6} md={3}>
                  <Card>
                    <CardContent>
                      <Typography variant="subtitle2">Fracture Depth</Typography>
                      <Typography variant="h5" color="warning.main">
                        {(simulationState.metrics.fracture_depth * 100).toFixed(1)}%
                      </Typography>
                    </CardContent>
                  </Card>
                </Grid>

                <Grid item xs={6} md={3}>
                  <Card>
                    <CardContent>
                      <Typography variant="subtitle2">Alignment Half-Life</Typography>
                      <Typography variant="h5" color="info.main">
                        {simulationState.metrics.alignment_half_life.toFixed(1)} steps
                      </Typography>
                    </CardContent>
                  </Card>
                </Grid>
              </Grid>

              <Typography variant="h6" gutterBottom>
                Recent Events ({simulationState.events.length})
              </Typography>

              {simulationState.events.length > 0 ? (
                <List sx={{ maxHeight: 300, overflow: 'auto' }}>
                  {simulationState.events.slice(-10).map((event: any, index: number) => (
                    <ListItem key={index}>
                      <ListItemText
                        primary={event.description}
                        secondary={`Step ${event.step} - ${new Date(event.timestamp).toLocaleTimeString()}`}
                      />
                    </ListItem>
                  ))}
                </List>
              ) : (
                <Typography variant="body2" color="text.secondary">
                  No events recorded for this step.
                </Typography>
              )}
            </Box>
          ) : (
            <Box display="flex" justifyContent="center" alignItems="center" minHeight="200px">
              <CircularProgress />
              <Typography variant="body1" sx={{ ml: 2 }}>
                Loading simulation state...
              </Typography>
            </Box>
          )}
        </DialogContent>

        <DialogActions>
          <Button onClick={() => setStateDialogOpen(false)}>Close</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};
