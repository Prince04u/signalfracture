import React, { useState, useEffect, useCallback, useMemo } from 'react';
import {
  Box, Paper, Typography, Grid, Card, CardContent, Button,
  Slider, FormControlLabel, Switch, CircularProgress, Select,
  MenuItem, FormControl, InputLabel, Alert
} from '@mui/material';
import { ResponsiveHeatMap } from '@nivo/heatmap';
import { apiClient } from '../services/apiClient';

interface HeatmapData {
  emitter: string;
  signal: string;
  receiver: string;
  misalignment: number;
  intensity: number;
}

interface HeatmapMatrix {
  id: string;
  data: {
    x: string;
    y: number;
  }[];
}

export const MisalignmentHeatmap: React.FC = () => {
  const [heatmapData, setHeatmapData] = useState<HeatmapMatrix[]>([]);
  const [rawData, setRawData] = useState<HeatmapData[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [autoRefresh, setAutoRefresh] = useState<boolean>(true);
  const [refreshInterval, setRefreshInterval] = useState<number>(3000);
  const [viewMode, setViewMode] = useState<'signal-receiver' | 'emitter-signal'>('signal-receiver');
  const [threshold, setThreshold] = useState<number>(0.5);
  const [showLabels, setShowLabels] = useState<boolean>(true);

  // Fetch heatmap data
  const fetchHeatmapData = useCallback(async () => {
    try {
      setIsLoading(true);

      // Fetch entities
      const [emittersRes, receiversRes, signalsRes] = await Promise.all([
        apiClient.get('/emitters'),
        apiClient.get('/receivers'),
        apiClient.get('/signals')
      ]);

      const mockData: HeatmapData[] = [];

      // Generate mock misalignment data
      signalsRes.data.forEach((signal: any) => {
        receiversRes.data.forEach((receiver: any) => {
          // Simulate realistic misalignment patterns
          baseMisalignment = Math.random() * 0.3;
          signalComplexity = signal.ambiguity || 0.5;
          receiverBias = receiver.bias_sensitivity || 0.5;
          temporalDrift = Math.sin(Date.now() * 0.001 + signal.id + receiver.id) * 0.2;

          misalignment = Math.max(0, Math.min(1,
            baseMisalignment +
            signalComplexity * 0.3 +
            receiverBias * 0.2 +
            temporalDrift
          ));

          mockData.push({
            emitter: `E${signal.emitter_id}`,
            signal: signal.name,
            receiver: receiver.name,
            misalignment,
            intensity: misalignment * 100
          });
        });
      });

      setRawData(mockData);
      setHeatmapData(transformDataForHeatmap(mockData, viewMode));

    } catch (error) {
      console.error('Failed to fetch heatmap data:', error);
    } finally {
      setIsLoading(false);
    }
  }, [viewMode]);

  // Transform data for heatmap visualization
  const transformDataForHeatmap = useCallback((data: HeatmapData[], mode: string): HeatmapMatrix[] => {
    if (mode === 'signal-receiver') {
      // Group by signal, show receivers on X-axis
      const signals = [...new Set(data.map(d => d.signal))];
      const receivers = [...new Set(data.map(d => d.receiver))];

      return signals.map(signal => ({
        id: signal,
        data: receivers.map(receiver => {
          const entry = data.find(d => d.signal === signal && d.receiver === receiver);
          return {
            x: receiver,
            y: entry ? entry.misalignment : 0
          };
        })
      }));
    } else {
      // Group by emitter, show signals on X-axis
      const emitters = [...new Set(data.map(d => d.emitter))];
      const signals = [...new Set(data.map(d => d.signal))];

      return emitters.map(emitter => ({
        id: emitter,
        data: signals.map(signal => {
          const entry = data.find(d => d.emitter === emitter && d.signal === signal);
          return {
            x: signal,
            y: entry ? entry.misalignment : 0
          };
        })
      }));
    }
  }, []);

  // Auto-refresh effect
  useEffect(() => {
    if (autoRefresh) {
      const interval = setInterval(fetchHeatmapData, refreshInterval);
      return () => clearInterval(interval);
    }
  }, [autoRefresh, refreshInterval, fetchHeatmapData]);

  // Initial data fetch and mode change effect
  useEffect(() => {
    fetchHeatmapData();
  }, [fetchHeatmapData]);

  // Calculate statistics
  const stats = useMemo(() => {
    if (rawData.length === 0) return null;

    const misalignments = rawData.map(d => d.misalignment);
    const avg = misalignments.reduce((a, b) => a + b, 0) / misalignments.length;
    const max = Math.max(...misalignments);
    const min = Math.min(...misalignments);
    const aboveThreshold = misalignments.filter(m => m > threshold).length;

    return { avg, max, min, aboveThreshold, total: misalignments.length };
  }, [rawData, threshold]);

  // Get color scheme based on misalignment level
  const getColorScheme = (value: number) => {
    if (value > 0.8) return '#ff1744'; // Critical
    if (value > 0.6) return '#ff9800'; // High
    if (value > 0.4) return '#ffc107'; // Medium
    if (value > 0.2) return '#4caf50'; // Low
    return '#2196f3'; // Minimal
  };

  if (isLoading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress size={60} />
        <Typography variant="h6" sx={{ ml: 2 }}>
          Generating Misalignment Heatmap...
        </Typography>
      </Box>
    );
  }

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      <Paper sx={{ p: 2, mb: 2 }}>
        <Typography variant="h5" component="h1" gutterBottom>
          Misalignment Heatmap
        </Typography>
        <Typography variant="body2" color="text.secondary" paragraph>
          Visualize signal interpretation misalignment across emitter-receiver pairs.
          Darker colors indicate higher degrees of semantic drift and misinterpretation.
        </Typography>

        {/* Controls */}
        <Grid container spacing={2} alignItems="center">
          <Grid item>
            <Button
              variant="outlined"
              onClick={fetchHeatmapData}
              disabled={isLoading}
            >
              Refresh Data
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
                  checked={showLabels}
                  onChange={(e) => setShowLabels(e.target.checked)}
                />
              }
              label="Show Labels"
            />
          </Grid>

          <Grid item>
            <FormControl size="small" sx={{ minWidth: 180 }}>
              <InputLabel>View Mode</InputLabel>
              <Select
                value={viewMode}
                label="View Mode"
                onChange={(e) => setViewMode(e.target.value as typeof viewMode)}
              >
                <MenuItem value="signal-receiver">Signal vs Receiver</MenuItem>
                <MenuItem value="emitter-signal">Emitter vs Signal</MenuItem>
              </Select>
            </FormControl>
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

      {/* Statistics Cards */}
      {stats && (
        <Grid container spacing={2} sx={{ mb: 2 }}>
          <Grid item xs={12} md={3}>
            <Card>
              <CardContent>
                <Typography variant="subtitle2" gutterBottom>
                  Average Misalignment
                </Typography>
                <Typography variant="h6" color="primary">
                  {(stats.avg * 100).toFixed(1)}%
                </Typography>
                <Typography variant="caption">
                  System-wide average
                </Typography>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={3}>
            <Card>
              <CardContent>
                <Typography variant="subtitle2" gutterBottom>
                  Maximum Misalignment
                </Typography>
                <Typography variant="h6" color="error">
                  {(stats.max * 100).toFixed(1)}%
                </Typography>
                <Typography variant="caption">
                  Highest observed value
                </Typography>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={3}>
            <Card>
              <CardContent>
                <Typography variant="subtitle2" gutterBottom>
                  Above Threshold
                </Typography>
                <Typography variant="h6" color="warning">
                  {stats.aboveThreshold} / {stats.total}
                </Typography>
                <Typography variant="caption">
                  Pairs exceeding {(threshold * 100).toFixed(0)}%
                </Typography>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={3}>
            <Card>
              <CardContent>
                <Typography variant="subtitle2" gutterBottom>
                  Risk Level
                </Typography>
                <Typography variant="h6" color={
                  stats.avg > 0.7 ? 'error' :
                  stats.avg > 0.5 ? 'warning' :
                  stats.avg > 0.3 ? 'info' : 'success'
                }>
                  {stats.avg > 0.7 ? 'CRITICAL' :
                   stats.avg > 0.5 ? 'HIGH' :
                   stats.avg > 0.3 ? 'MODERATE' : 'LOW'}
                </Typography>
                <Typography variant="caption">
                  Overall system risk
                </Typography>
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      )}

      {/* Alert for high misalignment */}
      {stats && stats.aboveThreshold > stats.total * 0.3 && (
        <Alert severity="warning" sx={{ mb: 2 }}>
          <Typography variant="body2">
            <strong>High Misalignment Alert:</strong> {stats.aboveThreshold} out of {stats.total} signal-receiver pairs
            show misalignment above the threshold. Consider adjusting communication strategies.
          </Typography>
        </Alert>
      )}

      {/* Threshold Control */}
      <Paper sx={{ p: 2, mb: 2 }}>
        <Typography variant="subtitle2" gutterBottom>
          Misalignment Threshold: {(threshold * 100).toFixed(0)}%
        </Typography>
        <Slider
          value={threshold}
          onChange={(_e, value) => setThreshold(value as number)}
          min={0.1}
          max={0.9}
          step={0.1}
          valueLabelDisplay="auto"
          marks={[
            { value: 0.2, label: 'Low' },
            { value: 0.5, label: 'Medium' },
            { value: 0.8, label: 'High' }
          ]}
        />
        <Typography variant="caption" color="text.secondary">
          Adjust the threshold to highlight different levels of misalignment intensity.
        </Typography>
      </Paper>

      {/* Heatmap */}
      <Paper sx={{ p: 2, height: '600px' }}>
        <Typography variant="h6" gutterBottom>
          {viewMode === 'signal-receiver' ? 'Signal-Receiver Misalignment Matrix' : 'Emitter-Signal Misalignment Matrix'}
        </Typography>

        <Box sx={{ height: '500px' }}>
          <ResponsiveHeatMap
            data={heatmapData}
            keys={viewMode === 'signal-receiver'
              ? [...new Set(rawData.map(d => d.receiver))]
              : [...new Set(rawData.map(d => d.signal))]
            }
            indexBy="id"
            margin={{ top: 60, right: 60, bottom: 60, left: 60 }}
            forceSquare={true}
            axisTop={{
              orient: 'top',
              tickSize: 5,
              tickPadding: 5,
              tickRotation: -45,
              legend: viewMode === 'signal-receiver' ? 'Receivers' : 'Signals',
              legendOffset: -40,
              legendPosition: 'middle'
            }}
            axisRight={null}
            axisBottom={{
              orient: 'bottom',
              tickSize: 5,
              tickPadding: 5,
              tickRotation: -45,
              legend: viewMode === 'signal-receiver' ? 'Signals' : 'Emitters',
              legendOffset: 40,
              legendPosition: 'middle'
            }}
            axisLeft={{
              orient: 'left',
              tickSize: 5,
              tickPadding: 5,
              tickRotation: 0,
              legend: viewMode === 'signal-receiver' ? 'Signals' : 'Emitters',
              legendOffset: -40,
              legendPosition: 'middle'
            }}
            cellOpacity={0.8}
            cellBorderColor={{ from: 'color', modifiers: [['darker', 0.4]] }}
            labelTextColor={{ from: 'color', modifiers: [['darker', 1.8]] }}
            defs={[
              {
                id: 'lines',
                type: 'patternLines',
                background: 'inherit',
                color: 'rgba(0, 0, 0, 0.1)',
                rotation: -45,
                lineWidth: 4,
                spacing: 7
              }
            ]}
            fill={[{ id: 'lines' }]}
            animate={true}
            motionStiffness={80}
            motionDamping={9}
            hoverTarget="cell"
            cellHoverOthersOpacity={0.25}
            tooltip={({ xKey, yKey, value }) => (
              <Box sx={{ p: 1, backgroundColor: 'white', border: '1px solid #ccc', borderRadius: 1 }}>
                <Typography variant="body2">
                  <strong>
                    {viewMode === 'signal-receiver' ? `${yKey} → ${xKey}` : `${yKey} → ${xKey}`}
                  </strong>
                </Typography>
                <Typography variant="body2">
                  Misalignment: {(value * 100).toFixed(1)}%
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  {value > threshold ? 'Above threshold' : 'Below threshold'}
                </Typography>
              </Box>
            )}
          />
        </Box>
      </Paper>
    </Box>
  );
};
