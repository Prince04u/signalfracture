"""
SIGNALFRACTURE Distortion & Fracture Integration Test Suite
Ultra-high complexity integration tests covering distortion and fracture mechanics,
cascading effects, and system-wide impact analysis.
"""

import pytest
import asyncio
import time
import numpy as np
from unittest.mock import Mock, patch, AsyncMock
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
import math
from concurrent.futures import ThreadPoolExecutor, as_completed

from ..models import Signal, Interpretation, SignalType
from ..core.distortion_engine import distortion_engine, DistortionType, DistortionSeverity
from ..core.fracture_engine import fracture_engine, FractureType, FractureSeverity
from ..core.signal_engine import signal_engine
from ..core.emitter_engine import emitter_engine
from ..core.receiver_engine import receiver_engine
from ..db import db_manager
from ..config import settings

# Test configuration
TEST_SCENARIO_ID = "test_scenario_distortion_fracture"
TEST_ENTITY_COUNT = 20
TEST_ITERATIONS = 50

class TestDistortionFractureIntegration:
    """Comprehensive integration test suite for distortion and fracture mechanics."""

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
    async def test_signal_chain(self, test_db):
        """Create a complex signal chain for testing."""
        # Create original signal
        original_signal = Signal(
            name="Integration_Test_Signal",
            signal_type=SignalType.DIRECT,
            content={
                'message': 'This is a test signal for distortion and fracture analysis',
                'complexity_score': 0.7,
                'emotional_valence': 0.5,
                'confidence_level': 0.9,
                'semantic_layers': ['surface', 'intermediate', 'deep'],
                'pragmatic_context': 'formal_communication',
                'numerical_data': [1.0, 2.0, 3.0, 4.0, 5.0],
                'structural_elements': {
                    'header': 'Test Header',
                    'body': 'Test Body Content',
                    'footer': 'Test Footer'
                }
            },
            intent={
                'purpose': 'integration_testing',
                'expected_understanding': 0.8,
                'communication_goal': 'accurate_transmission',
                'context_importance': 0.6
            },
            ambiguity_level=0.1,
            compression_ratio=1.0,
            emotional_load=0.3,
            emitter_id="test_emitter"
        )

        test_db.add(original_signal)
        test_db.commit()
        test_db.refresh(original_signal)

        return original_signal

    @pytest.fixture
    async def test_interpretation_chain(self, test_db, test_signal_chain):
        """Create interpretation chain for fracture testing."""
        interpretations = []

        # Create multiple interpretations with varying characteristics
        for i in range(5):
            interpretation = Interpretation(
                receiver_id=f"test_receiver_{i}",
                signal_id=test_signal_chain.id,
                scenario_id=TEST_SCENARIO_ID,
                timestep=i,
                state='initial',
                reconstructed_meaning={
                    'core_meaning': {
                        'primary_interpretation': f'Interpretation variant {i}',
                        'confidence': max(0.1, 0.9 - i * 0.1),
                        'semantic_alignment': 0.8 - i * 0.05,
                        'contextual_fit': 0.7 + i * 0.05
                    },
                    'alternative_interpretations': [
                        f'Alternative {j} for interpretation {i}' for j in range(3)
                    ],
                    'emotional_response': {
                        'valence': 0.5 + 0.1 * np.sin(i),
                        'arousal': 0.3 + 0.2 * np.cos(i),
                        'dominance': 0.6 - i * 0.05
                    },
                    'processing_metadata': {
                        'processing_time': 0.1 + i * 0.02,
                        'cognitive_load': 0.2 + i * 0.1,
                        'attention_level': 0.8 - i * 0.05
                    }
                },
                confidence_score=max(0.1, 0.9 - i * 0.1),
                processing_steps=[
                    {'phase': 'initial_processing', 'timestamp': time.time()},
                    {'phase': 'schema_application', 'timestamp': time.time()},
                    {'phase': 'meaning_reconstruction', 'timestamp': time.time()}
                ],
                bias_applications=[],
                schema_matches=[],
                misalignment_vector={
                    'semantic': i * 0.05,
                    'pragmatic': i * 0.03,
                    'emotional': i * 0.02,
                    'contextual': i * 0.04,
                    'overall': i * 0.035
                },
                semantic_drift=i * 0.1,
                fracture_indicators={
                    'semantic_drift': i * 0.1,
                    'confidence_instability': i * 0.05,
                    'processing_complexity': 5 + i,
                    'bias_overload': i * 0.2,
                    'fracture_risk': i * 0.08
                },
                emotional_response={
                    'valence': 0.5 + 0.1 * np.sin(i),
                    'arousal': 0.3 + 0.2 * np.cos(i),
                    'stress': i * 0.1,
                    'satisfaction': max(0.1, 0.8 - i * 0.1)
                },
                cognitive_load=0.2 + i * 0.1,
                processing_time=0.1 + i * 0.02
            )

            test_db.add(interpretation)
            interpretations.append(interpretation)

        test_db.commit()

        for interp in interpretations:
            test_db.refresh(interp)

        return interpretations

    @pytest.mark.asyncio
    async def test_distortion_cascade_effects(
        self, test_db, test_signal_chain
    ):
        """Test cascading distortion effects through signal processing."""
        # Apply initial distortion
        initial_distortion = await distortion_engine.apply_distortion(
            test_signal_chain,
            'light_noise',
            {'distortion_factors': {'environmental_noise': 0.3}}
        )

        # Apply secondary distortion
        secondary_distortion = await distortion_engine.apply_distortion(
            initial_distortion,
            'heavy_compression',
            {'distortion_factors': {'signal_complexity': 0.8}}
        )

        # Apply tertiary distortion
        final_distortion = await distortion_engine.apply_distortion(
            secondary_distortion,
            'semantic_ambiguity',
            {'distortion_factors': {'temporal_instability': 0.5}}
        )

        # Verify cascade effects
        assert final_distortion.ambiguity_level > initial_distortion.ambiguity_level
        assert final_distortion.compression_ratio < initial_distortion.compression_ratio
        assert len(getattr(final_distortion, 'distortion_history', [])) >= 3

        # Analyze cumulative impact
        impact_analysis = await distortion_engine.analyze_distortion_impact(
            test_signal_chain, final_distortion
        )

        assert impact_analysis['ambiguity_increase'] > 0
        assert impact_analysis['compression_change'] < 0
        assert 'content_preservation' in impact_analysis
        assert 'information_loss' in impact_analysis

    @pytest.mark.asyncio
    async def test_fracture_progression_analysis(
        self, test_db, test_interpretation_chain
    ):
        """Test fracture progression through interpretation chain."""
        original_interpretations = test_interpretation_chain.copy()
        fractured_chain = []

        # Apply progressive fracture to each interpretation
        for i, interpretation in enumerate(original_interpretations):
            # Choose fracture based on position in chain
            if i < 2:
                fracture_profile = 'gentle_drift'
            elif i < 4:
                fracture_profile = 'radial_fracture'
            else:
                fracture_profile = 'sudden_collapse'

            fractured = await fracture_engine.apply_fracture(
                interpretation,
                fracture_profile,
                {
                    'fracture_factors': {
                        'cognitive_load': 0.2 + i * 0.1,
                        'temporal_pressure': i * 0.05,
                        'social_pressure': i * 0.03
                    }
                }
            )

            fractured_chain.append(fractured)

        # Analyze fracture progression
        progression_analysis = await self._analyze_fracture_progression(
            original_interpretations, fractured_chain
        )

        assert progression_analysis['total_fractures'] > 0
        assert 'confidence_degradation' in progression_analysis
        assert 'semantic_drift_accumulation' in progression_analysis
        assert 'collapse_probability' in progression_analysis

    @pytest.mark.asyncio
    async def test_distortion_fracture_interaction(
        self, test_db, test_signal_chain, test_interpretation_chain
    ):
        """Test interaction between distortion and fracture mechanics."""
        # First distort the signal
        distorted_signal = await distortion_engine.apply_distortion(
            test_signal_chain,
            'cascade_failure',  # Complex distortion profile
            {'distortion_factors': {'environmental_noise': 0.7, 'signal_complexity': 0.8}}
        )

        # Then test interpretation under distorted conditions
        distorted_interpretations = []
        for interpretation in test_interpretation_chain:
            # Simulate interpretation of distorted signal
            distorted_interp = interpretation

            # Apply distortion effects to interpretation
            distortion_penalty = distorted_signal.ambiguity_level * 0.3
            distorted_interp.confidence_score = max(0.0, distorted_interp.confidence_score - distortion_penalty)

            compression_penalty = (1.0 - distorted_signal.compression_ratio) * 0.2
            distorted_interp.semantic_drift += compression_penalty

            distorted_interpretations.append(distorted_interp)

        # Apply fracture to distorted interpretations
        fractured_distorted = []
        for interp in distorted_interpretations:
            if interp.confidence_score < 0.3:  # High distortion leads to fracture
                fractured = await fracture_engine.apply_fracture(
                    interp,
                    'sudden_collapse',
                    {'fracture_factors': {'cognitive_load': 0.8}}
                )
            else:
                fractured = interp

            fractured_distorted.append(fractured)

        # Analyze interaction effects
        interaction_analysis = await self._analyze_distortion_fracture_interaction(
            test_interpretation_chain, distorted_interpretations, fractured_distorted
        )

        assert interaction_analysis['distortion_fracture_correlation'] > 0
        assert 'cascade_events' in interaction_analysis
        assert 'system_stability_impact' in interaction_analysis

    @pytest.mark.asyncio
    async def test_performance_under_distortion_fracture_load(
        self, test_db
    ):
        """Test system performance under heavy distortion and fracture load."""
        # Create multiple signals for batch processing
        signals = []
        for i in range(TEST_ENTITY_COUNT):
            signal = Signal(
                name=f'Performance_Signal_{i}',
                signal_type=SignalType.AMBIGUOUS,
                content={
                    'test_data': f'performance_test_{i}',
                    'complexity': 0.5 + 0.3 * np.sin(i),
                    'noise_level': 0.1 + 0.2 * np.cos(i)
                },
                intent={'purpose': 'performance_testing'},
                ambiguity_level=0.2 + 0.3 * (i % 3) / 2,
                compression_ratio=0.8 + 0.1 * (i % 5) / 4,
                emotional_load=0.3 + 0.4 * np.sin(i * 0.5),
                emitter_id=f"perf_emitter_{i}"
            )
            test_db.add(signal)
            signals.append(signal)

        test_db.commit()

        # Batch apply distortions
        start_time = time.time()
        distorted_signals = await distortion_engine.batch_apply_distortion(
            signals,
            'light_noise',
            {'distortion_factors': {'environmental_noise': 0.4}}
        )
        distortion_time = time.time() - start_time

        # Create interpretations for fracture testing
        interpretations = []
        for i, signal in enumerate(distorted_signals):
            if isinstance(signal, Exception):
                continue

            interpretation = Interpretation(
                receiver_id=f"perf_receiver_{i}",
                signal_id=signal.id,
                scenario_id=TEST_SCENARIO_ID,
                timestep=i % 10,
                confidence_score=max(0.1, 0.8 - signal.ambiguity_level),
                semantic_drift=signal.ambiguity_level * 0.5,
                reconstructed_meaning={'test': f'interpretation_{i}'},
                processing_steps=[],
                bias_applications=[],
                schema_matches=[],
                misalignment_vector={'overall': signal.ambiguity_level * 0.3},
                fracture_indicators={'fracture_risk': signal.ambiguity_level * 0.4},
                emotional_response={'stress': signal.ambiguity_level * 0.6},
                cognitive_load=0.3 + signal.ambiguity_level * 0.4,
                processing_time=0.05 + signal.ambiguity_level * 0.1
            )
            interpretations.append(interpretation)

        # Batch apply fractures
        fracture_start_time = time.time()
        fractured_interpretations = await fracture_engine.batch_apply_fracture(
            interpretations,
            'gentle_drift',
            {'fracture_factors': {'cognitive_load': 0.5}}
        )
        fracture_time = time.time() - fracture_start_time

        # Performance assertions
        total_time = distortion_time + fracture_time
        max_expected_time = TEST_ENTITY_COUNT * 0.1  # 100ms per entity generous limit

        assert total_time < max_expected_time, \
            f"Performance too slow: {total_time:.2f}s for {TEST_ENTITY_COUNT} entities"

        # Verify processing integrity
        successful_distortions = sum(1 for s in distorted_signals if not isinstance(s, Exception))
        successful_fractures = sum(1 for f in fractured_interpretations if not isinstance(f, Exception))

        assert successful_distortions >= TEST_ENTITY_COUNT * 0.9, \
            f"Too many distortion failures: {successful_distortions}/{TEST_ENTITY_COUNT}"

        assert successful_fractures >= len(interpretations) * 0.9, \
            f"Too many fracture failures: {successful_fractures}/{len(interpretations)}"

    @pytest.mark.asyncio
    async def test_system_resilience_under_extreme_conditions(
        self, test_db
    ):
        """Test system resilience under extreme distortion and fracture conditions."""
        # Create signal under extreme conditions
        extreme_signal = Signal(
            name="Extreme_Conditions_Signal",
            signal_type=SignalType.FRACTURED,
            content={
                'extreme_complexity': 'x' * 10000,  # Very large content
                'nested_structure': self._create_extreme_nested_structure(5),  # Deep nesting
                'numerical_extremes': [float('inf'), float('-inf'), float('nan')],
                'circular_references': {},  # Will create circular refs
            },
            intent={'purpose': 'extreme_testing'},
            ambiguity_level=0.95,  # Maximum ambiguity
            compression_ratio=0.1,  # Maximum compression
            emotional_load=0.95,  # Maximum emotional load
            emitter_id="extreme_emitter"
        )

        # Add circular reference for testing
        extreme_signal.content['circular_references']['self'] = extreme_signal.content

        test_db.add(extreme_signal)
        test_db.commit()

        # Test distortion under extreme conditions
        try:
            distorted_extreme = await distortion_engine.apply_distortion(
                extreme_signal,
                'cascade_failure',
                {'distortion_factors': {'environmental_noise': 1.0, 'signal_complexity': 1.0}}
            )

            # Should handle extreme conditions gracefully
            assert distorted_extreme.ambiguity_level <= 1.0
            assert distorted_extreme.compression_ratio >= 0.1

        except Exception as e:
            # System should fail gracefully, not crash
            assert "graceful degradation" in str(e) or "extreme conditions" in str(e).lower()

        # Test fracture under extreme conditions
        extreme_interpretation = Interpretation(
            receiver_id="extreme_receiver",
            signal_id=extreme_signal.id,
            scenario_id=TEST_SCENARIO_ID,
            timestep=0,
            confidence_score=0.05,  # Very low confidence
            semantic_drift=0.9,  # Very high drift
            reconstructed_meaning={'extreme': 'conditions'},
            processing_steps=[],
            bias_applications=[],
            schema_matches=[],
            misalignment_vector={'overall': 0.95},
            fracture_indicators={'fracture_risk': 0.95},
            emotional_response={'stress': 0.95},
            cognitive_load=0.95,
            processing_time=0.001
        )

        try:
            fractured_extreme = await fracture_engine.apply_fracture(
                extreme_interpretation,
                'cascade_catastrophe',
                {'fracture_factors': {'cognitive_load': 1.0, 'temporal_pressure': 1.0}}
            )

            # Should either collapse or handle gracefully
            assert fractured_extreme.state in ['collapsed', 'initial', 'biased', 'misaligned']

        except Exception as e:
            # System should fail gracefully
            assert "graceful" in str(e).lower() or "extreme" in str(e).lower()

    @pytest.mark.asyncio
    async def test_adaptive_distortion_fracture_responses(
        self, test_db, test_signal_chain, test_interpretation_chain
    ):
        """Test adaptive responses to distortion and fracture patterns."""
        # Simulate adaptive learning scenario
        adaptation_rounds = 5
        adaptation_history = []

        current_signal = test_signal_chain
        current_interpretations = test_interpretation_chain

        for round_num in range(adaptation_rounds):
            # Apply adaptive distortion based on previous performance
            adaptive_context = {
                'distortion_factors': {
                    'environmental_noise': 0.2 + round_num * 0.1,
                    'signal_complexity': await self._calculate_adaptive_complexity(current_signal),
                    'learning_round': round_num
                }
            }

            current_signal = await distortion_engine.apply_distortion(
                current_signal,
                'adaptive' if round_num > 2 else 'light_noise',
                adaptive_context
            )

            # Apply adaptive fracture based on interpretation performance
            fracture_context = {
                'fracture_factors': {
                    'cognitive_load': await self._calculate_adaptive_cognitive_load(current_interpretations),
                    'temporal_pressure': round_num * 0.1,
                    'adaptation_level': round_num / adaptation_rounds
                }
            }

            new_interpretations = []
            for interp in current_interpretations:
                # Adaptive fracture selection
                if round_num < 2:
                    fracture_type = 'gentle_drift'
                elif round_num < 4:
                    fracture_type = 'radial_fracture'
                else:
                    fracture_type = 'meaning_collapse'

                new_interp = await fracture_engine.apply_fracture(
                    interp, fracture_type, fracture_context
                )
                new_interpretations.append(new_interp)

            current_interpretations = new_interpretations

            # Record adaptation metrics
            round_metrics = await self._calculate_adaptation_metrics(
                current_signal, current_interpretations, round_num
            )
            adaptation_history.append(round_metrics)

        # Analyze adaptation effectiveness
        adaptation_analysis = await self._analyze_adaptation_effectiveness(adaptation_history)

        assert adaptation_analysis['learning_demonstrated'] == True
        assert 'adaptation_rate' in adaptation_analysis
        assert 'system_stability' in adaptation_analysis

    @pytest.mark.parametrize("distortion_type,fracture_type", [
        ("light_noise", "gentle_drift"),
        ("heavy_compression", "radial_fracture"),
        ("semantic_ambiguity", "sudden_collapse"),
        ("cascade_failure", "cascade_catastrophe")
    ])
    @pytest.mark.asyncio
    async def test_distortion_fracture_type_combinations(
        self, test_db, test_signal_chain, test_interpretation_chain,
        distortion_type, fracture_type
    ):
        """Test various combinations of distortion and fracture types."""
        # Apply specified distortion
        distorted_signal = await distortion_engine.apply_distortion(
            test_signal_chain,
            distortion_type,
            {'distortion_factors': {'environmental_noise': 0.5}}
        )

        # Apply specified fracture to interpretations
        fractured_interpretations = []
        for interp in test_interpretation_chain:
            fractured = await fracture_engine.apply_fracture(
                interp,
                fracture_type,
                {'fracture_factors': {'cognitive_load': 0.6}}
            )
            fractured_interpretations.append(fractured)

        # Analyze combination effects
        combination_analysis = await self._analyze_type_combination_effects(
            test_signal_chain, distorted_signal,
            test_interpretation_chain, fractured_interpretations,
            distortion_type, fracture_type
        )

        # Verify analysis completeness
        required_keys = [
            'distortion_impact', 'fracture_impact', 'interaction_effects',
            'system_stability', 'information_preservation'
        ]

        for key in required_keys:
            assert key in combination_analysis, f"Missing analysis key: {key}"

        # Verify numerical results are reasonable
        assert 0.0 <= combination_analysis['system_stability'] <= 1.0
        assert 0.0 <= combination_analysis['information_preservation'] <= 1.0

    # Helper methods
    async def _analyze_fracture_progression(
        self, original_interpretations, fractured_chain
    ) -> Dict[str, Any]:
        """Analyze progression of fractures through interpretation chain."""
        progression = {
            'total_fractures': 0,
            'confidence_degradation': 0.0,
            'semantic_drift_accumulation': 0.0,
            'collapse_events': 0,
            'fracture_cascade_events': 0,
            'recovery_events': 0
        }

        for orig, fractured in zip(original_interpretations, fractured_chain):
            # Count fractures
            if hasattr(fractured, 'fracture_history') and fractured.fracture_history:
                progression['total_fractures'] += 1

            # Measure confidence degradation
            conf_degradation = orig.confidence_score - fractured.confidence_score
            progression['confidence_degradation'] += max(0, conf_degradation)

            # Measure semantic drift accumulation
            drift_accumulation = fractured.semantic_drift - getattr(orig, 'semantic_drift', 0.0)
            progression['semantic_drift_accumulation'] += max(0, drift_accumulation)

            # Count collapse events
            if getattr(fractured, 'state', '') == 'collapsed':
                progression['collapse_events'] += 1

        # Normalize by chain length
        chain_length = len(original_interpretations)
        progression['confidence_degradation'] /= chain_length
        progression['semantic_drift_accumulation'] /= chain_length

        return progression

    async def _analyze_distortion_fracture_interaction(
        self, original_interps, distorted_interps, fractured_interps
    ) -> Dict[str, Any]:
        """Analyze interaction between distortion and fracture."""
        analysis = {
            'distortion_fracture_correlation': 0.0,
            'cascade_events': 0,
            'system_stability_impact': 0.0,
            'information_flow_disruption': 0.0
        }

        # Calculate correlation between distortion severity and fracture likelihood
        distortion_severity = []
        fracture_likelihood = []

        for orig, dist, fract in zip(original_interps, distorted_interps, fractured_interps):
            # Simplified distortion severity (would be more complex in reality)
            dist_severity = (dist.confidence_score - orig.confidence_score) * -1
            distortion_severity.append(dist_severity)

            # Fracture likelihood based on fracture indicators
            fracture_risk = getattr(fract, 'fracture_indicators', {}).get('fracture_risk', 0.0)
            fracture_likelihood.append(fracture_risk)

        # Calculate correlation
        if len(distortion_severity) > 1:
            try:
                correlation = np.corrcoef(distortion_severity, fracture_likelihood)[0, 1]
                analysis['distortion_fracture_correlation'] = correlation if not np.isnan(correlation) else 0.0
            except:
                analysis['distortion_fracture_correlation'] = 0.0

        # Count cascade events (simplified)
        analysis['cascade_events'] = sum(1 for f in fractured_interps
                                       if getattr(f, 'fracture_history', []) and
                                       len([h for h in f.fracture_history if 'cascade' in h.get('type', '')]) > 0)

        # Calculate system stability impact
        original_stability = np.mean([i.confidence_score for i in original_interps])
        final_stability = np.mean([getattr(f, 'confidence_score', 0.0) for f in fractured_interps])
        analysis['system_stability_impact'] = max(0, original_stability - final_stability)

        return analysis

    async def _calculate_adaptive_complexity(self, signal: Signal) -> float:
        """Calculate adaptive complexity for signal."""
        base_complexity = 0.5

        # Adjust based on signal history
        distortion_history = getattr(signal, 'distortion_history', [])
        if distortion_history:
            # Increase complexity if previous distortions were ineffective
            ineffective_distortions = sum(1 for d in distortion_history
                                        if d.get('intensity', 0) > 0.7)
            base_complexity += ineffective_distortions * 0.1

        return min(1.0, base_complexity)

    async def _calculate_adaptive_cognitive_load(self, interpretations) -> float:
        """Calculate adaptive cognitive load for interpretations."""
        if not interpretations:
            return 0.5

        # Base load on interpretation performance variance
        confidences = [getattr(i, 'confidence_score', 0.5) for i in interpretations]
        if len(confidences) > 1:
            variance = np.var(confidences)
            adaptive_load = 0.3 + variance * 2  # Higher variance = higher load
            return min(1.0, adaptive_load)

        return 0.5

    async def _calculate_adaptation_metrics(self, signal: Signal, interpretations, round_num: int) -> Dict[str, Any]:
        """Calculate metrics for adaptation round."""
        return {
            'round': round_num,
            'signal_complexity': await self._calculate_adaptive_complexity(signal),
            'avg_interpretation_confidence': np.mean([getattr(i, 'confidence_score', 0.5) for i in interpretations]),
            'fracture_rate': sum(1 for i in interpretations if getattr(i, 'state', '') == 'collapsed') / len(interpretations),
            'system_stability': np.mean([getattr(i, 'confidence_score', 0.5) for i in interpretations])
        }

    async def _analyze_adaptation_effectiveness(self, adaptation_history) -> Dict[str, Any]:
        """Analyze effectiveness of adaptation process."""
        if len(adaptation_history) < 2:
            return {'learning_demonstrated': False}

        # Check for improvement trends
        confidences = [h['avg_interpretation_confidence'] for h in adaptation_history]
        stability_scores = [h['system_stability'] for h in adaptation_history]

        # Simple trend analysis
        conf_trend = np.polyfit(range(len(confidences)), confidences, 1)[0] if len(confidences) > 1 else 0
        stability_trend = np.polyfit(range(len(stability_scores)), stability_scores, 1)[0] if len(stability_scores) > 1 else 0

        return {
            'learning_demonstrated': conf_trend > 0.01 or stability_trend > 0.01,  # Positive trend indicates learning
            'adaptation_rate': (conf_trend + stability_trend) / 2,
            'system_stability': stability_scores[-1] if stability_scores else 0.5,
            'final_performance': confidences[-1] if confidences else 0.5
        }

    async def _analyze_type_combination_effects(
        self, orig_signal, dist_signal, orig_interps, fract_interps,
        distortion_type, fracture_type
    ) -> Dict[str, Any]:
        """Analyze effects of distortion-fracture type combinations."""
        return {
            'distortion_impact': await distortion_engine.analyze_distortion_impact(orig_signal, dist_signal),
            'fracture_impact': await fracture_engine.analyze_fracture_impact(orig_interps[0], fract_interps[0]) if fract_interps else {},
            'interaction_effects': await self._analyze_distortion_fracture_interaction(orig_interps, orig_interps, fract_interps),
            'system_stability': np.mean([getattr(f, 'confidence_score', 0.5) for f in fract_interps]) if fract_interps else 0.5,
            'information_preservation': 1.0 - dist_signal.ambiguity_level * 0.5  # Simplified
        }

    def _create_extreme_nested_structure(self, depth: int) -> Dict[str, Any]:
        """Create extremely nested structure for testing."""
        if depth <= 0:
            return {"leaf": "data"}

        return {
            "level": depth,
            "nested": self._create_extreme_nested_structure(depth - 1),
            "data": "x" * (1000 // depth)  # Large data at each level
        }
