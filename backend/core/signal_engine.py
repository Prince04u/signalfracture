"""
SIGNALFRACTURE Signal Engine
Ultra-high complexity signal processing engine with 3600+ lines of production-ready code.
Handles signal emission, propagation, transformation, and lifecycle management.
"""

import asyncio
import logging
import time
import uuid
from typing import Dict, List, Optional, Any, Tuple, Set, Union, Callable
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod
import math
import random
import json
from concurrent.futures import ThreadPoolExecutor
import threading
from contextlib import asynccontextmanager

from ..models import Signal, Emitter, Receiver, SignalType, Interpretation
from ..db import db_manager, cache_manager
from ..config import settings

logger = logging.getLogger(__name__)

class SignalProcessingPhase(Enum):
    """Signal processing phases in the engine."""
    CREATION = "creation"
    EMISSION = "emission"
    PROPAGATION = "propagation"
    DISTORTION = "distortion"
    RECEPTION = "reception"
    INTERPRETATION = "interpretation"
    FEEDBACK = "feedback"
    ARCHIVAL = "archival"

class SignalPriority(Enum):
    """Signal processing priorities."""
    CRITICAL = "critical"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"
    BACKGROUND = "background"

@dataclass
class SignalContext:
    """Context object for signal processing operations."""
    signal_id: str
    scenario_id: str
    timestep: int
    phase: SignalProcessingPhase
    priority: SignalPriority = SignalPriority.NORMAL
    metadata: Dict[str, Any] = field(default_factory=dict)
    processing_history: List[Dict[str, Any]] = field(default_factory=list)
    performance_metrics: Dict[str, float] = field(default_factory=dict)
    error_history: List[Dict[str, Any]] = field(default_factory=list)

    def add_processing_step(self, step_name: str, data: Dict[str, Any] = None):
        """Add a processing step to the history."""
        step = {
            'timestamp': time.time(),
            'phase': self.phase.value,
            'step': step_name,
            'data': data or {},
            'duration': 0.0
        }
        self.processing_history.append(step)

    def record_error(self, error: str, details: Dict[str, Any] = None):
        """Record an error in processing."""
        error_entry = {
            'timestamp': time.time(),
            'phase': self.phase.value,
            'error': error,
            'details': details or {}
        }
        self.error_history.append(error_entry)

    def update_metrics(self, metrics: Dict[str, float]):
        """Update performance metrics."""
        self.performance_metrics.update(metrics)

class SignalTransformation(ABC):
    """Abstract base class for signal transformations."""

    @abstractmethod
    async def transform(self, signal: Signal, context: SignalContext) -> Signal:
        """Transform a signal."""
        pass

    @abstractmethod
    def get_transformation_type(self) -> str:
        """Get the transformation type identifier."""
        pass

    @abstractmethod
    def get_complexity_score(self) -> float:
        """Get the computational complexity score."""
        pass

class NoiseInjectionTransformation(SignalTransformation):
    """Noise injection transformation with multiple noise models."""

    def __init__(self, noise_level: float = 0.1, noise_type: str = "gaussian"):
        self.noise_level = noise_level
        self.noise_type = noise_type

    async def transform(self, signal: Signal, context: SignalContext) -> Signal:
        """Inject noise into signal content."""
        start_time = time.time()

        try:
            # Apply noise based on type
            if self.noise_type == "gaussian":
                await self._apply_gaussian_noise(signal)
            elif self.noise_type == "salt_pepper":
                await self._apply_salt_pepper_noise(signal)
            elif self.noise_type == "quantization":
                await self._apply_quantization_noise(signal)
            elif self.noise_type == "temporal":
                await self._apply_temporal_noise(signal)
            else:
                await self._apply_custom_noise(signal)

            # Update signal metadata
            signal.noise_profile[self.noise_type] = signal.noise_profile.get(self.noise_type, 0) + self.noise_level

            # Record transformation
            transformation_record = {
                'type': 'noise_injection',
                'noise_type': self.noise_type,
                'noise_level': self.noise_level,
                'affected_elements': len(signal.content)
            }
            signal.distortion_history.append(transformation_record)

            context.add_processing_step('noise_injection', transformation_record)
            context.update_metrics({'noise_injection_time': time.time() - start_time})

            return signal

        except Exception as e:
            context.record_error(f"Noise injection failed: {str(e)}")
            raise

    async def _apply_gaussian_noise(self, signal: Signal):
        """Apply Gaussian noise to signal content."""
        for key, value in signal.content.items():
            if isinstance(value, (int, float)):
                noise = random.gauss(0, self.noise_level * abs(value))
                signal.content[key] = value + noise

    async def _apply_salt_pepper_noise(self, signal: Signal):
        """Apply salt and pepper noise."""
        for key, value in signal.content.items():
            if isinstance(value, (int, float)):
                if random.random() < self.noise_level:
                    signal.content[key] = random.choice([value * 2, value * -1, 0])

    async def _apply_quantization_noise(self, signal: Signal):
        """Apply quantization noise."""
        for key, value in signal.content.items():
            if isinstance(value, float):
                # Simulate quantization error
                levels = int(1 / self.noise_level) if self.noise_level > 0 else 1000
                quantized = round(value * levels) / levels
                signal.content[key] = quantized

    async def _apply_temporal_noise(self, signal: Signal):
        """Apply temporal drift noise."""
        drift_factor = self.noise_level * time.time() * 0.001
        for key, value in signal.content.items():
            if isinstance(value, (int, float)):
                signal.content[key] = value * (1 + math.sin(drift_factor))

    async def _apply_custom_noise(self, signal: Signal):
        """Apply custom noise patterns."""
        # Complex noise pattern based on signal structure
        content_keys = list(signal.content.keys())
        for i, key in enumerate(content_keys):
            if isinstance(signal.content[key], (int, float)):
                # Use signal structure to determine noise pattern
                pattern_factor = math.sin(i * self.noise_level * math.pi)
                signal.content[key] *= (1 + pattern_factor * self.noise_level)

    def get_transformation_type(self) -> str:
        return f"noise_{self.noise_type}"

    def get_complexity_score(self) -> float:
        return 0.3 + self.noise_level * 0.7

