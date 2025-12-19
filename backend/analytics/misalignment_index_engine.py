"""
SIGNALFRACTURE Misalignment Index Engine
Ultra-high complexity analytics engine for calculating misalignment indices,
alignment metrics, and systemic misalignment analysis.
"""

import asyncio
import logging
import math
import random
import time
import numpy as np
from typing import Dict, List, Optional, Any, Tuple, Set, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod
from scipy import stats
from sklearn.decomposition import PCA
from sklearn.cluster import DBSCAN
from collections import defaultdict

from ..models import Interpretation, Signal, Simulation
from ..db import cache_manager
from ..config import settings

logger = logging.getLogger(__name__)

class MisalignmentType(Enum):
    """Types of misalignment."""
    SEMANTIC_MISALIGNMENT = "semantic_misalignment"
    PRAGMATIC_MISALIGNMENT = "pragmatic_misalignment"
    EMOTIONAL_MISALIGNMENT = "emotional_misalignment"
    CONTEXTUAL_MISALIGNMENT = "contextual_misalignment"
    TEMPORAL_MISALIGNMENT = "temporal_misalignment"
    STRUCTURAL_MISALIGNMENT = "structural_misalignment"
    REFERENTIAL_MISALIGNMENT = "referential_misalignment"
    COGNITIVE_MISALIGNMENT = "cognitive_misalignment"

class IndexCalculationMethod(Enum):
    """Methods for calculating misalignment indices."""
    VECTOR_DISTANCE = "vector_distance"
    PROBABILITY_DISTRIBUTION = "probability_distribution"
    INFORMATION_THEORETIC = "information_theoretic"
    GRAPH_THEORETIC = "graph_theoretic"
    TOPOLOGICAL = "topological"
    DYNAMICAL_SYSTEMS = "dynamical_systems"
    COMPLEX_NETWORKS = "complex_networks"
    FRACTAL_DIMENSION = "fractal_dimension"

@dataclass
class MisalignmentVector:
    """Represents a misalignment vector in high-dimensional space."""
    dimensions: int = 128
    components: np.ndarray = field(default_factory=lambda: np.zeros(128))
    magnitude: float = 0.0
    direction: np.ndarray = field(default_factory=lambda: np.zeros(128))
    timestamp: float = field(default_factory=time.time)

    def __post_init__(self):
        """Calculate derived properties."""
        self.magnitude = np.linalg.norm(self.components)
        if self.magnitude > 0:
            self.direction = self.components / self.magnitude
        else:
            self.direction = np.zeros(self.dimensions)

    def dot_product(self, other: 'MisalignmentVector') -> float:
        """Calculate dot product with another vector."""
        return np.dot(self.components, other.components)

    def cosine_similarity(self, other: 'MisalignmentVector') -> float:
        """Calculate cosine similarity."""
        if self.magnitude == 0 or other.magnitude == 0:
            return 0.0
        return self.dot_product(other) / (self.magnitude * other.magnitude)

    def angular_distance(self, other: 'MisalignmentVector') -> float:
        """Calculate angular distance."""
        similarity = self.cosine_similarity(other)
        return math.acos(max(-1.0, min(1.0, similarity)))

@dataclass
class MisalignmentIndex:
    """Comprehensive misalignment index calculation result."""
    index_value: float
    confidence: float
    components: Dict[MisalignmentType, float] = field(default_factory=dict)
    calculation_method: IndexCalculationMethod = IndexCalculationMethod.VECTOR_DISTANCE
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def get_overall_severity(self) -> str:
        """Get severity classification."""
        if self.index_value >= 0.8:
            return "critical"
        elif self.index_value >= 0.6:
            return "severe"
        elif self.index_value >= 0.4:
            return "moderate"
        elif self.index_value >= 0.2:
            return "minor"
        else:
            return "negligible"

class IndexCalculator(ABC):
    """Abstract base class for index calculators."""

    @abstractmethod
    async def calculate_index(
        self,
        interpretations: List[Interpretation],
        signals: List[Signal],
        context: Dict[str, Any] = None
    ) -> MisalignmentIndex:
        """Calculate misalignment index."""
        pass

    @abstractmethod
    def get_supported_method(self) -> IndexCalculationMethod:
        """Get supported calculation method."""
        pass

    @abstractmethod
    def get_complexity_score(self) -> float:
        """Get computational complexity score."""
        pass

