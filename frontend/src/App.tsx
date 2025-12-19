import React, { useState, useEffect, useCallback } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import { CssBaseline, Box, AppBar, Toolbar, Typography, Container, Grid, Paper, Tabs, Tab, CircularProgress } from '@mui/material';
import { SignalTopologyView } from './engine/SignalTopologyView';
import { InterpretationDriftView } from './engine/InterpretationDriftView';
import { MisalignmentHeatmap } from './engine/MisalignmentHeatmap';
import { MeaningCollapseTimeline } from './engine/MeaningCollapseTimeline';
import { SignalPathReplay } from './engine/SignalPathReplay';
import { EmitterPanel } from './panels/EmitterPanel';
import { ReceiverPanel } from './panels/ReceiverPanel';
import { SignalPanel } from './panels/SignalPanel';
import { ScenarioPanel } from './panels/ScenarioPanel';
import { SimulationPanel } from './panels/SimulationPanel';
import { AnalyticsPanel } from './panels/AnalyticsPanel';
import { useEmitters } from './hooks/useEmitters';
import { useReceivers } from './hooks/useReceivers';
import { useSignals } from './hooks/useSignals';
import { useSimulation } from './hooks/useSimulation';
import { useAnalytics } from './hooks/useAnalytics';
import { apiClient } from './services/apiClient';

// Ultra-high complexity SIGNALFRACTURE React application
// Implements complete frontend with real-time visualization and controls

const theme = createTheme({
  palette: {
    mode: 'dark',
    primary: {
      main: '#00ffff',
    },
    secondary: {
      main: '#ff4081',
    },
    background: {
      default: '#0a0a0a',
      paper: '#1a1a1a',
    },
  },
  typography: {
    fontFamily: '"Roboto Mono", "Courier New", monospace',
    h1: {
      fontSize: '2.5rem',
      fontWeight: 700,
    },
    h2: {
      fontSize: '2rem',
      fontWeight: 600,
    },
    h3: {
      fontSize: '1.5rem',
      fontWeight: 500,
    },
  },
  components: {
    MuiPaper: {
      styleOverrides: {
        root: {
          backgroundImage: 'none',
          border: '1px solid #333',
        },
      },
    },
    MuiButton: {
      styleOverrides: {
        root: {
          textTransform: 'none',
          borderRadius: 8,
        },
      },
    },
  },
});

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

function TabPanel(props: TabPanelProps) {
  const { children, value, index, ...other } = props;

  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`signalfracture-tabpanel-${index}`}
      aria-labelledby={`signalfracture-tab-${index}`}
      {...other}
    >
      {value === index && (
        <Box sx={{ p: 3 }}>
          {children}
        </Box>
      )}
    </div>
  );
}

function a11yProps(index: number) {
  return {
    id: `signalfracture-tab-${index}`,
    'aria-controls': `signalfracture-tabpanel-${index}`,
  };
}

