"""
SIGNALFRACTURE SFL Service
Comprehensive Signal Fracture Language compiler and interpreter service.
Handles DSL parsing, compilation, validation, and execution.
"""

import logging
from typing import Dict, List, Optional, Any, Tuple, Set
from uuid import UUID, uuid4
from sqlalchemy.orm import Session
import re
import json
from datetime import datetime, timezone
from pathlib import Path

from ..schemas import (
    SFLCompileRequest, SFLCompileResponse,
    ScenarioCreate, EmitterCreate, ReceiverCreate, SignalCreate
)
from ..db import db_manager, cache_manager
from ..config import settings

logger = logging.getLogger(__name__)

class SFLService:
    """Comprehensive SFL compiler and interpreter service."""

    def __init__(self):
        self.compilation_cache: Dict[str, Dict[str, Any]] = {}
        self.cache_ttl = settings.CACHE_TTL
        self.max_source_size = settings.SFL_MAX_SOURCE_SIZE

        # SFL syntax patterns
        self._initialize_syntax_patterns()

    def _initialize_syntax_patterns(self):
        """Initialize SFL syntax patterns for parsing."""
        self.patterns = {
            'scenario_declaration': re.compile(r'SCENARIO\s+(\w+)\s*\{'),
            'emitter_declaration': re.compile(r'EMITTER\s+(\w+)\s+AS\s+(\w+)\s*\{'),
            'receiver_declaration': re.compile(r'RECEIVER\s+(\w+)\s+AS\s+(\w+)\s*\{'),
            'signal_declaration': re.compile(r'SIGNAL\s+(\w+)\s+AS\s+(\w+)\s*\{'),
            'property_assignment': re.compile(r'(\w+)\s+(.+)'),
            'block_end': re.compile(r'\}'),
            'comment': re.compile(r'//.*$'),
            'multiline_comment': re.compile(r'/\*.*?\*/', re.DOTALL),
            'string_literal': re.compile(r'"([^"]*)"'),
            'number_literal': re.compile(r'\d+\.?\d*'),
            'array_literal': re.compile(r'\[([^\]]*)\]'),
            'identifier': re.compile(r'\b[A-Za-z_]\w*\b')
        }

        # Keywords
        self.keywords = {
            'EMITTER', 'RECEIVER', 'SIGNAL', 'SCENARIO', 'AS', 'INTENT',
            'EXPRESSIVENESS', 'OPENNESS', 'AMBIGUITY', 'COMPRESSION',
            'DESCRIPTION', 'RUN', 'STEPS', 'FEEDBACK_LOOPS', 'EXPORT',
            'METRICS', 'SNAPSHOTS', 'SCHEMAS', 'BIAS_PROFILE', 'EXPECTATION_FRAMES',
            'TRUST_LEVELS', 'EMOTIONAL_RESONANCE', 'COGNITIVE_FLEXIBILITY',
            'SCHEMA_COMPLEXITY', 'EMOTIONAL_LOAD', 'CONTEXTUAL_MARKERS',
            'CULTURAL_CONTEXT', 'NOISE_PROFILE', 'DISTORTION_HISTORY',
            'PROPAGATION_PATH', 'RECEPTION_HISTORY', 'ADAPTATION_HISTORY',
            'REINFORCEMENT_WEIGHTS', 'COMMUNICATION_STYLE', 'EMOTIONAL_STATE',
            'CONFIDENCE_LEVEL', 'AUTHORITY_LEVEL', 'INTERPRETATION_HISTORY',
            'TYPE', 'CONTENT', 'EMITTER'
        }

    async def compile_sfl(
        self,
        db: Session,
        request: SFLCompileRequest
    ) -> SFLCompileResponse:
        """Compile SFL source code into executable scenario."""
        try:
            # Validate source
            await self._validate_sfl_source(request.source)

            # Check cache
            cache_key = f"sfl:{hash(request.source)}"
            if not request.validate_only and cache_key in self.compilation_cache:
                cached_result = self.compilation_cache[cache_key]
                if self._is_cache_valid(cached_result):
                    return SFLCompileResponse(
                        success=True,
                        scenario=cached_result['scenario'],
                        errors=[],
                        warnings=[]
                    )

            # Parse SFL
            parse_result = await self._parse_sfl(request.source)

            if parse_result['errors']:
                return SFLCompileResponse(
                    success=False,
                    scenario=None,
                    errors=parse_result['errors'],
                    warnings=parse_result['warnings']
                )

            # Compile to scenario
            if request.validate_only:
                # Just validate, don't create entities
                scenario_data = await self._compile_to_scenario_data(parse_result['ast'])
                return SFLCompileResponse(
                    success=True,
                    scenario=None,
                    errors=[],
                    warnings=parse_result['warnings']
                )
            else:
                # Full compilation with entity creation
                scenario = await self._compile_and_create_scenario(db, parse_result['ast'])

                # Cache successful compilation
                self.compilation_cache[cache_key] = {
                    'scenario': scenario,
                    'timestamp': datetime.now(timezone.utc),
                    'source_hash': hash(request.source)
                }

                return SFLCompileResponse(
                    success=True,
                    scenario=scenario,
                    errors=[],
                    warnings=parse_result['warnings']
                )

        except Exception as e:
            logger.error(f"SFL compilation failed: {e}")
            return SFLCompileResponse(
                success=False,
                scenario=None,
                errors=[f"Compilation failed: {str(e)}"],
                warnings=[]
            )

    async def _validate_sfl_source(self, source: str) -> None:
        """Validate SFL source code."""
        if not source or not source.strip():
            raise ValueError("SFL source cannot be empty")

        if len(source) > self.max_source_size:
            raise ValueError(f"SFL source exceeds maximum size of {self.max_source_size} characters")

        # Basic syntax validation
        if 'SCENARIO' not in source:
            raise ValueError("SFL source must contain a SCENARIO declaration")

        if 'RUN' not in source:
            raise ValueError("SFL source must contain a RUN block")

        # Check for balanced braces
        brace_count = source.count('{') - source.count('}')
        if brace_count != 0:
            raise ValueError("Unbalanced braces in SFL source")

    async def _parse_sfl(self, source: str) -> Dict[str, Any]:
        """Parse SFL source into AST."""
        result = {
            'ast': {},
            'errors': [],
            'warnings': []
        }

        try:
            # Remove comments
            source = self._remove_comments(source)

            # Tokenize
            tokens = self._tokenize_sfl(source)

            # Parse tokens into AST
            ast, errors, warnings = await self._parse_tokens(tokens)

            result['ast'] = ast
            result['errors'] = errors
            result['warnings'] = warnings

        except Exception as e:
            result['errors'].append(f"Parse error: {str(e)}")

        return result

    def _remove_comments(self, source: str) -> str:
        """Remove comments from SFL source."""
        # Remove single-line comments
        source = self.patterns['comment'].sub('', source)

        # Remove multi-line comments
        source = self.patterns['multiline_comment'].sub('', source)

        return source

    def _tokenize_sfl(self, source: str) -> List[Dict[str, Any]]:
        """Tokenize SFL source code."""
        tokens = []
        lines = source.split('\n')
        line_number = 1

        for line in lines:
            line = line.strip()
            if not line:
                line_number += 1
                continue

            # Try to match patterns
            for pattern_name, pattern in self.patterns.items():
                matches = pattern.findall(line)
                if matches:
                    for match in matches:
                        if pattern_name == 'scenario_declaration':
                            tokens.append({
                                'type': 'SCENARIO_DECLARATION',
                                'value': match,
                                'line': line_number
                            })
                        elif pattern_name == 'emitter_declaration':
                            name, alias = match
                            tokens.append({
                                'type': 'EMITTER_DECLARATION',
                                'name': name,
                                'alias': alias,
                                'line': line_number
                            })
                        elif pattern_name == 'receiver_declaration':
                            name, alias = match
                            tokens.append({
                                'type': 'RECEIVER_DECLARATION',
                                'name': name,
                                'alias': alias,
                                'line': line_number
                            })
                        elif pattern_name == 'signal_declaration':
                            name, alias = match
                            tokens.append({
                                'type': 'SIGNAL_DECLARATION',
                                'name': name,
                                'alias': alias,
                                'line': line_number
                            })
                        elif pattern_name == 'property_assignment':
                            prop, value = match
                            tokens.append({
                                'type': 'PROPERTY_ASSIGNMENT',
                                'property': prop.strip(),
                                'value': value.strip(),
                                'line': line_number
                            })
                        elif pattern_name == 'block_end':
                            tokens.append({
                                'type': 'BLOCK_END',
                                'line': line_number
                            })

            line_number += 1

        return tokens

    async def _parse_tokens(self, tokens: List[Dict[str, Any]]) -> Tuple[Dict[str, Any], List[str], List[str]]:
        """Parse tokens into AST."""
        ast = {
            'scenario': {},
            'emitters': [],
            'receivers': [],
            'signals': [],
            'run_config': {},
            'export_config': {}
        }

        errors = []
        warnings = []

        i = 0
        current_context = None
        current_entity = None

        while i < len(tokens):
            token = tokens[i]

            try:
                if token['type'] == 'SCENARIO_DECLARATION':
                    current_context = 'scenario'
                    ast['scenario']['name'] = token['value']
                    i += 1

                elif token['type'] in ['EMITTER_DECLARATION', 'RECEIVER_DECLARATION', 'SIGNAL_DECLARATION']:
                    entity_type = token['type'].split('_')[0].lower()
                    current_context = entity_type
                    current_entity = {
                        'name': token['name'],
                        'alias': token['alias'],
                        'properties': {}
                    }
                    i += 1

                elif token['type'] == 'PROPERTY_ASSIGNMENT':
                    property_name = token['property']
                    property_value = await self._parse_property_value(token['value'])

                    if current_context == 'scenario':
                        ast['scenario'][property_name.lower()] = property_value
                    elif current_context in ['emitter', 'receiver', 'signal']:
                        current_entity['properties'][property_name.lower()] = property_value
                    elif current_context == 'run':
                        ast['run_config'][property_name.lower()] = property_value
                    elif current_context == 'export':
                        ast['export_config'][property_name.lower()] = property_value

                    i += 1

                elif token['type'] == 'BLOCK_END':
                    if current_entity:
                        # Add completed entity to AST
                        ast[current_context + 's'].append(current_entity)
                        current_entity = None

                    current_context = None
                    i += 1

                else:
                    # Try to identify context from keywords
                    if token.get('value') == 'RUN':
                        current_context = 'run'
                    elif token.get('value') == 'EXPORT':
                        current_context = 'export'

                    i += 1

            except Exception as e:
                errors.append(f"Parse error at line {token.get('line', 'unknown')}: {str(e)}")
                i += 1

        # Validation checks
        if not ast['scenario'].get('name'):
            errors.append("Scenario must have a name")

        if not ast['run_config'].get('steps'):
            warnings.append("No step count specified in RUN block, using default")

        return ast, errors, warnings

    async def _parse_property_value(self, value_str: str) -> Any:
        """Parse property value from string."""
        value_str = value_str.strip()

        # Try number
        try:
            if '.' in value_str:
                return float(value_str)
            else:
                return int(value_str)
        except ValueError:
            pass

        # Try boolean
        if value_str.lower() in ['true', 'false']:
            return value_str.lower() == 'true'

        # Try string (remove quotes if present)
        if value_str.startswith('"') and value_str.endswith('"'):
            return value_str[1:-1]

        # Try array
        if value_str.startswith('[') and value_str.endswith(']'):
            array_content = value_str[1:-1].strip()
            if array_content:
                # Simple comma-separated parsing
                items = [item.strip().strip('"') for item in array_content.split(',')]
                return items
            else:
                return []

        # Try identifier/keyword
        return value_str

    async def _compile_to_scenario_data(self, ast: Dict[str, Any]) -> Dict[str, Any]:
        """Compile AST to scenario data structure."""
        scenario_data = {
            'name': ast['scenario'].get('name', 'Compiled_Scenario'),
            'description': ast['scenario'].get('description', ''),
            'config': {},
            'max_timesteps': ast['run_config'].get('steps', 100),
            'emitter_ids': [],
            'receiver_ids': [],
            'signal_ids': []
        }

        # Add configuration from AST
        scenario_data['config'].update({
            'sfl_compiled': True,
            'compilation_timestamp': datetime.now(timezone.utc).isoformat(),
            'entity_counts': {
                'emitters': len(ast['emitters']),
                'receivers': len(ast['receivers']),
                'signals': len(ast['signals'])
            }
        })

        return scenario_data

    async def _compile_and_create_scenario(self, db: Session, ast: Dict[str, Any]) -> Any:
        """Compile AST and create actual scenario with entities."""
        # Create emitters
        emitter_ids = []
        for emitter_ast in ast['emitters']:
            try:
                emitter_create = await self._create_emitter_from_ast(emitter_ast)
                from .emitter_service import emitter_service
                emitter = await emitter_service.create_emitter(db, emitter_create)
                emitter_ids.append(emitter.id)
            except Exception as e:
                logger.warning(f"Failed to create emitter from AST: {e}")

        # Create receivers
        receiver_ids = []
        for receiver_ast in ast['receivers']:
            try:
                receiver_create = await self._create_receiver_from_ast(receiver_ast)
                from .receiver_service import receiver_service
                receiver = await receiver_service.create_receiver(db, receiver_create)
                receiver_ids.append(receiver.id)
            except Exception as e:
                logger.warning(f"Failed to create receiver from AST: {e}")

        # Create signals
        signal_ids = []
        for signal_ast in ast['signals']:
            try:
                signal_create = await self._create_signal_from_ast(signal_ast, emitter_ids)
                from .signal_service import signal_service
                signal = await signal_service.create_signal(db, signal_create)
                signal_ids.append(signal.id)
            except Exception as e:
                logger.warning(f"Failed to create signal from AST: {e}")

        # Create scenario
        scenario_data = await self._compile_to_scenario_data(ast)
        scenario_data['emitter_ids'] = emitter_ids
        scenario_data['receiver_ids'] = receiver_ids
        scenario_data['signal_ids'] = signal_ids

        from ..schemas import ScenarioCreate
        scenario_create = ScenarioCreate(**scenario_data)

        from .scenario_service import scenario_service
        scenario = await scenario_service.create_scenario(db, scenario_create)

        return scenario

    async def _create_emitter_from_ast(self, emitter_ast: Dict[str, Any]) -> EmitterCreate:
        """Create emitter from AST node."""
        properties = emitter_ast.get('properties', {})

        # Extract emitter properties with defaults
        return EmitterCreate(
            name=emitter_ast['name'],
            type=properties.get('type', 'default'),
            intent_clarity=float(properties.get('intent', 0.5)),
            expressiveness=float(properties.get('expressiveness', 0.5)),
            cognitive_bias_profile=properties.get('cognitive_bias_profile', {}),
            communication_style=properties.get('communication_style', {}),
            emotional_state=properties.get('emotional_state', {}),
            confidence_level=float(properties.get('confidence_level', 0.7)),
            authority_level=float(properties.get('authority_level', 0.5)),
            adaptation_history=properties.get('adaptation_history', []),
            reinforcement_weights=properties.get('reinforcement_weights', {})
        )

    async def _create_receiver_from_ast(self, receiver_ast: Dict[str, Any]) -> ReceiverCreate:
        """Create receiver from AST node."""
        properties = receiver_ast.get('properties', {})

        return ReceiverCreate(
            name=receiver_ast['name'],
            type=properties.get('type', 'default'),
            openness=float(properties.get('openness', 0.5)),
            cognitive_flexibility=float(properties.get('cognitive_flexibility', 0.5)),
            schema_complexity=int(properties.get('schema_complexity', 10)),
            interpretation_schemas=properties.get('schemas', []),
            bias_profile=properties.get('bias_profile', {}),
            expectation_frames=properties.get('expectation_frames', []),
            trust_levels=properties.get('trust_levels', {}),
            emotional_resonance=properties.get('emotional_resonance', {}),
            interpretation_history=properties.get('interpretation_history', []),
            adaptation_weights=properties.get('adaptation_weights', {})
        )

    async def _create_signal_from_ast(self, signal_ast: Dict[str, Any], emitter_ids: List[str]) -> SignalCreate:
        """Create signal from AST node."""
        properties = signal_ast.get('properties', {})

        # Find emitter ID (simplified - would need proper AST linking)
        emitter_id = emitter_ids[0] if emitter_ids else None

        return SignalCreate(
            name=signal_ast['name'],
            signal_type=properties.get('type', 'direct'),
            content=properties.get('content', {}),
            intent=properties.get('intent', {}),
            ambiguity_level=float(properties.get('ambiguity', 0.0)),
            compression_ratio=float(properties.get('compression', 1.0)),
            noise_profile=properties.get('noise_profile', {}),
            emotional_load=float(properties.get('emotional_load', 0.0)),
            contextual_markers=properties.get('contextual_markers', {}),
            cultural_context=properties.get('cultural_context', {}),
            emitter_id=emitter_id
        )

    def _is_cache_valid(self, cached_result: Dict[str, Any]) -> bool:
        """Check if cached compilation result is still valid."""
        if 'timestamp' not in cached_result:
            return False

        cache_age = datetime.now(timezone.utc) - cached_result['timestamp']
        return cache_age.total_seconds() < self.cache_ttl

    async def validate_sfl_syntax(self, source: str) -> Dict[str, Any]:
        """Validate SFL syntax without full compilation."""
        try:
            await self._validate_sfl_source(source)
            parse_result = await self._parse_sfl(source)

            return {
                'valid': len(parse_result['errors']) == 0,
                'errors': parse_result['errors'],
                'warnings': parse_result['warnings'],
                'ast_summary': {
                    'scenario_name': parse_result['ast'].get('scenario', {}).get('name'),
                    'entity_counts': {
                        'emitters': len(parse_result['ast'].get('emitters', [])),
                        'receivers': len(parse_result['ast'].get('receivers', [])),
                        'signals': len(parse_result['ast'].get('signals', []))
                    }
                }
            }

        except Exception as e:
            return {
                'valid': False,
                'errors': [str(e)],
                'warnings': [],
                'ast_summary': None
            }

    async def get_sfl_templates(self) -> Dict[str, str]:
        """Get SFL code templates."""
        templates = {
            'basic_scenario': '''
SCENARIO BasicExample {
    DESCRIPTION "A basic signal fracture scenario"

    EMITTER Teacher AS E1 {
        INTENT 0.8
        EXPRESSIVENESS 0.7
        CONFIDENCE_LEVEL 0.9
        AUTHORITY_LEVEL 0.8
    }

    RECEIVER Student AS R1 {
        OPENNESS 0.6
        COGNITIVE_FLEXIBILITY 0.5
        SCHEMA_COMPLEXITY 8
    }

    SIGNAL Explanation AS S1 {
        EMITTER E1
        AMBIGUITY 0.2
        COMPRESSION 0.9
        EMOTIONAL_LOAD 0.3
    }

    RUN {
        STEPS 50
        FEEDBACK_LOOPS 20
    }

    EXPORT {
        METRICS [
            "misalignment_index",
            "semantic_entropy",
            "fracture_depth"
        ]
        SNAPSHOTS [0,10,25,50]
    }
}
''',

            'complex_scenario': '''
SCENARIO ComplexMisalignment {
    DESCRIPTION "Complex scenario with multiple emitters and receivers"

    // Multiple emitters with different profiles
    EMITTER Expert AS E1 {
        INTENT 0.9
        EXPRESSIVENESS 0.8
        CONFIDENCE_LEVEL 0.95
        AUTHORITY_LEVEL 0.9
        COGNITIVE_BIAS_PROFILE {
            "confirmation_bias": 0.1,
            "anchoring_bias": 0.2
        }
    }

    EMITTER Novice AS E2 {
        INTENT 0.6
        EXPRESSIVENESS 0.9
        CONFIDENCE_LEVEL 0.5
        AUTHORITY_LEVEL 0.3
    }

    // Multiple receivers with different schemas
    RECEIVER Analyst AS R1 {
        OPENNESS 0.8
        COGNITIVE_FLEXIBILITY 0.9
        SCHEMA_COMPLEXITY 15
        BIAS_PROFILE {
            "confirmation_bias": 0.3,
            "availability_bias": 0.4
        }
    }

    RECEIVER Layperson AS R2 {
        OPENNESS 0.4
        COGNITIVE_FLEXIBILITY 0.3
        SCHEMA_COMPLEXITY 5
        BIAS_PROFILE {
            "halo_effect": 0.6,
            "false_consensus": 0.5
        }
    }

    // Multiple signals
    SIGNAL TechnicalExplanation AS S1 {
        EMITTER E1
        AMBIGUITY 0.1
        COMPRESSION 0.8
        CONTENT {
            "technical_details": "Complex algorithm explanation",
            "mathematical_notation": "Advanced calculus concepts"
        }
    }

    SIGNAL SimpleExplanation AS S2 {
        EMITTER E2
        AMBIGUITY 0.4
        COMPRESSION 0.95
        CONTENT {
            "simple_analogy": "Like baking a cake",
            "everyday_examples": "Common cooking metaphors"
        }
    }

    RUN {
        STEPS 200
        FEEDBACK_LOOPS 80
    }

    EXPORT {
        METRICS [
            "misalignment_index",
            "semantic_entropy",
            "fracture_depth",
            "alignment_half_life"
        ]
        SNAPSHOTS [0,40,80,120,160,200]
    }
}
'''
        }

        return templates

    async def get_sfl_documentation(self) -> Dict[str, Any]:
        """Get SFL documentation and reference."""
        return {
            'syntax': {
                'scenario_declaration': 'SCENARIO Name { ... }',
                'entity_declaration': 'EMITTER/RECEIVER/SIGNAL Name AS Alias { ... }',
                'property_assignment': 'PROPERTY_NAME value',
                'blocks': 'RUN { ... } EXPORT { ... }'
            },
            'keywords': list(self.keywords),
            'data_types': ['string', 'number', 'boolean', 'array', 'object'],
            'emitter_properties': [
                'INTENT', 'EXPRESSIVENESS', 'CONFIDENCE_LEVEL', 'AUTHORITY_LEVEL',
                'COGNITIVE_BIAS_PROFILE', 'COMMUNICATION_STYLE', 'EMOTIONAL_STATE'
            ],
            'receiver_properties': [
                'OPENNESS', 'COGNITIVE_FLEXIBILITY', 'SCHEMA_COMPLEXITY',
                'BIAS_PROFILE', 'EXPECTATION_FRAMES', 'TRUST_LEVELS'
            ],
            'signal_properties': [
                'AMBIGUITY', 'COMPRESSION', 'EMOTIONAL_LOAD', 'CONTENT',
                'CONTEXTUAL_MARKERS', 'CULTURAL_CONTEXT', 'NOISE_PROFILE'
            ],
            'run_properties': ['STEPS', 'FEEDBACK_LOOPS'],
            'export_properties': ['METRICS', 'SNAPSHOTS'],
            'examples': await self.get_sfl_templates()
        }

# Service instance
sfl_service = SFLService()