class VectorDistanceCalculator(IndexCalculator):
    """Vector distance-based misalignment calculation."""

    def __init__(self, dimensions: int = 128):
        self.dimensions = dimensions
        self.distance_metrics = {
            'euclidean': self._euclidean_distance,
            'manhattan': self._manhattan_distance,
            'cosine': self._cosine_distance,
            'mahalanobis': self._mahalanobis_distance,
            'hamming': self._hamming_distance,
            'jaccard': self._jaccard_distance,
            'wasserstein': self._wasserstein_distance,
            'bhattacharyya': self._bhattacharyya_distance
        }

    async def calculate_index(
        self,
        interpretations: List[Interpretation],
        signals: List[Signal],
        context: Dict[str, Any] = None
    ) -> MisalignmentIndex:
        """Calculate misalignment index using vector distances."""
        start_time = time.time()

        if not interpretations or not signals:
            return MisalignmentIndex(
                index_value=0.0,
                confidence=0.0,
                calculation_method=self.get_supported_method()
            )

        # Create misalignment vectors for each interpretation-signal pair
        misalignment_vectors = []

        for interp in interpretations:
            for signal in signals:
                vector = await self._create_misalignment_vector(interp, signal, context)
                misalignment_vectors.append(vector)

        # Calculate aggregate misalignment
        if misalignment_vectors:
            # Use multiple distance metrics for robustness
            distances = []
            for metric_name, metric_func in self.distance_metrics.items():
                if len(misalignment_vectors) >= 2:
                    # Calculate pairwise distances
                    pairwise_distances = []
                    for i in range(len(misalignment_vectors)):
                        for j in range(i + 1, len(misalignment_vectors)):
                            distance = metric_func(
                                misalignment_vectors[i].components,
                                misalignment_vectors[j].components
                            )
                            pairwise_distances.append(distance)

                    if pairwise_distances:
                        avg_distance = np.mean(pairwise_distances)
                        distances.append(avg_distance)

            # Combine distances using weighted average
            if distances:
                weights = np.array([1.0 / (i + 1) for i in range(len(distances))])  # Prefer earlier metrics
                weights = weights / np.sum(weights)
                combined_distance = np.average(distances, weights=weights)

                # Normalize to [0, 1] range
                index_value = min(1.0, combined_distance / 10.0)  # Assuming max reasonable distance is 10
            else:
                index_value = 0.0
        else:
            index_value = 0.0

        # Calculate confidence based on sample size and variance
        sample_size = len(misalignment_vectors)
        confidence = min(1.0, sample_size / 50.0)  # Confidence increases with sample size

        # Calculate component-wise misalignment
        components = await self._calculate_component_misalignment(interpretations, signals)

        calculation_time = time.time() - start_time

        return MisalignmentIndex(
            index_value=index_value,
            confidence=confidence,
            components=components,
            calculation_method=self.get_supported_method(),
            metadata={
                'vectors_analyzed': len(misalignment_vectors),
                'calculation_time': calculation_time,
                'distance_metrics_used': len(distances),
                'sample_size': sample_size
            }
        )

    async def _create_misalignment_vector(
        self,
        interpretation: Interpretation,
        signal: Signal,
        context: Dict[str, Any] = None
    ) -> MisalignmentVector:
        """Create a misalignment vector from interpretation and signal."""
        # Extract features from interpretation
        interp_features = await self._extract_interpretation_features(interpretation)

        # Extract features from signal
        signal_features = await self._extract_signal_features(signal)

        # Calculate misalignment components
        misalignment_components = np.zeros(self.dimensions)

        # Semantic misalignment (first 32 dimensions)
        semantic_misalignment = await self._calculate_semantic_misalignment(interp_features, signal_features)
        misalignment_components[:32] = semantic_misalignment[:32] if len(semantic_misalignment) >= 32 else semantic_misalignment

        # Pragmatic misalignment (next 32 dimensions)
        pragmatic_misalignment = await self._calculate_pragmatic_misalignment(interp_features, signal_features)
        misalignment_components[32:64] = pragmatic_misalignment[:32] if len(pragmatic_misalignment) >= 32 else pragmatic_misalignment

        # Emotional misalignment (next 32 dimensions)
        emotional_misalignment = await self._calculate_emotional_misalignment(interp_features, signal_features)
        misalignment_components[64:96] = emotional_misalignment[:32] if len(emotional_misalignment) >= 32 else emotional_misalignment

        # Contextual misalignment (final 32 dimensions)
        contextual_misalignment = await self._calculate_contextual_misalignment(interp_features, signal_features, context)
        misalignment_components[96:] = contextual_misalignment[:32] if len(contextual_misalignment) >= 32 else contextual_misalignment

        return MisalignmentVector(
            dimensions=self.dimensions,
            components=misalignment_components,
            timestamp=time.time()
        )

    async def _extract_interpretation_features(self, interpretation: Interpretation) -> Dict[str, Any]:
        """Extract numerical features from interpretation."""
        features = {}

        # Basic confidence and drift
        features['confidence'] = interpretation.confidence_score
        features['semantic_drift'] = getattr(interpretation, 'semantic_drift', 0.0)

        # Misalignment vector components
        if hasattr(interpretation, 'misalignment_vector'):
            features['misalignment_vector'] = interpretation.misalignment_vector

        # Emotional response
        if hasattr(interpretation, 'emotional_response'):
            emotional = interpretation.emotional_response
            features['valence'] = emotional.get('valence', 0.0)
            features['arousal'] = emotional.get('arousal', 0.0)
            features['dominance'] = emotional.get('dominance', 0.0)

        # Cognitive load
        features['cognitive_load'] = getattr(interpretation, 'cognitive_load', 0.5)

        # Processing time (normalized)
        features['processing_time'] = min(1.0, getattr(interpretation, 'processing_time', 0.1) / 10.0)

        return features

    async def _extract_signal_features(self, signal: Signal) -> Dict[str, Any]:
        """Extract numerical features from signal."""
        features = {}

        # Basic signal properties
        features['ambiguity_level'] = getattr(signal, 'ambiguity_level', 0.0)
        features['compression_ratio'] = getattr(signal, 'compression_ratio', 1.0)
        features['emotional_load'] = getattr(signal, 'emotional_load', 0.0)

        # Content complexity (rough approximation)
        content_str = str(signal.content) if signal.content else ""
        features['content_length'] = len(content_str)
        features['content_complexity'] = len(set(content_str)) / max(1, len(content_str))

        # Intent vector (if available)
        if hasattr(signal, 'intent_vector') and signal.intent_vector:
            features['intent_vector'] = np.array(signal.intent_vector)

        return features

    async def _calculate_semantic_misalignment(
        self,
        interp_features: Dict[str, Any],
        signal_features: Dict[str, Any]
    ) -> np.ndarray:
        """Calculate semantic misalignment vector."""
        # Create semantic misalignment based on meaning reconstruction differences
        semantic_vector = np.zeros(32)

        # Confidence vs ambiguity misalignment
        confidence = interp_features.get('confidence', 0.5)
        ambiguity = signal_features.get('ambiguity_level', 0.0)
        semantic_vector[0] = abs(confidence - (1.0 - ambiguity))

        # Semantic drift contribution
        drift = interp_features.get('semantic_drift', 0.0)
        semantic_vector[1] = drift

        # Content complexity mismatch
        content_complexity = signal_features.get('content_complexity', 0.5)
        processing_complexity = interp_features.get('processing_time', 0.1)
        semantic_vector[2] = abs(content_complexity - processing_complexity)

        # Add noise and variation for remaining dimensions
        for i in range(3, 32):
            semantic_vector[i] = random.gauss(0, 0.1) + 0.1 * (confidence - ambiguity)

        return semantic_vector

    async def _calculate_pragmatic_misalignment(
        self,
        interp_features: Dict[str, Any],
        signal_features: Dict[str, Any]
    ) -> np.ndarray:
        """Calculate pragmatic misalignment vector."""
        pragmatic_vector = np.zeros(32)

        # Context appropriateness
        compression = signal_features.get('compression_ratio', 1.0)
        cognitive_load = interp_features.get('cognitive_load', 0.5)
        pragmatic_vector[0] = abs(compression - cognitive_load)

        # Intent fulfillment
        emotional_signal = signal_features.get('emotional_load', 0.0)
        emotional_interp = interp_features.get('arousal', 0.5)
        pragmatic_vector[1] = abs(emotional_signal - emotional_interp)

        return pragmatic_vector

    async def _calculate_emotional_misalignment(
        self,
        interp_features: Dict[str, Any],
        signal_features: Dict[str, Any]
    ) -> np.ndarray:
        """Calculate emotional misalignment vector."""
        emotional_vector = np.zeros(32)

        # Emotional congruence
        signal_emotion = signal_features.get('emotional_load', 0.0)
        interp_valence = interp_features.get('valence', 0.5)
        emotional_vector[0] = abs(signal_emotion - interp_valence)

        return emotional_vector

    async def _calculate_contextual_misalignment(
        self,
        interp_features: Dict[str, Any],
        signal_features: Dict[str, Any],
        context: Dict[str, Any] = None
    ) -> np.ndarray:
        """Calculate contextual misalignment vector."""
        contextual_vector = np.zeros(32)

        # Temporal context
        if context:
            temporal_pressure = context.get('temporal_pressure', 0.0)
            processing_time = interp_features.get('processing_time', 0.1)
            contextual_vector[0] = abs(temporal_pressure - processing_time)

        return contextual_vector

    async def _calculate_component_misalignment(
        self,
        interpretations: List[Interpretation],
        signals: List[Signal]
    ) -> Dict[MisalignmentType, float]:
        """Calculate component-wise misalignment scores."""
        components = {}

        # Aggregate misalignment types across all pairs
        semantic_scores = []
        pragmatic_scores = []
        emotional_scores = []
        contextual_scores = []

        for interp in interpretations:
            for signal in signals:
                # Calculate individual component scores
                interp_features = await self._extract_interpretation_features(interp)
                signal_features = await self._extract_signal_features(signal)

                semantic_score = np.mean(await self._calculate_semantic_misalignment(interp_features, signal_features))
                pragmatic_score = np.mean(await self._calculate_pragmatic_misalignment(interp_features, signal_features))
                emotional_score = np.mean(await self._calculate_emotional_misalignment(interp_features, signal_features))
                contextual_score = np.mean(await self._calculate_contextual_misalignment(interp_features, signal_features))

                semantic_scores.append(semantic_score)
                pragmatic_scores.append(pragmatic_score)
                emotional_scores.append(emotional_score)
                contextual_scores.append(contextual_score)

        # Average across all pairs
        components[MisalignmentType.SEMANTIC_MISALIGNMENT] = np.mean(semantic_scores) if semantic_scores else 0.0
        components[MisalignmentType.PRAGMATIC_MISALIGNMENT] = np.mean(pragmatic_scores) if pragmatic_scores else 0.0
        components[MisalignmentType.EMOTIONAL_MISALIGNMENT] = np.mean(emotional_scores) if emotional_scores else 0.0
        components[MisalignmentType.CONTEXTUAL_MISALIGNMENT] = np.mean(contextual_scores) if contextual_scores else 0.0

        return components

    # Distance metric implementations
    def _euclidean_distance(self, a: np.ndarray, b: np.ndarray) -> float:
        """Calculate Euclidean distance."""
        return np.linalg.norm(a - b)

    def _manhattan_distance(self, a: np.ndarray, b: np.ndarray) -> float:
        """Calculate Manhattan distance."""
        return np.sum(np.abs(a - b))

    def _cosine_distance(self, a: np.ndarray, b: np.ndarray) -> float:
        """Calculate cosine distance."""
        dot_product = np.dot(a, b)
        norm_a = np.linalg.norm(a)
        norm_b = np.linalg.norm(b)
        if norm_a == 0 or norm_b == 0:
            return 1.0
        cosine_similarity = dot_product / (norm_a * norm_b)
        return 1.0 - cosine_similarity

    def _mahalanobis_distance(self, a: np.ndarray, b: np.ndarray) -> float:
        """Calculate Mahalanobis distance."""
        try:
            # Use identity matrix as covariance approximation
            inv_covariance = np.eye(len(a))
            diff = a - b
            return np.sqrt(np.dot(np.dot(diff, inv_covariance), diff))
        except:
            return self._euclidean_distance(a, b)

    def _hamming_distance(self, a: np.ndarray, b: np.ndarray) -> float:
        """Calculate Hamming distance."""
        return np.sum(a != b)

    def _jaccard_distance(self, a: np.ndarray, b: np.ndarray) -> float:
        """Calculate Jaccard distance."""
        intersection = np.sum(np.minimum(a, b))
        union = np.sum(np.maximum(a, b))
        if union == 0:
            return 0.0
        jaccard_similarity = intersection / union
        return 1.0 - jaccard_similarity

    def _wasserstein_distance(self, a: np.ndarray, b: np.ndarray) -> float:
        """Calculate Wasserstein distance (Earth Mover's Distance)."""
        try:
            # Sort the arrays
            a_sorted = np.sort(a)
            b_sorted = np.sort(b)
            return np.sum(np.abs(a_sorted - b_sorted))
        except:
            return self._euclidean_distance(a, b)

    def _bhattacharyya_distance(self, a: np.ndarray, b: np.ndarray) -> float:
        """Calculate Bhattacharyya distance."""
        try:
            # Treat as probability distributions
            a_norm = a / np.sum(a) if np.sum(a) > 0 else a
            b_norm = b / np.sum(b) if np.sum(b) > 0 else b

            bc_coefficient = np.sum(np.sqrt(a_norm * b_norm))
            if bc_coefficient <= 0:
                return 1.0
            return -np.log(bc_coefficient)
        except:
            return self._cosine_distance(a, b)

    def get_supported_method(self) -> IndexCalculationMethod:
        return IndexCalculationMethod.VECTOR_DISTANCE

    def get_complexity_score(self) -> float:
        return 0.7

