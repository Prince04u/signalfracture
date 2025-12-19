import React, { useState, useEffect, useCallback } from 'react';
import {
  Box, Paper, Typography, Grid, Card, CardContent, Button,
  TextField, Slider, FormControl, InputLabel, Select, MenuItem,
  Dialog, DialogTitle, DialogContent, DialogActions, List,
  ListItem, ListItemText, ListItemSecondaryAction, IconButton,
  Chip, Alert, CircularProgress, Fab
} from '@mui/material';
import {
  Add, Edit, Delete, Send, Settings, TrendingUp
} from '@mui/icons-material';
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

interface CreateEmitterRequest {
  name: string;
  expressiveness: number;
  bias_sensitivity: number;
  contextual_awareness: number;
  intent_clarity: number;
}

export const EmitterPanel: React.FC = () => {
  const [emitters, setEmitters] = useState<Emitter[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [dialogOpen, setDialogOpen] = useState<boolean>(false);
  const [editingEmitter, setEditingEmitter] = useState<Emitter | null>(null);
  const [formData, setFormData] = useState<CreateEmitterRequest>({
    name: '',
    expressiveness: 0.5,
    bias_sensitivity: 0.3,
    contextual_awareness: 0.7,
    intent_clarity: 0.8
  });

  // Fetch emitters
  const fetchEmitters = useCallback(async () => {
    try {
      setIsLoading(true);
      const response = await apiClient.get('/emitters');
      setEmitters(response.data);
    } catch (error) {
      console.error('Failed to fetch emitters:', error);
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Create emitter
  const createEmitter = useCallback(async () => {
    try {
      await apiClient.post('/emitters', formData);
      setDialogOpen(false);
      resetForm();
      fetchEmitters();
    } catch (error) {
      console.error('Failed to create emitter:', error);
    }
  }, [formData, fetchEmitters]);

  // Update emitter
  const updateEmitter = useCallback(async () => {
    if (!editingEmitter) return;

    try {
      await apiClient.put(`/emitters/${editingEmitter.id}`, formData);
      setDialogOpen(false);
      setEditingEmitter(null);
      resetForm();
      fetchEmitters();
    } catch (error) {
      console.error('Failed to update emitter:', error);
    }
  }, [editingEmitter, formData, fetchEmitters]);

  // Delete emitter
  const deleteEmitter = useCallback(async (id: number) => {
    try {
      await apiClient.delete(`/emitters/${id}`);
      fetchEmitters();
    } catch (error) {
      console.error('Failed to delete emitter:', error);
    }
  }, [fetchEmitters]);

  // Reset form
  const resetForm = () => {
    setFormData({
      name: '',
      expressiveness: 0.5,
      bias_sensitivity: 0.3,
      contextual_awareness: 0.7,
      intent_clarity: 0.8
    });
  };

  // Open create dialog
  const openCreateDialog = () => {
    setEditingEmitter(null);
    resetForm();
    setDialogOpen(true);
  };

  // Open edit dialog
  const openEditDialog = (emitter: Emitter) => {
    setEditingEmitter(emitter);
    setFormData({
      name: emitter.name,
      expressiveness: emitter.expressiveness,
      bias_sensitivity: emitter.bias_sensitivity,
      contextual_awareness: emitter.contextual_awareness,
      intent_clarity: emitter.intent_clarity
    });
    setDialogOpen(true);
  };

  // Handle form submit
  const handleSubmit = () => {
    if (editingEmitter) {
      updateEmitter();
    } else {
      createEmitter();
    }
  };

  // Get expressiveness level
  const getExpressivenessLevel = (value: number) => {
    if (value > 0.8) return { label: 'Highly Expressive', color: 'success' };
    if (value > 0.6) return { label: 'Expressive', color: 'info' };
    if (value > 0.4) return { label: 'Moderate', color: 'warning' };
    return { label: 'Reserved', color: 'error' };
  };

  // Initial fetch
  useEffect(() => {
    fetchEmitters();
  }, [fetchEmitters]);

  if (isLoading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress size={60} />
        <Typography variant="h6" sx={{ ml: 2 }}>
          Loading Emitters...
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
              Emitter Management
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Configure signal emitters with different expressiveness and bias characteristics.
              Each emitter represents a source of signals with unique communication traits.
            </Typography>
          </Box>

          <Fab
            color="primary"
            aria-label="add emitter"
            onClick={openCreateDialog}
          >
            <Add />
          </Fab>
        </Box>
      </Paper>

      {/* Stats Cards */}
      <Grid container spacing={2} sx={{ mb: 2 }}>
        <Grid item xs={12} md={4}>
          <Card>
            <CardContent>
              <Typography variant="subtitle2" gutterBottom>
                Total Emitters
              </Typography>
              <Typography variant="h4" color="primary">
                {emitters.length}
              </Typography>
              <Typography variant="caption">
                Active signal sources
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={4}>
          <Card>
            <CardContent>
              <Typography variant="subtitle2" gutterBottom>
                Average Expressiveness
              </Typography>
              <Typography variant="h4" color="secondary">
                {emitters.length > 0
                  ? (emitters.reduce((sum, e) => sum + e.expressiveness, 0) / emitters.length * 100).toFixed(0)
                  : 0}%
              </Typography>
              <Typography variant="caption">
                Communication clarity
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={4}>
          <Card>
            <CardContent>
              <Typography variant="subtitle2" gutterBottom>
                Highest Bias Sensitivity
              </Typography>
              <Typography variant="h4" color="warning">
                {emitters.length > 0
                  ? (Math.max(...emitters.map(e => e.bias_sensitivity)) * 100).toFixed(0)
                  : 0}%
              </Typography>
              <Typography variant="caption">
                Most biased emitter
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Emitters List */}
      <Paper sx={{ p: 2, flex: 1, overflow: 'auto' }}>
        <Typography variant="h6" gutterBottom>
          Emitters ({emitters.length})
        </Typography>

        {emitters.length === 0 ? (
          <Alert severity="info">
            <Typography variant="body2">
              No emitters configured. Click the + button to create your first emitter.
            </Typography>
          </Alert>
        ) : (
          <List>
            {emitters.map((emitter) => {
              const expressivenessLevel = getExpressivenessLevel(emitter.expressiveness);

              return (
                <ListItem key={emitter.id} sx={{ mb: 1, border: '1px solid #e0e0e0', borderRadius: 1 }}>
                  <ListItemText
                    primary={
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <Typography variant="h6">{emitter.name}</Typography>
                        <Chip
                          size="small"
                          label={expressivenessLevel.label}
                          color={expressivenessLevel.color as any}
                        />
                      </Box>
                    }
                    secondary={
                      <Box sx={{ mt: 1 }}>
                        <Grid container spacing={1}>
                          <Grid item xs={6} sm={3}>
                            <Typography variant="caption" display="block">
                              Expressiveness: {(emitter.expressiveness * 100).toFixed(0)}%
                            </Typography>
                          </Grid>
                          <Grid item xs={6} sm={3}>
                            <Typography variant="caption" display="block">
                              Bias: {(emitter.bias_sensitivity * 100).toFixed(0)}%
                            </Typography>
                          </Grid>
                          <Grid item xs={6} sm={3}>
                            <Typography variant="caption" display="block">
                              Context: {(emitter.contextual_awareness * 100).toFixed(0)}%
                            </Typography>
                          </Grid>
                          <Grid item xs={6} sm={3}>
                            <Typography variant="caption" display="block">
                              Clarity: {(emitter.intent_clarity * 100).toFixed(0)}%
                            </Typography>
                          </Grid>
                        </Grid>
                        <Typography variant="caption" color="text.secondary" sx={{ mt: 0.5, display: 'block' }}>
                          Created: {new Date(emitter.created_at).toLocaleDateString()}
                        </Typography>
                      </Box>
                    }
                  />

                  <ListItemSecondaryAction>
                    <IconButton
                      edge="end"
                      aria-label="edit"
                      onClick={() => openEditDialog(emitter)}
                      sx={{ mr: 1 }}
                    >
                      <Edit />
                    </IconButton>
                    <IconButton
                      edge="end"
                      aria-label="delete"
                      onClick={() => deleteEmitter(emitter.id)}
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
          {editingEmitter ? 'Edit Emitter' : 'Create New Emitter'}
        </DialogTitle>

        <DialogContent>
          <Box sx={{ pt: 1 }}>
            <TextField
              fullWidth
              label="Emitter Name"
              value={formData.name}
              onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
              sx={{ mb: 3 }}
            />

            <Typography variant="subtitle2" gutterBottom>
              Expressiveness: {(formData.expressiveness * 100).toFixed(0)}%
            </Typography>
            <Typography variant="caption" color="text.secondary" display="block" gutterBottom>
              How clearly the emitter communicates intent
            </Typography>
            <Slider
              value={formData.expressiveness}
              onChange={(_e, value) => setFormData(prev => ({ ...prev, expressiveness: value as number }))}
              min={0}
              max={1}
              step={0.1}
              marks
              valueLabelDisplay="auto"
              sx={{ mb: 3 }}
            />

            <Typography variant="subtitle2" gutterBottom>
              Bias Sensitivity: {(formData.bias_sensitivity * 100).toFixed(0)}%
            </Typography>
            <Typography variant="caption" color="text.secondary" display="block" gutterBottom>
              How much the emitter's own biases affect signal generation
            </Typography>
            <Slider
              value={formData.bias_sensitivity}
              onChange={(_e, value) => setFormData(prev => ({ ...prev, bias_sensitivity: value as number }))}
              min={0}
              max={1}
              step={0.1}
              marks
              valueLabelDisplay="auto"
              sx={{ mb: 3 }}
            />

            <Typography variant="subtitle2" gutterBottom>
              Contextual Awareness: {(formData.contextual_awareness * 100).toFixed(0)}%
            </Typography>
            <Typography variant="caption" color="text.secondary" display="block" gutterBottom>
              How well the emitter adapts to communication context
            </Typography>
            <Slider
              value={formData.contextual_awareness}
              onChange={(_e, value) => setFormData(prev => ({ ...prev, contextual_awareness: value as number }))}
              min={0}
              max={1}
              step={0.1}
              marks
              valueLabelDisplay="auto"
              sx={{ mb: 3 }}
            />

            <Typography variant="subtitle2" gutterBottom>
              Intent Clarity: {(formData.intent_clarity * 100).toFixed(0)}%
            </Typography>
            <Typography variant="caption" color="text.secondary" display="block" gutterBottom>
              How clearly defined the emitter's intentions are
            </Typography>
            <Slider
              value={formData.intent_clarity}
              onChange={(_e, value) => setFormData(prev => ({ ...prev, intent_clarity: value as number }))}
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
            disabled={!formData.name.trim()}
          >
            {editingEmitter ? 'Update' : 'Create'}
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};
