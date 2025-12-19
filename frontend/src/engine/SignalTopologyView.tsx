import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Box, Paper, Typography, Grid, Card, CardContent, Button, Slider, FormControlLabel, Switch, CircularProgress } from '@mui/material';
import { ForceGraph2D } from 'react-force-graph';
import { apiClient } from '../services/apiClient';

interface Node {
  id: string;
  name: string;
  type: 'emitter' | 'receiver' | 'signal';
  val: number;
  color: string;
}

interface Link {
  source: string;
  target: string;
  value: number;
  color: string;
}

interface TopologyData {
  nodes: Node[];
  links: Link[];
}

export const SignalTopologyView: React.FC = () => {
  const [topologyData, setTopologyData] = useState<TopologyData>({ nodes: [], links: [] });
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [autoRefresh, setAutoRefresh] = useState<boolean>(true);
  const [refreshInterval, setRefreshInterval] = useState<number>(2000);
  const [showLabels, setShowLabels] = useState<boolean>(true);
  const [selectedNode, setSelectedNode] = useState<Node | null>(null);
  const fgRef = useRef<any>();

  // Fetch topology data
  const fetchTopologyData = useCallback(async () => {
    try {
      setIsLoading(true);

      // Fetch entities from API
      const [emittersRes, receiversRes, signalsRes] = await Promise.all([
        apiClient.get('/emitters'),
        apiClient.get('/receivers'),
        apiClient.get('/signals')
      ]);

      // Transform data for force graph
      const nodes: Node[] = [];
      const links: Link[] = [];

      // Add emitters
      emittersRes.data.forEach((emitter: any) => {
        nodes.push({
          id: `emitter_${emitter.id}`,
          name: emitter.name,
          type: 'emitter',
          val: 8,
          color: '#ff6b6b'
        });
      });

      // Add receivers
      receiversRes.data.forEach((receiver: any) => {
        nodes.push({
          id: `receiver_${receiver.id}`,
          name: receiver.name,
          type: 'receiver',
          val: 6,
          color: '#4ecdc4'
        });
      });

      // Add signals and connections
      signalsRes.data.forEach((signal: any) => {
        nodes.push({
          id: `signal_${signal.id}`,
          name: signal.name,
          type: 'signal',
          val: 4,
          color: '#ffe66d'
        });

        // Connect signal to its emitter
        links.push({
          source: `emitter_${signal.emitter_id}`,
          target: `signal_${signal.id}`,
          value: 1,
          color: '#ff6b6b'
        });

        // Connect signal to all receivers (broadcast model)
        receiversRes.data.forEach((receiver: any) => {
          links.push({
            source: `signal_${signal.id}`,
            target: `receiver_${receiver.id}`,
            value: 0.5,
            color: '#ffe66d'
          });
        });
      });

      setTopologyData({ nodes, links });

    } catch (error) {
      console.error('Failed to fetch topology data:', error);
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Auto-refresh effect
  useEffect(() => {
    if (autoRefresh) {
      const interval = setInterval(fetchTopologyData, refreshInterval);
      return () => clearInterval(interval);
    }
  }, [autoRefresh, refreshInterval, fetchTopologyData]);

  // Initial data fetch
  useEffect(() => {
    fetchTopologyData();
  }, [fetchTopologyData]);

  // Node click handler
  const handleNodeClick = useCallback((node: any) => {
    setSelectedNode(node);
    // Center camera on clicked node
    if (fgRef.current) {
      fgRef.current.centerAt(node.x, node.y, 1000);
      fgRef.current.zoom(2, 2000);
    }
  }, []);

  // Node hover handler
  const handleNodeHover = useCallback((node: any) => {
    if (node) {
      document.body.style.cursor = 'pointer';
    } else {
      document.body.style.cursor = 'default';
    }
  }, []);

  // Node color function
  const getNodeColor = useCallback((node: any) => {
    return node.color;
  }, []);

  // Link color function
  const getLinkColor = useCallback((link: any) => {
    return link.color;
  }, []);

  // Node label function
  const getNodeLabel = useCallback((node: any) => {
    return showLabels ? `${node.type}: ${node.name}` : '';
  }, [showLabels]);

  if (isLoading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress size={60} />
        <Typography variant="h6" sx={{ ml: 2 }}>
          Loading Signal Topology...
        </Typography>
      </Box>
    );
  }

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      <Paper sx={{ p: 2, mb: 2 }}>
        <Typography variant="h5" component="h1" gutterBottom>
          Signal Topology Network
        </Typography>
        <Typography variant="body2" color="text.secondary" paragraph>
          Interactive visualization of signal flow through the emitter-receiver network.
          Nodes represent entities, edges show signal propagation paths.
        </Typography>

        {/* Controls */}
        <Grid container spacing={2} alignItems="center">
          <Grid item>
            <Button
              variant="outlined"
              onClick={fetchTopologyData}
              disabled={isLoading}
            >
              Refresh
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

          {autoRefresh && (
            <Grid item xs={12} sm={3}>
              <Typography variant="caption" display="block" gutterBottom>
                Refresh Interval: {refreshInterval}ms
              </Typography>
              <Slider
                value={refreshInterval}
                onChange={(_e, value) => setRefreshInterval(value as number)}
                min={500}
                max={10000}
                step={500}
                valueLabelDisplay="auto"
              />
            </Grid>
          )}
        </Grid>
      </Paper>

      {/* Main content */}
      <Grid container spacing={2} sx={{ flex: 1 }}>
        {/* Force graph visualization */}
        <Grid item xs={12} lg={selectedNode ? 8 : 12}>
          <Paper sx={{ height: '600px', p: 1 }}>
            <ForceGraph2D
              ref={fgRef}
              graphData={topologyData}
              nodeLabel={getNodeLabel}
              nodeColor={getNodeColor}
              linkColor={getLinkColor}
              onNodeClick={handleNodeClick}
              onNodeHover={handleNodeHover}
              nodeRelSize={6}
              linkDirectionalArrowLength={3}
              linkDirectionalArrowRelPos={1}
              cooldownTicks={100}
              d3AlphaDecay={0.02}
              d3VelocityDecay={0.3}
              width={selectedNode ? 600 : undefined}
              height={600}
            />
          </Paper>
        </Grid>

        {/* Node details panel */}
        {selectedNode && (
          <Grid item xs={12} lg={4}>
            <Paper sx={{ p: 2, height: '600px', overflow: 'auto' }}>
              <Typography variant="h6" gutterBottom>
                Node Details
              </Typography>

              <Card sx={{ mb: 2 }}>
                <CardContent>
                  <Typography variant="subtitle1" color="primary">
                    {selectedNode.type.toUpperCase()}
                  </Typography>
                  <Typography variant="h6">
                    {selectedNode.name}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    ID: {selectedNode.id}
                  </Typography>
                </CardContent>
              </Card>

              {/* Node statistics */}
              <Typography variant="subtitle2" gutterBottom>
                Network Statistics
              </Typography>

              <Box sx={{ mb: 2 }}>
                <Typography variant="body2">
                  Total Nodes: {topologyData.nodes.length}
                </Typography>
                <Typography variant="body2">
                  Total Connections: {topologyData.links.length}
                </Typography>
                <Typography variant="body2">
                  Emitters: {topologyData.nodes.filter(n => n.type === 'emitter').length}
                </Typography>
                <Typography variant="body2">
                  Receivers: {topologyData.nodes.filter(n => n.type === 'receiver').length}
                </Typography>
                <Typography variant="body2">
                  Signals: {topologyData.nodes.filter(n => n.type === 'signal').length}
                </Typography>
              </Box>

              {/* Legend */}
              <Typography variant="subtitle2" gutterBottom>
                Legend
              </Typography>

              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  <Box sx={{ width: 16, height: 16, backgroundColor: '#ff6b6b', borderRadius: '50%' }} />
                  <Typography variant="body2">Emitter</Typography>
                </Box>

                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  <Box sx={{ width: 16, height: 16, backgroundColor: '#ffe66d', borderRadius: '50%' }} />
                  <Typography variant="body2">Signal</Typography>
                </Box>

                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  <Box sx={{ width: 16, height: 16, backgroundColor: '#4ecdc4', borderRadius: '50%' }} />
                  <Typography variant="body2">Receiver</Typography>
                </Box>
              </Box>
            </Paper>
          </Grid>
        )}
      </Grid>
    </Box>
  );
};