class ProbabilityDistributionCalculator(IndexCalculator):
    """Probability distribution-based misalignment calculation."""

    async def calculate_index(
        self,
        interpretations: List[Interpretation],
        signals: List[Signal],
        context: Dict[str, Any] = None
    ) -> MisalignmentIndex:
        """Calculate misalignment using probability distributions."""
        if not interpretations:
            return MisalignmentIndex(
                index_value=0.0,
                confidence=0.0,
                calculation_method=self.get_supported_method()
            )

        # Extract probability distributions
        interp_distributions = []
        for interp in interpretations:
            dist = await self._extract_interpretation_distribution(interp)
            interp_distributions.append(dist)

        signal_distributions = []
        for signal in signals:
            dist = await self._extract_signal_distribution(signal)
            signal_distributions.append(dist)

        # Calculate KL divergence between distributions
        kl_divergences = []
        for interp_dist in interp_distributions:
            for signal_dist in signal_distributions:
                kl_div = await self._calculate_kl_divergence(interp_dist, signal_dist)
                kl_divergences.append(kl_div)

        # Average KL divergence as misalignment index
        if kl_divergences:
            avg_kl = np.mean(kl_divergences)
            # Normalize KL divergence (rough heuristic)
            index_value = min(1.0, avg_kl / 5.0)
        else:
            index_value = 0.0

        confidence = min(1.0, len(kl_divergences) / 100.0)

        return MisalignmentIndex(
            index_value=index_value,
            confidence=confidence,
            calculation_method=self.get_supported_method(),
            metadata={'kl_divergences_calculated': len(kl_divergences)}
        )

    async def _extract_interpretation_distribution(self, interpretation: Interpretation) -> np.ndarray:
        """Extract probability distribution from interpretation."""
        # Create a probability distribution based on interpretation features
        features = [
            interpretation.confidence_score,
            getattr(interpretation, 'semantic_drift', 0.0),
            getattr(interpretation, 'cognitive_load', 0.5),
            getattr(interpretation, 'processing_time', 0.1)
        ]

        # Normalize to create probability distribution
        features = np.array(features)
        if np.sum(features) > 0:
            features = features / np.sum(features)

        return features

    async def _extract_signal_distribution(self, signal: Signal) -> np.ndarray:
        """Extract probability distribution from signal."""
        features = [
            getattr(signal, 'ambiguity_level', 0.0),
            getattr(signal, 'compression_ratio', 1.0),
            getattr(signal, 'emotional_load', 0.0),
            len(str(signal.content)) / 1000.0  # Normalized content length
        ]

        features = np.array(features)
        if np.sum(features) > 0:
            features = features / np.sum(features)

        return features

    async def _calculate_kl_divergence(self, p: np.ndarray, q: np.ndarray) -> float:
        """Calculate KL divergence between distributions."""
        # Ensure same length
        min_len = min(len(p), len(q))
        p = p[:min_len]
        q = q[:min_len]

        # Add small epsilon to avoid division by zero
        epsilon = 1e-10
        p = p + epsilon
        q = q + epsilon

        # Normalize
        p = p / np.sum(p)
        q = q / np.sum(q)

        return np.sum(p * np.log(p / q))

    def get_supported_method(self) -> IndexCalculationMethod:
        return IndexCalculationMethod.PROBABILITY_DISTRIBUTION

    def get_complexity_score(self) -> float:
        return 0.6

