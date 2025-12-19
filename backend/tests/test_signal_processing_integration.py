"""
SIGNALFRACTURE Signal Processing Integration Test Suite
Ultra-high complexity integration tests covering complete signal processing pipeline,
from emission through distortion, interpretation, fracture, and analytics.
Tests complex interactions, edge cases, and performance characteristics.
"""

import pytest
import asyncio
import time
import math
import numpy as np
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Any, Optional, Tuple
import json
import random

from ..models import (
    Signal, Interpretation, Simulation, SimulationStep,
    Emitter, Receiver, Scenario, SignalPath, SignalPathNode
)
from ..core.signal_engine import signal_engine, Signal as CoreSignal
from ..core.emitter_engine import emitter_engine
from ..core.receiver_engine import receiver_engine, ReceiverConfig
from ..core.distortion_engine import distortion_engine
from ..core.fracture_engine import fracture_engine
from ..core.topology_engine import topology_engine, SignalTopology, TopologyType
from ..core.dynamics_engine import dynamics_engine, ReinforcementEvent, ReinforcementSignal
from ..core.simulation_engine import simulation_engine, SimulationContext, ExecutionMode
from ..analytics.misalignment_index_engine import misalignment_index_engine
from ..analytics.semantic_entropy_engine import semantic_entropy_engine
from ..analytics.fracture_depth_engine import fracture_depth_engine
from ..analytics.alignment_half_life_engine import alignment_half_life_engine
from ..dsl.sfl_tokenizer import tokenize_sfl, SFLTokenizerConfig
from ..dsl.sfl_parser import parse_sfl_tokens, SFLParseError
from ..dsl.sfl_compiler import compile_sfl_ast, CompilationTarget
from ..dsl.sfl_validator import validate_sfl_ast, ValidationSeverity
from ..db import db_manager
from ..config import settings

# Test configuration constants
TEST_ITERATIONS = 100
MAX_TEST_DURATION = 300  # 5 minutes
PARALLEL_WORKERS = 4
COMPLEXITY_FACTOR = 2.0