const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [systemStatus, setSystemStatus] = useState<any>(null);

  // Custom hooks for data management
  const emitters = useEmitters();
  const receivers = useReceivers();
  const signals = useSignals();
  const simulation = useSimulation();
  const analytics = useAnalytics();

  // System health check
  const checkSystemHealth = useCallback(async () => {
    try {
      const response = await apiClient.get('/health');
      setSystemStatus(response.data);
    } catch (error) {
      console.error('Health check failed:', error);
      setSystemStatus({ status: 'error' });
    }
  }, []);

  // Initialize application
  useEffect(() => {
    const initializeApp = async () => {
      try {
        await checkSystemHealth();

        // Load initial data
        await Promise.all([
          emitters.loadEmitters(),
          receivers.loadReceivers(),
          signals.loadSignals(),
          simulation.loadScenarios(),
          analytics.loadAnalytics()
        ]);

        setIsLoading(false);
      } catch (error) {
        console.error('App initialization failed:', error);
        setIsLoading(false);
      }
    };

    initializeApp();

    // Set up periodic health checks
    const healthCheckInterval = setInterval(checkSystemHealth, 30000); // 30 seconds

    return () => clearInterval(healthCheckInterval);
  }, [checkSystemHealth, emitters, receivers, signals, simulation, analytics]);

  const handleTabChange = (event: React.SyntheticEvent, newValue: number) => {
    setActiveTab(newValue);
  };

  if (isLoading) {
    return (
      <ThemeProvider theme={theme}>
        <CssBaseline />
        <Box
          display="flex"
          justifyContent="center"
          alignItems="center"
          minHeight="100vh"
          flexDirection="column"
        >
          <CircularProgress size={60} sx={{ mb: 2 }} />
          <Typography variant="h6" color="primary">
            INITIALIZING SIGNALFRACTURE ENGINE
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
            Loading ultra-high complexity signal interpretation simulation...
          </Typography>
        </Box>
      </ThemeProvider>
    );
  }

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <Router>
        <Box sx={{ flexGrow: 1, minHeight: '100vh', backgroundColor: 'background.default' }}>
          {/* Application Header */}
          <AppBar position="static" sx={{ backgroundColor: 'background.paper', borderBottom: '1px solid #333' }}>
            <Toolbar>
              <Typography variant="h4" component="div" sx={{ flexGrow: 1, color: 'primary.main', fontWeight: 'bold' }}>
                SIGNALFRACTURE
              </Typography>
              <Typography variant="subtitle1" sx={{ color: 'text.secondary', mr: 2 }}>
                Signal Interpretation & Misalignment Engine
              </Typography>
              <Box sx={{ display: 'flex', alignItems: 'center' }}>
                <Box
                  sx={{
                    width: 12,
                    height: 12,
                    borderRadius: '50%',
                    backgroundColor: systemStatus?.status === 'healthy' ? 'success.main' : 'error.main',
                    mr: 1
                  }}
                />
                <Typography variant="body2" color="text.secondary">
                  {systemStatus?.status === 'healthy' ? 'ONLINE' : 'OFFLINE'}
                </Typography>
              </Box>
            </Toolbar>
          </AppBar>

          {/* Main Content */}
          <Container maxWidth={false} sx={{ mt: 2, mb: 2 }}>
            <Grid container spacing={2}>
              {/* Control Panels */}
              <Grid item xs={12} md={3}>
                <Paper sx={{ p: 2, height: 'fit-content' }}>
                  <Typography variant="h6" gutterBottom sx={{ color: 'primary.main' }}>
                    CONTROL PANELS
                  </Typography>
                  <Tabs
                    orientation="vertical"
                    variant="scrollable"
                    value={activeTab}
                    onChange={handleTabChange}
                    sx={{ borderRight: 1, borderColor: 'divider' }}
                  >
                    <Tab label="Topology" {...a11yProps(0)} />
                    <Tab label="Drift" {...a11yProps(1)} />
                    <Tab label="Heatmap" {...a11yProps(2)} />
                    <Tab label="Collapse" {...a11yProps(3)} />
                    <Tab label="Replay" {...a11yProps(4)} />
                    <Tab label="Entities" {...a11yProps(5)} />
                    <Tab label="Simulation" {...a11yProps(6)} />
                    <Tab label="Analytics" {...a11yProps(7)} />
                  </Tabs>
                </Paper>
              </Grid>

              {/* Main Visualization Area */}
              <Grid item xs={12} md={9}>
                <Paper sx={{ p: 2, minHeight: '600px' }}>
                  <TabPanel value={activeTab} index={0}>
                    <SignalTopologyView />
                  </TabPanel>
                  <TabPanel value={activeTab} index={1}>
                    <InterpretationDriftView />
                  </TabPanel>
                  <TabPanel value={activeTab} index={2}>
                    <MisalignmentHeatmap />
                  </TabPanel>
                  <TabPanel value={activeTab} index={3}>
                    <MeaningCollapseTimeline />
                  </TabPanel>
                  <TabPanel value={activeTab} index={4}>
                    <SignalPathReplay />
                  </TabPanel>
                  <TabPanel value={activeTab} index={5}>
                    <Grid container spacing={2}>
                      <Grid item xs={12} md={4}>
                        <EmitterPanel />
                      </Grid>
                      <Grid item xs={12} md={4}>
                        <ReceiverPanel />
                      </Grid>
                      <Grid item xs={12} md={4}>
                        <SignalPanel />
                      </Grid>
                    </Grid>
                  </TabPanel>
                  <TabPanel value={activeTab} index={6}>
                    <SimulationPanel />
                  </TabPanel>
                  <TabPanel value={activeTab} index={7}>
                    <AnalyticsPanel />
                  </TabPanel>
                </Paper>
              </Grid>
            </Grid>

            {/* Status Bar */}
            <Paper sx={{ mt: 2, p: 1, backgroundColor: 'background.paper' }}>
              <Grid container spacing={2} alignItems="center">
                <Grid item xs={12} sm={3}>
                  <Typography variant="body2" color="text.secondary">
                    Active Emitters: {emitters.emitters.length}
                  </Typography>
                </Grid>
                <Grid item xs={12} sm={3}>
                  <Typography variant="body2" color="text.secondary">
                    Active Receivers: {receivers.receivers.length}
                  </Typography>
                </Grid>
                <Grid item xs={12} sm={3}>
                  <Typography variant="body2" color="text.secondary">
                    Active Signals: {signals.signals.length}
                  </Typography>
                </Grid>
                <Grid item xs={12} sm={3}>
                  <Typography variant="body2" color="text.secondary">
                    Running Scenarios: {simulation.scenarios.filter(s => s.status === 'running').length}
                  </Typography>
                </Grid>
              </Grid>
            </Paper>
          </Container>
        </Box>
      </Router>
    </ThemeProvider>
  );
};

export default App;