class InformationTheoreticCalculator(IndexCalculator):
    """Information-theoretic misalignment calculation."""

    async def calculate_index(
        self,
        interpretations: List[Interpretation],
        signals: List[Signal],
        context: Dict[str, Any] = None
    ) -> MisalignmentIndex:
        """Calculate misalignment using information theory."""
        if not interpretations or not signals:
            return MisalignmentIndex(
                index_value=0.0,
                confidence=0.0,
                calculation_method=self.get_supported_method()
            )

        # Calculate mutual information between interpretations and signals
        mutual_info = await self._calculate_mutual_information(interpretations, signals)

        # Calculate entropy of individual components
        interp_entropy = await self._calculate_entropy(interpretations)
        signal_entropy = await self._calculate_entropy(signals)

        # Calculate conditional entropy
        conditional_entropy = interp_entropy - mutual_info

        # Misalignment index based on conditional entropy
        # Higher conditional entropy means more misalignment
        max_entropy = max(interp_entropy, signal_entropy)
        if max_entropy > 0:
            index_value = conditional_entropy / max_entropy
        else:
            index_value = 0.0

        confidence = min(1.0, (len(interpretations) + len(signals)) / 50.0)

        return MisalignmentIndex(
            index_value=index_value,
            confidence=confidence,
            calculation_method=self.get_supported_method(),
            metadata={
                'mutual_information': mutual_info,
                'conditional_entropy': conditional_entropy,
                'interpretation_entropy': interp_entropy,
                'signal_entropy': signal_entropy
            }
        )

    async def _calculate_mutual_information(
        self,
        interpretations: List[Interpretation],
        signals: List[Signal]
    ) -> float:
        """Calculate mutual information between interpretations and signals."""
        # Simplified mutual information calculation
        # In practice, this would use more sophisticated methods
        if len(interpretations) == 0 or len(signals) == 0:
            return 0.0

        # Create joint distribution approximation
        joint_probs = np.zeros((len(interpretations), len(signals)))

        for i, interp in enumerate(interpretations):
            for j, signal in enumerate(signals):
                # Calculate similarity as probability
                similarity = await self._calculate_similarity(interp, signal)
                joint_probs[i, j] = similarity

        # Normalize to probability distribution
        if np.sum(joint_probs) > 0:
            joint_probs = joint_probs / np.sum(joint_probs)

        # Calculate marginals
        interp_marginal = np.sum(joint_probs, axis=1)
        signal_marginal = np.sum(joint_probs, axis=0)

        # Calculate mutual information
        mutual_info = 0.0
        for i in range(len(interpretations)):
            for j in range(len(signals)):
                if joint_probs[i, j] > 0 and interp_marginal[i] > 0 and signal_marginal[j] > 0:
                    mutual_info += joint_probs[i, j] * np.log(
                        joint_probs[i, j] / (interp_marginal[i] * signal_marginal[j])
                    )

        return max(0.0, mutual_info)

    async def _calculate_entropy(self, entities: Union[List[Interpretation], List[Signal]]) -> float:
        """Calculate entropy of entity set."""
        if not entities:
            return 0.0

        # Create feature vectors for each entity
        feature_vectors = []
        for entity in entities:
            if isinstance(entity, Interpretation):
                features = [
                    entity.confidence_score,
                    getattr(entity, 'semantic_drift', 0.0),
                    getattr(entity, 'cognitive_load', 0.5)
                ]
            else:  # Signal
                features = [
                    getattr(entity, 'ambiguity_level', 0.0),
                    getattr(entity, 'compression_ratio', 1.0),
                    getattr(entity, 'emotional_load', 0.0)
                ]
            feature_vectors.append(features)

        # Calculate entropy using histogram approach
        feature_vectors = np.array(feature_vectors)
        if feature_vectors.size == 0:
            return 0.0

        # Create histogram for each dimension
        entropy_sum = 0.0
        for dim in range(feature_vectors.shape[1]):
            values = feature_vectors[:, dim]
            hist, _ = np.histogram(values, bins=10, density=True)
            hist = hist[hist > 0]  # Remove zero probabilities
            if len(hist) > 0:
                entropy_sum += -np.sum(hist * np.log(hist))

        return entropy_sum / feature_vectors.shape[1]  # Average across dimensions

    async def _calculate_similarity(self, interpretation: Interpretation, signal: Signal) -> float:
        """Calculate similarity between interpretation and signal."""
        # Simple similarity based on key features
        confidence = interpretation.confidence_score
        ambiguity = getattr(signal, 'ambiguity_level', 0.0)

        # Higher confidence + lower ambiguity = higher similarity
        similarity = confidence * (1.0 - ambiguity)

        return max(0.0, min(1.0, similarity))

    def get_supported_method(self) -> IndexCalculationMethod:
        return IndexCalculationMethod.INFORMATION_THEORETIC

    def get_complexity_score(self) -> float:
        return 0.8

