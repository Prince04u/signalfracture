"""
SIGNALFRACTURE Full Simulation Test Suite
Ultra-high complexity integration tests covering complete simulation workflows.
Tests end-to-end scenarios with real data, performance validation, and edge cases.
"""

import pytest
import asyncio
import time
from unittest.mock import Mock, patch, AsyncMock
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
import numpy as np
from concurrent.futures import ThreadPoolExecutor

from ..models import (
    Emitter, Receiver, Signal, Scenario, Interpretation,
    SimulationStatus, SignalType, InterpretationState
)
from ..schemas import (
    ScenarioCreate, EmitterCreate, ReceiverCreate, SignalCreate,
    ScenarioRunRequest
)
from ..services.simulation_service import SimulationService
from ..services.emitter_service import EmitterService
from ..services.receiver_service import ReceiverService
from ..services.signal_service import SignalService
from ..core.emitter_engine import emitter_engine, EmitterPerformanceMonitor
from ..core.receiver_engine import receiver_engine, ReceiverPerformanceMonitor
from ..core.signal_engine import signal_engine
from ..db import db_manager
from ..config import settings

# Test configuration
TEST_DB_URL = "sqlite:///:memory:"
TEST_SCENARIO_STEPS = 50
TEST_ENTITY_COUNT = 10

