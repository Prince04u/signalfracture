import express from 'express';
import cors from 'cors';
import helmet from 'helmet';
import morgan from 'morgan';
import compression from 'compression';
import { register, collectDefaultMetrics } from 'prom-client';
import winston from 'winston';
import { SFLCompiler } from './compiler';

// Configure logging
const logger = winston.createLogger({
  level: 'info',
  format: winston.format.combine(
    winston.format.timestamp(),
    winston.format.errors({ stack: true }),
    winston.format.json()
  ),
  transports: [
    new winston.transports.Console({
      format: winston.format.simple()
    }),
    new winston.transports.File({ filename: 'dsl-compiler.log' })
  ]
});

// Initialize Express app
const app = express();
const PORT = process.env.PORT || 3001;

// Middleware
app.use(helmet());
app.use(cors());
app.use(compression());
app.use(morgan('combined'));
app.use(express.json({ limit: '10mb' }));
app.use(express.urlencoded({ extended: true }));

// Prometheus metrics
collectDefaultMetrics();

// Initialize SFL Compiler
const compiler = new SFLCompiler();

// Routes
app.get('/health', (req, res) => {
  res.json({
    status: 'healthy',
    timestamp: new Date().toISOString(),
    service: 'signalfracture-dsl-compiler'
  });
});

app.get('/metrics', async (req, res) => {
  try {
    res.set('Content-Type', register.contentType);
    res.end(await register.metrics());
  } catch (ex) {
    res.status(500).end(ex);
  }
});

app.post('/compile', async (req, res) => {
  try {
    const { script, options = {} } = req.body;

    if (!script) {
      return res.status(400).json({
        error: 'Missing script parameter',
        message: 'SFL script is required for compilation'
      });
    }

    logger.info('Compiling SFL script', { scriptLength: script.length });

    const result = await compiler.compile(script, options);

    logger.info('SFL compilation successful', {
      hasErrors: result.errors.length > 0,
      entitiesCreated: result.entities ? Object.keys(result.entities).length : 0
    });

    res.json({
      success: result.errors.length === 0,
      result,
      timestamp: new Date().toISOString()
    });

  } catch (error) {
    logger.error('SFL compilation failed', { error: error.message });
    res.status(500).json({
      error: 'Compilation failed',
      message: error.message,
      timestamp: new Date().toISOString()
    });
  }
});

app.post('/validate', async (req, res) => {
  try {
    const { script } = req.body;

    if (!script) {
      return res.status(400).json({
        error: 'Missing script parameter',
        message: 'SFL script is required for validation'
      });
    }

    logger.info('Validating SFL script', { scriptLength: script.length });

    const result = await compiler.validate(script);

    res.json({
      valid: result.valid,
      errors: result.errors,
      warnings: result.warnings,
      timestamp: new Date().toISOString()
    });

  } catch (error) {
    logger.error('SFL validation failed', { error: error.message });
    res.status(500).json({
      error: 'Validation failed',
      message: error.message,
      timestamp: new Date().toISOString()
    });
  }
});

app.get('/grammar', (req, res) => {
  res.json({
    grammar: compiler.getGrammar(),
    version: '1.0.0',
    timestamp: new Date().toISOString()
  });
});

// Error handling middleware
app.use((err: Error, req: express.Request, res: express.Response, next: express.NextFunction) => {
  logger.error('Unhandled error', { error: err.message, stack: err.stack });
  res.status(500).json({
    error: 'Internal server error',
    message: err.message,
    timestamp: new Date().toISOString()
  });
});

// 404 handler
app.use((req, res) => {
  res.status(404).json({
    error: 'Not found',
    message: `Route ${req.method} ${req.path} not found`,
    timestamp: new Date().toISOString()
  });
});

// Start server
app.listen(PORT, () => {
  logger.info(`SIGNALFRACTURE DSL Compiler Service listening on port ${PORT}`);
  console.log(`🚀 SIGNALFRACTURE DSL Compiler Service running on port ${PORT}`);
});

// Graceful shutdown
process.on('SIGTERM', () => {
  logger.info('SIGTERM received, shutting down gracefully');
  process.exit(0);
});

process.on('SIGINT', () => {
  logger.info('SIGINT received, shutting down gracefully');
  process.exit(0);
});