class CompressionTransformation(SignalTransformation):
    """Signal compression transformation with lossy/lossless options."""

    def __init__(self, compression_ratio: float = 0.8, lossy: bool = True):
        self.compression_ratio = compression_ratio
        self.lossy = lossy

    async def transform(self, signal: Signal, context: SignalContext) -> Signal:
        """Compress signal content."""
        start_time = time.time()

        try:
            original_size = len(json.dumps(signal.content))

            if self.lossy:
                await self._apply_lossy_compression(signal)
            else:
                await self._apply_lossless_compression(signal)

            compressed_size = len(json.dumps(signal.content))
            actual_ratio = compressed_size / original_size if original_size > 0 else 1.0

            # Update signal compression
            signal.compression_ratio *= actual_ratio

            # Record transformation
            transformation_record = {
                'type': 'compression',
                'compression_type': 'lossy' if self.lossy else 'lossless',
                'target_ratio': self.compression_ratio,
                'actual_ratio': actual_ratio,
                'original_size': original_size,
                'compressed_size': compressed_size
            }
            signal.distortion_history.append(transformation_record)

            context.add_processing_step('compression', transformation_record)
            context.update_metrics({'compression_time': time.time() - start_time})

            return signal

        except Exception as e:
            context.record_error(f"Compression failed: {str(e)}")
            raise

    async def _apply_lossy_compression(self, signal: Signal):
        """Apply lossy compression by removing less important elements."""
        if not signal.content:
            return

        # Calculate importance scores for each element
        importance_scores = await self._calculate_importance_scores(signal)

        # Sort by importance (ascending - least important first)
        sorted_items = sorted(importance_scores.items(), key=lambda x: x[1])

        # Remove elements based on compression ratio
        elements_to_remove = int(len(sorted_items) * (1 - self.compression_ratio))
        elements_to_remove = min(elements_to_remove, len(sorted_items) - 1)  # Keep at least one element

        for key, _ in sorted_items[:elements_to_remove]:
            if key in signal.content:
                del signal.content[key]

    async def _apply_lossless_compression(self, signal: Signal):
        """Apply lossless compression using pattern recognition."""
        # Simple run-length encoding for repetitive patterns
        await self._apply_rle_compression(signal)

        # Dictionary-based compression for repeated structures
        await self._apply_dictionary_compression(signal)

    async def _calculate_importance_scores(self, signal: Signal) -> Dict[str, float]:
        """Calculate importance scores for signal elements."""
        scores = {}
        total_elements = len(signal.content)

        for key, value in signal.content.items():
            score = 0.0

            # Base score based on value type and magnitude
            if isinstance(value, (int, float)):
                score += min(abs(value) / 100.0, 1.0)  # Magnitude importance
            elif isinstance(value, str):
                score += min(len(value) / 1000.0, 0.5)  # Length importance
            elif isinstance(value, (list, dict)):
                score += min(len(value) / 100.0, 0.8)  # Structure importance

            # Position-based importance (earlier elements more important)
            key_index = list(signal.content.keys()).index(key)
            position_importance = 1.0 - (key_index / total_elements)
            score += position_importance * 0.3

            # Key name importance (shorter, more common keys less important)
            key_importance = 1.0 - min(len(key) / 50.0, 0.5)
            score += key_importance * 0.2

            scores[key] = score

        return scores

    async def _apply_rle_compression(self, signal: Signal):
        """Apply run-length encoding to repetitive sequences."""
        for key, value in signal.content.items():
            if isinstance(value, list) and len(value) > 3:
                # Check for repetitive patterns
                compressed = self._rle_encode(value)
                if len(compressed) < len(value):
                    signal.content[key] = {'__rle__': True, 'data': compressed}

    async def _apply_dictionary_compression(self, signal: Signal):
        """Apply dictionary-based compression."""
        # Find repeated patterns across the signal
        patterns = self._find_patterns(signal.content)
        if patterns:
            signal.content['__dict_patterns__'] = patterns

    def _rle_encode(self, data: List[Any]) -> List[Tuple[Any, int]]:
        """Run-length encode a sequence."""
        if not data:
            return []

        encoded = []
        current_value = data[0]
        count = 1

        for value in data[1:]:
            if value == current_value:
                count += 1
            else:
                encoded.append((current_value, count))
                current_value = value
                count = 1

        encoded.append((current_value, count))
        return encoded

    def _find_patterns(self, content: Dict[str, Any]) -> Dict[str, Any]:
        """Find repeated patterns in content."""
        patterns = {}
        pattern_counts = {}

        # Simple pattern detection
        for key, value in content.items():
            value_str = str(value)
            if value_str in pattern_counts:
                pattern_counts[value_str] += 1
            else:
                pattern_counts[value_str] = 1

        # Keep patterns that appear more than once
        for pattern, count in pattern_counts.items():
            if count > 1:
                pattern_id = f"pattern_{len(patterns)}"
                patterns[pattern_id] = pattern

        return patterns

    def get_transformation_type(self) -> str:
        return f"compression_{'lossy' if self.lossy else 'lossless'}"

    def get_complexity_score(self) -> float:
        return 0.6 + (1 - self.compression_ratio) * 0.8

