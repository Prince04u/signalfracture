"""
SIGNALFRACTURE SFL Compiler
Ultra-high complexity compiler for Signal Fracture Language (SFL).
Converts AST into executable simulation scenarios with full optimization and validation.
"""

import asyncio
import logging
import uuid
from typing import Dict, List, Any, Optional, Union, Callable
from dataclasses import dataclass, field
from enum import Enum

from .sfl_parser import ASTNode, ASTNodeType, DeclarationNode
from ..models import (
    Emitter, Receiver, Signal, Scenario, Simulation,
    ScenarioEmitter, ScenarioReceiver, ScenarioSignal
)
from .. import schemas

logger = logging.getLogger(__name__)

class CompilationTarget(Enum):
    """Targets for SFL compilation."""
    SIMULATION_SCENARIO = "simulation_scenario"
    INTERPRETER_CODE = "interpreter_code"
    VALIDATION_RULES = "validation_rules"
    OPTIMIZATION_PROFILE = "optimization_profile"

@dataclass
class CompilationContext:
    """Context for SFL compilation."""
    target: CompilationTarget
    source_ast: ASTNode
    symbol_table: Dict[str, Any] = field(default_factory=dict)
    errors: List[Dict[str, Any]] = field(default_factory=list)
    warnings: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def add_error(self, message: str, node: Optional[ASTNode] = None, **kwargs):
        """Add a compilation error."""
        error = {
            'type': 'error',
            'message': message,
            'node_type': node.node_type.value if node else None,
            'line': node.token.line if node and node.token else None,
            'column': node.token.column if node and node.token else None,
            **kwargs
        }
        self.errors.append(error)

    def add_warning(self, message: str, node: Optional[ASTNode] = None, **kwargs):
        """Add a compilation warning."""
        warning = {
            'type': 'warning',
            'message': message,
            'node_type': node.node_type.value if node else None,
            'line': node.token.line if node and node.token else None,
            'column': node.token.column if node and node.token else None,
            **kwargs
        }
        self.warnings.append(warning)

    def define_symbol(self, name: str, value: Any, node: Optional[ASTNode] = None):
        """Define a symbol in the symbol table."""
        if name in self.symbol_table:
            self.add_warning(f"Symbol '{name}' redefined", node)
        self.symbol_table[name] = value

    def lookup_symbol(self, name: str) -> Optional[Any]:
        """Look up a symbol in the symbol table."""
        return self.symbol_table.get(name)

@dataclass
class CompilationResult:
    """Result of SFL compilation."""
    success: bool
    target: CompilationTarget
    output: Any = None
    context: CompilationContext = None
    execution_plan: Dict[str, Any] = field(default_factory=dict)
    optimization_hints: List[str] = field(default_factory=list)