class TestFullSimulation:
    """Complete integration test suite for SIGNALFRACTURE simulation."""

    @pytest.fixture
    def test_db(self):
        """Create in-memory test database."""
        engine = create_engine(
            TEST_DB_URL,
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
    def simulation_service(self):
        """Create simulation service instance."""
        return SimulationService()

    @pytest.fixture
    def emitter_service(self):
        """Create emitter service instance."""
        return EmitterService()

    @pytest.fixture
    def receiver_service(self):
        """Create receiver service instance."""
        return ReceiverService()

    @pytest.fixture
    def signal_service(self):
        """Create signal service instance."""
        return SignalService()

    @pytest.fixture
    async def test_entities(self, test_db):
        """Create comprehensive test entities."""
        entities = {
            'emitters': [],
            'receivers': [],
            'signals': []
        }

        # Create diverse emitters
        emitter_configs = [
            {
                'name': f'Expert_Emitter_{i}',
                'type': 'expert',
                'intent_clarity': 0.9,
                'expressiveness': 0.8,
                'confidence_level': 0.95,
                'authority_level': 0.9
            }
            for i in range(TEST_ENTITY_COUNT // 2)
        ] + [
            {
                'name': f'Novice_Emitter_{i}',
                'type': 'novice',
                'intent_clarity': 0.5,
                'expressiveness': 0.7,
                'confidence_level': 0.6,
                'authority_level': 0.4
            }
            for i in range(TEST_ENTITY_COUNT // 2)
        ]

        for config in emitter_configs:
            emitter = Emitter(**config)
            test_db.add(emitter)
            entities['emitters'].append(emitter)

        # Create diverse receivers
        receiver_configs = [
            {
                'name': f'Analyst_Receiver_{i}',
                'type': 'analyst',
                'openness': 0.8,
                'cognitive_flexibility': 0.9,
                'schema_complexity': 15,
                'bias_profile': {'confirmation_bias': 0.3, 'anchoring_bias': 0.2}
            }
            for i in range(TEST_ENTITY_COUNT // 2)
        ] + [
            {
                'name': f'Layperson_Receiver_{i}',
                'type': 'layperson',
                'openness': 0.4,
                'cognitive_flexibility': 0.3,
                'schema_complexity': 5,
                'bias_profile': {'halo_effect': 0.6, 'false_consensus': 0.5}
            }
            for i in range(TEST_ENTITY_COUNT // 2)
        ]

        for config in receiver_configs:
            receiver = Receiver(**config)
            test_db.add(receiver)
            entities['receivers'].append(receiver)

        # Create signals linking emitters to receivers
        for i, emitter in enumerate(entities['emitters']):
            for j, receiver in enumerate(entities['receivers']):
                if (i + j) % 3 == 0:  # Create varied connectivity
                    signal = Signal(
                        name=f'Signal_E{i}_R{j}',
                        signal_type=SignalType.DIRECT if i % 2 == 0 else SignalType.AMBIGUOUS,
                        content={
                            'message': f'Test message from {emitter.name} to {receiver.name}',
                            'complexity': (i + j) / (len(entities['emitters']) + len(entities['receivers'])),
                            'emotional_content': 0.5 + 0.3 * np.sin(i + j)
                        },
                        intent={
                            'purpose': 'communication',
                            'expected_understanding': 0.7,
                            'urgency': 0.4 + 0.2 * np.cos(i)
                        },
                        ambiguity_level=0.2 + 0.3 * (i % 3) / 2,
                        compression_ratio=0.9 - 0.2 * (j % 2),
                        emotional_load=0.3 + 0.4 * np.sin(i * j),
                        emitter_id=emitter.id
                    )
                    test_db.add(signal)
                    entities['signals'].append(signal)

        test_db.commit()

        # Refresh entities
        for entity_list in entities.values():
            for entity in entity_list:
                test_db.refresh(entity)

        return entities

    @pytest.mark.asyncio
    async def test_complete_simulation_workflow(
        self, test_db, simulation_service, test_entities
    ):
        """Test complete simulation workflow from creation to completion."""
        # Create scenario
        scenario_data = ScenarioCreate(
            name="Test_Complete_Simulation",
            description="Full integration test scenario",
            max_timesteps=TEST_SCENARIO_STEPS,
            emitter_ids=[e.id for e in test_entities['emitters']],
            receiver_ids=[r.id for r in test_entities['receivers']],
            signal_ids=[s.id for s in test_entities['signals']]
        )

        scenario = await simulation_service.create_scenario(test_db, scenario_data)
        assert scenario.name == "Test_Complete_Simulation"
        assert scenario.status == SimulationStatus.CREATED
        assert scenario.max_timesteps == TEST_SCENARIO_STEPS

        # Start simulation
        run_request = ScenarioRunRequest(
            scenario_id=scenario.id,
            steps=TEST_SCENARIO_STEPS,
            real_time=False
        )

        start_time = time.time()
        run_response = await simulation_service.run_scenario(test_db, run_request, Mock())
        simulation_time = time.time() - start_time

        assert run_response.success == True
        assert run_response.scenario_id == scenario.id

        # Wait for simulation to complete (in real implementation, this would be async)
        await asyncio.sleep(0.1)  # Brief pause for processing

        # Verify simulation completion
        updated_scenario = await simulation_service.get_scenario(test_db, str(scenario.id))
        assert updated_scenario.status in [SimulationStatus.COMPLETED, SimulationStatus.RUNNING]

        # Verify interpretations were created
        interpretations = test_db.query(Interpretation).filter(
            Interpretation.scenario_id == scenario.id
        ).all()

        assert len(interpretations) > 0

        # Verify performance metrics
        assert simulation_time < 30.0  # Should complete within 30 seconds

        # Verify data integrity
        for interp in interpretations:
            assert interp.confidence_score >= 0.0 and interp.confidence_score <= 1.0
            assert interp.semantic_drift >= 0.0
            assert isinstance(interp.reconstructed_meaning, dict)
            assert interp.processing_time >= 0.0

    @pytest.mark.asyncio
    async def test_simulation_performance_scaling(
        self, test_db, simulation_service
    ):
        """Test simulation performance with varying entity counts."""
        entity_counts = [5, 10, 20]
        performance_results = {}

        for count in entity_counts:
            # Create entities
            emitters = []
            receivers = []
            signals = []

            for i in range(count):
                emitter = Emitter(
                    name=f'Perf_Emitter_{i}',
                    intent_clarity=0.7,
                    expressiveness=0.6,
                    confidence_level=0.8,
                    authority_level=0.7
                )
                test_db.add(emitter)
                emitters.append(emitter)

                receiver = Receiver(
                    name=f'Perf_Receiver_{i}',
                    openness=0.6,
                    cognitive_flexibility=0.7,
                    schema_complexity=10
                )
                test_db.add(receiver)
                receivers.append(receiver)

            # Create some signals
            for i in range(min(count, 10)):  # Limit signals for performance
                signal = Signal(
                    name=f'Perf_Signal_{i}',
                    content={'test': f'performance_test_{i}'},
                    emitter_id=emitters[i % len(emitters)].id
                )
                test_db.add(signal)
                signals.append(signal)

            test_db.commit()

            # Create scenario
            scenario = await simulation_service.create_scenario(
                test_db,
                ScenarioCreate(
                    name=f'Perf_Test_{count}',
                    max_timesteps=min(count * 2, 20),  # Scale timesteps with entity count
                    emitter_ids=[e.id for e in emitters],
                    receiver_ids=[r.id for r in receivers],
                    signal_ids=[s.id for s in signals]
                )
            )

            # Run simulation and measure performance
            start_time = time.time()

            run_request = ScenarioRunRequest(
                scenario_id=scenario.id,
                steps=min(count * 2, 20),
                real_time=False
            )

            await simulation_service.run_scenario(test_db, run_request, Mock())

            # Wait for completion
            await asyncio.sleep(0.1)

            execution_time = time.time() - start_time

            performance_results[count] = {
                'execution_time': execution_time,
                'entities': count,
                'efficiency': execution_time / count if count > 0 else 0
            }

            # Verify scaling properties
            if count > 5:
                prev_efficiency = performance_results[5]['efficiency']
                current_efficiency = performance_results[count]['efficiency']

                # Efficiency should not degrade more than linearly
                efficiency_ratio = current_efficiency / prev_efficiency
                entity_ratio = count / 5

                assert efficiency_ratio <= entity_ratio * 2.0, \
                    f"Performance scaling issue: {efficiency_ratio} vs {entity_ratio}"

    @pytest.mark.asyncio
    async def test_simulation_error_handling(
        self, test_db, simulation_service
    ):
        """Test simulation error handling and recovery."""
        # Test with invalid scenario
        with pytest.raises(ValueError):
            await simulation_service.run_scenario(
                test_db,
                ScenarioRunRequest(scenario_id="invalid-id", steps=10),
                Mock()
            )

        # Test with empty scenario
        empty_scenario = await simulation_service.create_scenario(
            test_db,
            ScenarioCreate(
                name="Empty_Test",
                max_timesteps=10,
                emitter_ids=[],
                receiver_ids=[],
                signal_ids=[]
            )
        )

        # Should handle empty scenario gracefully
        run_response = await simulation_service.run_scenario(
            test_db,
            ScenarioRunRequest(scenario_id=empty_scenario.id, steps=5),
            Mock()
        )

        assert run_response.success == True

        # Test simulation interruption
        active_scenario = await simulation_service.create_scenario(
            test_db,
            ScenarioCreate(
                name="Interrupt_Test",
                max_timesteps=100,  # Long simulation
                emitter_ids=[],  # Empty for speed
                receiver_ids=[],
                signal_ids=[]
            )
        )

        await simulation_service.run_scenario(
            test_db,
            ScenarioRunRequest(scenario_id=active_scenario.id, steps=100),
            Mock()
        )

        # Cancel simulation
        cancelled = await simulation_service.cancel_simulation(str(active_scenario.id))
        assert cancelled == True

    @pytest.mark.asyncio
    async def test_signal_processing_accuracy(
        self, test_db, signal_service
    ):
        """Test signal processing accuracy and distortion handling."""
        # Create test signal with known properties
        test_signal = await signal_service.create_signal(
            test_db,
            SignalCreate(
                name="Accuracy_Test_Signal",
                signal_type=SignalType.DIRECT,
                content={
                    'original_message': 'This is a test message for accuracy validation',
                    'precision_data': [1.23456, 2.78901, 3.45678],
                    'complex_structure': {
                        'nested': {
                            'deeply': {
                                'embedded': 'data'
                            }
                        }
                    }
                },
                intent={
                    'purpose': 'accuracy_test',
                    'expected_precision': 0.95,
                    'required_integrity': 0.9
                },
                ambiguity_level=0.1,  # Low ambiguity
                compression_ratio=0.95,  # Minimal compression
                emotional_load=0.2,
                emitter_id="test-emitter-id"  # Mock ID
            )
        )

        # Process signal through engine
        processed_signal = await signal_engine.process_signal(
            test_signal, "test-scenario", 1
        )

        # Verify signal integrity
        assert processed_signal.name == test_signal.name
        assert 'original_message' in processed_signal.content
        assert isinstance(processed_signal.content['precision_data'], list)

        # Check distortion bounds
        assert processed_signal.ambiguity_level >= test_signal.ambiguity_level
        assert processed_signal.compression_ratio <= test_signal.compression_ratio

        # Verify processing metadata
        assert hasattr(processed_signal, 'propagation_path')
        assert isinstance(processed_signal.propagation_path, list)

    @pytest.mark.asyncio
    async def test_interpretation_consistency(
        self, test_db, simulation_service, test_entities
    ):
        """Test interpretation consistency across multiple runs."""
        # Create scenario
        scenario = await simulation_service.create_scenario(
            test_db,
            ScenarioCreate(
                name="Consistency_Test",
                max_timesteps=10,
                emitter_ids=[e.id for e in test_entities['emitters'][:3]],
                receiver_ids=[r.id for r in test_entities['receivers'][:3]],
                signal_ids=[s.id for s in test_entities['signals'][:2]]
            )
        )

        # Run simulation multiple times
        results = []
        for run in range(3):
            # Reset scenario
            scenario.current_timestep = 0
            scenario.status = SimulationStatus.CREATED
            test_db.commit()

            # Run simulation
            await simulation_service.run_scenario(
                test_db,
                ScenarioRunRequest(scenario_id=scenario.id, steps=10),
                Mock()
            )

            await asyncio.sleep(0.1)  # Allow processing

            # Collect results
            interpretations = test_db.query(Interpretation).filter(
                Interpretation.scenario_id == scenario.id
            ).all()

            results.append({
                'run': run,
                'interpretation_count': len(interpretations),
                'avg_confidence': np.mean([i.confidence_score for i in interpretations]) if interpretations else 0,
                'avg_misalignment': np.mean([i.misalignment_vector.get('overall', 0) for i in interpretations]) if interpretations else 0
            })

        # Verify consistency
        confidences = [r['avg_confidence'] for r in results]
        misalignments = [r['avg_misalignment'] for r in results]

        # Check confidence consistency (low variance)
        if len(confidences) > 1:
            confidence_variance = np.var(confidences)
            assert confidence_variance < 0.1, f"Confidence variance too high: {confidence_variance}"

        # Check misalignment consistency
        if len(misalignments) > 1:
            misalignment_variance = np.var(misalignments)
            assert misalignment_variance < 0.2, f"Misalignment variance too high: {misalignment_variance}"

    @pytest.mark.asyncio
    async def test_memory_efficiency(
        self, test_db, simulation_service
    ):
        """Test simulation memory efficiency with large datasets."""
        # Create large number of entities
        large_entity_count = 50

        emitters = []
        receivers = []
        signals = []

        for i in range(large_entity_count):
            emitter = Emitter(
                name=f'Memory_Emitter_{i}',
                intent_clarity=0.7,
                expressiveness=0.6,
                confidence_level=0.8
            )
            test_db.add(emitter)
            emitters.append(emitter)

            receiver = Receiver(
                name=f'Memory_Receiver_{i}',
                openness=0.6,
                cognitive_flexibility=0.7,
                schema_complexity=10
            )
            test_db.add(receiver)
            receivers.append(receiver)

        # Create signals (sparse connectivity for memory efficiency)
        for i in range(0, large_entity_count, 5):  # Every 5th emitter
            signal = Signal(
                name=f'Memory_Signal_{i}',
                content={'test': f'memory_test_{i}'},
                emitter_id=emitters[i].id
            )
            test_db.add(signal)
            signals.append(signal)

        test_db.commit()

        # Monitor memory usage during simulation
        import psutil
        import os

        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB

        # Create and run simulation
        scenario = await simulation_service.create_scenario(
            test_db,
            ScenarioCreate(
                name="Memory_Test",
                max_timesteps=20,
                emitter_ids=[e.id for e in emitters],
                receiver_ids=[r.id for r in receivers],
                signal_ids=[s.id for s in signals]
            )
        )

        await simulation_service.run_scenario(
            test_db,
            ScenarioRunRequest(scenario_id=scenario.id, steps=20),
            Mock()
        )

        await asyncio.sleep(0.1)

        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory

        # Assert memory efficiency (should not increase by more than 100MB for this test)
        assert memory_increase < 100.0, f"Memory increase too high: {memory_increase}MB"

        # Verify simulation completed successfully
        updated_scenario = await simulation_service.get_scenario(test_db, str(scenario.id))
        assert updated_scenario.status == SimulationStatus.COMPLETED

    @pytest.mark.asyncio
    async def test_concurrent_simulations(
        self, test_db, simulation_service
    ):
        """Test running multiple simulations concurrently."""
        concurrent_scenarios = 3
        scenarios = []

        # Create multiple scenarios
        for i in range(concurrent_scenarios):
            scenario = await simulation_service.create_scenario(
                test_db,
                ScenarioCreate(
                    name=f'Concurrent_Test_{i}',
                    max_timesteps=10,
                    emitter_ids=[],  # Empty for speed
                    receiver_ids=[],
                    signal_ids=[]
                )
            )
            scenarios.append(scenario)

        # Run all simulations concurrently
        start_time = time.time()

        run_tasks = []
        for scenario in scenarios:
            run_request = ScenarioRunRequest(
                scenario_id=scenario.id,
                steps=10,
                real_time=False
            )
            task = simulation_service.run_scenario(test_db, run_request, Mock())
            run_tasks.append(task)

        results = await asyncio.gather(*run_tasks, return_exceptions=True)
        total_time = time.time() - start_time

        # Verify all simulations completed successfully
        successful_runs = sum(1 for r in results if not isinstance(r, Exception) and r.success)
        assert successful_runs == concurrent_scenarios

        # Verify reasonable total execution time (should be less than sequential)
        expected_sequential_time = concurrent_scenarios * 5.0  # 5 seconds per simulation
        assert total_time < expected_sequential_time, \
            f"Concurrent execution too slow: {total_time}s vs expected < {expected_sequential_time}s"

    @pytest.mark.asyncio
    async def test_engine_performance_monitoring(
        self, test_db, simulation_service, test_entities
    ):
        """Test performance monitoring and metrics collection."""
        # Create scenario
        scenario = await simulation_service.create_scenario(
            test_db,
            ScenarioCreate(
                name="Monitoring_Test",
                max_timesteps=20,
                emitter_ids=[e.id for e in test_entities['emitters'][:2]],
                receiver_ids=[r.id for r in test_entities['receivers'][:2]],
                signal_ids=[s.id for s in test_entities['signals'][:1]]
            )
        )

        # Run simulation
        await simulation_service.run_scenario(
            test_db,
            ScenarioRunRequest(scenario_id=scenario.id, steps=20),
            Mock()
        )

        await asyncio.sleep(0.1)

        # Check performance monitoring data
        sim_perf = await simulation_service._SimulationService__performance_monitor.get_simulation_performance(
            str(scenario.id)
        )

        assert 'total_steps' in sim_perf
        assert 'total_duration' in sim_perf
        assert 'total_interpretations' in sim_perf
        assert sim_perf['total_steps'] == 20
        assert sim_perf['total_duration'] > 0
        assert sim_perf['performance_rating'] in ['excellent', 'good', 'fair', 'poor']

        # Check emitter performance monitoring
        for emitter in test_entities['emitters'][:2]:
            emitter_perf = await emitter_service.get_emitter_stats(test_db, str(emitter.id))
            assert 'performance_stats' in emitter_perf
            assert 'total_emissions' in emitter_perf['performance_stats']

        # Check receiver performance monitoring
        for receiver in test_entities['receivers'][:2]:
            receiver_perf = await receiver_service.get_receiver_stats(test_db, str(receiver.id))
            assert 'performance_stats' in receiver_perf
            assert 'total_interpretations' in receiver_perf['performance_stats']

    @pytest.mark.asyncio
    async def test_data_integrity_and_validation(
        self, test_db, simulation_service, test_entities
    ):
        """Test data integrity and validation throughout simulation."""
        # Create scenario
        scenario = await simulation_service.create_scenario(
            test_db,
            ScenarioCreate(
                name="Integrity_Test",
                max_timesteps=15,
                emitter_ids=[e.id for e in test_entities['emitters'][:3]],
                receiver_ids=[r.id for r in test_entities['receivers'][:3]],
                signal_ids=[s.id for s in test_entities['signals'][:2]]
            )
        )

        # Run simulation
        await simulation_service.run_scenario(
            test_db,
            ScenarioRunRequest(scenario_id=scenario.id, steps=15),
            Mock()
        )

        await asyncio.sleep(0.1)

        # Verify data integrity
        interpretations = test_db.query(Interpretation).filter(
            Interpretation.scenario_id == scenario.id
        ).all()

        for interp in interpretations:
            # Validate required fields
            assert interp.id is not None
            assert interp.receiver_id is not None
            assert interp.signal_id is not None
            assert interp.scenario_id == scenario.id
            assert interp.timestep >= 0 and interp.timestep <= 15
            assert interp.state in InterpretationState

            # Validate numeric constraints
            assert 0.0 <= interp.confidence_score <= 1.0
            assert interp.semantic_drift >= 0.0
            assert interp.processing_time >= 0.0

            # Validate complex data structures
            assert isinstance(interp.reconstructed_meaning, dict)
            assert isinstance(interp.misalignment_vector, dict)
            assert isinstance(interp.fracture_indicators, dict)
            assert isinstance(interp.emotional_response, dict)

            # Validate misalignment vector structure
            misalignment = interp.misalignment_vector
            required_keys = ['semantic', 'pragmatic', 'emotional', 'contextual', 'overall']
            for key in required_keys:
                assert key in misalignment
                assert 0.0 <= misalignment[key] <= 1.0

            # Validate fracture indicators
            fracture = interp.fracture_indicators
            required_fracture_keys = ['fracture_risk', 'confidence_instability', 'semantic_drift']
            for key in required_fracture_keys:
                assert key in fracture
                assert 0.0 <= fracture[key] <= 1.0

        # Verify scenario metrics integrity
        assert scenario.global_metrics is not None
        assert 'total_interpretations' in scenario.global_metrics
        assert scenario.global_metrics['total_interpretations'] == len(interpretations)

        # Verify analytics snapshots integrity
        from ..models import AnalyticsSnapshot
        snapshots = test_db.query(AnalyticsSnapshot).filter(
            AnalyticsSnapshot.scenario_id == scenario.id
        ).order_by(AnalyticsSnapshot.timestep).all()

        for snapshot in snapshots:
            assert snapshot.timestep >= 0
            assert 0.0 <= snapshot.misalignment_index <= 1.0
            assert snapshot.semantic_entropy >= 0.0
            assert 0.0 <= snapshot.fracture_depth <= 1.0
            assert snapshot.alignment_half_life >= 0.0

    @pytest.mark.asyncio
    async def test_simulation_recovery_and_checkpointing(
        self, test_db, simulation_service, test_entities
    ):
        """Test simulation recovery from checkpoints and error recovery."""
        # Create scenario
        scenario = await simulation_service.create_scenario(
            test_db,
            ScenarioCreate(
                name="Recovery_Test",
                max_timesteps=30,
                emitter_ids=[e.id for e in test_entities['emitters'][:2]],
                receiver_ids=[r.id for r in test_entities['receivers'][:2]],
                signal_ids=[s.id for s in test_entities['signals'][:1]]
            )
        )

        # Run simulation for partial completion
        await simulation_service.run_scenario(
            test_db,
            ScenarioRunRequest(scenario_id=scenario.id, steps=10),
            Mock()
        )

        await asyncio.sleep(0.1)

        # Verify partial completion
        partial_scenario = await simulation_service.get_scenario(test_db, str(scenario.id))
        assert partial_scenario.current_timestep == 10

        # Get checkpoint data
        checkpoint_data = await simulation_service.get_scenario_state(
            test_db, str(scenario.id), 10
        )

        assert checkpoint_data.scenario.current_timestep == 10
        assert len(checkpoint_data.interpretations) > 0

        # Resume simulation from checkpoint
        await simulation_service.run_scenario(
            test_db,
            ScenarioRunRequest(scenario_id=scenario.id, steps=20),  # Run remaining steps
            Mock()
        )

        await asyncio.sleep(0.1)

        # Verify full completion
        final_scenario = await simulation_service.get_scenario(test_db, str(scenario.id))
        assert final_scenario.current_timestep == 30
        assert final_scenario.status == SimulationStatus.COMPLETED

        # Verify continuous interpretation data
        all_interpretations = test_db.query(Interpretation).filter(
            Interpretation.scenario_id == scenario.id
        ).order_by(Interpretation.timestep).all()

        # Check for continuous timesteps
        timesteps = [interp.timestep for interp in all_interpretations]
        expected_timesteps = list(range(1, 31))  # Timesteps 1-30

        # Allow for some flexibility in interpretation generation
        covered_timesteps = set(timesteps)
        coverage_ratio = len(covered_timesteps) / 30.0
        assert coverage_ratio > 0.8, f"Timestep coverage too low: {coverage_ratio}"

    @pytest.mark.parametrize("entity_count", [1, 5, 10])
    @pytest.mark.asyncio
    async def test_simulation_scalability_parametrized(
        self, test_db, simulation_service, entity_count
    ):
        """Parametrized test for simulation scalability."""
        # Create entities
        emitters = []
        receivers = []
        signals = []

        for i in range(entity_count):
            emitter = Emitter(
                name=f'Scale_Emitter_{i}',
                intent_clarity=0.7,
                expressiveness=0.6,
                confidence_level=0.8
            )
            test_db.add(emitter)
            emitters.append(emitter)

            receiver = Receiver(
                name=f'Scale_Receiver_{i}',
                openness=0.6,
                cognitive_flexibility=0.7,
                schema_complexity=10
            )
            test_db.add(receiver)
            receivers.append(receiver)

        # Create signals
        for emitter in emitters[:min(entity_count, 5)]:  # Limit signals
            signal = Signal(
                name=f'Scale_Signal_{emitter.name}',
                content={'test': f'scalability_test_{emitter.name}'},
                emitter_id=emitter.id
            )
            test_db.add(signal)
            signals.append(signal)

        test_db.commit()

        # Create and run scenario
        scenario = await simulation_service.create_scenario(
            test_db,
            ScenarioCreate(
                name=f'Scalability_Test_{entity_count}',
                max_timesteps=min(entity_count * 2, 20),
                emitter_ids=[e.id for e in emitters],
                receiver_ids=[r.id for r in receivers],
                signal_ids=[s.id for s in signals]
            )
        )

        start_time = time.time()

        await simulation_service.run_scenario(
            test_db,
            ScenarioRunRequest(scenario_id=scenario.id, steps=min(entity_count * 2, 20)),
            Mock()
        )

        await asyncio.sleep(0.1)

        execution_time = time.time() - start_time

        # Verify performance scales reasonably
        max_expected_time = entity_count * 2.0  # 2 seconds per entity (generous)
        assert execution_time < max_expected_time, \
            f"Execution time too high for {entity_count} entities: {execution_time}s"

        # Verify completion
        final_scenario = await simulation_service.get_scenario(test_db, str(scenario.id))
        assert final_scenario.status == SimulationStatus.COMPLETED
