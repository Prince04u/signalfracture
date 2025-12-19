import React, { useState, useEffect, useCallback } from 'react';
import {
  Box, Paper, Typography, Grid, Card, CardContent, Button,
  TextField, FormControl, InputLabel, Select, MenuItem,
  Dialog, DialogTitle, DialogContent, DialogActions, List,
  ListItem, ListItemText, ListItemSecondaryAction, IconButton,
  Chip, Alert, CircularProgress, Fab, Accordion, AccordionSummary,
  AccordionDetails, Checkbox, FormControlLabel, Divider
} from '@mui/material';
import {
  Add, Edit, Delete, PlayArrow, Settings, ExpandMore,
  Group, Waves, Hearing, Timeline
} from '@mui/icons-material';
import { apiClient } from '../services/apiClient';

interface Scenario {
  id: number;
  name: string;
  description: string;
  emitter_ids: number[];
  receiver_ids: number[];
  signal_ids: number[];
  created_at: string;
  updated_at: string;
}

interface CreateScenarioRequest {
  name: string;
  description: string;
  emitter_ids: number[];
  receiver_ids: number[];
  signal_ids: number[];
}

interface Emitter {
  id: number;
  name: string;
}

interface Receiver {
  id: number;
  name: string;
}

interface Signal {
  id: number;
  name: string;
  emitter_id: number;
}