class SFLCompiler:
    """Compiler for Signal Fracture Language (SFL)."""

    def __init__(self):
        self.compilation_stats = {
            'total_compilations': 0,
            'successful_compilations': 0,
            'failed_compilations': 0,
            'warnings_generated': 0,
            'errors_generated': 0,
            'optimization_applied': 0
        }

    async def compile(
        self,
        ast: ASTNode,
        target: CompilationTarget = CompilationTarget.SIMULATION_SCENARIO,
        **kwargs
    ) -> CompilationResult:
        """Compile SFL AST to target format."""
        self.compilation_stats['total_compilations'] += 1

        context = CompilationContext(target=target, source_ast=ast)

        try:
            if target == CompilationTarget.SIMULATION_SCENARIO:
                output = await self._compile_to_simulation_scenario(ast, context, **kwargs)
            elif target == CompilationTarget.INTERPRETER_CODE:
                output = await self._compile_to_interpreter_code(ast, context, **kwargs)
            elif target == CompilationTarget.VALIDATION_RULES:
                output = await self._compile_to_validation_rules(ast, context, **kwargs)
            elif target == CompilationTarget.OPTIMIZATION_PROFILE:
                output = await self._compile_to_optimization_profile(ast, context, **kwargs)
            else:
                raise ValueError(f"Unsupported compilation target: {target}")

            success = len(context.errors) == 0
            if success:
                self.compilation_stats['successful_compilations'] += 1
            else:
                self.compilation_stats['failed_compilations'] += 1

            self.compilation_stats['warnings_generated'] += len(context.warnings)
            self.compilation_stats['errors_generated'] += len(context.errors)

            result = CompilationResult(
                success=success,
                target=target,
                output=output,
                context=context,
                execution_plan=context.metadata.get('execution_plan', {}),
                optimization_hints=context.metadata.get('optimization_hints', [])
            )

            return result

        except Exception as e:
            logger.error(f"Compilation failed: {e}")
            context.add_error(f"Compilation failed: {str(e)}")
            self.compilation_stats['failed_compilations'] += 1

            return CompilationResult(
                success=False,
                target=target,
                context=context
            )

    async def _compile_to_simulation_scenario(
        self,
        ast: ASTNode,
        context: CompilationContext,
        **kwargs
    ) -> Dict[str, Any]:
        """Compile AST to simulation scenario."""
        scenario_data = {
            'scenario': None,
            'emitters': [],
            'receivers': [],
            'signals': [],
            'execution_plan': {},
            'validation_rules': []
        }

        # Phase 1: Symbol collection
        await self._collect_symbols(ast, context)

        # Phase 2: Declaration compilation
        await self._compile_declarations(ast, context, scenario_data)

        # Phase 3: Relationship resolution
        await self._resolve_relationships(ast, context, scenario_data)

        # Phase 4: Execution plan generation
        await self._generate_execution_plan(ast, context, scenario_data)

        # Phase 5: Optimization
        await self._apply_optimizations(context, scenario_data)

        # Phase 6: Validation
        await self._validate_compilation(context, scenario_data)

        return scenario_data

    async def _collect_symbols(self, ast: ASTNode, context: CompilationContext):
        """Collect symbols from AST."""
        def collect_from_node(node: ASTNode):
            if hasattr(node, 'alias') and node.alias:
                context.define_symbol(node.alias, node, node)

            for child in node.children:
                collect_from_node(child)

        collect_from_node(ast)

    async def _compile_declarations(
        self,
        ast: ASTNode,
        context: CompilationContext,
        scenario_data: Dict[str, Any]
    ):
        """Compile declarations into simulation objects."""
        for child in ast.children:
            if child.node_type == ASTNodeType.EMITTER_DECLARATION:
                emitter = await self._compile_emitter(child, context)
                if emitter:
                    scenario_data['emitters'].append(emitter)

            elif child.node_type == ASTNodeType.RECEIVER_DECLARATION:
                receiver = await self._compile_receiver(child, context)
                if receiver:
                    scenario_data['receivers'].append(receiver)

            elif child.node_type == ASTNodeType.SIGNAL_DECLARATION:
                signal = await self._compile_signal(child, context)
                if signal:
                    scenario_data['signals'].append(signal)

            elif child.node_type == ASTNodeType.SCENARIO_DECLARATION:
                scenario = await self._compile_scenario(child, context)
                if scenario:
                    scenario_data['scenario'] = scenario

    async def _compile_emitter(self, node: DeclarationNode, context: CompilationContext) -> Optional[Dict[str, Any]]:
        """Compile emitter declaration."""
        try:
            emitter_data = {
                'name': node.name,
                'alias': node.alias,
                'intent_pool': node.properties.get('INTENT', []),
                'expressiveness': node.properties.get('EXPRESSIVENESS', 0.5),
                'bias_tendencies': node.properties.get('BIAS', {}),
                'contextual_awareness': node.properties.get('CONTEXT_AWARENESS', 0.5),
                'emotional_baseline': node.properties.get('EMOTIONAL_BASELINE', 0.0),
                'metadata': node.properties.get('METADATA', {})
            }

            # Validate required properties
            if not emitter_data['name']:
                context.add_error("Emitter missing name", node)
                return None

            # Type checking and conversion
            await self._validate_emitter_properties(emitter_data, node, context)

            return emitter_data

        except Exception as e:
            context.add_error(f"Emitter compilation failed: {str(e)}", node)
            return None

    async def _compile_receiver(self, node: DeclarationNode, context: CompilationContext) -> Optional[Dict[str, Any]]:
        """Compile receiver declaration."""
        try:
            receiver_data = {
                'name': node.name,
                'alias': node.alias,
                'internal_schemas': node.properties.get('SCHEMAS', []),
                'bias_lenses': node.properties.get('BIAS_LENSES', {}),
                'expectation_frames': node.properties.get('EXPECTATIONS', []),
                'openness': node.properties.get('OPENNESS', 0.5),
                'cognitive_load_tolerance': node.properties.get('COGNITIVE_TOLERANCE', 0.7),
                'metadata': node.properties.get('METADATA', {})
            }

            # Validate required properties
            if not receiver_data['name']:
                context.add_error("Receiver missing name", node)
                return None

            # Type checking and conversion
            await self._validate_receiver_properties(receiver_data, node, context)

            return receiver_data

        except Exception as e:
            context.add_error(f"Receiver compilation failed: {str(e)}", node)
            return None

    async def _compile_signal(self, node: DeclarationNode, context: CompilationContext) -> Optional[Dict[str, Any]]:
        """Compile signal declaration."""
        try:
            signal_data = {
                'name': node.name,
                'alias': node.alias,
                'emitter_alias': node.properties.get('EMITTER'),
                'ambiguity_override': node.properties.get('AMBIGUITY', None),
                'compression_override': node.properties.get('COMPRESSION', None),
                'emotional_load_override': node.properties.get('EMOTIONAL_LOAD', None),
                'context_tags': node.properties.get('CONTEXT_TAGS', []),
                'metadata': node.properties.get('METADATA', {})
            }

            # Validate required properties
            if not signal_data['name']:
                context.add_error("Signal missing name", node)
                return None

            # Check emitter reference
            if signal_data['emitter_alias']:
                emitter = context.lookup_symbol(signal_data['emitter_alias'])
                if not emitter:
                    context.add_error(f"Signal references unknown emitter '{signal_data['emitter_alias']}'", node)
                    return None
            else:
                context.add_error("Signal missing emitter reference", node)
                return None

            # Type checking and conversion
            await self._validate_signal_properties(signal_data, node, context)

            return signal_data

        except Exception as e:
            context.add_error(f"Signal compilation failed: {str(e)}", node)
            return None

    async def _compile_scenario(self, node: DeclarationNode, context: CompilationContext) -> Optional[Dict[str, Any]]:
        """Compile scenario declaration."""
        try:
            scenario_data = {
                'name': node.name,
                'alias': node.alias,
                'description': node.properties.get('DESCRIPTION', ''),
                'steps': 100,  # default
                'feedback_loops': 10,  # default
                'export_metrics': [],
                'snapshot_steps': [],
                'emitter_aliases': [],
                'receiver_aliases': [],
                'signal_aliases': [],
                'metadata': node.properties.get('METADATA', {})
            }

            # Process RUN block
            run_block = node.get_child_by_type(ASTNodeType.RUN_BLOCK)
            if run_block:
                run_props = run_block.properties
                scenario_data['steps'] = run_props.get('STEPS', scenario_data['steps'])
                scenario_data['feedback_loops'] = run_props.get('FEEDBACK_LOOPS', scenario_data['feedback_loops'])

            # Process EXPORT block
            export_block = node.get_child_by_type(ASTNodeType.EXPORT_BLOCK)
            if export_block:
                export_props = export_block.properties
                scenario_data['export_metrics'] = export_props.get('METRICS', [])
                scenario_data['snapshot_steps'] = export_props.get('SNAPSHOTS', [])

            # Collect entity references
            await self._collect_entity_references(node, scenario_data, context)

            # Validate scenario properties
            await self._validate_scenario_properties(scenario_data, node, context)

            return scenario_data

        except Exception as e:
            context.add_error(f"Scenario compilation failed: {str(e)}", node)
            return None

    async def _collect_entity_references(
        self,
        scenario_node: DeclarationNode,
        scenario_data: Dict[str, Any],
        context: CompilationContext
    ):
        """Collect entity references from scenario properties."""
        # Look for EMITTERS, RECEIVERS, SIGNALS properties
        emitters_prop = scenario_node.properties.get('EMITTERS', [])
        receivers_prop = scenario_node.properties.get('RECEIVERS', [])
        signals_prop = scenario_node.properties.get('SIGNALS', [])

        # Convert to lists if single values
        if isinstance(emitters_prop, str):
            emitters_prop = [emitters_prop]
        if isinstance(receivers_prop, str):
            receivers_prop = [receivers_prop]
        if isinstance(signals_prop, str):
            signals_prop = [signals_prop]

        scenario_data['emitter_aliases'] = emitters_prop
        scenario_data['receiver_aliases'] = receivers_prop
        scenario_data['signal_aliases'] = signals_prop

    async def _resolve_relationships(
        self,
        ast: ASTNode,
        context: CompilationContext,
        scenario_data: Dict[str, Any]
    ):
        """Resolve relationships between compiled entities."""
        scenario = scenario_data['scenario']
        if not scenario:
            return

        # Validate entity references
        for alias in scenario['emitter_aliases']:
            if not context.lookup_symbol(alias):
                context.add_error(f"Scenario references unknown emitter '{alias}'")

        for alias in scenario['receiver_aliases']:
            if not context.lookup_symbol(alias):
                context.add_error(f"Scenario references unknown receiver '{alias}'")

        for alias in scenario['signal_aliases']:
            if not context.lookup_symbol(alias):
                context.add_error(f"Scenario references unknown signal '{alias}'")

    async def _generate_execution_plan(
        self,
        ast: ASTNode,
        context: CompilationContext,
        scenario_data: Dict[str, Any]
    ):
        """Generate execution plan for the simulation."""
        scenario = scenario_data['scenario']
        if not scenario:
            return

        execution_plan = {
            'phases': [
                {
                    'name': 'initialization',
                    'steps': ['load_entities', 'validate_relationships', 'initialize_topology']
                },
                {
                    'name': 'signal_emission',
                    'steps': ['emit_signals', 'apply_distortion', 'update_topology']
                },
                {
                    'name': 'interpretation',
                    'steps': ['process_interpretations', 'apply_fracture', 'update_state']
                },
                {
                    'name': 'reinforcement',
                    'steps': ['calculate_rewards', 'update_learning', 'adapt_parameters']
                },
                {
                    'name': 'analysis',
                    'steps': ['collect_metrics', 'generate_snapshots', 'update_analytics']
                }
            ],
            'total_steps': scenario['steps'],
            'feedback_loops_per_step': scenario['feedback_loops'],
            'entity_counts': {
                'emitters': len(scenario_data['emitters']),
                'receivers': len(scenario_data['receivers']),
                'signals': len(scenario_data['signals'])
            }
        }

        scenario_data['execution_plan'] = execution_plan
        context.metadata['execution_plan'] = execution_plan

    async def _apply_optimizations(
        self,
        context: CompilationContext,
        scenario_data: Dict[str, Any]
    ):
        """Apply compilation optimizations."""
        optimizations = []

        # Entity count optimization
        entity_count = len(scenario_data['emitters']) + len(scenario_data['receivers']) + len(scenario_data['signals'])
        if entity_count > 50:
            optimizations.append("high_entity_count_optimization")
            context.add_warning("High entity count detected - consider reducing for better performance")

        # Relationship complexity optimization
        scenario = scenario_data['scenario']
        if scenario:
            relationship_complexity = len(scenario['emitter_aliases']) * len(scenario['receiver_aliases'])
            if relationship_complexity > 100:
                optimizations.append("relationship_complexity_optimization")
                context.add_warning("Complex relationship network detected - consider simplifying")

        # Execution plan optimization
        execution_plan = scenario_data.get('execution_plan', {})
        if execution_plan.get('total_steps', 0) > 1000:
            optimizations.append("long_simulation_optimization")
            context.add_warning("Long simulation detected - consider reducing steps or enabling parallel execution")

        context.metadata['optimization_hints'] = optimizations
        scenario_data['optimization_hints'] = optimizations

        self.compilation_stats['optimization_applied'] += len(optimizations)

    async def _validate_compilation(
        self,
        context: CompilationContext,
        scenario_data: Dict[str, Any]
    ):
        """Validate the compiled scenario."""
        validation_rules = []

        # Check minimum requirements
        if len(scenario_data['emitters']) == 0:
            context.add_error("Scenario must have at least one emitter")
            validation_rules.append("min_emitters")

        if len(scenario_data['receivers']) == 0:
            context.add_error("Scenario must have at least one receiver")
            validation_rules.append("min_receivers")

        # Check signal-emitter relationships
        for signal in scenario_data['signals']:
            emitter_alias = signal.get('emitter_alias')
            if emitter_alias and emitter_alias not in [e['alias'] for e in scenario_data['emitters']]:
                context.add_error(f"Signal '{signal['alias']}' references unknown emitter '{emitter_alias}'")
                validation_rules.append("signal_emitter_reference")

        scenario_data['validation_rules'] = validation_rules

    # Property validation methods
    async def _validate_emitter_properties(self, data: Dict[str, Any], node: ASTNode, context: CompilationContext):
        """Validate emitter properties."""
        # Expressiveness validation
        expressiveness = data.get('expressiveness', 0.5)
        if not (0.0 <= expressiveness <= 1.0):
            context.add_warning("Expressiveness should be between 0.0 and 1.0", node)

        # Intent pool validation
        intent_pool = data.get('intent_pool', [])
        if not isinstance(intent_pool, list):
            context.add_error("Intent pool must be a list", node)

    async def _validate_receiver_properties(self, data: Dict[str, Any], node: ASTNode, context: CompilationContext):
        """Validate receiver properties."""
        # Openness validation
        openness = data.get('openness', 0.5)
        if not (0.0 <= openness <= 1.0):
            context.add_warning("Openness should be between 0.0 and 1.0", node)

        # Cognitive tolerance validation
        tolerance = data.get('cognitive_load_tolerance', 0.7)
        if not (0.0 <= tolerance <= 1.0):
            context.add_warning("Cognitive tolerance should be between 0.0 and 1.0", node)

    async def _validate_signal_properties(self, data: Dict[str, Any], node: ASTNode, context: CompilationContext):
        """Validate signal properties."""
        # Ambiguity validation
        ambiguity = data.get('ambiguity_override')
        if ambiguity is not None and not (0.0 <= ambiguity <= 1.0):
            context.add_warning("Ambiguity should be between 0.0 and 1.0", node)

        # Compression validation
        compression = data.get('compression_override')
        if compression is not None and not (0.0 <= compression <= 1.0):
            context.add_warning("Compression should be between 0.0 and 1.0", node)

    async def _validate_scenario_properties(self, data: Dict[str, Any], node: ASTNode, context: CompilationContext):
        """Validate scenario properties."""
        # Steps validation
        steps = data.get('steps', 100)
        if steps <= 0:
            context.add_error("Steps must be positive", node)

        # Feedback loops validation
        feedback_loops = data.get('feedback_loops', 10)
        if feedback_loops < 0:
            context.add_error("Feedback loops cannot be negative", node)

    # Additional compilation targets
    async def _compile_to_interpreter_code(
        self,
        ast: ASTNode,
        context: CompilationContext,
        **kwargs
    ) -> Dict[str, Any]:
        """Compile AST to interpreter bytecode (simplified)."""
        # This would generate actual executable code in a full implementation
        return {
            'bytecode': 'simplified_interpreter_code',
            'instructions': ['load_scenario', 'initialize_entities', 'run_simulation'],
            'metadata': context.metadata
        }

    async def _compile_to_validation_rules(
        self,
        ast: ASTNode,
        context: CompilationContext,
        **kwargs
    ) -> List[Dict[str, Any]]:
        """Compile AST to validation rules."""
        rules = []

        # Generate validation rules from AST structure
        for child in ast.children:
            if hasattr(child, 'properties'):
                for key, value in child.properties.items():
                    rules.append({
                        'entity_type': child.node_type.value,
                        'property': key,
                        'expected_type': type(value).__name__,
                        'constraints': await self._generate_constraints(key, value)
                    })

        return rules

    async def _compile_to_optimization_profile(
        self,
        ast: ASTNode,
        context: CompilationContext,
        **kwargs
    ) -> Dict[str, Any]:
        """Compile AST to optimization profile."""
        profile = {
            'entity_counts': {},
            'complexity_metrics': {},
            'optimization_suggestions': []
        }

        # Analyze entity counts
        entity_counts = {}
        for child in ast.children:
            entity_type = child.node_type.value
            entity_counts[entity_type] = entity_counts.get(entity_type, 0) + 1

        profile['entity_counts'] = entity_counts

        # Generate optimization suggestions
        total_entities = sum(entity_counts.values())
        if total_entities > 20:
            profile['optimization_suggestions'].append('consider_parallel_processing')

        return profile

    async def _generate_constraints(self, key: str, value: Any) -> Dict[str, Any]:
        """Generate validation constraints for a property."""
        constraints = {}

        if isinstance(value, (int, float)):
            constraints['type'] = 'numeric'
            constraints['range'] = [0, 1000]  # Default range
        elif isinstance(value, str):
            constraints['type'] = 'string'
            constraints['max_length'] = 1000
        elif isinstance(value, list):
            constraints['type'] = 'array'
            constraints['max_items'] = 100
        elif isinstance(value, dict):
            constraints['type'] = 'object'
            constraints['required_keys'] = list(value.keys())

        return constraints

    def get_compilation_stats(self) -> Dict[str, Any]:
        """Get compilation statistics."""
        return self.compilation_stats.copy()

# Convenience functions
async def compile_sfl_ast(
    ast: ASTNode,
    target: CompilationTarget = CompilationTarget.SIMULATION_SCENARIO,
    **kwargs
) -> CompilationResult:
    """Compile SFL AST to target format."""
    compiler = SFLCompiler()
    return await compiler.compile(ast, target, **kwargs)

async def compile_sfl_to_scenario(ast: ASTNode, **kwargs) -> Dict[str, Any]:
    """Compile SFL AST to simulation scenario."""
    result = await compile_sfl_ast(ast, CompilationTarget.SIMULATION_SCENARIO, **kwargs)
    return result.output if result.success else None
