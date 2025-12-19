import axios from 'axios';

export interface SFLCompilationResult {
  success: boolean;
  entities?: {
    emitters: any[];
    receivers: any[];
    signals: any[];
    scenario: any;
  };
  errors: string[];
  warnings: string[];
  ast?: any;
  metadata?: {
    compilationTime: number;
    scriptSize: number;
    complexity: number;
  };
}

export interface SFLValidationResult {
  valid: boolean;
  errors: string[];
  warnings: string[];
}

export class SFLCompiler {
  private backendUrl: string;

  constructor(backendUrl: string = 'http://backend:8000') {
    this.backendUrl = backendUrl;
  }

  async compile(script: string, options: any = {}): Promise<SFLCompilationResult> {
    const startTime = Date.now();

    try {
      // Basic SFL parsing (simplified for demo)
      const ast = this.parseSFL(script);
      const entities = await this.createEntities(ast, options);

      const compilationTime = Date.now() - startTime;

      return {
        success: true,
        entities,
        errors: [],
        warnings: [],
        ast,
        metadata: {
          compilationTime,
          scriptSize: script.length,
          complexity: this.calculateComplexity(ast)
        }
      };

    } catch (error) {
      return {
        success: false,
        errors: [error.message],
        warnings: [],
        metadata: {
          compilationTime: Date.now() - startTime,
          scriptSize: script.length,
          complexity: 0
        }
      };
    }
  }

  async validate(script: string): Promise<SFLValidationResult> {
    try {
      // Basic validation
      const errors: string[] = [];
      const warnings: string[] = [];

      // Check for basic syntax
      if (!script.includes('scenario')) {
        errors.push('SFL script must contain a scenario definition');
      }

      if (!script.includes('emitters') || !script.includes('receivers')) {
        warnings.push('Consider defining both emitters and receivers for complete scenarios');
      }

      // Check for balanced braces/brackets
      const openBraces = (script.match(/\{/g) || []).length;
      const closeBraces = (script.match(/\}/g) || []).length;
      if (openBraces !== closeBraces) {
        errors.push('Unbalanced braces in SFL script');
      }

      return {
        valid: errors.length === 0,
        errors,
        warnings
      };

    } catch (error) {
      return {
        valid: false,
        errors: [error.message],
        warnings: []
      };
    }
  }

  private parseSFL(script: string): any {
    // Simplified SFL parser - in a real implementation, this would be much more sophisticated
    const lines = script.split('\n').map(line => line.trim()).filter(line => line && !line.startsWith('//'));

    const ast: any = {
      type: 'scenario',
      emitters: [],
      receivers: [],
      signals: [],
      connections: []
    };

    let currentSection = null;

    for (const line of lines) {
      if (line.startsWith('scenario')) {
        const nameMatch = line.match(/scenario\s+(\w+)/);
        if (nameMatch) {
          ast.name = nameMatch[1];
        }
      } else if (line === 'emitters:') {
        currentSection = 'emitters';
      } else if (line === 'receivers:') {
        currentSection = 'receivers';
      } else if (line === 'signals:') {
        currentSection = 'signals';
      } else if (currentSection && line.includes('{')) {
        const entity = this.parseEntity(line);
        if (entity) {
          ast[currentSection].push(entity);
        }
      }
    }

    return ast;
  }

  private parseEntity(line: string): any {
    // Simple entity parser
    const match = line.match(/(\w+)\s*\{([^}]+)\}/);
    if (!match) return null;

    const name = match[1];
    const properties = match[2];

    const entity: any = { name };

    // Parse properties
    const propMatches = properties.match(/(\w+)\s*:\s*([^,]+)/g);
    if (propMatches) {
      propMatches.forEach(prop => {
        const [key, value] = prop.split(':').map(s => s.trim());
        entity[key] = this.parseValue(value);
      });
    }

    return entity;
  }

  private parseValue(value: string): any {
    value = value.trim();

    // Try to parse as number
    if (!isNaN(Number(value))) {
      return Number(value);
    }

    // Try to parse as boolean
    if (value === 'true') return true;
    if (value === 'false') return false;

    // Return as string (remove quotes if present)
    return value.replace(/^["']|["']$/g, '');
  }

  private async createEntities(ast: any, options: any): Promise<any> {
    const entities = {
      emitters: [],
      receivers: [],
      signals: [],
      scenario: null
    };

    try {
      // Create emitters
      for (const emitter of ast.emitters || []) {
        const response = await axios.post(`${this.backendUrl}/emitters`, {
          name: emitter.name,
          expressiveness: emitter.expressiveness || 0.5,
          bias_sensitivity: emitter.bias || 0.3,
          contextual_awareness: emitter.context || 0.7,
          intent_clarity: emitter.intent || 0.8
        });
        entities.emitters.push(response.data);
      }

      // Create receivers
      for (const receiver of ast.receivers || []) {
        const response = await axios.post(`${this.backendUrl}/receivers`, {
          name: receiver.name,
          openness: receiver.openness || 0.6,
          bias_sensitivity: receiver.bias || 0.4,
          interpretation_depth: receiver.depth || 0.7,
          trust_threshold: receiver.trust || 0.5
        });
        entities.receivers.push(response.data);
      }

      // Create signals
      for (const signal of ast.signals || []) {
        // Find emitter by name
        const emitter = entities.emitters.find((e: any) => e.name === signal.emitter);
        if (emitter) {
          const response = await axios.post(`${this.backendUrl}/signals`, {
            name: signal.name,
            emitter_id: emitter.id,
            intent: signal.intent || 0.8,
            ambiguity: signal.ambiguity || 0.2,
            compression: signal.compression || 0.1,
            distortion: signal.distortion || 0.05
          });
          entities.signals.push(response.data);
        }
      }

      // Create scenario
      if (ast.name) {
        const response = await axios.post(`${this.backendUrl}/scenarios`, {
          name: ast.name,
          description: `Compiled from SFL script`,
          emitter_ids: entities.emitters.map((e: any) => e.id),
          receiver_ids: entities.receivers.map((r: any) => r.id),
          signal_ids: entities.signals.map((s: any) => s.id)
        });
        entities.scenario = response.data;
      }

    } catch (error) {
      throw new Error(`Failed to create entities: ${error.message}`);
    }

    return entities;
  }

  private calculateComplexity(ast: any): number {
    // Simple complexity calculation
    const entityCount = (ast.emitters?.length || 0) +
                       (ast.receivers?.length || 0) +
                       (ast.signals?.length || 0);

    return Math.min(entityCount * 10, 100); // Scale to 0-100
  }

  getGrammar(): any {
    return {
      version: '1.0.0',
      syntax: {
        scenario: 'scenario <name> { ... }',
        emitters: 'emitters: { <emitter_definitions> }',
        receivers: 'receivers: { <receiver_definitions> }',
        signals: 'signals: { <signal_definitions> }',
        entity: '<name> { <properties> }',
        properties: '<key>: <value>, ...'
      },
      examples: [
        `scenario ExampleScenario {
          emitters: {
            emitter1 { expressiveness: 0.8, bias: 0.2 }
          }
          receivers: {
            receiver1 { openness: 0.7, depth: 0.8 }
          }
          signals: {
            signal1 { emitter: emitter1, intent: 0.9 }
          }
        }`
      ]
    };
  }
}