class MisalignmentIndexEngine:
    """Main misalignment index engine coordinating all calculations."""

    def __init__(self):
        self.calculators: Dict[IndexCalculationMethod, IndexCalculator] = {}
        self.index_history: List[MisalignmentIndex] = []
        self.calculation_cache: Dict[str, MisalignmentIndex] = {}

        # Initialize calculators
        self._initialize_calculators()

        # Performance tracking
        self.engine_stats = {
            'total_calculations': 0,
            'cache_hits': 0,
            'avg_calculation_time': 0.0,
            'error_count': 0
        }

    def _initialize_calculators(self):
        """Initialize index calculators."""
        self.calculators = {
            IndexCalculationMethod.VECTOR_DISTANCE: VectorDistanceCalculator(),
            IndexCalculationMethod.PROBABILITY_DISTRIBUTION: ProbabilityDistributionCalculator(),
            IndexCalculationMethod.INFORMATION_THEORETIC: InformationTheoreticCalculator(),
        }

    async def calculate_misalignment_index(
        self,
        interpretations: List[Interpretation],
        signals: List[Signal],
        method: IndexCalculationMethod = IndexCalculationMethod.VECTOR_DISTANCE,
        context: Dict[str, Any] = None,
        use_cache: bool = True
    ) -> MisalignmentIndex:
        """Calculate misalignment index using specified method."""
        start_time = time.time()

        # Create cache key
        cache_key = self._create_cache_key(interpretations, signals, method, context)

        # Check cache
        if use_cache and cache_key in self.calculation_cache:
            self.engine_stats['cache_hits'] += 1
            return self.calculation_cache[cache_key]

        try:
            # Get appropriate calculator
            calculator = self.calculators.get(method)
            if not calculator:
                raise ValueError(f"No calculator available for method: {method}")

            # Calculate index
            index = await calculator.calculate_index(interpretations, signals, context)

            # Store in cache
            if use_cache:
                self.calculation_cache[cache_key] = index

            # Store in history
            self.index_history.append(index)

            # Update performance stats
            calculation_time = time.time() - start_time
            self.engine_stats['total_calculations'] += 1
            self.engine_stats['avg_calculation_time'] = (
                (self.engine_stats['avg_calculation_time'] * (self.engine_stats['total_calculations'] - 1)) +
                calculation_time
            ) / self.engine_stats['total_calculations']

            return index

        except Exception as e:
            self.engine_stats['error_count'] += 1
            logger.error(f"Misalignment index calculation failed: {e}")

            # Return default index on error
            return MisalignmentIndex(
                index_value=0.0,
                confidence=0.0,
                calculation_method=method,
                metadata={'error': str(e)}
            )

    async def calculate_ensemble_index(
        self,
        interpretations: List[Interpretation],
        signals: List[Signal],
        context: Dict[str, Any] = None,
        weights: Dict[IndexCalculationMethod, float] = None
    ) -> MisalignmentIndex:
        """Calculate ensemble misalignment index using multiple methods."""
        if not weights:
            # Default equal weights
            weights = {method: 1.0 / len(self.calculators) for method in self.calculators.keys()}

        # Calculate indices using all methods
        indices = {}
        for method in self.calculators.keys():
            indices[method] = await self.calculate_misalignment_index(
                interpretations, signals, method, context
            )

        # Combine results using weighted average
        weighted_values = []
        weighted_confidences = []
        component_contributions = defaultdict(list)

        for method, index in indices.items():
            weight = weights.get(method, 0.0)
            if weight > 0:
                weighted_values.append(index.index_value * weight)
                weighted_confidences.append(index.confidence * weight)

                # Collect component contributions
                for component_type, component_value in index.components.items():
                    component_contributions[component_type].append(component_value * weight)

        # Aggregate results
        ensemble_value = sum(weighted_values)
        ensemble_confidence = sum(weighted_confidences)

        # Aggregate components
        ensemble_components = {}
        for component_type, contributions in component_contributions.items():
            ensemble_components[component_type] = sum(contributions)

        return MisalignmentIndex(
            index_value=ensemble_value,
            confidence=ensemble_confidence,
            components=ensemble_components,
            calculation_method=IndexCalculationMethod.VECTOR_DISTANCE,  # Default
            metadata={
                'ensemble_methods': list(indices.keys()),
                'method_weights': weights,
                'individual_indices': {method.value: index.index_value for method, index in indices.items()}
            }
        )

    async def analyze_index_trends(
        self,
        time_window: float = 3600.0  # 1 hour
    ) -> Dict[str, Any]:
        """Analyze trends in misalignment indices over time."""
        current_time = time.time()
        recent_indices = [
            index for index in self.index_history
            if current_time - index.timestamp <= time_window
        ]

        if not recent_indices:
            return {'trend': 'insufficient_data'}

        # Calculate trends
        values = [index.index_value for index in recent_indices]
        timestamps = [index.timestamp for index in recent_indices]

        # Linear regression for trend
        if len(values) >= 2:
            slope, intercept, r_value, p_value, std_err = stats.linregress(
                np.array(timestamps) - timestamps[0], values
            )

            trend_direction = 'increasing' if slope > 0.001 else 'decreasing' if slope < -0.001 else 'stable'
            trend_strength = abs(slope) * 3600  # Per hour change
        else:
            trend_direction = 'unknown'
            trend_strength = 0.0
            r_value = 0.0

        # Statistical measures
        avg_index = np.mean(values)
        std_index = np.std(values)
        min_index = np.min(values)
        max_index = np.max(values)

        return {
            'trend_direction': trend_direction,
            'trend_strength': trend_strength,
            'correlation_coefficient': r_value,
            'average_index': avg_index,
            'index_volatility': std_index,
            'min_index': min_index,
            'max_index': max_index,
            'samples_analyzed': len(recent_indices),
            'time_window_seconds': time_window
        }

    async def detect_anomalous_misalignment(
        self,
        current_index: MisalignmentIndex,
        historical_indices: List[MisalignmentIndex] = None,
        threshold_sigma: float = 2.0
    ) -> Dict[str, Any]:
        """Detect anomalous misalignment patterns."""
        if historical_indices is None:
            historical_indices = self.index_history[-100:]  # Last 100 indices

        if len(historical_indices) < 10:
            return {'anomaly_detected': False, 'reason': 'insufficient_historical_data'}

        # Calculate statistical baseline
        historical_values = [idx.index_value for idx in historical_indices]
        mean_value = np.mean(historical_values)
        std_value = np.std(historical_values)

        # Check if current index is anomalous
        z_score = (current_index.index_value - mean_value) / max(std_value, 0.001)
        is_anomalous = abs(z_score) > threshold_sigma

        anomaly_info = {
            'anomaly_detected': is_anomalous,
            'z_score': z_score,
            'threshold_sigma': threshold_sigma,
            'baseline_mean': mean_value,
            'baseline_std': std_value,
            'deviation_from_mean': current_index.index_value - mean_value
        }

        if is_anomalous:
            anomaly_info['anomaly_type'] = 'high_misalignment' if z_score > 0 else 'low_misalignment'
            anomaly_info['severity'] = abs(z_score) / threshold_sigma

        return anomaly_info

    def _create_cache_key(
        self,
        interpretations: List[Interpretation],
        signals: List[Signal],
        method: IndexCalculationMethod,
        context: Dict[str, Any] = None
    ) -> str:
        """Create cache key for index calculation."""
        # Create deterministic key based on entity IDs and parameters
        interp_ids = sorted([str(getattr(i, 'id', i)) for i in interpretations])
        signal_ids = sorted([str(getattr(s, 'id', s)) for s in signals])

        context_hash = hash(str(sorted(context.items()))) if context else 0

        key_components = [
            ','.join(interp_ids),
            ','.join(signal_ids),
            method.value,
            str(context_hash)
        ]

        return '|'.join(key_components)

    async def get_engine_stats(self) -> Dict[str, Any]:
        """Get engine performance statistics."""
        return {
            'calculators_available': len(self.calculators),
            'calculations_performed': self.engine_stats['total_calculations'],
            'cache_performance': {
                'cache_size': len(self.calculation_cache),
                'cache_hit_rate': self.engine_stats['cache_hits'] / max(1, self.engine_stats['total_calculations'])
            },
            'performance_metrics': {
                'avg_calculation_time': self.engine_stats['avg_calculation_time'],
                'error_rate': self.engine_stats['error_count'] / max(1, self.engine_stats['total_calculations'])
            },
            'historical_data': {
                'indices_calculated': len(self.index_history),
                'oldest_index': min([idx.timestamp for idx in self.index_history]) if self.index_history else None,
                'newest_index': max([idx.timestamp for idx in self.index_history]) if self.index_history else None
            },
            'calculator_complexity': {
                method.value: calculator.get_complexity_score()
                for method, calculator in self.calculators.items()
            }
        }

    async def clear_cache(self):
        """Clear calculation cache."""
        self.calculation_cache.clear()

    async def optimize_calculators(self) -> Dict[str, Any]:
        """Optimize calculator performance based on usage patterns."""
        # Analyze usage patterns and suggest optimizations
        optimizations = []

        if self.engine_stats['total_calculations'] > 100:
            # Identify most used methods
            method_usage = defaultdict(int)
            for index in self.index_history:
                method_usage[index.calculation_method] += 1

            most_used = max(method_usage.items(), key=lambda x: x[1])

            optimizations.append({
                'optimization': 'prioritize_calculator',
                'method': most_used[0].value,
                'usage_percentage': most_used[1] / self.engine_stats['total_calculations']
            })

        return {'optimizations': optimizations}

