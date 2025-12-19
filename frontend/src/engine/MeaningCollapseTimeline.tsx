import React, { useState, useEffect, useCallback } from 'react';
import {
  Box, Paper, Typography, Grid, Card, CardContent, Button,
  Slider, FormControlLabel, Switch, CircularProgress, Chip,
  Timeline, TimelineItem, TimelineSeparator, TimelineConnector,
  TimelineContent, TimelineDot, TimelineOppositeContent
} from '@mui/material';
import {
  Warning, Error, Info, BrokenImage, Timeline as TimelineIcon
} from '@mui/icons-material';
import { apiClient } from '../services/apiClient';

interface CollapseEvent {
  id: string;
  timestamp: string;
  step: number;
  severity: 'minor' | 'moderate' | 'major' | 'catastrophic';
  type: 'semantic_drift' | 'meaning_erosion' | 'interpretation_failure' | 'complete_collapse';
  signal: string;
  receiver: string;
  description: string;
  impact: number;
  recovery_time?: number;
}

interface TimelineStats {
  totalEvents: number;
  catastrophicEvents: number;
  averageRecovery: number;
  currentRisk: number;
}

export const MeaningCollapseTimeline: React.FC = () => {
  const [timelineEvents, setTimelineEvents] = useState<CollapseEvent[]>([]);
  const [stats, setStats] = useState<TimelineStats | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [autoRefresh, setAutoRefresh] = useState<boolean>(true);
  const [refreshInterval, setRefreshInterval] = useState<number>(5000);
  const [severityFilter, setSeverityFilter] = useState<string>('all');
  const [showRecovery, setShowRecovery] = useState<boolean>(true);

  // Fetch timeline data
  const fetchTimelineData = useCallback(async () => {
    try {
      setIsLoading(true);

      // Simulate fetching collapse events
      // In a real implementation, this would come from the backend
      const mockEvents: CollapseEvent[] = [];
      const baseTime = Date.now() - (50 * 10000); // 50 events, ~10 seconds apart

      const signalNames = ['Signal_Alpha', 'Signal_Beta', 'Signal_Gamma', 'Signal_Delta'];
      const receiverNames = ['Receiver_1', 'Receiver_2', 'Receiver_3', 'Receiver_4'];

      for (let i = 0; i < 50; i++) {
        const severity = Math.random() > 0.8 ? 'catastrophic' :
                        Math.random() > 0.6 ? 'major' :
                        Math.random() > 0.4 ? 'moderate' : 'minor';

        const types: CollapseEvent['type'][] = [
          'semantic_drift', 'meaning_erosion', 'interpretation_failure', 'complete_collapse'
        ];

        const type = types[Math.floor(Math.random() * types.length)];
        const impact = severity === 'catastrophic' ? 1.0 :
                      severity === 'major' ? 0.7 + Math.random() * 0.3 :
                      severity === 'moderate' ? 0.4 + Math.random() * 0.3 :
                      0.1 + Math.random() * 0.3;

        const recovery = impact > 0.8 ? Math.floor(Math.random() * 20) + 5 :
                        impact > 0.6 ? Math.floor(Math.random() * 15) + 3 :
                        Math.floor(Math.random() * 10) + 1;

        mockEvents.push({
          id: `collapse_${i}`,
          timestamp: new Date(baseTime + i * 10000).toISOString(),
          step: i * 5,
          severity,
          type,
          signal: signalNames[Math.floor(Math.random() * signalNames.length)],
          receiver: receiverNames[Math.floor(Math.random() * receiverNames.length)],
          description: generateEventDescription(type, severity, impact),
          impact,
          recovery_time: recovery
        });
      }

      // Sort by timestamp (most recent first)
      mockEvents.sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime());

      setTimelineEvents(mockEvents);
      setStats(calculateTimelineStats(mockEvents));

    } catch (error) {
      console.error('Failed to fetch timeline data:', error);
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Generate descriptive text for events
  const generateEventDescription = (type: string, severity: string, impact: number): string => {
    const baseDescriptions = {
      semantic_drift: 'Gradual loss of original meaning through accumulated misinterpretations',
      meaning_erosion: 'Progressive degradation of semantic content over multiple interpretations',
      interpretation_failure: 'Complete breakdown in signal comprehension by receiver',
      complete_collapse: 'Total loss of meaningful communication between emitter and receiver'
    };

    const severityText = severity === 'catastrophic' ? 'catastrophic' :
                        severity === 'major' ? 'severe' : 'significant';

    return `${severityText} ${baseDescriptions[type as keyof typeof baseDescriptions]} (${(impact * 100).toFixed(0)}% impact)`;
  };

  // Calculate timeline statistics
  const calculateTimelineStats = (events: CollapseEvent[]): TimelineStats => {
    const totalEvents = events.length;
    const catastrophicEvents = events.filter(e => e.severity === 'catastrophic').length;
    const recoveries = events.filter(e => e.recovery_time).map(e => e.recovery_time!);
    const averageRecovery = recoveries.length > 0 ?
      recoveries.reduce((a, b) => a + b, 0) / recoveries.length : 0;

    // Calculate current risk based on recent events
    const recentEvents = events.slice(0, 10);
    const recentImpacts = recentEvents.map(e => e.impact);
    const currentRisk = recentImpacts.length > 0 ?
      recentImpacts.reduce((a, b) => a + b, 0) / recentImpacts.length : 0;

    return {
      totalEvents,
      catastrophicEvents,
      averageRecovery,
      currentRisk
    };
  };

  // Filter events based on severity
  const filteredEvents = timelineEvents.filter(event => {
    if (severityFilter === 'all') return true;
    return event.severity === severityFilter;
  });

  // Auto-refresh effect
  useEffect(() => {
    if (autoRefresh) {
      const interval = setInterval(fetchTimelineData, refreshInterval);
      return () => clearInterval(interval);
    }
  }, [autoRefresh, refreshInterval, fetchTimelineData]);

  // Initial data fetch
  useEffect(() => {
    fetchTimelineData();
  }, [fetchTimelineData]);

  // Get severity color and icon
  const getSeverityProps = (severity: string) => {
    switch (severity) {
      case 'catastrophic':
        return { color: 'error', icon: <Error />, bgColor: '#ffebee' };
      case 'major':
        return { color: 'warning', icon: <Warning />, bgColor: '#fff3e0' };
      case 'moderate':
        return { color: 'info', icon: <Info />, bgColor: '#e3f2fd' };
      default:
        return { color: 'default', icon: <BrokenImage />, bgColor: '#f5f5f5' };
    }
  };

  // Get event type color
  const getTypeColor = (type: string) => {
    switch (type) {
      case 'complete_collapse': return 'error';
      case 'interpretation_failure': return 'warning';
      case 'meaning_erosion': return 'info';
      default: return 'default';
    }
  };

  if (isLoading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress size={60} />
        <Typography variant="h6" sx={{ ml: 2 }}>
          Loading Meaning Collapse Timeline...
        </Typography>
      </Box>
    );
  }

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      <Paper sx={{ p: 2, mb: 2 }}>
        <Typography variant="h5" component="h1" gutterBottom>
          Meaning Collapse Timeline
        </Typography>
        <Typography variant="body2" color="text.secondary" paragraph>
          Track the progression of meaning collapse events across the simulation.
          Each event represents a significant breakdown in signal interpretation.
        </Typography>

        {/* Controls */}
        <Grid container spacing={2} alignItems="center">
          <Grid item>
            <Button
              variant="outlined"
              onClick={fetchTimelineData}
              disabled={isLoading}
            >
              Refresh Timeline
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
                  checked={showRecovery}
                  onChange={(e) => setShowRecovery(e.target.checked)}
                />
              }
              label="Show Recovery Times"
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
                min={2000}
                max={15000}
                step={1000}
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
                  Total Events
                </Typography>
                <Typography variant="h6" color="primary">
                  {stats.totalEvents}
                </Typography>
                <Typography variant="caption">
                  Collapse events recorded
                </Typography>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={3}>
            <Card>
              <CardContent>
                <Typography variant="subtitle2" gutterBottom>
                  Catastrophic Events
                </Typography>
                <Typography variant="h6" color="error">
                  {stats.catastrophicEvents}
                </Typography>
                <Typography variant="caption">
                  Most severe incidents
                </Typography>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={3}>
            <Card>
              <CardContent>
                <Typography variant="subtitle2" gutterBottom>
                  Average Recovery
                </Typography>
                <Typography variant="h6" color="warning">
                  {stats.averageRecovery.toFixed(1)} steps
                </Typography>
                <Typography variant="caption">
                  Time to restore meaning
                </Typography>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={3}>
            <Card>
              <CardContent>
                <Typography variant="subtitle2" gutterBottom>
                  Current Risk Level
                </Typography>
                <Typography variant="h6" color={
                  stats.currentRisk > 0.7 ? 'error' :
                  stats.currentRisk > 0.5 ? 'warning' :
                  stats.currentRisk > 0.3 ? 'info' : 'success'
                }>
                  {(stats.currentRisk * 100).toFixed(0)}%
                </Typography>
                <Typography variant="caption">
                  Based on recent events
                </Typography>
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      )}

      {/* Severity Filter */}
      <Paper sx={{ p: 2, mb: 2 }}>
        <Typography variant="subtitle2" gutterBottom>
          Filter by Severity
        </Typography>
        <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
          {['all', 'minor', 'moderate', 'major', 'catastrophic'].map((severity) => (
            <Chip
              key={severity}
              label={severity === 'all' ? 'All Events' : severity.charAt(0).toUpperCase() + severity.slice(1)}
              variant={severityFilter === severity ? 'filled' : 'outlined'}
              color={severity === 'all' ? 'default' : getSeverityProps(severity).color as any}
              onClick={() => setSeverityFilter(severity)}
              sx={{ textTransform: 'capitalize' }}
            />
          ))}
        </Box>
      </Paper>

      {/* Timeline */}
      <Paper sx={{ p: 2, flex: 1, overflow: 'auto' }}>
        <Typography variant="h6" gutterBottom sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <TimelineIcon />
          Event Timeline ({filteredEvents.length} events)
        </Typography>

        <Timeline position="alternate" sx={{ p: 0 }}>
          {filteredEvents.slice(0, 50).map((event, index) => {
            const severityProps = getSeverityProps(event.severity);

            return (
              <TimelineItem key={event.id}>
                <TimelineOppositeContent
                  sx={{ m: 'auto 0' }}
                  align="right"
                  variant="body2"
                  color="text.secondary"
                >
                  <Typography variant="caption" display="block">
                    Step {event.step}
                  </Typography>
                  <Typography variant="caption">
                    {new Date(event.timestamp).toLocaleTimeString()}
                  </Typography>
                </TimelineOppositeContent>

                <TimelineSeparator>
                  <TimelineDot color={severityProps.color as any}>
                    {severityProps.icon}
                  </TimelineDot>
                  {index < filteredEvents.length - 1 && <TimelineConnector />}
                </TimelineSeparator>

                <TimelineContent sx={{ py: '12px', px: 2 }}>
                  <Paper
                    elevation={2}
                    sx={{
                      p: 2,
                      backgroundColor: severityProps.bgColor,
                      borderLeft: `4px solid ${severityProps.color === 'error' ? '#f44336' :
                                                severityProps.color === 'warning' ? '#ff9800' :
                                                severityProps.color === 'info' ? '#2196f3' : '#9e9e9e'}`
                    }}
                  >
                    <Box sx={{ mb: 1 }}>
                      <Typography variant="subtitle2" color="primary">
                        {event.signal} → {event.receiver}
                      </Typography>

                      <Box sx={{ display: 'flex', gap: 1, mt: 0.5 }}>
                        <Chip
                          size="small"
                          label={event.severity.toUpperCase()}
                          color={severityProps.color as any}
                        />
                        <Chip
                          size="small"
                          label={event.type.replace('_', ' ').toUpperCase()}
                          color={getTypeColor(event.type) as any}
                          variant="outlined"
                        />
                      </Box>
                    </Box>

                    <Typography variant="body2" paragraph>
                      {event.description}
                    </Typography>

                    <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <Typography variant="caption" color="text.secondary">
                        Impact: {(event.impact * 100).toFixed(0)}%
                      </Typography>

                      {showRecovery && event.recovery_time && (
                        <Typography variant="caption" color="text.secondary">
                          Recovery: {event.recovery_time} steps
                        </Typography>
                      )}
                    </Box>
                  </Paper>
                </TimelineContent>
              </TimelineItem>
            );
          })}
        </Timeline>

        {filteredEvents.length === 0 && (
          <Box sx={{ textAlign: 'center', py: 4 }}>
            <Typography variant="body1" color="text.secondary">
              No events match the current filter criteria.
            </Typography>
          </Box>
        )}
      </Paper>
    </Box>
  );
};
