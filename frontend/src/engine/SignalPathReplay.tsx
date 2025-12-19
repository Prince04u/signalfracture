import React, { useState, useEffect, useCallback, useRef } from 'react';
import {
  Box, Paper, Typography, Grid, Card, CardContent, Button,
  Slider, FormControlLabel, Switch, CircularProgress, IconButton,
  LinearProgress, Chip, Alert
} from '@mui/material';
import {
  PlayArrow, Pause, Stop, SkipPrevious, SkipNext, Replay,
  FastForward, FastRewind, Timeline
} from '@mui/icons-material';
import { apiClient } from '../services/apiClient';

interface PathNode {
  id: string;
  type: 'emitter' | 'signal' | 'receiver';
  name: string;
  position: { x: number; y: number };
  timestamp: number;
  state: any;
}

interface SignalPath {
  signalId: string;
  signalName: string;
  nodes: PathNode[];
  totalSteps: number;
  currentStep: number;
  isPlaying: boolean;
  speed: number;
}

interface ReplayControls {
  isPlaying: boolean;
  currentStep: number;
  totalSteps: number;
  speed: number;
  selectedPath: string | null;
}

export const SignalPathReplay: React.FC = () => {
  const [signalPaths, setSignalPaths] = useState<SignalPath[]>([]);
  const [controls, setControls] = useState<ReplayControls>({
    isPlaying: false,
    currentStep: 0,
    totalSteps: 100,
    speed: 1,
    selectedPath: null
  });
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [autoReplay, setAutoReplay] = useState<boolean>(false);
  const animationRef = useRef<number>();
  const canvasRef = useRef<HTMLCanvasElement>(null);

  // Fetch signal path data
  const fetchSignalPaths = useCallback(async () => {
    try {
      setIsLoading(true);

      // Fetch entities for path generation
      const [emittersRes, receiversRes, signalsRes] = await Promise.all([
        apiClient.get('/emitters'),
        apiClient.get('/receivers'),
        apiClient.get('/signals')
      ]);

      const mockPaths: SignalPath[] = [];

      signalsRes.data.forEach((signal: any, signalIndex: number) => {
        const nodes: PathNode[] = [];
        const totalSteps = 100;

        // Add emitter node
        const emitter = emittersRes.data.find((e: any) => e.id === signal.emitter_id);
        if (emitter) {
          nodes.push({
            id: `emitter_${emitter.id}`,
            type: 'emitter',
            name: emitter.name,
            position: { x: 100, y: 200 },
            timestamp: 0,
            state: { expressiveness: emitter.expressiveness || 0.5 }
          });
        }

        // Add signal propagation nodes
        for (let step = 0; step < totalSteps; step++) {
          const progress = step / totalSteps;
          const distortion = Math.sin(progress * Math.PI * 2 + signalIndex) * 0.3;

          nodes.push({
            id: `signal_${signal.id}_step_${step}`,
            type: 'signal',
            name: signal.name,
            position: {
              x: 100 + (progress * 600) + (distortion * 50),
              y: 200 + (Math.sin(progress * Math.PI * 4) * 100)
            },
            timestamp: step * 100,
            state: {
              ambiguity: Math.max(0, (signal.ambiguity || 0.2) + distortion),
              compression: signal.compression || 0.1,
              intent: signal.intent || 0.8
            }
          });
        }

        // Add receiver nodes
        receiversRes.data.forEach((receiver: any, receiverIndex: number) => {
          nodes.push({
            id: `receiver_${receiver.id}`,
            type: 'receiver',
            name: receiver.name,
            position: { x: 700, y: 100 + receiverIndex * 150 },
            timestamp: totalSteps * 100,
            state: {
              openness: receiver.openness || 0.5,
              bias: receiver.bias_sensitivity || 0.3
            }
          });
        });

        mockPaths.push({
          signalId: signal.id.toString(),
          signalName: signal.name,
          nodes,
          totalSteps,
          currentStep: 0,
          isPlaying: false,
          speed: 1
        });
      });

      setSignalPaths(mockPaths);

      if (mockPaths.length > 0) {
        setControls(prev => ({
          ...prev,
          selectedPath: mockPaths[0].signalId,
          totalSteps: mockPaths[0].totalSteps
        }));
      }

    } catch (error) {
      console.error('Failed to fetch signal paths:', error);
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Animation loop
  const animate = useCallback(() => {
    if (controls.isPlaying && controls.selectedPath) {
      setControls(prev => {
        const nextStep = prev.currentStep + prev.speed;
        if (nextStep >= prev.totalSteps) {
          if (autoReplay) {
            return { ...prev, currentStep: 0 };
          } else {
            return { ...prev, isPlaying: false, currentStep: prev.totalSteps };
          }
        }
        return { ...prev, currentStep: nextStep };
      });
    }
    animationRef.current = requestAnimationFrame(animate);
  }, [controls.isPlaying, controls.selectedPath, controls.speed, autoReplay]);

  // Start/stop animation
  useEffect(() => {
    if (controls.isPlaying) {
      animationRef.current = requestAnimationFrame(animate);
    } else {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
    }

    return () => {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
    };
  }, [controls.isPlaying, animate]);

  // Draw canvas
  const drawCanvas = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas || !controls.selectedPath) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const selectedPath = signalPaths.find(p => p.signalId === controls.selectedPath);
    if (!selectedPath) return;

    // Clear canvas
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Draw background grid
    ctx.strokeStyle = '#f0f0f0';
    ctx.lineWidth = 1;
    for (let x = 0; x < canvas.width; x += 50) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, canvas.height);
      ctx.stroke();
    }
    for (let y = 0; y < canvas.height; y += 50) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(canvas.width, y);
      ctx.stroke();
    }

    // Get current nodes up to current step
    const currentNodes = selectedPath.nodes.filter(node =>
      node.timestamp <= controls.currentStep * 100
    );

    // Draw path lines
    if (currentNodes.length > 1) {
      ctx.strokeStyle = '#2196f3';
      ctx.lineWidth = 3;
      ctx.beginPath();

      const pathNodes = currentNodes.filter(n => n.type === 'signal');
      pathNodes.forEach((node, index) => {
        if (index === 0) {
          ctx.moveTo(node.position.x, node.position.y);
        } else {
          ctx.lineTo(node.position.x, node.position.y);
        }
      });

      // Draw to receivers
      const lastSignalNode = pathNodes[pathNodes.length - 1];
      if (lastSignalNode) {
        const receivers = currentNodes.filter(n => n.type === 'receiver');
        receivers.forEach(receiver => {
          ctx.moveTo(lastSignalNode.position.x, lastSignalNode.position.y);
          ctx.lineTo(receiver.position.x, receiver.position.y);
        });
      }

      ctx.stroke();
    }

    // Draw nodes
    currentNodes.forEach(node => {
      const isActive = node.timestamp === Math.floor(controls.currentStep * 100);

      // Draw node circle
      ctx.beginPath();
      ctx.arc(node.position.x, node.position.y, isActive ? 12 : 8, 0, 2 * Math.PI);

      switch (node.type) {
        case 'emitter':
          ctx.fillStyle = isActive ? '#ff6b6b' : '#ffb3b3';
          break;
        case 'signal':
          ctx.fillStyle = isActive ? '#ffe66d' : '#fff3b3';
          break;
        case 'receiver':
          ctx.fillStyle = isActive ? '#4ecdc4' : '#b3e5e1';
          break;
      }

      ctx.fill();
      ctx.strokeStyle = '#333';
      ctx.lineWidth = 2;
      ctx.stroke();

      // Draw label
      ctx.fillStyle = '#333';
      ctx.font = isActive ? 'bold 12px Arial' : '11px Arial';
      ctx.textAlign = 'center';
      ctx.fillText(node.name, node.position.x, node.position.y - 20);
    });

  }, [controls, signalPaths]);

  // Redraw when controls change
  useEffect(() => {
    drawCanvas();
  }, [drawCanvas]);

  // Initial data fetch
  useEffect(() => {
    fetchSignalPaths();
  }, [fetchSignalPaths]);

  // Control handlers
  const handlePlayPause = () => {
    setControls(prev => ({ ...prev, isPlaying: !prev.isPlaying }));
  };

  const handleStop = () => {
    setControls(prev => ({ ...prev, isPlaying: false, currentStep: 0 }));
  };

  const handleStep = (direction: 'forward' | 'backward') => {
    setControls(prev => ({
      ...prev,
      currentStep: Math.max(0, Math.min(
        prev.totalSteps,
        prev.currentStep + (direction === 'forward' ? 1 : -1)
      ))
    }));
  };

  const handleSpeedChange = (_event: Event, newValue: number | number[]) => {
    setControls(prev => ({ ...prev, speed: newValue as number }));
  };

  const handleStepChange = (_event: Event, newValue: number | number[]) => {
    setControls(prev => ({ ...prev, currentStep: newValue as number, isPlaying: false }));
  };

  const handlePathSelect = (pathId: string) => {
    const path = signalPaths.find(p => p.signalId === pathId);
    if (path) {
      setControls(prev => ({
        ...prev,
        selectedPath: pathId,
        currentStep: 0,
        totalSteps: path.totalSteps,
        isPlaying: false
      }));
    }
  };

  const selectedPath = signalPaths.find(p => p.signalId === controls.selectedPath);
  const progress = controls.totalSteps > 0 ? (controls.currentStep / controls.totalSteps) * 100 : 0;

  if (isLoading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress size={60} />
        <Typography variant="h6" sx={{ ml: 2 }}>
          Loading Signal Path Replay...
        </Typography>
      </Box>
    );
  }

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      <Paper sx={{ p: 2, mb: 2 }}>
        <Typography variant="h5" component="h1" gutterBottom>
          Signal Path Replay
        </Typography>
        <Typography variant="body2" color="text.secondary" paragraph>
          Interactive replay of signal propagation through the emitter-receiver network.
          Watch how signals transform and distort as they travel through the system.
        </Typography>

        {/* Path Selection */}
        <Box sx={{ mb: 2 }}>
          <Typography variant="subtitle2" gutterBottom>
            Select Signal Path
          </Typography>
          <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
            {signalPaths.map((path) => (
              <Chip
                key={path.signalId}
                label={path.signalName}
                variant={controls.selectedPath === path.signalId ? 'filled' : 'outlined'}
                color="primary"
                onClick={() => handlePathSelect(path.signalId)}
              />
            ))}
          </Box>
        </Box>

        {/* Controls */}
        <Grid container spacing={2} alignItems="center">
          <Grid item>
            <IconButton onClick={handleStop} size="large">
              <Stop />
            </IconButton>
            <IconButton onClick={() => handleStep('backward')} size="large">
              <SkipPrevious />
            </IconButton>
            <IconButton onClick={handlePlayPause} size="large" color="primary">
              {controls.isPlaying ? <Pause /> : <PlayArrow />}
            </IconButton>
            <IconButton onClick={() => handleStep('forward')} size="large">
              <SkipNext />
            </IconButton>
            <IconButton onClick={() => setControls(prev => ({ ...prev, currentStep: 0 }))} size="large">
              <Replay />
            </IconButton>
          </Grid>

          <Grid item>
            <FormControlLabel
              control={
                <Switch
                  checked={autoReplay}
                  onChange={(e) => setAutoReplay(e.target.checked)}
                />
              }
              label="Auto-replay"
            />
          </Grid>

          <Grid item xs={12} sm={4}>
            <Typography variant="caption" display="block" gutterBottom>
              Playback Speed: {controls.speed}x
            </Typography>
            <Slider
              value={controls.speed}
              onChange={handleSpeedChange}
              min={0.1}
              max={3}
              step={0.1}
              valueLabelDisplay="auto"
            />
          </Grid>
        </Grid>
      </Paper>

      {/* Progress and Info */}
      <Grid container spacing={2} sx={{ mb: 2 }}>
        <Grid item xs={12} md={8}>
          <Card>
            <CardContent>
              <Typography variant="subtitle2" gutterBottom>
                Simulation Progress
              </Typography>
              <LinearProgress
                variant="determinate"
                value={progress}
                sx={{ height: 8, borderRadius: 4 }}
              />
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mt: 1 }}>
                <Typography variant="caption">
                  Step {Math.floor(controls.currentStep)} / {controls.totalSteps}
                </Typography>
                <Typography variant="caption">
                  {progress.toFixed(1)}% Complete
                </Typography>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={4}>
          <Card>
            <CardContent>
              <Typography variant="subtitle2" gutterBottom>
                Current Signal
              </Typography>
              <Typography variant="h6" color="primary">
                {selectedPath?.signalName || 'None Selected'}
              </Typography>
              <Typography variant="caption">
                {selectedPath ? `${selectedPath.nodes.length} nodes in path` : 'Select a signal to begin'}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Step Control */}
      <Paper sx={{ p: 2, mb: 2 }}>
        <Typography variant="subtitle2" gutterBottom>
          Step Control
        </Typography>
        <Slider
          value={controls.currentStep}
          onChange={handleStepChange}
          min={0}
          max={controls.totalSteps}
          step={1}
          valueLabelDisplay="auto"
          valueLabelFormat={(value) => `Step ${Math.floor(value)}`}
        />
      </Paper>

      {/* Canvas */}
      <Paper sx={{ p: 2, flex: 1, display: 'flex', justifyContent: 'center' }}>
        <Box sx={{ position: 'relative' }}>
          <canvas
            ref={canvasRef}
            width={800}
            height={400}
            style={{
              border: '1px solid #ccc',
              borderRadius: '4px',
              backgroundColor: '#fafafa'
            }}
          />

          {controls.isPlaying && (
            <Box
              sx={{
                position: 'absolute',
                top: 10,
                right: 10,
                backgroundColor: 'rgba(0, 0, 0, 0.7)',
                color: 'white',
                px: 2,
                py: 1,
                borderRadius: 1,
                fontSize: '0.875rem'
              }}
            >
              <Timeline sx={{ mr: 1, fontSize: '1rem' }} />
              Playing at {controls.speed}x speed
            </Box>
          )}
        </Box>
      </Paper>

      {/* Status Alert */}
      {controls.currentStep >= controls.totalSteps && !autoReplay && (
        <Alert severity="info" sx={{ mt: 2 }}>
          <Typography variant="body2">
            Replay complete. {autoReplay ? 'Auto-replay is enabled.' : 'Click replay to start over or select auto-replay.'}
          </Typography>
        </Alert>
      )}
    </Box>
  );
};