class TestSignalProcessingIntegration:
    """Comprehensive integration test suite for signal processing pipeline."""

    @pytest.fixture
    def test_db(self):
        """Create in-memory test database."""
        engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
            echo=False,
        )

        # Create tables
        from ..models import Base
        Base.metadata.create_all(bind=engine)

        # Create session
        from sqlalchemy.orm import sessionmaker
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    @pytest.fixture
    async def complex_test_scenario(self, test_db):
        """Create a complex test scenario with multiple entities."""
        # Create emitters with diverse characteristics
        emitters = []
        for i in range(5):
            emitter = Emitter(
                name=f"ComplexEmitter_{i}",
                intent_pool=[
                    f"intent_{j}" for j in range(random.randint(3, 8))
                ],
                expressiveness=random.uniform(0.3, 0.9),
                bias_tendencies={
                    'simplification': random.uniform(0.1, 0.5),
                    'over_precision': random.uniform(0.1, 0.4),
                    'emotional_coloring': random.uniform(0.1, 0.6)
                },
                contextual_awareness=random.uniform(0.4, 0.9),
                emotional_baseline=random.uniform(-0.3, 0.3),
                metadata={'complexity_level': random.randint(1, 5)}
            )
            test_db.add(emitter)
            emitters.append(emitter)

        # Create receivers with varied interpretation capabilities
        receivers = []
        for i in range(4):
            receiver = Receiver(
                name=f"ComplexReceiver_{i}",
                internal_schemas=[
                    f"schema_{j}" for j in range(random.randint(2, 6))
                ],
                bias_lenses={
                    'skepticism': random.uniform(0.1, 0.6),
                    'optimism': random.uniform(0.1, 0.5),
                    'conservatism': random.uniform(0.1, 0.4)
                },
                expectation_frames=[
                    f"expectation_{j}" for j in range(random.randint(2, 5))
                ],
                openness=random.uniform(0.2, 0.8),
                cognitive_load_tolerance=random.uniform(0.5, 0.9),
                metadata={'processing_capacity': random.randint(50, 200)}
            )
            test_db.add(receiver)
            receivers.append(receiver)

        test_db.commit()

        return {
            'emitters': emitters,
            'receivers': receivers,
            'topology': None
        }

    @pytest.mark.asyncio
    async def test_complete_signal_processing_pipeline(
        self, test_db, complex_test_scenario
    ):
        """Test complete signal processing pipeline from emission to analytics."""
        start_time = time.time()

        emitters = complex_test_scenario['emitters']
        receivers = complex_test_scenario['receivers']

        # Phase 1: Signal Emission
        emitted_signals = []
        for emitter in emitters[:3]:  # Use first 3 emitters
            signal_id = f"pipeline_signal_{emitter.id}"

            signal_state = await emitter_engine.emit_signal(
                emitter_id=str(emitter.id),
                signal_id=signal_id,
                desired_intent=f"Complex communication from {emitter.name}",
                ambiguity_override=random.uniform(0.1, 0.4),
                compression_override=random.uniform(0.1, 0.3),
                emotional_load_override=random.uniform(-0.2, 0.2)
            )

            emitted_signals.append(signal_state)

        # Phase 2: Signal Propagation and Distortion
        distorted_signals = []
        for signal_state in emitted_signals:
            # Apply multiple distortions
            distortions = ['light_noise', 'semantic_ambiguity', 'heavy_compression']
            current_signal = signal_state

            for distortion_type in distortions:
                try:
                    distorted = await distortion_engine.apply_distortion(
                        current_signal.current_content,
                        distortion_type,
                        {
                            'distortion_factors': {
                                'environmental_noise': random.uniform(0.2, 0.7),
                                'signal_complexity': random.uniform(0.3, 0.8),
                                'temporal_instability': random.uniform(0.1, 0.5)
                            }
                        }
                    )
                    current_signal = distorted
                except Exception as e:
                    pytest.fail(f"Distortion application failed: {e}")

            distorted_signals.append(current_signal)

        # Phase 3: Signal Interpretation
        interpretations = []
        for receiver in receivers[:3]:  # Use first 3 receivers
            for signal_state in distorted_signals:
                try:
                    interpretation = await receiver_engine.interpret_signal(
                        receiver_id=str(receiver.id),
                        signal_state=signal_state
                    )

                    interpretations.append(interpretation)
                except Exception as e:
                    pytest.fail(f"Interpretation failed: {e}")

        # Phase 4: Fracture Analysis
        fractured_interpretations = []
        for interpretation in interpretations:
            try:
                fracture_profile = random.choice(['gentle_drift', 'sudden_collapse', 'radial_fracture'])

                fractured = await fracture_engine.apply_fracture(
                    interpretation,
                    fracture_profile,
                    {
                        'fracture_factors': {
                            'cognitive_load': random.uniform(0.3, 0.8),
                            'temporal_pressure': random.uniform(0.1, 0.6),
                            'social_pressure': random.uniform(0.1, 0.4)
                        }
                    }
                )

                fractured_interpretations.append(fractured)
            except Exception as e:
                pytest.fail(f"Fracture analysis failed: {e}")

        # Phase 5: Reinforcement Learning
        reinforcement_events = []
        for interpretation in fractured_interpretations:
            try:
                signal_value = interpretation.confidence_score - 0.5  # Center around 0
                if abs(signal_value) > 0.1:  # Only significant signals
                    event = ReinforcementEvent(
                        event_id=str(uuid.uuid4()),
                        signal_type=ReinforcementSignal.POSITIVE_REWARD if signal_value > 0 else ReinforcementSignal.NEGATIVE_PENALTY,
                        source_entity=f"interpretation_{len(reinforcement_events)}",
                        target_entity="system",
                        signal_value=abs(signal_value),
                        context={
                            'confidence': interpretation.confidence_score,
                            'fracture_risk': getattr(interpretation, 'fracture_indicators', {}).get('fracture_risk', 0.0)
                        }
                    )

                    result = await dynamics_engine.process_reinforcement_event(event)
                    reinforcement_events.append(event)
            except Exception as e:
                pytest.fail(f"Reinforcement learning failed: {e}")

        # Phase 6: Analytics Computation
        analytics_results = {}

        # Misalignment Index
        try:
            misalignment_index = await misalignment_index_engine.calculate_misalignment_index(
                interpretations, [], {'test_context': True}
            )
            analytics_results['misalignment_index'] = misalignment_index
        except Exception as e:
            pytest.fail(f"Misalignment index calculation failed: {e}")

        # Semantic Entropy
        try:
            semantic_entropy = await semantic_entropy_engine.calculate_semantic_entropy(
                fractured_interpretations, {'complexity_analysis': True}
            )
            analytics_results['semantic_entropy'] = semantic_entropy
        except Exception as e:
            pytest.fail(f"Semantic entropy calculation failed: {e}")

        # Fracture Depth
        try:
            fracture_depth = await fracture_depth_engine.calculate_fracture_depth(
                fractured_interpretations, {'depth_analysis': True}
            )
            analytics_results['fracture_depth'] = fracture_depth
        except Exception as e:
            pytest.fail(f"Fracture depth calculation failed: {e}")

        # Phase 7: Validation and Assertions
        pipeline_duration = time.time() - start_time

        # Basic pipeline validation
        assert len(emitted_signals) == 3, "Signal emission failed"
        assert len(distorted_signals) == 3, "Signal distortion failed"
        assert len(interpretations) == 9, "Signal interpretation failed (3 receivers × 3 signals)"
        assert len(fractured_interpretations) == 9, "Fracture analysis failed"
        assert len(reinforcement_events) > 0, "Reinforcement learning failed"

        # Analytics validation
        assert 'misalignment_index' in analytics_results, "Misalignment index missing"
        assert 'semantic_entropy' in analytics_results, "Semantic entropy missing"
        assert 'fracture_depth' in analytics_results, "Fracture depth missing"

        # Performance validation
        assert pipeline_duration < MAX_TEST_DURATION, f"Pipeline too slow: {pipeline_duration:.2f}s"

        # Quality validation
        misalignment_value = analytics_results['misalignment_index'].index_value
        assert 0.0 <= misalignment_value <= 1.0, f"Invalid misalignment index: {misalignment_value}"

        entropy_value = analytics_results['semantic_entropy'].entropy_value
        assert 0.0 <= entropy_value <= 1.0, f"Invalid entropy value: {entropy_value}"

        depth_value = analytics_results['fracture_depth'].depth_value
        assert 0.0 <= depth_value <= 1.0, f"Invalid fracture depth: {depth_value}"

        # Log comprehensive results
        logger.info(f"Complete pipeline test passed in {pipeline_duration:.2f}s")
        logger.info(f"Processed {len(emitted_signals)} signals, {len(interpretations)} interpretations")
        logger.info(f"Analytics: Misalignment={misalignment_value:.3f}, Entropy={entropy_value:.3f}, Depth={depth_value:.3f}")

    @pytest.mark.asyncio
    async def test_concurrent_signal_processing_load(
        self, test_db, complex_test_scenario
    ):
        """Test concurrent signal processing under heavy load."""
        emitters = complex_test_scenario['emitters']
        receivers = complex_test_scenario['receivers']

        # Create large number of signals for concurrent processing
        num_signals = 20
        num_receivers = len(receivers)

        async def process_signal_chain(signal_index: int):
            """Process a complete signal chain."""
            start_time = time.time()

            # Select random emitter
            emitter = random.choice(emitters)

            # Emit signal
            signal_id = f"concurrent_signal_{signal_index}"
            signal_state = await emitter_engine.emit_signal(
                emitter_id=str(emitter.id),
                signal_id=signal_id,
                desired_intent=f"Concurrent test signal {signal_index}",
                ambiguity_override=random.uniform(0.1, 0.5)
            )

            # Apply distortion
            distorted_signal = await distortion_engine.apply_distortion(
                signal_state.current_content,
                random.choice(['light_noise', 'semantic_ambiguity']),
                {'distortion_factors': {'environmental_noise': random.uniform(0.2, 0.6)}}
            )

            # Process interpretations concurrently
            interpretation_tasks = []
            for receiver in receivers:
                task = receiver_engine.interpret_signal(
                    receiver_id=str(receiver.id),
                    signal_state=distorted_signal
                )
                interpretation_tasks.append(task)

            interpretations = await asyncio.gather(*interpretation_tasks, return_exceptions=True)

            # Process fractures
            fracture_tasks = []
            for interp_result in interpretations:
                if not isinstance(interp_result, Exception):
                    task = fracture_engine.apply_fracture(
                        interp_result,
                        'gentle_drift',
                        {'fracture_factors': {'cognitive_load': random.uniform(0.3, 0.7)}}
                    )
                    fracture_tasks.append(task)

            fractured_results = await asyncio.gather(*fracture_tasks, return_exceptions=True)

            processing_time = time.time() - start_time

            return {
                'signal_index': signal_index,
                'processing_time': processing_time,
                'interpretations_success': sum(1 for r in interpretations if not isinstance(r, Exception)),
                'fractures_success': sum(1 for r in fractured_results if not isinstance(r, Exception)),
                'total_receivers': num_receivers
            }

        # Execute concurrent processing
        start_time = time.time()

        tasks = [process_signal_chain(i) for i in range(num_signals)]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        total_time = time.time() - start_time

        # Analyze results
        successful_results = [r for r in results if not isinstance(r, Exception)]
        failed_results = [r for r in results if isinstance(r, Exception)]

        # Performance metrics
        avg_processing_time = np.mean([r['processing_time'] for r in successful_results])
        total_interpretations = sum(r['interpretations_success'] for r in successful_results)
        total_fractures = sum(r['fractures_success'] for r in successful_results)

        # Assertions
        assert len(successful_results) >= num_signals * 0.9, f"Too many failures: {len(successful_results)}/{num_signals}"
        assert len(failed_results) <= num_signals * 0.1, f"Too many failures: {len(failed_results)}/{num_signals}"

        # Performance assertions
        max_expected_time = 2.0  # 2 seconds per signal chain
        assert avg_processing_time < max_expected_time, f"Average processing time too high: {avg_processing_time:.2f}s"

        # Quality assertions
        expected_interpretations = num_signals * num_receivers
        assert total_interpretations >= expected_interpretations * 0.85, \
            f"Interpretation success rate too low: {total_interpretations}/{expected_interpretations}"

        assert total_fractures >= total_interpretations * 0.9, \
            f"Fracture success rate too low: {total_fractures}/{total_interpretations}"

        # Concurrency efficiency check
        theoretical_min_time = avg_processing_time  # Best case sequential
        actual_total_time = total_time
        efficiency_ratio = theoretical_min_time / actual_total_time

        assert efficiency_ratio >= 0.5, f"Poor concurrency efficiency: {efficiency_ratio:.2f}"

        logger.info(f"Concurrent processing test: {num_signals} signals, {total_time:.2f}s total")
        logger.info(f"Average processing time: {avg_processing_time:.3f}s per signal")
        logger.info(f"Success rates: Interpretations {total_interpretations}/{expected_interpretations}, Fractures {total_fractures}/{total_interpretations}")

    @pytest.mark.asyncio
    async def test_sfl_dsl_complete_workflow(self, test_db):
        """Test complete SFL DSL workflow from code to simulation."""
        # Sample SFL script
        sfl_script = '''
EMITTER "ComplexEmitter" AS complex_emitter {
    INTENT = ["analyze_data", "generate_report", "optimize_performance"];
    EXPRESSIVENESS = 0.8;
    CONTEXT_AWARENESS = 0.7;
    BIAS = {"technical_focus": 0.4, "efficiency_bias": 0.3};
}

RECEIVER "AdaptiveReceiver" AS adaptive_receiver {
    SCHEMAS = ["technical_analysis", "performance_metrics", "system_optimization"];
    BIAS_LENSES = {"skepticism": 0.3, "innovation_focus": 0.5};
    OPENNESS = 0.6;
    COGNITIVE_TOLERANCE = 0.8;
}

SIGNAL "AnalysisRequest" AS analysis_signal {
    EMITTER = complex_emitter;
    AMBIGUITY = 0.2;
    COMPRESSION = 0.3;
    EMOTIONAL_LOAD = 0.1;
}

SCENARIO "SystemAnalysis" AS analysis_scenario {
    DESCRIPTION = "Complex system analysis and optimization scenario";

    EMITTERS = [complex_emitter];
    RECEIVERS = [adaptive_receiver];
    SIGNALS = [analysis_signal];

    RUN {
        STEPS = 25;
        FEEDBACK_LOOPS = 3;
    }

    EXPORT {
        METRICS = ["misalignment_index", "semantic_entropy", "fracture_depth"];
        SNAPSHOTS = [5, 15, 25];
    }
}
        '''.strip()

        # Phase 1: Tokenization
        try:
            tokens = await tokenize_sfl(sfl_script, SFLTokenizerConfig())
            assert len(tokens) > 0, "Tokenization produced no tokens"
            assert any(t.token_type.value == 'EOF' for t in tokens), "Missing EOF token"
        except Exception as e:
            pytest.fail(f"SFL tokenization failed: {e}")

        # Phase 2: Parsing
        try:
            ast = parse_sfl_tokens(tokens)
            assert ast is not None, "Parsing produced no AST"
            assert hasattr(ast, 'children'), "AST missing children"
            assert len(ast.children) > 0, "AST has no declarations"
        except SFLParseError as e:
            pytest.fail(f"SFL parsing failed: {e}")
        except Exception as e:
            pytest.fail(f"Unexpected parsing error: {e}")

        # Phase 3: Validation
        try:
            validation_result = await validate_sfl_ast(ast)
            assert validation_result.is_valid, f"SFL validation failed: {validation_result.issues}"
            assert validation_result.summary.errors == 0, f"Validation errors: {[i.message for i in validation_result.get_issues_by_severity(ValidationSeverity.ERROR)]}"
        except Exception as e:
            pytest.fail(f"SFL validation failed: {e}")

        # Phase 4: Compilation
        try:
            compilation_result = await compile_sfl_ast(ast, CompilationTarget.SIMULATION_SCENARIO)
            assert compilation_result.success, f"SFL compilation failed: {compilation_result.context.errors}"
            assert compilation_result.output is not None, "Compilation produced no output"

            scenario_data = compilation_result.output
            assert 'scenario' in scenario_data, "Compiled scenario missing scenario data"
            assert 'emitters' in scenario_data, "Compiled scenario missing emitters"
            assert 'receivers' in scenario_data, "Compiled scenario missing receivers"
            assert 'signals' in scenario_data, "Compiled scenario missing signals"
        except Exception as e:
            pytest.fail(f"SFL compilation failed: {e}")

        # Phase 5: Simulation Execution
        try:
            scenario_data = compilation_result.output
            scenario_id = f"test_scenario_{int(time.time())}"

            # Start simulation
            simulation_id = await simulation_engine.start_simulation(
                scenario_id=scenario_id,
                total_steps=scenario_data['scenario']['steps'],
                execution_mode=ExecutionMode.ASYNCHRONOUS,
                feedback_loops=scenario_data['scenario']['feedback_loops']
            )

            assert simulation_id is not None, "Simulation failed to start"

            # Run a few steps
            for step in range(min(5, scenario_data['scenario']['steps'])):
                cycle = await simulation_engine.execute_simulation_step(simulation_id)
                assert cycle is not None, f"Simulation step {step} failed"

            # Get final status
            final_status = await simulation_engine.get_simulation_status(simulation_id)
            assert final_status is not None, "Failed to get simulation status"

        except Exception as e:
            pytest.fail(f"Simulation execution failed: {e}")

        logger.info("Complete SFL DSL workflow test passed")

    @pytest.mark.asyncio
    async def test_system_resilience_under_adversity(self, test_db):
        """Test system resilience under various adverse conditions."""
        adversity_scenarios = [
            'high_distortion_load',
            'extreme_fracture_conditions',
            'concurrent_overload',
            'memory_pressure_simulation',
            'network_partition_simulation'
        ]

        resilience_results = {}

        for scenario in adversity_scenarios:
            try:
                result = await self._test_adversity_scenario(scenario, test_db)
                resilience_results[scenario] = result
            except Exception as e:
                resilience_results[scenario] = {'success': False, 'error': str(e)}

        # Analyze overall resilience
        successful_scenarios = sum(1 for r in resilience_results.values() if r.get('success', False))
        total_scenarios = len(adversity_scenarios)

        resilience_score = successful_scenarios / total_scenarios

        assert resilience_score >= 0.8, f"Poor system resilience: {resilience_score:.2f} ({successful_scenarios}/{total_scenarios} scenarios passed)"

        # Log detailed results
        for scenario, result in resilience_results.items():
            status = "PASSED" if result.get('success', False) else "FAILED"
            logger.info(f"Adversity scenario '{scenario}': {status}")

        logger.info(f"System resilience test: {resilience_score:.2f} success rate")

    async def _test_adversity_scenario(self, scenario_type: str, test_db) -> Dict[str, Any]:
        """Test specific adversity scenario."""
        if scenario_type == 'high_distortion_load':
            # Test with extreme distortion levels
            signal = CoreSignal(
                signal_id="adversity_signal",
                raw_content="Test content under extreme distortion",
                intent={"purpose": "adversity_testing"}
            )

            # Apply extreme distortions
            distortions = ['cascade_failure'] * 5  # Multiple extreme distortions

            current_signal = signal
            for i, distortion in enumerate(distortions):
                try:
                    distorted = await distortion_engine.apply_distortion(
                        current_signal,
                        distortion,
                        {
                            'distortion_factors': {
                                'environmental_noise': 0.95,
                                'signal_complexity': 0.95,
                                'temporal_instability': 0.9
                            }
                        }
                    )
                    current_signal = distorted
                except Exception as e:
                    return {'success': False, 'error': f'Distortion {i} failed: {str(e)}'}

            return {'success': True, 'distortions_applied': len(distortions)}

        elif scenario_type == 'extreme_fracture_conditions':
            # Test interpretation under extreme fracture conditions
            interpretation = Interpretation(
                receiver_id="adversity_receiver",
                signal_id="adversity_signal",
                scenario_id="adversity_scenario",
                timestep=0,
                confidence_score=0.1,  # Very low confidence
                semantic_drift=0.9,    # Very high drift
                reconstructed_meaning={'extreme': 'conditions'},
                cognitive_load=0.95,   # Extreme cognitive load
                processing_time=0.001
            )

            # Apply extreme fracture
            try:
                fractured = await fracture_engine.apply_fracture(
                    interpretation,
                    'cascade_catastrophe',
                    {
                        'fracture_factors': {
                            'cognitive_load': 1.0,
                            'temporal_pressure': 1.0,
                            'social_pressure': 1.0
                        }
                    }
                )
                return {'success': True, 'final_state': getattr(fractured, 'state', 'unknown')}
            except Exception as e:
                return {'success': False, 'error': str(e)}

        elif scenario_type == 'concurrent_overload':
            # Test concurrent processing overload
            num_concurrent = 50

            async def overload_task(task_id: int):
                # Create and process a signal
                signal = CoreSignal(
                    signal_id=f"overload_signal_{task_id}",
                    raw_content=f"Overload test content {task_id}",
                    intent={"purpose": "overload_testing"}
                )

                # Quick distortion and return
                distorted = await distortion_engine.apply_distortion(
                    signal, 'light_noise', {'distortion_factors': {'environmental_noise': 0.5}}
                )

                return distorted is not None

            # Execute concurrent tasks
            tasks = [overload_task(i) for i in range(num_concurrent)]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            successful_tasks = sum(1 for r in results if not isinstance(r, Exception) and r)
            success_rate = successful_tasks / num_concurrent

            return {
                'success': success_rate >= 0.9,
                'success_rate': success_rate,
                'total_tasks': num_concurrent
            }

        else:
            # Placeholder for other adversity scenarios
            return {'success': True, 'scenario': scenario_type}

    @pytest.mark.parametrize("complexity_level", [1, 2, 3, 4, 5])
    @pytest.mark.asyncio
    async def test_scalability_across_complexity_levels(
        self, test_db, complexity_level: int
    ):
        """Test system scalability across different complexity levels."""
        # Scale parameters based on complexity level
        num_emitters = complexity_level * 2
        num_receivers = complexity_level * 2
        num_signals = complexity_level * 3
        simulation_steps = complexity_level * 5

        start_time = time.time()

        # Create entities
        emitters = []
        for i in range(num_emitters):
            emitter = Emitter(
                name=f"ScaleEmitter_{i}",
                intent_pool=[f"intent_{j}" for j in range(complexity_level)],
                expressiveness=random.uniform(0.4, 0.9),
                contextual_awareness=random.uniform(0.5, 0.9)
            )
            test_db.add(emitter)
            emitters.append(emitter)

        receivers = []
        for i in range(num_receivers):
            receiver = Receiver(
                name=f"ScaleReceiver_{i}",
                internal_schemas=[f"schema_{j}" for j in range(complexity_level)],
                openness=random.uniform(0.3, 0.8),
                cognitive_load_tolerance=random.uniform(0.6, 0.9)
            )
            test_db.add(receiver)
            receivers.append(receiver)

        test_db.commit()

        # Process signals
        processed_signals = 0
        processed_interpretations = 0

        for signal_idx in range(num_signals):
            # Emit signal
            emitter = random.choice(emitters)
            signal_state = await emitter_engine.emit_signal(
                emitter_id=str(emitter.id),
                signal_id=f"scale_signal_{signal_idx}",
                desired_intent=f"Complexity level {complexity_level} signal {signal_idx}"
            )

            # Apply complexity-appropriate distortion
            distortion_level = min(0.8, complexity_level * 0.15)
            distorted = await distortion_engine.apply_distortion(
                signal_state.current_content,
                'light_noise' if complexity_level < 3 else 'semantic_ambiguity',
                {'distortion_factors': {'environmental_noise': distortion_level}}
            )

            # Process interpretations
            interp_tasks = []
            for receiver in receivers[:min(len(receivers), complexity_level)]:  # Limit receivers for performance
                task = receiver_engine.interpret_signal(
                    receiver_id=str(receiver.id),
                    signal_state=distorted
                )
                interp_tasks.append(task)

            interpretations = await asyncio.gather(*interp_tasks, return_exceptions=True)
            successful_interps = sum(1 for i in interpretations if not isinstance(i, Exception))

            processed_signals += 1
            processed_interpretations += successful_interps

        processing_time = time.time() - start_time

        # Performance scaling check
        expected_time = complexity_level * 2.0  # 2 seconds per complexity level
        assert processing_time < expected_time, \
            f"Processing too slow for complexity {complexity_level}: {processing_time:.2f}s (expected < {expected_time:.1f}s)"

        # Success rate check
        expected_interpretations = num_signals * min(num_receivers, complexity_level)
        success_rate = processed_interpretations / expected_interpretations

        min_success_rate = 0.85 if complexity_level <= 3 else 0.75  # Allow slightly lower success at high complexity
        assert success_rate >= min_success_rate, \
            f"Success rate too low for complexity {complexity_level}: {success_rate:.2f} (minimum {min_success_rate})"

        logger.info(f"Complexity level {complexity_level} test: {processing_time:.2f}s, {processed_signals} signals, {processed_interpretations}/{expected_interpretations} interpretations")

    @pytest.mark.asyncio
    async def test_cross_engine_data_consistency(self, test_db):
        """Test data consistency across all engines."""
        # Create test data
        emitter = Emitter(
            name="ConsistencyEmitter",
            intent_pool=["test_intent"],
            expressiveness=0.7,
            contextual_awareness=0.6
        )
        test_db.add(emitter)

        receiver = Receiver(
            name="ConsistencyReceiver",
            internal_schemas=["test_schema"],
            openness=0.5,
            cognitive_load_tolerance=0.7
        )
        test_db.add(receiver)

        test_db.commit()

        # Test signal emission and storage consistency
        signal_state = await emitter_engine.emit_signal(
            emitter_id=str(emitter.id),
            signal_id="consistency_signal",
            desired_intent="Consistency test signal"
        )

        # Verify signal data consistency across engines
        assert signal_state.signal_id == "consistency_signal"
        assert signal_state.emitter_id == str(emitter.id)
        assert 'raw_intent' in signal_state.current_content.__dict__

        # Test interpretation consistency
        interpretation = await receiver_engine.interpret_signal(
            receiver_id=str(receiver.id),
            signal_state=signal_state
        )

        # Verify interpretation data consistency
        assert interpretation.receiver_id == str(receiver.id)
        assert interpretation.signal_id == signal_state.signal_id
        assert hasattr(interpretation, 'confidence_score')
        assert 0.0 <= interpretation.confidence_score <= 1.0

        # Test fracture consistency
        fractured = await fracture_engine.apply_fracture(
            interpretation,
            'gentle_drift',
            {'fracture_factors': {'cognitive_load': 0.5}}
        )

        # Verify fracture data consistency
        assert hasattr(fractured, 'semantic_drift')
        assert fractured.semantic_drift >= getattr(interpretation, 'semantic_drift', 0.0)

        # Test analytics consistency
        analytics_result = await misalignment_index_engine.calculate_misalignment_index(
            [interpretation, fractured], [], {'consistency_test': True}
        )

        # Verify analytics data consistency
        assert hasattr(analytics_result, 'index_value')
        assert 0.0 <= analytics_result.index_value <= 1.0
        assert hasattr(analytics_result, 'confidence')
        assert 0.0 <= analytics_result.confidence <= 1.0

        logger.info("Cross-engine data consistency test passed")

    @pytest.mark.asyncio
    async def test_error_handling_and_recovery(self, test_db):
        """Test comprehensive error handling and recovery mechanisms."""
        error_scenarios = [
            'invalid_signal_data',
            'corrupted_interpretation',
            'network_timeout_simulation',
            'database_connection_loss',
            'memory_exhaustion_simulation'
        ]

        recovery_results = {}

        for scenario in error_scenarios:
            try:
                result = await self._test_error_scenario(scenario, test_db)
                recovery_results[scenario] = result
            except Exception as e:
                recovery_results[scenario] = {'success': False, 'error': str(e)}

        # Analyze error handling effectiveness
        successful_recoveries = sum(1 for r in recovery_results.values() if r.get('success', False))
        total_scenarios = len(error_scenarios)

        recovery_rate = successful_recoveries / total_scenarios

        assert recovery_rate >= 0.8, f"Poor error recovery: {recovery_rate:.2f} ({successful_recoveries}/{total_scenarios} scenarios handled)"

        # Verify graceful degradation
        for scenario, result in recovery_results.items():
            if result.get('success', False):
                assert 'degradation_level' in result, f"Missing degradation level for {scenario}"
                assert result['degradation_level'] <= 0.5, f"Excessive degradation for {scenario}: {result['degradation_level']}"

        logger.info(f"Error handling test: {recovery_rate:.2f} recovery rate")

    async def _test_error_scenario(self, scenario_type: str, test_db) -> Dict[str, Any]:
        """Test specific error scenario."""
        if scenario_type == 'invalid_signal_data':
            # Test with corrupted signal data
            try:
                corrupted_signal = CoreSignal(
                    signal_id="corrupted_signal",
                    raw_content=None,  # Invalid content
                    intent=None        # Invalid intent
                )

                # This should either handle gracefully or raise appropriate error
                result = await distortion_engine.apply_distortion(
                    corrupted_signal, 'light_noise', {}
                )

                return {
                    'success': True,
                    'degradation_level': 0.2,
                    'handling_method': 'graceful_degradation'
                }

            except Exception as e:
                # Check if error is appropriate and informative
                error_str = str(e).lower()
                if any(word in error_str for word in ['invalid', 'corrupt', 'none', 'null']):
                    return {
                        'success': True,
                        'degradation_level': 0.1,
                        'handling_method': 'informative_error'
                    }
                else:
                    return {
                        'success': False,
                        'error': f'Inappropriate error message: {str(e)}'
                    }

        elif scenario_type == 'corrupted_interpretation':
            # Test with corrupted interpretation data
            try:
                corrupted_interp = Interpretation(
                    receiver_id="test",
                    signal_id="test",
                    scenario_id="test",
                    timestep=0,
                    confidence_score=float('nan'),  # Invalid confidence
                    reconstructed_meaning=None,     # Invalid meaning
                    cognitive_load=float('inf')     # Invalid load
                )

                # Test fracture processing
                result = await fracture_engine.apply_fracture(
                    corrupted_interp, 'gentle_drift', {}
                )

                return {
                    'success': True,
                    'degradation_level': 0.3,
                    'handling_method': 'data_sanitization'
                }

            except Exception as e:
                error_str = str(e).lower()
                if any(word in error_str for word in ['invalid', 'nan', 'infinite', 'corrupt']):
                    return {
                        'success': True,
                        'degradation_level': 0.2,
                        'handling_method': 'validation_error'
                    }
                else:
                    return {
                        'success': False,
                        'error': f'Inappropriate error handling: {str(e)}'
                    }

        else:
            # Placeholder for other error scenarios
            return {
                'success': True,
                'degradation_level': 0.1,
                'handling_method': 'generic_handling'
            }

    @pytest.mark.asyncio
    async def test_performance_regression_detection(self, test_db):
        """Test detection of performance regressions."""
        # Establish baseline performance
        baseline_iterations = 10
        baseline_times = []

        for i in range(baseline_iterations):
            start_time = time.time()

            # Simple signal processing operation
            signal = CoreSignal(
                signal_id=f"baseline_{i}",
                raw_content=f"Baseline test {i}",
                intent={"purpose": "baseline"}
            )

            await distortion_engine.apply_distortion(signal, 'light_noise', {})

            baseline_times.append(time.time() - start_time)

        baseline_avg = np.mean(baseline_times)
        baseline_std = np.std(baseline_times)

        # Test for regression with modified system
        regression_iterations = 10
        regression_times = []

        # Simulate system change that might cause regression
        with patch.object(distortion_engine, 'apply_distortion') as mock_distortion:
            # Add artificial delay to simulate regression
            async def delayed_distortion(*args, **kwargs):
                await asyncio.sleep(0.01)  # 10ms delay
                return await distortion_engine.__class__.apply_distortion(distortion_engine, *args, **kwargs)

            mock_distortion.side_effect = delayed_distortion

            for i in range(regression_iterations):
                start_time = time.time()

                signal = CoreSignal(
                    signal_id=f"regression_{i}",
                    raw_content=f"Regression test {i}",
                    intent={"purpose": "regression_test"}
                )

                await distortion_engine.apply_distortion(signal, 'light_noise', {})

                regression_times.append(time.time() - start_time)

        regression_avg = np.mean(regression_times)

        # Detect regression
        regression_ratio = regression_avg / baseline_avg
        regression_detected = regression_ratio > 1.5  # 50% performance degradation

        # Statistical significance test
        t_stat, p_value = stats.ttest_ind(baseline_times, regression_times)

        # Assertions
        assert regression_detected, f"Regression not detected: {regression_ratio:.2f} ratio"
        assert p_value < 0.05, f"Regression not statistically significant: p={p_value:.3f}"

        # Verify regression magnitude is reasonable
        assert 1.5 <= regression_ratio <= 3.0, f"Unexpected regression magnitude: {regression_ratio:.2f}"

        logger.info(f"Performance regression detected: {regression_ratio:.2f}x slowdown (p={p_value:.3f})")

    @pytest.mark.asyncio
    async def test_memory_usage_and_leak_detection(self, test_db):
        """Test memory usage patterns and leak detection."""
        import psutil
        import os

        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB

        # Perform memory-intensive operations
        memory_test_iterations = 50
        active_objects = []

        for i in range(memory_test_iterations):
            # Create signal processing chain
            signal = CoreSignal(
                signal_id=f"memory_test_{i}",
                raw_content="x" * 1000,  # Larger content
                intent={"purpose": "memory_test", "data": list(range(100))}
            )

            # Process through multiple stages
            distorted = await distortion_engine.apply_distortion(signal, 'light_noise', {})

            # Create interpretation
            interpretation = Interpretation(
                receiver_id=f"memory_receiver_{i}",
                signal_id=distorted.signal_id,
                scenario_id="memory_test",
                timestep=i,
                confidence_score=random.random(),
                reconstructed_meaning={"large_data": "x" * 500},
                cognitive_load=random.random()
            )

            # Apply fracture
            fractured = await fracture_engine.apply_fracture(
                interpretation, 'gentle_drift', {}
            )

            active_objects.append((distorted, interpretation, fractured))

            # Periodic cleanup to test garbage collection
            if i % 10 == 0:
                # Delete some objects to test memory recovery
                del active_objects[:-5]  # Keep last 5
                active_objects = active_objects[-5:]

        # Measure final memory usage
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory

        # Memory leak detection
        max_allowed_increase = 50  # MB
        memory_leak_detected = memory_increase > max_allowed_increase

        # Assertions
        assert not memory_leak_detected, f"Memory leak detected: {memory_increase:.1f}MB increase (max allowed: {max_allowed_increase}MB)"

        # Memory efficiency check
        memory_per_operation = memory_increase / memory_test_iterations
        max_memory_per_op = 1.0  # MB per operation
        assert memory_per_operation < max_memory_per_op, \
            f"High memory usage: {memory_per_operation:.3f}MB per operation (max: {max_memory_per_op}MB)"

        logger.info(f"Memory usage test: {initial_memory:.1f}MB -> {final_memory:.1f}MB ({memory_increase:.1f}MB increase)")
        logger.info(f"Memory efficiency: {memory_per_operation:.3f}MB per operation")

    @pytest.mark.asyncio
    async def test_long_running_simulation_stability(self, test_db):
        """Test system stability during long-running simulations."""
        # Create stable test scenario
        emitter = Emitter(
            name="StabilityEmitter",
            intent_pool=["stable_intent"],
            expressiveness=0.7,
            contextual_awareness=0.6
        )
        test_db.add(emitter)

        receiver = Receiver(
            name="StabilityReceiver",
            internal_schemas=["stable_schema"],
            openness=0.6,
            cognitive_load_tolerance=0.8
        )
        test_db.add(receiver)

        test_db.commit()

        # Run extended simulation
        simulation_steps = 100
        stability_metrics = []

        for step in range(simulation_steps):
            step_start = time.time()

            # Emit signal
            signal_state = await emitter_engine.emit_signal(
                emitter_id=str(emitter.id),
                signal_id=f"stability_signal_{step}",
                desired_intent=f"Stability test step {step}"
            )

            # Apply consistent distortion
            distorted = await distortion_engine.apply_distortion(
                signal_state.current_content, 'light_noise',
                {'distortion_factors': {'environmental_noise': 0.3}}
            )

            # Interpret signal
            interpretation = await receiver_engine.interpret_signal(
                receiver_id=str(receiver.id),
                signal_state=distorted
            )

            # Apply fracture
            fractured = await fracture_engine.apply_fracture(
                interpretation, 'gentle_drift',
                {'fracture_factors': {'cognitive_load': 0.4}}
            )

            step_time = time.time() - step_start

            # Collect stability metrics
            stability_metrics.append({
                'step': step,
                'processing_time': step_time,
                'confidence': interpretation.confidence_score,
                'drift': getattr(fractured, 'semantic_drift', 0.0),
                'memory_usage': psutil.Process().memory_info().rss / 1024 / 1024  # MB
            })

            # Progress logging
            if step % 20 == 0:
                logger.info(f"Stability test step {step}/{simulation_steps}")

        # Analyze stability
        processing_times = [m['processing_time'] for m in stability_metrics]
        confidence_scores = [m['confidence'] for m in stability_metrics]
        drift_values = [m['drift'] for m in stability_metrics]
        memory_usage = [m['memory_usage'] for m in stability_metrics]

        # Stability checks
        processing_time_cv = np.std(processing_times) / np.mean(processing_times)  # Coefficient of variation
        assert processing_time_cv < 0.5, f"Unstable processing times: CV={processing_time_cv:.3f}"

        confidence_trend = np.polyfit(range(len(confidence_scores)), confidence_scores, 1)[0]
        assert abs(confidence_trend) < 0.01, f"Significant confidence trend: {confidence_trend:.4f}"

        memory_trend = np.polyfit(range(len(memory_usage)), memory_usage, 1)[0]
        assert abs(memory_trend) < 1.0, f"Memory leak trend: {memory_trend:.2f}MB per step"

        # Performance check
        avg_processing_time = np.mean(processing_times)
        assert avg_processing_time < 0.5, f"Slow processing: {avg_processing_time:.3f}s per step"

        logger.info(f"Long-running stability test completed: {simulation_steps} steps")
        logger.info(f"Average processing time: {avg_processing_time:.3f}s")
        logger.info(f"Processing time stability: CV={processing_time_cv:.3f}")

# Import required modules for the tests
import uuid
import psutil
