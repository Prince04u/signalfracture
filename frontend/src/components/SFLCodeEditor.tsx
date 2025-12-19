import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Box, Paper, Typography, Button, Grid, Chip, Alert, CircularProgress } from '@mui/material';
import { PlayArrow, Stop, CheckCircle, Error, Warning, Code, Save } from '@mui/icons-material';
import Editor from '@monaco-editor/react';
import * as monaco from 'monaco-editor';
import { apiClient } from '../services/apiClient';

interface ValidationIssue {
  severity: 'error' | 'warning' | 'info' | 'suggestion';
  category: string;
  message: string;
  line?: number;
  column?: number;
  node_type?: string;
  suggestion?: string;
  rule_id?: string;
}

interface ValidationResult {
  is_valid: boolean;
  issues: ValidationIssue[];
  summary: {
    total_issues: number;
    errors: number;
    warnings: number;
    suggestions: number;
  };
}

interface CompilationResult {
  success: boolean;
  target: string;
  scenario_id?: number;
  message?: string;
  errors?: string[];
}

const SFLCodeEditor: React.FC = () => {
  const [code, setCode] = useState<string>(getDefaultSFLCode());
  const [isValidating, setIsValidating] = useState<boolean>(false);
  const [isCompiling, setIsCompiling] = useState<boolean>(false);
  const [validationResult, setValidationResult] = useState<ValidationResult | null>(null);
  const [compilationResult, setCompilationResult] = useState<CompilationResult | null>(null);
  const [isRunning, setIsRunning] = useState<boolean>(false);
  const [simulationId, setSimulationId] = useState<number | null>(null);
  const editorRef = useRef<monaco.editor.IStandaloneCodeEditor | null>(null);

  // Monaco Editor setup
  const handleEditorDidMount = useCallback((editor: monaco.editor.IStandaloneCodeEditor) => {
    editorRef.current = editor;

    // Configure Monaco for SFL language
    monaco.languages.register({ id: 'sfl' });

    monaco.languages.setMonarchTokensProvider('sfl', {
      tokenizer: {
        root: [
          // Keywords
          [/\b(EMITTER|RECEIVER|SIGNAL|SCENARIO|AS|RUN|EXPORT|STEPS|FEEDBACK_LOOPS|METRICS|SNAPSHOTS)\b/, 'keyword'],

          // Strings
          [/"([^"\\]|\\.)*$/, 'string.invalid'], // non-terminated string
          [/"/, { token: 'string.quote', bracket: '@open', next: '@string' }],

          // Numbers
          [/\d+\.\d+/, 'number.float'],
          [/\d+/, 'number'],

          // Booleans
          [/\b(true|false)\b/, 'keyword'],

          // Identifiers
          [/[a-zA-Z_][a-zA-Z0-9_]*/, 'identifier'],

          // Operators and punctuation
          [/=|\{|\}|\[|\]|,|;|\.|:/, 'delimiter'],

          // Comments
          [/#.*$/, 'comment'],
        ],
        string: [
          [/[^\\"]+/, 'string'],
          [/\\./, 'string.escape'],
          [/"/, { token: 'string.quote', bracket: '@close', next: '@pop' }]
        ]
      }
    });

    monaco.languages.setLanguageConfiguration('sfl', {
      comments: {
        lineComment: '#'
      },
      brackets: [
        ['{', '}'],
        ['[', ']'],
        ['(', ')']
      ],
      autoClosingPairs: [
        { open: '{', close: '}' },
        { open: '[', close: ']' },
        { open: '(', close: ')' },
        { open: '"', close: '"' }
      ]
    });

    // Set theme
    monaco.editor.defineTheme('sflTheme', {
      base: 'vs-dark',
      inherit: true,
      rules: [
        { token: 'keyword', foreground: '569CD6', fontStyle: 'bold' },
        { token: 'string', foreground: 'CE9178' },
        { token: 'number', foreground: 'B5CEA8' },
        { token: 'comment', foreground: '6A9955', fontStyle: 'italic' },
        { token: 'identifier', foreground: '9CDCFE' },
        { token: 'delimiter', foreground: 'D4D4D4' }
      ],
      colors: {
        'editor.background': '#1e1e1e',
        'editor.foreground': '#d4d4d4',
        'editor.lineHighlightBackground': '#2d2d30',
        'editorCursor.foreground': '#aeafad',
        'editor.selectionBackground': '#264f78',
        'editor.inactiveSelectionBackground': '#3a3d41'
      }
    });

    monaco.editor.setTheme('sflTheme');
  }, []);

  // Validation function
  const validateCode = async () => {
    if (!code.trim()) {
      setValidationResult({
        is_valid: false,
        issues: [{
          severity: 'error',
          category: 'syntax',
          message: 'Code cannot be empty'
        }],
        summary: { total_issues: 1, errors: 1, warnings: 0, suggestions: 0 }
      });
      return;
    }

    setIsValidating(true);
    try {
      // Note: This would call a backend validation endpoint in a full implementation
      // For now, we'll do basic client-side validation
      const issues = performBasicValidation(code);

      const result: ValidationResult = {
        is_valid: issues.filter(i => i.severity === 'error').length === 0,
        issues,
        summary: {
          total_issues: issues.length,
          errors: issues.filter(i => i.severity === 'error').length,
          warnings: issues.filter(i => i.severity === 'warning').length,
          suggestions: issues.filter(i => i.severity === 'suggestion').length
        }
      };

      setValidationResult(result);

      // Update Monaco editor markers
      if (editorRef.current) {
        const markers: monaco.editor.IMarkerData[] = issues
          .filter(issue => issue.line !== undefined)
          .map(issue => ({
            startLineNumber: issue.line!,
            startColumn: issue.column || 1,
            endLineNumber: issue.line!,
            endColumn: (issue.column || 1) + 10,
            message: issue.message,
            severity: issue.severity === 'error'
              ? monaco.MarkerSeverity.Error
              : issue.severity === 'warning'
              ? monaco.MarkerSeverity.Warning
              : monaco.MarkerSeverity.Info
          }));

        monaco.editor.setModelMarkers(editorRef.current.getModel()!, 'sfl', markers);
      }

    } catch (error) {
      console.error('Validation error:', error);
      setValidationResult({
        is_valid: false,
        issues: [{
          severity: 'error',
          category: 'validation',
          message: 'Validation failed due to an error'
        }],
        summary: { total_issues: 1, errors: 1, warnings: 0, suggestions: 0 }
      });
    } finally {
      setIsValidating(false);
    }
  };

  // Compilation function
  const compileCode = async () => {
    if (!validationResult?.is_valid) {
      setCompilationResult({
        success: false,
        target: 'simulation_scenario',
        errors: ['Code must be valid before compilation']
      });
      return;
    }

    setIsCompiling(true);
    try {
      const response = await apiClient.compileSFL({ script: code });

      if (response.status === 200) {
        setCompilationResult({
          success: true,
          target: 'simulation_scenario',
          scenario_id: response.data.scenario_id,
          message: response.data.message
        });
      } else {
        setCompilationResult({
          success: false,
          target: 'simulation_scenario',
          errors: ['Compilation failed']
        });
      }
    } catch (error: any) {
      console.error('Compilation error:', error);
      setCompilationResult({
        success: false,
        target: 'simulation_scenario',
        errors: [error.response?.data?.detail || 'Compilation failed due to an error']
      });
    } finally {
      setIsCompiling(false);
    }
  };

  // Run simulation
  const runSimulation = async () => {
    if (!compilationResult?.success || !compilationResult.scenario_id) {
      return;
    }

    setIsRunning(true);
    try {
      const response = await apiClient.runScenario({
        scenario_id: compilationResult.scenario_id
      });

      if (response.status === 200) {
        setSimulationId(response.data.simulation_id);
      }
    } catch (error) {
      console.error('Simulation start error:', error);
    } finally {
      setIsRunning(false);
    }
  };

  // Stop simulation
  const stopSimulation = async () => {
    if (!simulationId) return;

    try {
      await apiClient.post(`/scenario/stop/${simulationId}`);
      setSimulationId(null);
    } catch (error) {
      console.error('Simulation stop error:', error);
    }
  };

  // Basic client-side validation
  const performBasicValidation = (code: string): ValidationIssue[] => {
    const issues: ValidationIssue[] = [];
    const lines = code.split('\n');

    // Check for basic syntax issues
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i].trim();
      const lineNumber = i + 1;

      // Check for unclosed braces
      const openBraces = (line.match(/\{/g) || []).length;
      const closeBraces = (line.match(/\}/g) || []).length;
      if (openBraces > closeBraces) {
        // Look ahead for closing brace
        let foundClosing = false;
        for (let j = i + 1; j < lines.length && j < i + 10; j++) {
          if (lines[j].includes('}')) {
            foundClosing = true;
            break;
          }
        }
        if (!foundClosing) {
          issues.push({
            severity: 'warning',
            category: 'syntax',
            message: 'Possible unclosed brace',
            line: lineNumber
          });
        }
      }

      // Check for missing semicolons in property assignments
      if (line.includes('=') && !line.includes(';') && !line.includes('{') && !line.includes('}')) {
        issues.push({
          severity: 'suggestion',
          category: 'syntax',
          message: 'Consider adding semicolon after property assignment',
          line: lineNumber,
          suggestion: 'Add ; at the end of the line'
        });
      }

      // Check for string literals
      const stringMatches = line.match(/"[^"]*"/g);
      if (stringMatches) {
        for (const match of stringMatches) {
          if (!match.endsWith('"') || match.length < 2) {
            issues.push({
              severity: 'error',
              category: 'syntax',
              message: 'Unterminated string literal',
              line: lineNumber
            });
          }
        }
      }
    }

    // Check for required declarations
    if (!code.includes('EMITTER')) {
      issues.push({
        severity: 'warning',
        category: 'semantics',
        message: 'No emitter declarations found',
        suggestion: 'Add at least one EMITTER declaration'
      });
    }

    if (!code.includes('RECEIVER')) {
      issues.push({
        severity: 'warning',
        category: 'semantics',
        message: 'No receiver declarations found',
        suggestion: 'Add at least one RECEIVER declaration'
      });
    }

    if (!code.includes('SCENARIO')) {
      issues.push({
        severity: 'error',
        category: 'semantics',
        message: 'No scenario declaration found',
        suggestion: 'Add a SCENARIO declaration to define the simulation'
      });
    }

    return issues;
  };

  // Get default SFL code template
  function getDefaultSFLCode(): string {
    return `# SIGNALFRACTURE Example Scenario
# This is a sample SFL script demonstrating the basic syntax

EMITTER "Teacher" AS teacher {
    INTENT = ["explain_concept", "clarify_doubt", "provide_example"];
    EXPRESSIVENESS = 0.8;
    CONTEXT_AWARENESS = 0.7;
    BIAS = {"simplification": 0.3};
}

RECEIVER "Student" AS student {
    SCHEMAS = ["academic", "practical"];
    BIAS_LENSES = {"skepticism": 0.4};
    OPENNESS = 0.6;
    COGNITIVE_TOLERANCE = 0.8;
}

SIGNAL "LectureExplanation" AS lecture {
    EMITTER = teacher;
    AMBIGUITY = 0.2;
    COMPRESSION = 0.3;
}

SCENARIO "ClassroomInteraction" AS classroom {
    DESCRIPTION = "Simulation of teacher-student interaction in a classroom setting";

    EMITTERS = [teacher];
    RECEIVERS = [student];
    SIGNALS = [lecture];

    RUN {
        STEPS = 50;
        FEEDBACK_LOOPS = 5;
    }

    EXPORT {
        METRICS = ["misalignment_index", "semantic_entropy"];
        SNAPSHOTS = [10, 25, 50];
    }
}`;
  }

  return (
    <Box sx={{ height: '100vh', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      <Paper sx={{ p: 2, mb: 2 }}>
        <Typography variant="h5" component="h1" gutterBottom>
          <Code sx={{ mr: 1, verticalAlign: 'middle' }} />
          Signal Fracture Language (SFL) Editor
        </Typography>
        <Typography variant="body2" color="text.secondary">
          Write, validate, and compile SFL scripts to create signal interpretation simulations
        </Typography>
      </Paper>

      {/* Toolbar */}
      <Paper sx={{ p: 2, mb: 2 }}>
        <Grid container spacing={2} alignItems="center">
          <Grid item>
            <Button
              variant="contained"
              color="primary"
              onClick={validateCode}
              disabled={isValidating}
              startIcon={isValidating ? <CircularProgress size={16} /> : <CheckCircle />}
            >
              {isValidating ? 'Validating...' : 'Validate'}
            </Button>
          </Grid>

          <Grid item>
            <Button
              variant="contained"
              color="secondary"
              onClick={compileCode}
              disabled={isCompiling || !validationResult?.is_valid}
              startIcon={isCompiling ? <CircularProgress size={16} /> : <Save />}
            >
              {isCompiling ? 'Compiling...' : 'Compile'}
            </Button>
          </Grid>

          <Grid item>
            <Button
              variant="contained"
              color="success"
              onClick={runSimulation}
              disabled={isRunning || !compilationResult?.success}
              startIcon={isRunning ? <CircularProgress size={16} /> : <PlayArrow />}
            >
              {isRunning ? 'Starting...' : 'Run Simulation'}
            </Button>
          </Grid>

          {simulationId && (
            <Grid item>
              <Button
                variant="outlined"
                color="error"
                onClick={stopSimulation}
                startIcon={<Stop />}
              >
                Stop Simulation
              </Button>
            </Grid>
          )}

          {/* Status indicators */}
          <Grid item xs>
            <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
              {validationResult && (
                <Chip
                  label={`Validation: ${validationResult.is_valid ? 'Valid' : 'Invalid'}`}
                  color={validationResult.is_valid ? 'success' : 'error'}
                  size="small"
                  icon={validationResult.is_valid ? <CheckCircle /> : <Error />}
                />
              )}

              {compilationResult && (
                <Chip
                  label={`Compilation: ${compilationResult.success ? 'Success' : 'Failed'}`}
                  color={compilationResult.success ? 'success' : 'error'}
                  size="small"
                  icon={compilationResult.success ? <CheckCircle /> : <Error />}
                />
              )}

              {simulationId && (
                <Chip
                  label={`Running (ID: ${simulationId})`}
                  color="primary"
                  size="small"
                  icon={<PlayArrow />}
                />
              )}
            </Box>
          </Grid>
        </Grid>
      </Paper>

      {/* Main content */}
      <Box sx={{ flex: 1, display: 'flex', gap: 2 }}>
        {/* Code editor */}
        <Box sx={{ flex: 1 }}>
          <Paper sx={{ height: '100%', p: 1 }}>
            <Editor
              height="100%"
              language="sfl"
              value={code}
              onChange={(value) => setCode(value || '')}
              onMount={handleEditorDidMount}
              options={{
                minimap: { enabled: false },
                fontSize: 14,
                lineNumbers: 'on',
                roundedSelection: false,
                scrollBeyondLastLine: false,
                automaticLayout: true,
                wordWrap: 'on',
                theme: 'sflTheme'
              }}
            />
          </Paper>
        </Box>

        {/* Issues panel */}
        <Box sx={{ width: 400 }}>
          <Paper sx={{ height: '100%', p: 2, overflow: 'auto' }}>
            <Typography variant="h6" gutterBottom>
              Issues & Results
            </Typography>

            {/* Validation results */}
            {validationResult && (
              <Box sx={{ mb: 3 }}>
                <Typography variant="subtitle2" gutterBottom>
                  Validation Results
                </Typography>
                <Box sx={{ display: 'flex', gap: 1, mb: 1 }}>
                  <Chip
                    label={`${validationResult.summary.errors} errors`}
                    color="error"
                    size="small"
                  />
                  <Chip
                    label={`${validationResult.summary.warnings} warnings`}
                    color="warning"
                    size="small"
                  />
                  <Chip
                    label={`${validationResult.summary.suggestions} suggestions`}
                    color="info"
                    size="small"
                  />
                </Box>

                {validationResult.issues.map((issue, index) => (
                  <Alert
                    key={index}
                    severity={
                      issue.severity === 'error' ? 'error' :
                      issue.severity === 'warning' ? 'warning' : 'info'
                    }
                    sx={{ mb: 1 }}
                    icon={issue.severity === 'error' ? <Error /> :
                          issue.severity === 'warning' ? <Warning /> : <CheckCircle />}
                  >
                    <Typography variant="body2">
                      {issue.message}
                      {issue.line && ` (Line ${issue.line})`}
                    </Typography>
                    {issue.suggestion && (
                      <Typography variant="caption" display="block" sx={{ mt: 0.5 }}>
                        Suggestion: {issue.suggestion}
                      </Typography>
                    )}
                  </Alert>
                ))}
              </Box>
            )}

            {/* Compilation results */}
            {compilationResult && (
              <Box sx={{ mb: 3 }}>
                <Typography variant="subtitle2" gutterBottom>
                  Compilation Results
                </Typography>
                <Alert
                  severity={compilationResult.success ? 'success' : 'error'}
                  sx={{ mb: 1 }}
                >
                  <Typography variant="body2">
                    {compilationResult.message || 'Compilation completed'}
                  </Typography>
                  {compilationResult.scenario_id && (
                    <Typography variant="caption" display="block">
                      Scenario ID: {compilationResult.scenario_id}
                    </Typography>
                  )}
                  {compilationResult.errors && compilationResult.errors.map((error, index) => (
                    <Typography key={index} variant="caption" display="block" color="error">
                      {error}
                    </Typography>
                  ))}
                </Alert>
              </Box>
            )}

            {/* Help text */}
            {!validationResult && !compilationResult && (
              <Typography variant="body2" color="text.secondary">
                Write your SFL code in the editor and click "Validate" to check for issues.
                Once validated, click "Compile" to create a simulation scenario, then "Run Simulation" to execute it.
              </Typography>
            )}
          </Paper>
        </Box>
      </Box>
    </Box>
  );
};

export default SFLCodeEditor;
