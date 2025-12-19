import React, { useState, useEffect, useCallback } from 'react';
import {
  Box, Paper, Typography, Grid, Card, CardContent, Button,
  TextField, Slider, FormControl, InputLabel, Select, MenuItem,
  Dialog, DialogTitle, DialogContent, DialogActions, List,
  ListItem, ListItemText, ListItemSecondaryAction, IconButton,
  Chip, Alert, CircularProgress, Fab
} from '@mui/material';
import {
  Add, Edit, Delete, Hearing, Settings, Psychology
} from '@mui/icons-material';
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

interface CreateReceiverRequest {
  name: string;
  openness: number;
  bias_sensitivity: number;
  interpretation_depth: number;
  trust_threshold: number;
}

export const ReceiverPanel: React.FC = () => {
  const [receivers, setReceivers] = useState<Receiver[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [dialogOpen, setDialogOpen] = useState<boolean>(false);
  const [editingReceiver, setEditingReceiver] = useState<Receiver | null>(null);
  const [formData, setFormData] = useState<CreateReceiverRequest>({
    name: '',
    openness: 0.6,
    bias_sensitivity: 0.4,
    interpretation_depth: 0.7,
    trust_threshold: 0.5
  });

  // Fetch receivers
  const fetchReceivers = useCallback(async () => {
    try {
      setIsLoading(true);
      const response = await apiClient.get('/receivers');
      setReceivers(response.data);
    } catch (error) {
      console.error('Failed to fetch receivers:', error);
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Create receiver
  const createReceiver = useCallback(async () => {
    try {
      await apiClient.post('/receivers', formData);
      setDialogOpen(false);
      resetForm();
      fetchReceivers();
    } catch (error) {
      console.error('Failed to create receiver:', error);
    }
  }, [formData, fetchReceivers]);

  // Update receiver
  const updateReceiver = useCallback(async () => {
    if (!editingReceiver) return;

    try {
      await apiClient.put(`/receivers/${editingReceiver.id}`, formData);
      setDialogOpen(false);
      setEditingReceiver(null);
      resetForm();
      fetchReceivers();
    } catch (error) {
      console.error('Failed to update receiver:', error);
    }
  }, [editingReceiver, formData, fetchReceivers]);

  // Delete receiver
  const deleteReceiver = useCallback(async (id: number) => {
    try {
      await apiClient.delete(`/receivers/${id}`);
      fetchReceivers();
    } catch (error) {
      console.error('Failed to delete receiver:', error);
    }
  }, [fetchReceivers]);

  // Reset form
  const resetForm = () => {
    setFormData({
      name: '',
      openness: 0.6,
      bias_sensitivity: 0.4,
      interpretation_depth: 0.7,
      trust_threshold: 0.5
    });
  };

  // Open create dialog
  const openCreateDialog = () => {
    setEditingReceiver(null);
    resetForm();
    setDialogOpen(true);
  };

  // Open edit dialog
  const openEditDialog = (receiver: Receiver) => {
    setEditingReceiver(receiver);
    setFormData({
      name: receiver.name,
      openness: receiver.openness,
      bias_sensitivity: receiver.bias_sensitivity,
      interpretation_depth: receiver.interpretation_depth,
      trust_threshold: receiver.trust_threshold
    });
    setDialogOpen(true);
  };

  // Handle form submit
  const handleSubmit = () => {
    if (editingReceiver) {
      updateReceiver();
    } else {
      createReceiver();
    }
  };

  // Get openness level
  const getOpennessLevel = (value: number) => {
    if (value > 0.8) return { label: 'Highly Open', color: 'success' };
    if (value > 0.6) return { label: 'Open', color: 'info' };
    if (value > 0.4) return { label: 'Selective', color: 'warning' };
    return { label: 'Closed', color: 'error' };
  };

  // Get interpretation style
  const getInterpretationStyle = (depth: number, bias: number) => {
    if (depth > 0.7 && bias < 0.3) return { label: 'Analytical', color: 'info' };
    if (depth > 0.7 && bias > 0.6) return { label: 'Biased Analyst', color: 'warning' };
    if (depth < 0.4 && bias < 0.3) return { label: 'Surface Level', color: 'default' };
    if (depth < 0.4 && bias > 0.6) return { label: 'Prejudiced', color: 'error' };
    return { label: 'Balanced', color: 'success' };
  };

  // Initial fetch
  useEffect(() => {
    fetchReceivers();
  }, [fetchReceivers]);

  if (isLoading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress size={60} />
        <Typography variant="h6" sx={{ ml: 2 }}>
          Loading Receivers...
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
              Receiver Management
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Configure signal receivers with different openness and interpretation characteristics.
              Each receiver represents a destination with unique processing traits.
            </Typography>
          </Box>

          <Fab
            color="primary"
            aria-label="add receiver"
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
                Total Receivers
              </Typography>
              <Typography variant="h4" color="primary">
                {receivers.length}
              </Typography>
              <Typography variant="caption">
                Active signal destinations
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={4}>
          <Card>
            <CardContent>
              <Typography variant="subtitle2" gutterBottom>
                Average Openness
              </Typography>
              <Typography variant="h4" color="secondary">
                {receivers.length > 0
                  ? (receivers.reduce((sum, r) => sum + r.openness, 0) / receivers.length * 100).toFixed(0)
                  : 0}%
              </Typography>
              <Typography variant="caption">
                Signal acceptance rate
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={4}>
          <Card>
            <CardContent>
              <Typography variant="subtitle2" gutterBottom>
                Deepest Interpreter
              </Typography>
              <Typography variant="h4" color="warning">
                {receivers.length > 0
                  ? (Math.max(...receivers.map(r => r.interpretation_depth)) * 100).toFixed(0)
                  : 0}%
              </Typography>
              <Typography variant="caption">
                Maximum analysis depth
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Receivers List */}
      <Paper sx={{ p: 2, flex: 1, overflow: 'auto' }}>
        <Typography variant="h6" gutterBottom>
          Receivers ({receivers.length})
        </Typography>

        {receivers.length === 0 ? (
          <Alert severity="info">
            <Typography variant="body2">
              No receivers configured. Click the + button to create your first receiver.
            </Typography>
          </Alert>
        ) : (
          <List>
            {receivers.map((receiver) => {
              const opennessLevel = getOpennessLevel(receiver.openness);
              const interpretationStyle = getInterpretationStyle(
                receiver.interpretation_depth,
                receiver.bias_sensitivity
              );

              return (
                <ListItem key={receiver.id} sx={{ mb: 1, border: '1px solid #e0e0e0', borderRadius: 1 }}>
                  <ListItemText
                    primary={
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <Typography variant="h6">{receiver.name}</Typography>
                        <Chip
                          size="small"
                          label={opennessLevel.label}
                          color={opennessLevel.color as any}
                        />
                        <Chip
                          size="small"
                          label={interpretationStyle.label}
                          color={interpretationStyle.color as any}
                          variant="outlined"
                        />
                      </Box>
                    }
                    secondary={
                      <Box sx={{ mt: 1 }}>
                        <Grid container spacing={1}>
                          <Grid item xs={6} sm={3}>
                            <Typography variant="caption" display="block">
                              Openness: {(receiver.openness * 100).toFixed(0)}%
                            </Typography>
                          </Grid>
                          <Grid item xs={6} sm={3}>
                            <Typography variant="caption" display="block">
                              Bias: {(receiver.bias_sensitivity * 100).toFixed(0)}%
                            </Typography>
                          </Grid>
                          <Grid item xs={6} sm={3}>
                            <Typography variant="caption" display="block">
                              Depth: {(receiver.interpretation_depth * 100).toFixed(0)}%
                            </Typography>
                          </Grid>
                          <Grid item xs={6} sm={3}>
                            <Typography variant="caption" display="block">
                              Trust: {(receiver.trust_threshold * 100).toFixed(0)}%
                            </Typography>
                          </Grid>
                        </Grid>
                        <Typography variant="caption" color="text.secondary" sx={{ mt: 0.5, display: 'block' }}>
                          Created: {new Date(receiver.created_at).toLocaleDateString()}
                        </Typography>
                      </Box>
                    }
                  />

                  <ListItemSecondaryAction>
                    <IconButton
                      edge="end"
                      aria-label="edit"
                      onClick={() => openEditDialog(receiver)}
                      sx={{ mr: 1 }}
                    >
                      <Edit />
                    </IconButton>
                    <IconButton
                      edge="end"
                      aria-label="delete"
                      onClick={() => deleteReceiver(receiver.id)}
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
          {editingReceiver ? 'Edit Receiver' : 'Create New Receiver'}
        </DialogTitle>

        <DialogContent>
          <Box sx={{ pt: 1 }}>
            <TextField
              fullWidth
              label="Receiver Name"
              value={formData.name}
              onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
              sx={{ mb: 3 }}
            />

            <Typography variant="subtitle2" gutterBottom>
              Openness: {(formData.openness * 100).toFixed(0)}%
            </Typography>
            <Typography variant="caption" color="text.secondary" display="block" gutterBottom>
              How receptive the receiver is to incoming signals
            </Typography>
            <Slider
              value={formData.openness}
              onChange={(_e, value) => setFormData(prev => ({ ...prev, openness: value as number }))}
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
              How much the receiver's own biases affect interpretation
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
              Interpretation Depth: {(formData.interpretation_depth * 100).toFixed(0)}%
            </Typography>
            <Typography variant="caption" color="text.secondary" display="block" gutterBottom>
              How deeply the receiver analyzes signals
            </Typography>
            <Slider
              value={formData.interpretation_depth}
              onChange={(_e, value) => setFormData(prev => ({ ...prev, interpretation_depth: value as number }))}
              min={0}
              max={1}
              step={0.1}
              marks
              valueLabelDisplay="auto"
              sx={{ mb: 3 }}
            />

            <Typography variant="subtitle2" gutterBottom>
              Trust Threshold: {(formData.trust_threshold * 100).toFixed(0)}%
            </Typography>
            <Typography variant="caption" color="text.secondary" display="block" gutterBottom>
              Minimum confidence level required to accept a signal
            </Typography>
            <Slider
              value={formData.trust_threshold}
              onChange={(_e, value) => setFormData(prev => ({ ...prev, trust_threshold: value as number }))}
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
            {editingReceiver ? 'Update' : 'Create'}
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};
