import React, { useState, useEffect, useCallback } from 'react';
import {
  Box, Paper, Typography, Grid, Card, CardContent, Button,
  TextField, Slider, FormControl, InputLabel, Select, MenuItem,
  Dialog, DialogTitle, DialogContent, DialogActions, List,
  ListItem, ListItemText, ListItemSecondaryAction, IconButton,
  Chip, Alert, CircularProgress, Fab, Accordion, AccordionSummary,
  AccordionDetails
} from '@mui/material';
import {
  Add, Edit, Delete, Waves, Settings, ExpandMore, TrendingUp
} from '@mui/icons-material';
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

interface CreateSignalRequest {
  name: string;
  emitter_id: number;
  intent: number;
  ambiguity: number;
  compression: number;
  distortion: number;
}

interface Emitter {
  id: number;
  name: string;
}

export const SignalPanel: React.FC = () => {
  const [signals, setSignals] = useState<Signal[]>([]);
  const [emitters, setEmitters] = useState<Emitter[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [dialogOpen, setDialogOpen] = useState<boolean>(false);
  const [editingSignal, setEditingSignal] = useState<Signal | null>(null);
  const [formData, setFormData] = useState<CreateSignalRequest>({
    name: '',
    emitter_id: 0,
    intent: 0.8,
    ambiguity: 0.2,
    compression: 0.1,
    distortion: 0.05
  });

  // Fetch signals and emitters
  const fetchData = useCallback(async () => {
    try {
      setIsLoading(true);
      const [signalsRes, emittersRes] = await Promise.all([
        apiClient.get('/signals'),
        apiClient.get('/emitters')
      ]);
      setSignals(signalsRes.data);
      setEmitters(emittersRes.data);
    } catch (error) {
      console.error('Failed to fetch data:', error);
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Create signal
  const createSignal = useCallback(async () => {
    try {
      await apiClient.post('/signals', formData);
      setDialogOpen(false);
      resetForm();
      fetchData();
    } catch (error) {
      console.error('Failed to create signal:', error);
    }
  }, [formData, fetchData]);

  // Update signal
  const updateSignal = useCallback(async () => {
    if (!editingSignal) return;

    try {
      await apiClient.put(`/signals/${editingSignal.id}`, formData);
      setDialogOpen(false);
      setEditingSignal(null);
      resetForm();
      fetchData();
    } catch (error) {
      console.error('Failed to update signal:', error);
    }
  }, [editingSignal, formData, fetchData]);

  // Delete signal
  const deleteSignal = useCallback(async (id: number) => {
    try {
      await apiClient.delete(`/signals/${id}`);
      fetchData();
    } catch (error) {
      console.error('Failed to delete signal:', error);
    }
  }, [fetchData]);

  // Reset form
  const resetForm = () => {
    setFormData({
      name: '',
      emitter_id: 0,
      intent: 0.8,
      ambiguity: 0.2,
      compression: 0.1,
      distortion: 0.05
    });
  };

  // Open create dialog
  const openCreateDialog = () => {
    setEditingSignal(null);
    resetForm();
    setDialogOpen(true);
  };

  // Open edit dialog
  const openEditDialog = (signal: Signal) => {
    setEditingSignal(signal);
    setFormData({
      name: signal.name,
      emitter_id: signal.emitter_id,
      intent: signal.intent,
      ambiguity: signal.ambiguity,
      compression: signal.compression,
      distortion: signal.distortion
    });
    setDialogOpen(true);
  };

  // Handle form submit
  const handleSubmit = () => {
    if (editingSignal) {
      updateSignal();
    } else {
      createSignal();
    }
  };

  // Get emitter name by id
  const getEmitterName = (emitterId: number) => {
    const emitter = emitters.find(e => e.id === emitterId);
    return emitter ? emitter.name : 'Unknown';
  };

  // Get signal quality assessment
  const getSignalQuality = (signal: Signal) => {
    const clarity = signal.intent * (1 - signal.ambiguity);
    const degradation = signal.compression + signal.distortion;

    if (clarity > 0.8 && degradation < 0.2) return { label: 'Excellent', color: 'success' };
    if (clarity > 0.6 && degradation < 0.4) return { label: 'Good', color: 'info' };
    if (clarity > 0.4 && degradation < 0.6) return { label: 'Fair', color: 'warning' };
    return { label: 'Poor', color: 'error' };
  };

  // Calculate signal metrics
  const calculateMetrics = (signal: Signal) => {
    const effectiveClarity = signal.intent * (1 - signal.ambiguity);
    const totalDegradation = signal.compression + signal.distortion;
    const signalStrength = Math.max(0, effectiveClarity - totalDegradation);

    return {
      clarity: effectiveClarity,
      degradation: totalDegradation,
      strength: signalStrength,
      interpretability: signalStrength > 0.5 ? 'High' : signalStrength > 0.3 ? 'Medium' : 'Low'
    };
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
          Loading Signals...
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
              Signal Management
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Configure signals with different intent, ambiguity, and distortion characteristics.
              Each signal represents a communication unit with unique transmission properties.
            </Typography>
          </Box>

          <Fab
            color="primary"
            aria-label="add signal"
            onClick={openCreateDialog}
            disabled={emitters.length === 0}
          >
            <Add />
          </Fab>
        </Box>
      </Paper>

      {/* Warning if no emitters */}
      {emitters.length === 0 && (
        <Alert severity="warning" sx={{ mb: 2 }}>
          <Typography variant="body2">
            No emitters available. Create emitters first before adding signals.
          </Typography>
        </Alert>
      )}

      {/* Stats Cards */}
      <Grid container spacing={2} sx={{ mb: 2 }}>
        <Grid item xs={12} md={4}>
          <Card>
            <CardContent>
              <Typography variant="subtitle2" gutterBottom>
                Total Signals
              </Typography>
              <Typography variant="h4" color="primary">
                {signals.length}
              </Typography>
              <Typography variant="caption">
                Active communication units
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={4}>
          <Card>
            <CardContent>
              <Typography variant="subtitle2" gutterBottom>
                Average Intent Clarity
              </Typography>
              <Typography variant="h4" color="secondary">
                {signals.length > 0
                  ? (signals.reduce((sum, s) => sum + s.intent, 0) / signals.length * 100).toFixed(0)
                  : 0}%
              </Typography>
              <Typography variant="caption">
                Mean communication intent
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={4}>
          <Card>
            <CardContent>
              <Typography variant="subtitle2" gutterBottom>
                Highest Ambiguity
              </Typography>
              <Typography variant="h4" color="warning">
                {signals.length > 0
                  ? (Math.max(...signals.map(s => s.ambiguity)) * 100).toFixed(0)
                  : 0}%
              </Typography>
              <Typography variant="caption">
                Most ambiguous signal
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Signals List */}
      <Paper sx={{ p: 2, flex: 1, overflow: 'auto' }}>
        <Typography variant="h6" gutterBottom>
          Signals ({signals.length})
        </Typography>

        {signals.length === 0 ? (
          <Alert severity="info">
            <Typography variant="body2">
              No signals configured. Click the + button to create your first signal.
            </Typography>
          </Alert>
        ) : (
          <List>
            {signals.map((signal) => {
              const quality = getSignalQuality(signal);
              const metrics = calculateMetrics(signal);

              return (
                <ListItem key={signal.id} sx={{ mb: 1, border: '1px solid #e0e0e0', borderRadius: 1 }}>
                  <ListItemText
                    primary={
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
                        <Typography variant="h6">{signal.name}</Typography>
                        <Chip
                          size="small"
                          label={quality.label}
                          color={quality.color as any}
                        />
                        <Chip
                          size="small"
                          label={`${metrics.interpretability} Interpretability`}
                          color={metrics.interpretability === 'High' ? 'success' :
                                 metrics.interpretability === 'Medium' ? 'warning' : 'error'}
                          variant="outlined"
                        />
                      </Box>
                    }
                    secondary={
                      <Box>
                        <Typography variant="body2" color="text.secondary" gutterBottom>
                          Emitter: {getEmitterName(signal.emitter_id)}
                        </Typography>

                        <Accordion sx={{ boxShadow: 'none', '&:before': { display: 'none' } }}>
                          <AccordionSummary
                            expandIcon={<ExpandMore />}
                            sx={{ px: 0, minHeight: 'auto' }}
                          >
                            <Typography variant="subtitle2">
                              Signal Properties
                            </Typography>
                          </AccordionSummary>
                          <AccordionDetails sx={{ px: 0 }}>
                            <Grid container spacing={2}>
                              <Grid item xs={6} sm={3}>
                                <Typography variant="caption" display="block">
                                  Intent: {(signal.intent * 100).toFixed(0)}%
                                </Typography>
                              </Grid>
                              <Grid item xs={6} sm={3}>
                                <Typography variant="caption" display="block">
                                  Ambiguity: {(signal.ambiguity * 100).toFixed(0)}%
                                </Typography>
                              </Grid>
                              <Grid item xs={6} sm={3}>
                                <Typography variant="caption" display="block">
                                  Compression: {(signal.compression * 100).toFixed(0)}%
                                </Typography>
                              </Grid>
                              <Grid item xs={6} sm={3}>
                                <Typography variant="caption" display="block">
                                  Distortion: {(signal.distortion * 100).toFixed(0)}%
                                </Typography>
                              </Grid>

                              <Grid item xs={12} sx={{ mt: 1 }}>
                                <Typography variant="caption" color="text.secondary" display="block">
                                  Effective Clarity: {(metrics.clarity * 100).toFixed(1)}% |
                                  Total Degradation: {(metrics.degradation * 100).toFixed(1)}% |
                                  Signal Strength: {(metrics.strength * 100).toFixed(1)}%
                                </Typography>
                              </Grid>
                            </Grid>
                          </AccordionDetails>
                        </Accordion>

                        <Typography variant="caption" color="text.secondary" sx={{ mt: 0.5, display: 'block' }}>
                          Created: {new Date(signal.created_at).toLocaleDateString()}
                        </Typography>
                      </Box>
                    }
                  />

                  <ListItemSecondaryAction>
                    <IconButton
                      edge="end"
                      aria-label="edit"
                      onClick={() => openEditDialog(signal)}
                      sx={{ mr: 1 }}
                    >
                      <Edit />
                    </IconButton>
                    <IconButton
                      edge="end"
                      aria-label="delete"
                      onClick={() => deleteSignal(signal.id)}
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
      <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>
          {editingSignal ? 'Edit Signal' : 'Create New Signal'}
        </DialogTitle>

        <DialogContent>
          <Box sx={{ pt: 1 }}>
            <TextField
              fullWidth
              label="Signal Name"
              value={formData.name}
              onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
              sx={{ mb: 3 }}
            />

            <FormControl fullWidth sx={{ mb: 3 }}>
              <InputLabel>Emitter</InputLabel>
              <Select
                value={formData.emitter_id}
                label="Emitter"
                onChange={(e) => setFormData(prev => ({ ...prev, emitter_id: e.target.value as number }))}
              >
                {emitters.map((emitter) => (
                  <MenuItem key={emitter.id} value={emitter.id}>
                    {emitter.name}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>

            <Typography variant="subtitle2" gutterBottom>
              Intent Clarity: {(formData.intent * 100).toFixed(0)}%
            </Typography>
            <Typography variant="caption" color="text.secondary" display="block" gutterBottom>
              How clearly the signal conveys the emitter's intended meaning
            </Typography>
            <Slider
              value={formData.intent}
              onChange={(_e, value) => setFormData(prev => ({ ...prev, intent: value as number }))}
              min={0}
              max={1}
              step={0.1}
              marks
              valueLabelDisplay="auto"
              sx={{ mb: 3 }}
            />

            <Typography variant="subtitle2" gutterBottom>
              Ambiguity Level: {(formData.ambiguity * 100).toFixed(0)}%
            </Typography>
            <Typography variant="caption" color="text.secondary" display="block" gutterBottom>
              How unclear or multi-interpretable the signal is
            </Typography>
            <Slider
              value={formData.ambiguity}
              onChange={(_e, value) => setFormData(prev => ({ ...prev, ambiguity: value as number }))}
              min={0}
              max={1}
              step={0.1}
              marks
              valueLabelDisplay="auto"
              sx={{ mb: 3 }}
            />

            <Typography variant="subtitle2" gutterBottom>
              Compression Ratio: {(formData.compression * 100).toFixed(0)}%
            </Typography>
            <Typography variant="caption" color="text.secondary" display="block" gutterBottom>
              How much information has been condensed or simplified
            </Typography>
            <Slider
              value={formData.compression}
              onChange={(_e, value) => setFormData(prev => ({ ...prev, compression: value as number }))}
              min={0}
              max={1}
              step={0.1}
              marks
              valueLabelDisplay="auto"
              sx={{ mb: 3 }}
            />

            <Typography variant="subtitle2" gutterBottom>
              Distortion Level: {(formData.distortion * 100).toFixed(0)}%
            </Typography>
            <Typography variant="caption" color="text.secondary" display="block" gutterBottom>
              How much noise or corruption has been introduced
            </Typography>
            <Slider
              value={formData.distortion}
              onChange={(_e, value) => setFormData(prev => ({ ...prev, distortion: value as number }))}
              min={0}
              max={1}
              step={0.1}
              marks
              valueLabelDisplay="auto"
            />
          </Box>
        </DialogContent>

        <DialogActions>
          <Button onClick={() => setDialogOpen(false)}>Cancel</Button>
          <Button
            onClick={handleSubmit}
            variant="contained"
            disabled={!formData.name.trim() || !formData.emitter_id}
          >
            {editingSignal ? 'Update' : 'Create'}
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};