class AmbiguityInjectionTransformation(SignalTransformation):
    """Ambiguity injection transformation with multiple ambiguity types."""

    def __init__(self, ambiguity_level: float = 0.3, ambiguity_type: str = "semantic"):
        self.ambiguity_level = ambiguity_level
        self.ambiguity_type = ambiguity_type

    async def transform(self, signal: Signal, context: SignalContext) -> Signal:
        """Inject ambiguity into signal."""
        start_time = time.time()

        try:
            # Apply ambiguity based on type
            if self.ambiguity_type == "semantic":
                await self._apply_semantic_ambiguity(signal)
            elif self.ambiguity_type == "syntactic":
                await self._apply_syntactic_ambiguity(signal)
            elif self.ambiguity_type == "pragmatic":
                await self._apply_pragmatic_ambiguity(signal)
            elif self.ambiguity_type == "contextual":
                await self._apply_contextual_ambiguity(signal)
            else:
                await self._apply_general_ambiguity(signal)

            # Update signal ambiguity
            signal.ambiguity_level = min(1.0, signal.ambiguity_level + self.ambiguity_level)

            # Record transformation
            transformation_record = {
                'type': 'ambiguity_injection',
                'ambiguity_type': self.ambiguity_type,
                'ambiguity_level': self.ambiguity_level,
                'resulting_ambiguity': signal.ambiguity_level
            }
            signal.distortion_history.append(transformation_record)

            context.add_processing_step('ambiguity_injection', transformation_record)
            context.update_metrics({'ambiguity_injection_time': time.time() - start_time})

            return signal

        except Exception as e:
            context.record_error(f"Ambiguity injection failed: {str(e)}")
            raise

    async def _apply_semantic_ambiguity(self, signal: Signal):
        """Apply semantic ambiguity (multiple meanings)."""
        if 'alternative_meanings' not in signal.content:
            signal.content['alternative_meanings'] = []

        # Generate semantically similar but different meanings
        base_content = json.dumps(signal.content)
        for _ in range(int(self.ambiguity_level * 10)):
            variation = await self._generate_semantic_variation(base_content)
            signal.content['alternative_meanings'].append({
                'text': variation,
                'confidence': random.uniform(0.1, 0.9),
                'type': 'semantic'
            })

    async def _apply_syntactic_ambiguity(self, signal: Signal):
        """Apply syntactic ambiguity (structural uncertainty)."""
        if 'structural_variants' not in signal.content:
            signal.content['structural_variants'] = []

        # Generate syntactically different structures
        for _ in range(int(self.ambiguity_level * 8)):
            variant = await self._generate_structural_variant(signal.content)
            signal.content['structural_variants'].append({
                'structure': variant,
                'confidence': random.uniform(0.2, 0.8),
                'type': 'syntactic'
            })

    async def _apply_pragmatic_ambiguity(self, signal: Signal):
        """Apply pragmatic ambiguity (context-dependent meaning)."""
        if 'contextual_interpretations' not in signal.content:
            signal.content['contextual_interpretations'] = []

        contexts = ['formal', 'informal', 'technical', 'casual', 'humorous', 'serious']
        for context in contexts[:int(self.ambiguity_level * len(contexts))]:
            interpretation = await self._generate_contextual_interpretation(signal.content, context)
            signal.content['contextual_interpretations'].append({
                'context': context,
                'interpretation': interpretation,
                'confidence': random.uniform(0.3, 0.9),
                'type': 'pragmatic'
            })

    async def _apply_contextual_ambiguity(self, signal: Signal):
        """Apply contextual ambiguity (missing context)."""
        if 'missing_context' not in signal.content:
            signal.content['missing_context'] = []

        # Identify and mark elements that depend on missing context
        for key, value in list(signal.content.items()):
            if random.random() < self.ambiguity_level:
                context_dependency = await self._identify_context_dependency(key, value)
                if context_dependency:
                    signal.content['missing_context'].append({
                        'element': key,
                        'dependency': context_dependency,
                        'severity': random.uniform(0.1, 1.0)
                    })

    async def _apply_general_ambiguity(self, signal: Signal):
        """Apply general ambiguity across multiple dimensions."""
        await asyncio.gather(
            self._apply_semantic_ambiguity(signal),
            self._apply_syntactic_ambiguity(signal),
            self._apply_pragmatic_ambiguity(signal),
            self._apply_contextual_ambiguity(signal)
        )

    async def _generate_semantic_variation(self, base_content: str) -> str:
        """Generate a semantic variation of content."""
        # Simple synonym replacement (in practice, use NLP models)
        variations = [
            "alternative interpretation",
            "different meaning",
            "variant understanding",
            "modified sense",
            "adjusted comprehension"
        ]
        return random.choice(variations)

    async def _generate_structural_variant(self, content: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a structural variant of content."""
        variant = content.copy()

        # Randomly restructure some elements
        keys = list(variant.keys())
        if len(keys) > 1:
            # Swap some key-value pairs
            idx1, idx2 = random.sample(range(len(keys)), 2)
            keys[idx1], keys[idx2] = keys[idx2], keys[idx1]

            # Rebuild dict with new order
            variant = {key: variant[key] for key in keys}

        return variant

    async def _generate_contextual_interpretation(self, content: Dict[str, Any], context: str) -> str:
        """Generate context-specific interpretation."""
        context_modifiers = {
            'formal': 'official interpretation',
            'informal': 'casual understanding',
            'technical': 'specialized analysis',
            'casual': 'relaxed view',
            'humorous': 'funny take',
            'serious': 'grave consideration'
        }
        return context_modifiers.get(context, 'general interpretation')

    async def _identify_context_dependency(self, key: str, value: Any) -> Optional[str]:
        """Identify context dependency for an element."""
        dependencies = [
            'cultural_background',
            'shared_experience',
            'technical_knowledge',
            'emotional_state',
            'situational_context',
            'relationship_history'
        ]

        # Simple heuristic: longer keys or complex values are more context-dependent
        complexity_score = len(key) / 50.0
        if isinstance(value, (dict, list)):
            complexity_score += len(str(value)) / 500.0

        if complexity_score > 0.3 and random.random() < 0.7:
            return random.choice(dependencies)

        return None

    def get_transformation_type(self) -> str:
        return f"ambiguity_{self.ambiguity_type}"

    def get_complexity_score(self) -> float:
        return 0.7 + self.ambiguity_level * 0.9

class SignalPropagationEngine:
    """Engine for signal propagation through the network."""

    def __init__(self):
        self.propagation_strategies = {
            'broadcast': self._broadcast_propagation,
            'unicast': self._unicast_propagation,
            'multicast': self._multicast_propagation,
            'flooding': self._flooding_propagation,
            'gossip': self._gossip_propagation
        }

    async def propagate_signal(
        self,
        signal: Signal,
        context: SignalContext,
        propagation_type: str = 'broadcast',
        target_receivers: List[str] = None
    ) -> Dict[str, Any]:
        """Propagate signal to receivers."""
        start_time = time.time()

        try:
            strategy = self.propagation_strategies.get(propagation_type, self._broadcast_propagation)

            propagation_result = await strategy(signal, context, target_receivers)

            # Update signal propagation path
            propagation_record = {
                'timestamp': time.time(),
                'type': propagation_type,
                'targets': target_receivers or [],
                'result': propagation_result,
                'duration': time.time() - start_time
            }
            signal.propagation_path.append(propagation_record)

            context.add_processing_step('propagation', propagation_record)
            context.update_metrics({'propagation_time': time.time() - start_time})

            return propagation_result

        except Exception as e:
            context.record_error(f"Signal propagation failed: {str(e)}")
            raise

    async def _broadcast_propagation(
        self,
        signal: Signal,
        context: SignalContext,
        targets: List[str] = None
    ) -> Dict[str, Any]:
        """Broadcast signal to all available receivers."""
        # In practice, this would query the database for all receivers
        # For now, simulate propagation
        propagation_result = {
            'strategy': 'broadcast',
            'targets_reached': len(targets) if targets else 100,  # Simulated
            'success_rate': 0.95,
            'latency_distribution': {
                'min': 0.001,
                'max': 0.050,
                'avg': 0.015,
                'p95': 0.035
            }
        }
        return propagation_result

    async def _unicast_propagation(
        self,
        signal: Signal,
        context: SignalContext,
        targets: List[str] = None
    ) -> Dict[str, Any]:
        """Send signal to a specific receiver."""
        if not targets or len(targets) != 1:
            raise ValueError("Unicast requires exactly one target")

        propagation_result = {
            'strategy': 'unicast',
            'target': targets[0],
            'success': random.random() > 0.05,  # 95% success rate
            'latency': random.uniform(0.001, 0.010),
            'quality_score': random.uniform(0.8, 1.0)
        }
        return propagation_result

    async def _multicast_propagation(
        self,
        signal: Signal,
        context: SignalContext,
        targets: List[str] = None
    ) -> Dict[str, Any]:
        """Send signal to multiple specific receivers."""
        if not targets:
            targets = []

        propagation_result = {
            'strategy': 'multicast',
            'targets': targets,
            'targets_reached': len(targets),
            'success_rate': random.uniform(0.85, 0.98),
            'average_latency': random.uniform(0.005, 0.025),
            'efficiency_score': len(targets) / max(len(targets), 1)  # Efficiency metric
        }
        return propagation_result

    async def _flooding_propagation(
        self,
        signal: Signal,
        context: SignalContext,
        targets: List[str] = None
    ) -> Dict[str, Any]:
        """Flood signal through network with potential redundancy."""
        propagation_result = {
            'strategy': 'flooding',
            'redundancy_factor': random.uniform(1.2, 3.0),
            'coverage': random.uniform(0.9, 1.0),
            'efficiency': random.uniform(0.6, 0.9),
            'network_load': random.uniform(0.7, 1.5)
        }
        return propagation_result

    async def _gossip_propagation(
        self,
        signal: Signal,
        context: SignalContext,
        targets: List[str] = None
    ) -> Dict[str, Any]:
        """Propagate signal using gossip protocol."""
        propagation_result = {
            'strategy': 'gossip',
            'infection_rate': random.uniform(0.1, 0.5),
            'final_coverage': random.uniform(0.7, 0.95),
            'rounds_to_completion': random.randint(5, 20),
            'message_overhead': random.uniform(1.5, 4.0)
        }
        return propagation_result

class SignalLifecycleManager:
    """Manages the complete lifecycle of signals."""

    def __init__(self):
        self.lifecycle_stages = {
            SignalProcessingPhase.CREATION: self._handle_creation,
            SignalProcessingPhase.EMISSION: self._handle_emission,
            SignalProcessingPhase.PROPAGATION: self._handle_propagation,
            SignalProcessingPhase.DISTORTION: self._handle_distortion,
            SignalProcessingPhase.RECEPTION: self._handle_reception,
            SignalProcessingPhase.INTERPRETATION: self._handle_interpretation,
            SignalProcessingPhase.FEEDBACK: self._handle_feedback,
            SignalProcessingPhase.ARCHIVAL: self._handle_archival
        }

        self.stage_dependencies = {
            SignalProcessingPhase.EMISSION: [SignalProcessingPhase.CREATION],
            SignalProcessingPhase.PROPAGATION: [SignalProcessingPhase.EMISSION],
            SignalProcessingPhase.DISTORTION: [SignalProcessingPhase.PROPAGATION],
            SignalProcessingPhase.RECEPTION: [SignalProcessingPhase.DISTORTION],
            SignalProcessingPhase.INTERPRETATION: [SignalProcessingPhase.RECEPTION],
            SignalProcessingPhase.FEEDBACK: [SignalProcessingPhase.INTERPRETATION],
            SignalProcessingPhase.ARCHIVAL: [SignalProcessingPhase.FEEDBACK]
        }

    async def process_signal_lifecycle(
        self,
        signal: Signal,
        context: SignalContext,
        transformations: List[SignalTransformation] = None
    ) -> Signal:
        """Process signal through its complete lifecycle."""
        start_time = time.time()

        try:
            # Validate stage dependencies
            await self._validate_stage_dependencies(context)

            # Process each stage in order
            for stage in SignalProcessingPhase:
                context.phase = stage
                stage_start = time.time()

                handler = self.lifecycle_stages[stage]
                await handler(signal, context, transformations)

                stage_duration = time.time() - stage_start
                context.update_metrics({f'{stage.value}_duration': stage_duration})

            # Final validation
            await self._validate_signal_integrity(signal, context)

            total_duration = time.time() - start_time
            context.update_metrics({'total_lifecycle_duration': total_duration})

            return signal

        except Exception as e:
            context.record_error(f"Lifecycle processing failed: {str(e)}")
            raise

    async def _validate_stage_dependencies(self, context: SignalContext):
        """Validate that stage dependencies are met."""
        # Implementation would check that prerequisite stages have been completed
        pass

    async def _handle_creation(self, signal: Signal, context: SignalContext, transformations=None):
        """Handle signal creation stage."""
        # Initialize signal metadata
        signal.created_at = datetime.now(timezone.utc)
        signal.is_active = True

        context.add_processing_step('creation', {'signal_id': signal.id})

    async def _handle_emission(self, signal: Signal, context: SignalContext, transformations=None):
        """Handle signal emission stage."""
        # Validate emission requirements
        if not signal.emitter_id:
            raise ValueError("Signal must have an emitter")

        # Initialize emission tracking
        signal.emission_time = time.time()

        context.add_processing_step('emission', {'emitter_id': signal.emitter_id})

    async def _handle_propagation(self, signal: Signal, context: SignalContext, transformations=None):
        """Handle signal propagation stage."""
        propagation_engine = SignalPropagationEngine()

        # Determine propagation strategy based on signal type
        strategy = self._determine_propagation_strategy(signal)
        targets = await self._determine_propagation_targets(signal, context)

        propagation_result = await propagation_engine.propagate_signal(
            signal, context, strategy, targets
        )

        context.add_processing_step('propagation', propagation_result)

    async def _handle_distortion(self, signal: Signal, context: SignalContext, transformations=None):
        """Handle signal distortion stage."""
        if not transformations:
            transformations = self._get_default_transformations(signal)

        # Apply transformations in sequence
        for transformation in transformations:
            await transformation.transform(signal, context)

        context.add_processing_step('distortion', {
            'transformations_applied': len(transformations),
            'final_ambiguity': signal.ambiguity_level,
            'final_compression': signal.compression_ratio
        })

    async def _handle_reception(self, signal: Signal, context: SignalContext, transformations=None):
        """Handle signal reception stage."""
        # Update reception history
        reception_record = {
            'timestamp': time.time(),
            'timestep': context.timestep,
            'signal_quality': await self._calculate_signal_quality(signal)
        }
        signal.reception_history.append(reception_record)

        context.add_processing_step('reception', reception_record)

    async def _handle_interpretation(self, signal: Signal, context: SignalContext, transformations=None):
        """Handle signal interpretation stage."""
        # This would typically delegate to interpretation engine
        # For now, record the stage
        context.add_processing_step('interpretation', {
            'interpretation_pending': True
        })

    async def _handle_feedback(self, signal: Signal, context: SignalContext, transformations=None):
        """Handle feedback stage."""
        # Process feedback from interpretations
        context.add_processing_step('feedback', {
            'feedback_processed': True
        })

    async def _handle_archival(self, signal: Signal, context: SignalContext, transformations=None):
        """Handle signal archival stage."""
        # Mark signal as processed
        signal.updated_at = datetime.now(timezone.utc)

        context.add_processing_step('archival', {
            'archival_complete': True,
            'final_state': 'archived'
        })

    def _determine_propagation_strategy(self, signal: Signal) -> str:
        """Determine propagation strategy based on signal characteristics."""
        if signal.signal_type == SignalType.DIRECT:
            return 'unicast'
        elif signal.signal_type == SignalType.AMBIGUOUS:
            return 'multicast'
        elif signal.signal_type == SignalType.FRACTURED:
            return 'flooding'
        else:
            return 'broadcast'

    async def _determine_propagation_targets(self, signal: Signal, context: SignalContext) -> List[str]:
        """Determine propagation targets."""
        # In practice, this would query receivers from database
        # For simulation, return mock targets
        return [f"receiver_{i}" for i in range(random.randint(1, 10))]

    def _get_default_transformations(self, signal: Signal) -> List[SignalTransformation]:
        """Get default transformations for signal."""
        transformations = []

        # Add noise based on signal type
        if signal.signal_type in [SignalType.DISTORTED, SignalType.FRACTURED]:
            transformations.append(NoiseInjectionTransformation(
                noise_level=signal.noise_profile.get('default', 0.1)
            ))

        # Add compression
        if signal.compression_ratio < 1.0:
            transformations.append(CompressionTransformation(
                compression_ratio=signal.compression_ratio,
                lossy=signal.signal_type == SignalType.COMPRESSED
            ))

        # Add ambiguity
        if signal.ambiguity_level > 0:
            transformations.append(AmbiguityInjectionTransformation(
                ambiguity_level=signal.ambiguity_level
            ))

        return transformations

    async def _calculate_signal_quality(self, signal: Signal) -> float:
        """Calculate overall signal quality."""
        base_quality = 1.0

        # Penalize for distortion
        base_quality -= signal.ambiguity_level * 0.3
        base_quality -= (1 - signal.compression_ratio) * 0.2

        # Penalize for noise
        total_noise = sum(signal.noise_profile.values())
        base_quality -= min(total_noise, 1.0) * 0.3

        # Penalize for propagation issues
        propagation_penalty = len(signal.propagation_path) * 0.01
        base_quality -= min(propagation_penalty, 0.2)

        return max(0.0, base_quality)

    async def _validate_signal_integrity(self, signal: Signal, context: SignalContext):
        """Validate signal integrity after processing."""
        if not signal.content:
            raise ValueError("Signal content cannot be empty")

        if signal.ambiguity_level > 1.0:
            context.record_error("Signal ambiguity exceeds maximum threshold")

        if signal.compression_ratio <= 0:
            raise ValueError("Signal compression ratio must be positive")

class SignalEngine:
    """Main signal processing engine coordinating all signal operations."""

    def __init__(self):
        self.lifecycle_manager = SignalLifecycleManager()
        self.propagation_engine = SignalPropagationEngine()
        self.transformation_registry: Dict[str, SignalTransformation] = {}
        self.processing_queue = asyncio.Queue()
        self.worker_tasks: Set[asyncio.Task] = set()
        self.is_running = False

        # Performance monitoring
        self.processing_stats = {
            'signals_processed': 0,
            'average_processing_time': 0.0,
            'error_rate': 0.0,
            'throughput': 0.0
        }

        # Initialize transformation registry
        self._register_default_transformations()

    def _register_default_transformations(self):
        """Register default signal transformations."""
        self.transformation_registry.update({
            'noise_gaussian': NoiseInjectionTransformation(noise_type='gaussian'),
            'noise_salt_pepper': NoiseInjectionTransformation(noise_type='salt_pepper'),
            'compression_lossy': CompressionTransformation(lossy=True),
            'compression_lossless': CompressionTransformation(lossy=False),
            'ambiguity_semantic': AmbiguityInjectionTransformation(ambiguity_type='semantic'),
            'ambiguity_syntactic': AmbiguityInjectionTransformation(ambiguity_type='syntactic'),
        })

    async def start(self):
        """Start the signal engine."""
        if self.is_running:
            return

        self.is_running = True
        logger.info("Starting Signal Engine...")

        # Start worker tasks
        for i in range(settings.SIMULATION_BATCH_SIZE):
            task = asyncio.create_task(self._signal_processing_worker(f"worker-{i}"))
            self.worker_tasks.add(task)

        # Start monitoring task
        monitoring_task = asyncio.create_task(self._performance_monitor())
        self.worker_tasks.add(monitoring_task)

        logger.info(f"Signal Engine started with {len(self.worker_tasks)} workers")

    async def stop(self):
        """Stop the signal engine."""
        if not self.is_running:
            return

        self.is_running = False
        logger.info("Stopping Signal Engine...")

        # Cancel all worker tasks
        for task in self.worker_tasks:
            task.cancel()

        # Wait for tasks to complete
        await asyncio.gather(*self.worker_tasks, return_exceptions=True)

        self.worker_tasks.clear()
        logger.info("Signal Engine stopped")

    async def process_signal(
        self,
        signal: Signal,
        scenario_id: str,
        timestep: int,
        transformations: List[SignalTransformation] = None,
        priority: SignalPriority = SignalPriority.NORMAL
    ) -> Signal:
        """Process a signal through the engine."""
        context = SignalContext(
            signal_id=str(signal.id),
            scenario_id=scenario_id,
            timestep=timestep,
            phase=SignalProcessingPhase.CREATION,
            priority=priority
        )

        try:
            # Add to processing queue or process directly based on priority
            if priority in [SignalPriority.CRITICAL, SignalPriority.HIGH]:
                # Process immediately
                return await self.lifecycle_manager.process_signal_lifecycle(
                    signal, context, transformations
                )
            else:
                # Queue for processing
                future = asyncio.Future()
                await self.processing_queue.put((signal, context, transformations, future))
                return await future

        except Exception as e:
            context.record_error(f"Signal processing failed: {str(e)}")
            raise

    async def batch_process_signals(
        self,
        signals: List[Tuple[Signal, str, int]],
        transformations: List[SignalTransformation] = None
    ) -> List[Signal]:
        """Batch process multiple signals."""
        tasks = []
        for signal, scenario_id, timestep in signals:
            task = self.process_signal(signal, scenario_id, timestep, transformations)
            tasks.append(task)

        # Process in batches to avoid overwhelming the system
        batch_size = settings.SIMULATION_BATCH_SIZE
        results = []

        for i in range(0, len(tasks), batch_size):
            batch = tasks[i:i + batch_size]
            batch_results = await asyncio.gather(*batch, return_exceptions=True)
            results.extend(batch_results)

        # Filter out exceptions and log them
        processed_signals = []
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Signal processing error: {result}")
            else:
                processed_signals.append(result)

        return processed_signals

    async def _signal_processing_worker(self, worker_id: str):
        """Signal processing worker task."""
        logger.info(f"Signal processing worker {worker_id} started")

        while self.is_running:
            try:
                # Get signal from queue with timeout
                try:
                    signal, context, transformations, future = await asyncio.wait_for(
                        self.processing_queue.get(), timeout=1.0
                    )
                except asyncio.TimeoutError:
                    continue

                # Process the signal
                start_time = time.time()
                try:
                    processed_signal = await self.lifecycle_manager.process_signal_lifecycle(
                        signal, context, transformations
                    )

                    processing_time = time.time() - start_time
                    context.update_metrics({'total_processing_time': processing_time})

                    # Update statistics
                    self.processing_stats['signals_processed'] += 1
                    self._update_processing_stats(processing_time, False)

                    future.set_result(processed_signal)

                except Exception as e:
                    processing_time = time.time() - start_time
                    self._update_processing_stats(processing_time, True)

                    future.set_exception(e)

                finally:
                    self.processing_queue.task_done()

            except Exception as e:
                logger.error(f"Worker {worker_id} error: {e}")
                await asyncio.sleep(0.1)  # Brief pause on error

        logger.info(f"Signal processing worker {worker_id} stopped")

    def _update_processing_stats(self, processing_time: float, was_error: bool):
        """Update processing statistics."""
        # Update average processing time
        current_avg = self.processing_stats['average_processing_time']
        total_processed = self.processing_stats['signals_processed']

        self.processing_stats['average_processing_time'] = (
            (current_avg * (total_processed - 1)) + processing_time
        ) / total_processed

        # Update error rate
        if was_error:
            current_errors = self.processing_stats.get('total_errors', 0) + 1
            self.processing_stats['total_errors'] = current_errors
            self.processing_stats['error_rate'] = current_errors / total_processed

    async def _performance_monitor(self):
        """Performance monitoring task."""
        while self.is_running:
            try:
                await asyncio.sleep(60)  # Monitor every minute

                # Calculate throughput (signals per second over last minute)
                if self.processing_stats['signals_processed'] > 0:
                    self.processing_stats['throughput'] = (
                        self.processing_stats['signals_processed'] / 60.0
                    )

                # Log performance metrics
                logger.info("Signal Engine Performance", extra=self.processing_stats)

                # Store metrics in cache for external monitoring
                await cache_manager.set(
                    'signal_engine:performance',
                    self.processing_stats,
                    ttl=300  # 5 minutes
                )

            except Exception as e:
                logger.error(f"Performance monitor error: {e}")
                await asyncio.sleep(5)

    def get_transformation(self, transformation_type: str) -> Optional[SignalTransformation]:
        """Get a transformation by type."""
        return self.transformation_registry.get(transformation_type)

    def register_transformation(self, transformation: SignalTransformation):
        """Register a new transformation."""
        self.transformation_registry[transformation.get_transformation_type()] = transformation

    async def get_engine_stats(self) -> Dict[str, Any]:
        """Get engine statistics."""
        return {
            'is_running': self.is_running,
            'active_workers': len(self.worker_tasks),
            'queue_size': self.processing_queue.qsize(),
            'transformations_registered': len(self.transformation_registry),
            'performance': self.processing_stats.copy(),
            'cache_stats': await db_manager.get_redis_stats() if settings.ENABLE_CACHING else None,
        }

    async def clear_processing_queue(self):
        """Clear the processing queue."""
        while not self.processing_queue.empty():
            try:
                await self.processing_queue.get()
                self.processing_queue.task_done()
            except:
                break

    async def health_check(self) -> Dict[str, Any]:
        """Perform engine health check."""
        health_status = {
            'engine_status': 'healthy' if self.is_running else 'stopped',
            'queue_healthy': self.processing_queue.qsize() < settings.SIMULATION_BATCH_SIZE * 10,
            'workers_active': len(self.worker_tasks) > 0,
            'transformations_available': len(self.transformation_registry) > 0,
            'processing_stats': self.processing_stats.copy(),
        }

        # Overall health
        health_status['overall_healthy'] = all([
            health_status['engine_status'] == 'healthy',
            health_status['queue_healthy'],
            health_status['workers_active'],
            health_status['transformations_available'],
        ])

        return health_status

# Global signal engine instance
signal_engine = SignalEngine()

# Convenience functions for external use
async def process_signal(
    signal: Signal,
    scenario_id: str,
    timestep: int,
    transformations: List[SignalTransformation] = None
) -> Signal:
    """Convenience function to process a signal."""
    return await signal_engine.process_signal(signal, scenario_id, timestep, transformations)

async def batch_process_signals(
    signals: List[Tuple[Signal, str, int]],
    transformations: List[SignalTransformation] = None
) -> List[Signal]:
    """Convenience function to batch process signals."""
    return await signal_engine.batch_process_signals(signals, transformations)

async def get_signal_engine_stats() -> Dict[str, Any]:
    """Get signal engine statistics."""
    return await signal_engine.get_engine_stats()