# Global misalignment index engine instance
misalignment_index_engine = MisalignmentIndexEngine()

# Convenience functions for external use
async def calculate_misalignment_index(
    interpretations: List[Interpretation],
    signals: List[Signal],
    method: IndexCalculationMethod = IndexCalculationMethod.VECTOR_DISTANCE,
    context: Dict[str, Any] = None
) -> MisalignmentIndex:
    """Calculate misalignment index."""
    return await misalignment_index_engine.calculate_misalignment_index(
        interpretations, signals, method, context
    )

async def calculate_ensemble_index(
    interpretations: List[Interpretation],
    signals: List[Signal],
    context: Dict[str, Any] = None
) -> MisalignmentIndex:
    """Calculate ensemble misalignment index."""
    return await misalignment_index_engine.calculate_ensemble_index(
        interpretations, signals, context
    )

async def analyze_index_trends(time_window: float = 3600.0) -> Dict[str, Any]:
    """Analyze misalignment index trends."""
    return await misalignment_index_engine.analyze_index_trends(time_window)

async def detect_anomalous_misalignment(
    current_index: MisalignmentIndex,
    threshold_sigma: float = 2.0
) -> Dict[str, Any]:
    """Detect anomalous misalignment."""
    return await misalignment_index_engine.detect_anomalous_misalignment(
        current_index, threshold_sigma=threshold_sigma
    )