export const ScenarioPanel: React.FC = () => {
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [emitters, setEmitters] = useState<Emitter[]>([]);
  const [receivers, setReceivers] = useState<Receiver[]>([]);
  const [signals, setSignals] = useState<Signal[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [dialogOpen, setDialogOpen] = useState<boolean>(false);
  const [editingScenario, setEditingScenario] = useState<Scenario | null>(null);
  const [formData, setFormData] = useState<CreateScenarioRequest>({
    name: '',
    description: '',
    emitter_ids: [],
    receiver_ids: [],
    signal_ids: []
  });

  // Fetch all data
  const fetchData = useCallback(async () => {
    try {
      setIsLoading(true);
      const [scenariosRes, emittersRes, receiversRes, signalsRes] = await Promise.all([
        apiClient.get('/scenarios'),
        apiClient.get('/emitters'),
        apiClient.get('/receivers'),
        apiClient.get('/signals')
      ]);
      setScenarios(scenariosRes.data);
      setEmitters(emittersRes.data);
      setReceivers(receiversRes.data);
      setSignals(signalsRes.data);
    } catch (error) {
      console.error('Failed to fetch data:', error);
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Create scenario
  const createScenario = useCallback(async () => {
    try {
      await apiClient.post('/scenarios', formData);
      setDialogOpen(false);
      resetForm();
      fetchData();
    } catch (error) {
      console.error('Failed to create scenario:', error);
    }
  }, [formData, fetchData]);

  // Update scenario
  const updateScenario = useCallback(async () => {
    if (!editingScenario) return;

    try {
      await apiClient.put(`/scenarios/${editingScenario.id}`, formData);
      setDialogOpen(false);
      setEditingScenario(null);
      resetForm();
      fetchData();
    } catch (error) {
      console.error('Failed to update scenario:', error);
    }
  }, [editingScenario, formData, fetchData]);

  // Delete scenario
  const deleteScenario = useCallback(async (id: number) => {
    try {
      await apiClient.delete(`/scenarios/${id}`);
      fetchData();
    } catch (error) {
      console.error('Failed to delete scenario:', error);
    }
  }, [fetchData]);

  // Run scenario simulation
  const runScenario = useCallback(async (scenarioId: number) => {
    try {
      await apiClient.post('/scenario/run', { scenario_id: scenarioId });
      // Could add success notification here
    } catch (error) {
      console.error('Failed to run scenario:', error);
    }
  }, []);

  // Reset form
  const resetForm = () => {
    setFormData({
      name: '',
      description: '',
      emitter_ids: [],
      receiver_ids: [],
      signal_ids: []
    });
  };

  // Open create dialog
  const openCreateDialog = () => {
    setEditingScenario(null);
    resetForm();
    setDialogOpen(true);
  };

  // Open edit dialog
  const openEditDialog = (scenario: Scenario) => {
    setEditingScenario(scenario);
    setFormData({
      name: scenario.name,
      description: scenario.description,
      emitter_ids: scenario.emitter_ids,
      receiver_ids: scenario.receiver_ids,
      signal_ids: scenario.signal_ids
    });
    setDialogOpen(true);
  };

  // Handle form submit
  const handleSubmit = () => {
    if (editingScenario) {
      updateScenario();
    } else {
      createScenario();
    }
  };

  // Handle checkbox changes
  const handleEmitterChange = (emitterId: number, checked: boolean) => {
    setFormData(prev => ({
      ...prev,
      emitter_ids: checked
        ? [...prev.emitter_ids, emitterId]
        : prev.emitter_ids.filter(id => id !== emitterId)
    }));
  };

  const handleReceiverChange = (receiverId: number, checked: boolean) => {
    setFormData(prev => ({
      ...prev,
      receiver_ids: checked
        ? [...prev.receiver_ids, receiverId]
        : prev.receiver_ids.filter(id => id !== receiverId)
    }));
  };

  const handleSignalChange = (signalId: number, checked: boolean) => {
    setFormData(prev => ({
      ...prev,
      signal_ids: checked
        ? [...prev.signal_ids, signalId]
        : prev.signal_ids.filter(id => id !== signalId)
    }));
  };

  // Get entity names
  const getEmitterNames = (ids: number[]) => {
    return ids.map(id => emitters.find(e => e.id === id)?.name || `Emitter ${id}`).join(', ');
  };

  const getReceiverNames = (ids: number[]) => {
    return ids.map(id => receivers.find(r => r.id === id)?.name || `Receiver ${id}`).join(', ');
  };

  const getSignalNames = (ids: number[]) => {
    return ids.map(id => signals.find(s => s.id === id)?.name || `Signal ${id}`).join(', ');
  };

  // Get scenario complexity
  const getScenarioComplexity = (scenario: Scenario) => {
    const totalEntities = scenario.emitter_ids.length + scenario.receiver_ids.length + scenario.signal_ids.length;
    if (totalEntities > 10) return { label: 'Complex', color: 'error' };
    if (totalEntities > 6) return { label: 'Moderate', color: 'warning' };
    if (totalEntities > 3) return { label: 'Simple', color: 'info' };
    return { label: 'Minimal', color: 'success' };
  };

  // Initial fetch
  useEffect(() => {
    fetchData();
  }, [fetchData]);

  if (isLoading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress size={60} />
        <Typography variant="h6" sx={{ ml: 2 }}>
          Loading Scenarios...
        </Typography>
      </Box>
    );
  }

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      <Paper sx={{ p: 2, mb: 2 }}>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Box>
            <Typography variant="h5" component="h1" gutterBottom>
              Scenario Management
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Configure simulation scenarios by combining emitters, receivers, and signals.
              Each scenario defines a complete communication environment for analysis.
            </Typography>
          </Box>

          <Fab
            color="primary"
            aria-label="add scenario"
            onClick={openCreateDialog}
            disabled={emitters.length === 0 || receivers.length === 0 || signals.length === 0}
          >
            <Add />
          </Fab>
        </Box>
      </Paper>

      {/* Warnings */}
      {(emitters.length === 0 || receivers.length === 0 || signals.length === 0) && (
        <Alert severity="warning" sx={{ mb: 2 }}>
          <Typography variant="body2">
            {!emitters.length && 'Create emitters, '}
            {!receivers.length && 'create receivers, '}
            {!signals.length && 'create signals '}
            before creating scenarios.
          </Typography>
        </Alert>
      )}

      {/* Stats Cards */}
      <Grid container spacing={2} sx={{ mb: 2 }}>
        <Grid item xs={12} md={4}>
          <Card>
            <CardContent>
              <Typography variant="subtitle2" gutterBottom>
                Total Scenarios
              </Typography>
              <Typography variant="h4" color="primary">
                {scenarios.length}
              </Typography>
              <Typography variant="caption">
                Configured simulation environments
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={4}>
          <Card>
            <CardContent>
              <Typography variant="subtitle2" gutterBottom>
                Average Complexity
              </Typography>
              <Typography variant="h4" color="secondary">
                {scenarios.length > 0
                  ? (scenarios.reduce((sum, s) =>
                      sum + s.emitter_ids.length + s.receiver_ids.length + s.signal_ids.length, 0
                    ) / scenarios.length).toFixed(1)
                  : 0}
              </Typography>
              <Typography variant="caption">
                Mean entities per scenario
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={4}>
          <Card>
            <CardContent>
              <Typography variant="subtitle2" gutterBottom>
                Most Complex Scenario
              </Typography>
              <Typography variant="h4" color="warning">
                {scenarios.length > 0
                  ? Math.max(...scenarios.map(s =>
                      s.emitter_ids.length + s.receiver_ids.length + s.signal_ids.length
                    ))
                  : 0}
              </Typography>
              <Typography variant="caption">
                Maximum entities in one scenario
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Scenarios List */}
      <Paper sx={{ p: 2, flex: 1, overflow: 'auto' }}>
        <Typography variant="h6" gutterBottom>
          Scenarios ({scenarios.length})
        </Typography>

        {scenarios.length === 0 ? (
          <Alert severity="info">
            <Typography variant="body2">
              No scenarios configured. Click the + button to create your first scenario.
            </Typography>
          </Alert>
        ) : (
          <List>
            {scenarios.map((scenario) => {
              const complexity = getScenarioComplexity(scenario);

              return (
                <ListItem key={scenario.id} sx={{ mb: 1, border: '1px solid #e0e0e0', borderRadius: 1 }}>
                  <ListItemText
                    primary={
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
                        <Typography variant="h6">{scenario.name}</Typography>
                        <Chip
                          size="small"
                          label={complexity.label}
                          color={complexity.color as any}
                        />
                        <Button
                          size="small"
                          variant="contained"
                          startIcon={<PlayArrow />}
                          onClick={() => runScenario(scenario.id)}
                        >
                          Run
                        </Button>
                      </Box>
                    }
                    secondary={
                      <Box>
                        <Typography variant="body2" color="text.secondary" gutterBottom>
                          {scenario.description}
                        </Typography>

                        <Accordion sx={{ boxShadow: 'none', '&:before': { display: 'none' } }}>
                          <AccordionSummary
                            expandIcon={<ExpandMore />}
                            sx={{ px: 0, minHeight: 'auto' }}
                          >
                            <Typography variant="subtitle2">
                              Scenario Configuration ({scenario.emitter_ids.length + scenario.receiver_ids.length + scenario.signal_ids.length} entities)
                            </Typography>
                          </AccordionSummary>
                          <AccordionDetails sx={{ px: 0 }}>
                            <Box sx={{ mb: 2 }}>
                              <Typography variant="subtitle2" color="primary" sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                                <Group /> Emitters ({scenario.emitter_ids.length})
                              </Typography>
                              <Typography variant="body2" sx={{ ml: 3 }}>
                                {scenario.emitter_ids.length > 0 ? getEmitterNames(scenario.emitter_ids) : 'None selected'}
                              </Typography>
                            </Box>

                            <Box sx={{ mb: 2 }}>
                              <Typography variant="subtitle2" color="secondary" sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                                <Hearing /> Receivers ({scenario.receiver_ids.length})
                              </Typography>
                              <Typography variant="body2" sx={{ ml: 3 }}>
                                {scenario.receiver_ids.length > 0 ? getReceiverNames(scenario.receiver_ids) : 'None selected'}
                              </Typography>
                            </Box>

                            <Box>
                              <Typography variant="subtitle2" color="warning.main" sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                                <Waves /> Signals ({scenario.signal_ids.length})
                              </Typography>
                              <Typography variant="body2" sx={{ ml: 3 }}>
                                {scenario.signal_ids.length > 0 ? getSignalNames(scenario.signal_ids) : 'None selected'}
                              </Typography>
                            </Box>
                          </AccordionDetails>
                        </Accordion>

                        <Typography variant="caption" color="text.secondary" sx={{ mt: 0.5, display: 'block' }}>
                          Created: {new Date(scenario.created_at).toLocaleDateString()}
                        </Typography>
                      </Box>
                    }
                  />

                  <ListItemSecondaryAction>
                    <IconButton
                      edge="end"
                      aria-label="edit"
                      onClick={() => openEditDialog(scenario)}
                      sx={{ mr: 1 }}
                    >
                      <Edit />
                    </IconButton>
                    <IconButton
                      edge="end"
                      aria-label="delete"
                      onClick={() => deleteScenario(scenario.id)}
                      color="error"
                    >
                      <Delete />
                    </IconButton>
                  </ListItemSecondaryAction>
                </ListItem>
              );
            })}
          </List>
        )}
      </Paper>

      {/* Create/Edit Dialog */}
      <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} maxWidth="md" fullWidth>
        <DialogTitle>
          {editingScenario ? 'Edit Scenario' : 'Create New Scenario'}
        </DialogTitle>

        <DialogContent>
          <Box sx={{ pt: 1 }}>
            <TextField
              fullWidth
              label="Scenario Name"
              value={formData.name}
              onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
              sx={{ mb: 2 }}
            />

            <TextField
              fullWidth
              multiline
              rows={3}
              label="Description"
              value={formData.description}
              onChange={(e) => setFormData(prev => ({ ...prev, description: e.target.value }))}
              sx={{ mb: 3 }}
            />

            <Typography variant="h6" gutterBottom>
              Select Entities
            </Typography>

            <Grid container spacing={3}>
              {/* Emitters */}
              <Grid item xs={12} md={4}>
                <Typography variant="subtitle1" color="primary" sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
                  <Group /> Emitters
                </Typography>
                <Box sx={{ maxHeight: 200, overflow: 'auto', border: '1px solid #e0e0e0', borderRadius: 1, p: 1 }}>
                  {emitters.map((emitter) => (
                    <FormControlLabel
                      key={emitter.id}
                      control={
                        <Checkbox
                          checked={formData.emitter_ids.includes(emitter.id)}
                          onChange={(e) => handleEmitterChange(emitter.id, e.target.checked)}
                        />
                      }
                      label={emitter.name}
                      sx={{ display: 'block', mb: 0.5 }}
                    />
                  ))}
                  {emitters.length === 0 && (
                    <Typography variant="body2" color="text.secondary">
                      No emitters available
                    </Typography>
                  )}
                </Box>
              </Grid>

              {/* Receivers */}
              <Grid item xs={12} md={4}>
                <Typography variant="subtitle1" color="secondary" sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
                  <Hearing /> Receivers
                </Typography>
                <Box sx={{ maxHeight: 200, overflow: 'auto', border: '1px solid #e0e0e0', borderRadius: 1, p: 1 }}>
                  {receivers.map((receiver) => (
                    <FormControlLabel
                      key={receiver.id}
                      control={
                        <Checkbox
                          checked={formData.receiver_ids.includes(receiver.id)}
                          onChange={(e) => handleReceiverChange(receiver.id, e.target.checked)}
                        />
                      }
                      label={receiver.name}
                      sx={{ display: 'block', mb: 0.5 }}
                    />
                  ))}
                  {receivers.length === 0 && (
                    <Typography variant="body2" color="text.secondary">
                      No receivers available
                    </Typography>
                  )}
                </Box>
              </Grid>

              {/* Signals */}
              <Grid item xs={12} md={4}>
                <Typography variant="subtitle1" color="warning.main" sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
                  <Waves /> Signals
                </Typography>
                <Box sx={{ maxHeight: 200, overflow: 'auto', border: '1px solid #e0e0e0', borderRadius: 1, p: 1 }}>
                  {signals.map((signal) => (
                    <FormControlLabel
                      key={signal.id}
                      control={
                        <Checkbox
                          checked={formData.signal_ids.includes(signal.id)}
                          onChange={(e) => handleSignalChange(signal.id, e.target.checked)}
                        />
                      }
                      label={`${signal.name} (from ${emitters.find(e => e.id === signal.emitter_id)?.name || 'Unknown'})`}
                      sx={{ display: 'block', mb: 0.5 }}
                    />
                  ))}
                  {signals.length === 0 && (
                    <Typography variant="body2" color="text.secondary">
                      No signals available
                    </Typography>
                  )}
                </Box>
              </Grid>
            </Grid>

            <Divider sx={{ my: 2 }} />

            <Typography variant="subtitle2" color="text.secondary">
              Selected: {formData.emitter_ids.length} emitters, {formData.receiver_ids.length} receivers, {formData.signal_ids.length} signals
            </Typography>
          </Box>
        </DialogContent>

        <DialogActions>
          <Button onClick={() => setDialogOpen(false)}>Cancel</Button>
          <Button
            onClick={handleSubmit}
            variant="contained"
            disabled={!formData.name.trim() || formData.emitter_ids.length === 0 || formData.receiver_ids.length === 0 || formData.signal_ids.length === 0}
          >
            {editingScenario ? 'Update' : 'Create'}
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};
