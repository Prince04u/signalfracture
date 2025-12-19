"""
SIGNALFRACTURE Semantic Entropy Engine
Ultra-high complexity analytics engine for calculating semantic entropy,
information disorder, and meaning degradation analysis.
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
from sklearn.cluster import KMeans
from collections import defaultdict

from ..models import Interpretation, Signal
from ..db import cache_manager
from ..config import settings

logger = logging.getLogger(__name__)

class EntropyType(Enum):
    """Types of semantic entropy."""
    SHANNON_ENTROPY = "shannon_entropy"
    RENYI_ENTROPY = "renyi_entropy"
    TSALLIS_ENTROPY = "tsallis_entropy"
    CONDITIONAL_ENTROPY = "conditional_entropy"
    MUTUAL_INFORMATION = "mutual_information"
    CROSS_ENTROPY = "cross_entropy"
    KULLBACK_LEIBLER = "kullback_leibler"
    JENSEN_SHANNON = "jensen_shannon"

class EntropyCalculationMethod(Enum):
    """Methods for entropy calculation."""
    PROBABILITY_DISTRIBUTION = "probability_distribution"
    INFORMATION_THEORETIC = "information_theoretic"
    GRAPH_THEORETIC = "graph_theoretic"
    TOPOLOGICAL = "topological"
    FRACTAL_DIMENSION = "fractal_dimension"
    COMPLEX_NETWORKS = "complex_networks"
    DYNAMICAL_SYSTEMS = "dynamical_systems"

@dataclass
class SemanticEntropy:
    """Semantic entropy calculation result."""
    entropy_value: float
    entropy_type: EntropyType
    calculation_method: EntropyCalculationMethod
    confidence: float
    components: Dict[str, float] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def get_entropy_level(self) -> str:
        """Get entropy level classification."""
        if self.entropy_value >= 0.8:
            return "maximum_disorder"
        elif self.entropy_value >= 0.6:
            return "high_disorder"
        elif self.entropy_value >= 0.4:
            return "moderate_disorder"
        elif self.entropy_value >= 0.2:
            return "low_disorder"
        else:
            return "minimal_disorder"

    def get_information_content(self) -> float:
        """Get information content (inverse of entropy)."""
        return 1.0 - self.entropy_value

class EntropyCalculator(ABC):
    """Abstract base class for entropy calculators."""

    @abstractmethod
    async def calculate_entropy(
        self,
        interpretations: List[Interpretation],
        context: Dict[str, Any] = None
    ) -> SemanticEntropy:
        """Calculate semantic entropy."""
        pass

    @abstractmethod
    def get_supported_method(self) -> EntropyCalculationMethod:
        """Get supported calculation method."""
        pass

    @abstractmethod
    def get_complexity_score(self) -> float:
        """Get computational complexity score."""
        pass

class ProbabilityDistributionEntropyCalculator(EntropyCalculator):
    """Probability distribution-based entropy calculation."""

    def __init__(self, alpha: float = 1.0):
        self.alpha = alpha  # Parameter for Renyi/Tsallis entropy

    async def calculate_entropy(
        self,
        interpretations: List[Interpretation],
        context: Dict[str, Any] = None
    ) -> SemanticEntropy:
        """Calculate entropy using probability distributions."""
        start_time = time.time()

        if not interpretations:
            return SemanticEntropy(
                entropy_value=0.0,
                entropy_type=EntropyType.SHANNON_ENTROPY,
                calculation_method=self.get_supported_method(),
                confidence=0.0
            )

        # Extract semantic features from interpretations
        semantic_features = await self._extract_semantic_features(interpretations)

        # Create probability distributions
        distributions = await self._create_probability_distributions(semantic_features)

        # Calculate entropy using multiple methods
        entropy_results = {}
        for entropy_type in EntropyType:
            if entropy_type == EntropyType.SHANNON_ENTROPY:
                entropy_results[entropy_type] = await self._calculate_shannon_entropy(distributions)
            elif entropy_type == EntropyType.RENYI_ENTROPY:
                entropy_results[entropy_type] = await self._calculate_renyi_entropy(distributions, self.alpha)
            elif entropy_type == EntropyType.TSALLIS_ENTROPY:
                entropy_results[entropy_type] = await self._calculate_tsallis_entropy(distributions, self.alpha)
            elif entropy_type == EntropyType.CONDITIONAL_ENTROPY:
                entropy_results[entropy_type] = await self._calculate_conditional_entropy(distributions)
            elif entropy_type == EntropyType.MUTUAL_INFORMATION:
                entropy_results[entropy_type] = await self._calculate_mutual_information(distributions)

        # Use Shannon entropy as primary measure
        primary_entropy = entropy_results.get(EntropyType.SHANNON_ENTROPY, 0.0)

        # Calculate confidence based on sample size and distribution quality
        sample_size = len(interpretations)
        distribution_quality = await self._assess_distribution_quality(distributions)
        confidence = min(1.0, (sample_size / 50.0) * distribution_quality)

        # Component breakdown
        components = {
            'shannon_entropy': entropy_results.get(EntropyType.SHANNON_ENTROPY, 0.0),
            'renyi_entropy': entropy_results.get(EntropyType.RENYI_ENTROPY, 0.0),
            'conditional_entropy': entropy_results.get(EntropyType.CONDITIONAL_ENTROPY, 0.0),
            'mutual_information': entropy_results.get(EntropyType.MUTUAL_INFORMATION, 0.0)
        }

        calculation_time = time.time() - start_time

        return SemanticEntropy(
            entropy_value=primary_entropy,
            entropy_type=EntropyType.SHANNON_ENTROPY,
            calculation_method=self.get_supported_method(),
            confidence=confidence,
            components=components,
            metadata={
                'sample_size': sample_size,
                'distributions_analyzed': len(distributions),
                'calculation_time': calculation_time,
                'distribution_quality': distribution_quality,
                'all_entropy_measures': {et.value: value for et, value in entropy_results.items()}
            }
        )

    async def _extract_semantic_features(self, interpretations: List[Interpretation]) -> List[Dict[str, float]]:
        """Extract semantic features from interpretations."""
        features = []

        for interp in interpretations:
            feature_dict = {
                'confidence': interp.confidence_score,
                'semantic_drift': getattr(interp, 'semantic_drift', 0.0),
                'cognitive_load': getattr(interp, 'cognitive_load', 0.5),
                'processing_time': getattr(interp, 'processing_time', 0.1),
                'emotional_stability': 1.0 - abs(getattr(interp, 'emotional_response', {}).get('stress', 0.0)),
                'meaning_coherence': await self._calculate_meaning_coherence(interp)
            }
            features.append(feature_dict)

        return features

    async def _calculate_meaning_coherence(self, interpretation: Interpretation) -> float:
        """Calculate coherence of reconstructed meaning."""
        coherence = 0.5  # Base coherence

        # Confidence contributes to coherence
        coherence += interpretation.confidence_score * 0.3

        # Low semantic drift increases coherence
        drift_penalty = getattr(interpretation, 'semantic_drift', 0.0) * 0.2
        coherence -= drift_penalty

        # Processing time affects coherence (too fast or too slow reduces coherence)
        processing_time = getattr(interpretation, 'processing_time', 0.1)
        optimal_time = 0.5
        time_penalty = abs(processing_time - optimal_time) * 2.0
        coherence -= min(0.2, time_penalty)

        return max(0.0, min(1.0, coherence))

    async def _create_probability_distributions(self, features: List[Dict[str, float]]) -> Dict[str, np.ndarray]:
        """Create probability distributions from features."""
        distributions = {}

        # Convert feature lists to numpy arrays
        feature_names = features[0].keys() if features else []
        feature_arrays = {name: np.array([f[name] for f in features]) for name in feature_names}

        # Create histograms for each feature
        for name, values in feature_arrays.items():
            if len(values) > 0:
                # Create probability distribution
                hist, bin_edges = np.histogram(values, bins=20, density=True)
                hist = hist / np.sum(hist)  # Normalize to probability distribution
                distributions[name] = hist

        # Create joint distribution approximation
        if len(features) > 1:
            # Simple joint distribution using PCA
            feature_matrix = np.array([[f[name] for name in feature_names] for f in features])
            if feature_matrix.shape[0] > 1 and feature_matrix.shape[1] > 1:
                try:
                    pca = PCA(n_components=min(5, feature_matrix.shape[1]))
                    pca_components = pca.fit_transform(feature_matrix)

                    # Create distribution from first principal component
                    pc1_values = pca_components[:, 0]
                    hist, _ = np.histogram(pc1_values, bins=15, density=True)
                    hist = hist / np.sum(hist)
                    distributions['joint_pca'] = hist
                except:
                    distributions['joint_pca'] = np.ones(15) / 15  # Uniform distribution fallback

        return distributions

    async def _calculate_shannon_entropy(self, distributions: Dict[str, np.ndarray]) -> float:
        """Calculate Shannon entropy."""
        total_entropy = 0.0
        total_weight = 0.0

        for name, dist in distributions.items():
            if np.sum(dist) > 0:
                # Normalize distribution
                dist = dist / np.sum(dist)

                # Calculate entropy for non-zero probabilities
                entropy = 0.0
                for p in dist:
                    if p > 0:
                        entropy -= p * np.log2(p)

                # Weight by distribution size (larger distributions get more weight)
                weight = len(dist)
                total_entropy += entropy * weight
                total_weight += weight

        return total_entropy / max(1.0, total_weight)

    async def _calculate_renyi_entropy(self, distributions: Dict[str, np.ndarray], alpha: float) -> float:
        """Calculate Renyi entropy."""
        if alpha == 1.0:
            return await self._calculate_shannon_entropy(distributions)

        total_entropy = 0.0
        total_weight = 0.0

        for name, dist in distributions.items():
            if np.sum(dist) > 0:
                dist = dist / np.sum(dist)

                entropy = 0.0
                for p in dist:
                    if p > 0:
                        entropy += p ** alpha

                if entropy > 0:
                    entropy = (1.0 / (1.0 - alpha)) * np.log2(entropy)

                weight = len(dist)
                total_entropy += entropy * weight
                total_weight += weight

        return total_entropy / max(1.0, total_weight)

    async def _calculate_tsallis_entropy(self, distributions: Dict[str, np.ndarray], q: float) -> float:
        """Calculate Tsallis entropy."""
        if q == 1.0:
            return await self._calculate_shannon_entropy(distributions)

        total_entropy = 0.0
        total_weight = 0.0

        for name, dist in distributions.items():
            if np.sum(dist) > 0:
                dist = dist / np.sum(dist)

                entropy = 0.0
                for p in dist:
                    if p > 0:
                        entropy += p ** q

                entropy = (1.0 - entropy) / (q - 1.0)

                weight = len(dist)
                total_entropy += entropy * weight
                total_weight += weight

        return total_entropy / max(1.0, total_weight)

    async def _calculate_conditional_entropy(self, distributions: Dict[str, np.ndarray]) -> float:
        """Calculate conditional entropy."""
        if len(distributions) < 2:
            return 0.0

        # Use two main distributions for conditional entropy
        dist_names = list(distributions.keys())
        p_x = distributions[dist_names[0]]
        p_y = distributions[dist_names[1]] if len(dist_names) > 1 else p_x

        # Create joint distribution approximation
        joint = np.outer(p_x, p_y)
        joint = joint / np.sum(joint)

        # Marginalize
        p_x_marginal = np.sum(joint, axis=1)
        p_y_marginal = np.sum(joint, axis=0)

        # Calculate conditional entropy H(X|Y)
        conditional_entropy = 0.0
        for i in range(len(p_x)):
            for j in range(len(p_y)):
                if joint[i, j] > 0 and p_y_marginal[j] > 0:
                    conditional_entropy -= joint[i, j] * np.log2(joint[i, j] / p_y_marginal[j])

        return conditional_entropy

    async def _calculate_mutual_information(self, distributions: Dict[str, np.ndarray]) -> float:
        """Calculate mutual information."""
        if len(distributions) < 2:
            return 0.0

        # Calculate entropies
        h_x = await self._calculate_shannon_entropy({'x': distributions[list(distributions.keys())[0]]})
        h_y = await self._calculate_shannon_entropy({'y': distributions[list(distributions.keys())[1]]})
        h_xy = await self._calculate_conditional_entropy(distributions)

        # Mutual information I(X;Y) = H(X) + H(Y) - H(X,Y)
        mutual_info = h_x + h_y - h_xy

        return max(0.0, mutual_info)

    async def _assess_distribution_quality(self, distributions: Dict[str, np.ndarray]) -> float:
        """Assess quality of probability distributions."""
        if not distributions:
            return 0.0

        quality_scores = []

        for name, dist in distributions.items():
            # Check for uniformity (bad) vs. structure (good)
            uniformity = stats.kstest(dist, 'uniform').pvalue

            # Check for sparsity (concentration in few bins is good)
            non_zero_bins = np.sum(dist > 0)
            sparsity_ratio = non_zero_bins / len(dist)

            # Combine metrics (lower uniformity + higher sparsity = better quality)
            quality = (1.0 - uniformity) * sparsity_ratio
            quality_scores.append(quality)

        return np.mean(quality_scores) if quality_scores else 0.0

    def get_supported_method(self) -> EntropyCalculationMethod:
        return EntropyCalculationMethod.PROBABILITY_DISTRIBUTION

    def get_complexity_score(self) -> float:
        return 0.7

class InformationTheoreticEntropyCalculator(EntropyCalculator):
    """Information-theoretic entropy calculation."""

    async def calculate_entropy(
        self,
        interpretations: List[Interpretation],
        context: Dict[str, Any] = None
    ) -> SemanticEntropy:
        """Calculate entropy using information theory."""
        start_time = time.time()

        if not interpretations:
            return SemanticEntropy(
                entropy_value=0.0,
                entropy_type=EntropyType.CROSS_ENTROPY,
                calculation_method=self.get_supported_method(),
                confidence=0.0
            )

        # Create semantic symbol sequences
        symbol_sequences = await self._create_symbol_sequences(interpretations)

        # Calculate entropy measures
        shannon_entropy = await self._calculate_sequence_entropy(symbol_sequences)
        cross_entropy = await self._calculate_cross_entropy(symbol_sequences)
        kl_divergence = await self._calculate_kl_divergence(symbol_sequences)

        # Use cross-entropy as primary measure (more sensitive to misalignment)
        primary_entropy = cross_entropy

        # Calculate confidence
        sequence_length = sum(len(seq) for seq in symbol_sequences)
        confidence = min(1.0, sequence_length / 1000.0)

        components = {
            'shannon_entropy': shannon_entropy,
            'cross_entropy': cross_entropy,
            'kl_divergence': kl_divergence,
            'sequence_complexity': await self._calculate_sequence_complexity(symbol_sequences)
        }

        calculation_time = time.time() - start_time

        return SemanticEntropy(
            entropy_value=primary_entropy,
            entropy_type=EntropyType.CROSS_ENTROPY,
            calculation_method=self.get_supported_method(),
            confidence=confidence,
            components=components,
            metadata={
                'sequences_analyzed': len(symbol_sequences),
                'total_symbols': sequence_length,
                'calculation_time': calculation_time,
                'vocabulary_size': await self._calculate_vocabulary_size(symbol_sequences)
            }
        )

    async def _create_symbol_sequences(self, interpretations: List[Interpretation]) -> List[List[str]]:
        """Create symbol sequences from interpretations."""
        sequences = []

        for interp in interpretations:
            sequence = []

            # Convert interpretation features to symbols
            confidence_level = 'H' if interp.confidence_score > 0.7 else 'M' if interp.confidence_score > 0.4 else 'L'
            sequence.append(confidence_level)

            drift_level = 'H' if getattr(interp, 'semantic_drift', 0.0) > 0.7 else 'M' if getattr(interp, 'semantic_drift', 0.0) > 0.4 else 'L'
            sequence.append(f"D{drift_level}")

            cognitive_level = 'H' if getattr(interp, 'cognitive_load', 0.5) > 0.7 else 'L'
            sequence.append(f"C{cognitive_level}")

            # Add meaning symbols based on reconstructed meaning
            meaning_symbols = await self._extract_meaning_symbols(interp)
            sequence.extend(meaning_symbols)

            sequences.append(sequence)

        return sequences

    async def _extract_meaning_symbols(self, interpretation: Interpretation) -> List[str]:
        """Extract meaning symbols from interpretation."""
        symbols = []

        if hasattr(interpretation, 'reconstructed_meaning'):
            meaning = interpretation.reconstructed_meaning

            # Core meaning symbols
            if 'core_meaning' in meaning:
                core = meaning['core_meaning']
                symbols.extend([f"CORE_{i}" for i in range(min(3, len(core)))])

            # Alternative meanings
            if 'alternative_meanings' in meaning:
                alt_count = len(meaning['alternative_meanings'])
                symbols.append(f"ALT_{min(5, alt_count)}")

        return symbols

    async def _calculate_sequence_entropy(self, sequences: List[List[str]]) -> float:
        """Calculate entropy of symbol sequences."""
        if not sequences:
            return 0.0

        # Flatten all sequences
        all_symbols = [symbol for seq in sequences for symbol in seq]

        if not all_symbols:
            return 0.0

        # Count symbol frequencies
        symbol_counts = defaultdict(int)
        for symbol in all_symbols:
            symbol_counts[symbol] += 1

        total_symbols = len(all_symbols)

        # Calculate Shannon entropy
        entropy = 0.0
        for count in symbol_counts.values():
            probability = count / total_symbols
            entropy -= probability * math.log2(probability)

        # Normalize by log of vocabulary size
        vocab_size = len(symbol_counts)
        if vocab_size > 1:
            max_entropy = math.log2(vocab_size)
            entropy = entropy / max_entropy

        return min(1.0, entropy)

    async def _calculate_cross_entropy(self, sequences: List[List[str]]) -> float:
        """Calculate cross-entropy between sequences."""
        if len(sequences) < 2:
            return 0.0

        # Use first sequence as reference
        reference_seq = sequences[0]

        cross_entropies = []

        for seq in sequences[1:]:
            if not seq:
                continue

            # Create probability distributions
            ref_counts = defaultdict(int)
            for symbol in reference_seq:
                ref_counts[symbol] += 1

            seq_counts = defaultdict(int)
            for symbol in seq:
                seq_counts[symbol] += 1

            # Calculate cross-entropy
            cross_entropy = 0.0
            total_ref = len(reference_seq)

            for symbol, count in seq_counts.items():
                seq_prob = count / len(seq)
                ref_prob = ref_counts.get(symbol, 0) / total_ref

                if ref_prob > 0:
                    cross_entropy -= seq_prob * math.log2(ref_prob)
                else:
                    # Symbol not in reference - maximum penalty
                    cross_entropy += seq_prob * 10  # Large penalty for novel symbols

            cross_entropies.append(cross_entropy)

        return np.mean(cross_entropies) if cross_entropies else 0.0

    async def _calculate_kl_divergence(self, sequences: List[List[str]]) -> float:
        """Calculate KL divergence between sequence distributions."""
        if len(sequences) < 2:
            return 0.0

        # Create symbol frequency distributions
        distributions = []

        for seq in sequences:
            counts = defaultdict(int)
            for symbol in seq:
                counts[symbol] += 1

            total = len(seq)
            if total > 0:
                dist = {symbol: count/total for symbol, count in counts.items()}
                distributions.append(dist)

        if len(distributions) < 2:
            return 0.0

        # Calculate pairwise KL divergences
        kl_divs = []

        for i in range(len(distributions)):
            for j in range(i + 1, len(distributions)):
                dist_p = distributions[i]
                dist_q = distributions[j]

                # Get all symbols
                all_symbols = set(dist_p.keys()) | set(dist_q.keys())

                kl_div = 0.0
                for symbol in all_symbols:
                    p = dist_p.get(symbol, 0.0)
                    q = dist_q.get(symbol, 1e-10)  # Small epsilon to avoid division by zero

                    if p > 0:
                        kl_div += p * math.log2(p / q)

                kl_divs.append(kl_div)

        return np.mean(kl_divs) if kl_divs else 0.0

    async def _calculate_sequence_complexity(self, sequences: List[List[str]]) -> float:
        """Calculate complexity of symbol sequences."""
        if not sequences:
            return 0.0

        complexities = []

        for seq in sequences:
            if len(seq) < 2:
                complexities.append(0.0)
                continue

            # Calculate Lempel-Ziv complexity (simplified)
            complexity = await self._lempel_ziv_complexity(seq)
            complexities.append(complexity)

        return np.mean(complexities) if complexities else 0.0

    async def _lempel_ziv_complexity(self, sequence: List[str]) -> float:
        """Calculate Lempel-Ziv complexity (simplified implementation)."""
        if len(sequence) <= 1:
            return 0.0

        # Simple substring counting approach
        substrings = set()
        i = 0

        while i < len(sequence):
            j = 1
            while i + j <= len(sequence):
                substring = tuple(sequence[i:i+j])
                if substring not in substrings:
                    substrings.add(substring)
                    break
                j += 1

            if j >= len(sequence) - i:
                break
            i += j

        # Normalize by sequence length
        complexity = len(substrings) / len(sequence)

        return min(1.0, complexity)

    async def _calculate_vocabulary_size(self, sequences: List[List[str]]) -> int:
        """Calculate total vocabulary size across sequences."""
        all_symbols = set()
        for seq in sequences:
            all_symbols.update(seq)

        return len(all_symbols)

    def get_supported_method(self) -> EntropyCalculationMethod:
        return EntropyCalculationMethod.INFORMATION_THEORETIC

    def get_complexity_score(self) -> float:
        return 0.8

class SemanticEntropyEngine:
    """Main semantic entropy engine coordinating all entropy calculations."""

    def __init__(self):
        self.calculators: Dict[EntropyCalculationMethod, EntropyCalculator] = {}
        self.entropy_history: List[SemanticEntropy] = []
        self.calculation_cache: Dict[str, SemanticEntropy] = {}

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
        """Initialize entropy calculators."""
        self.calculators = {
            EntropyCalculationMethod.PROBABILITY_DISTRIBUTION: ProbabilityDistributionEntropyCalculator(),
            EntropyCalculationMethod.INFORMATION_THEORETIC: InformationTheoreticEntropyCalculator(),
        }

    async def calculate_semantic_entropy(
        self,
        interpretations: List[Interpretation],
        method: EntropyCalculationMethod = EntropyCalculationMethod.PROBABILITY_DISTRIBUTION,
        context: Dict[str, Any] = None,
        use_cache: bool = True
    ) -> SemanticEntropy:
        """Calculate semantic entropy using specified method."""
        start_time = time.time()

        # Create cache key
        cache_key = self._create_cache_key(interpretations, method, context)

        # Check cache
        if use_cache and cache_key in self.calculation_cache:
            self.engine_stats['cache_hits'] += 1
            return self.calculation_cache[cache_key]

        try:
            # Get appropriate calculator
            calculator = self.calculators.get(method)
            if not calculator:
                raise ValueError(f"No calculator available for method: {method}")

            # Calculate entropy
            entropy = await calculator.calculate_entropy(interpretations, context)

            # Store in cache
            if use_cache:
                self.calculation_cache[cache_key] = entropy

            # Store in history
            self.entropy_history.append(entropy)

            # Update performance stats
            calculation_time = time.time() - start_time
            self.engine_stats['total_calculations'] += 1
            self.engine_stats['avg_calculation_time'] = (
                (self.engine_stats['avg_calculation_time'] * (self.engine_stats['total_calculations'] - 1)) +
                calculation_time
            ) / self.engine_stats['total_calculations']

            return entropy

        except Exception as e:
            self.engine_stats['error_count'] += 1
            logger.error(f"Semantic entropy calculation failed: {e}")

            # Return default entropy on error
            return SemanticEntropy(
                entropy_value=0.0,
                entropy_type=EntropyType.SHANNON_ENTROPY,
                calculation_method=method,
                confidence=0.0,
                metadata={'error': str(e)}
            )

    async def calculate_ensemble_entropy(
        self,
        interpretations: List[Interpretation],
        context: Dict[str, Any] = None,
        weights: Dict[EntropyCalculationMethod, float] = None
    ) -> SemanticEntropy:
        """Calculate ensemble semantic entropy using multiple methods."""
        if not weights:
            # Default equal weights
            weights = {method: 1.0 / len(self.calculators) for method in self.calculators.keys()}

        # Calculate entropies using all methods
        entropies = {}
        for method in self.calculators.keys():
            entropies[method] = await self.calculate_semantic_entropy(
                interpretations, method, context
            )

        # Combine results using weighted average
        weighted_values = []
        weighted_confidences = []
        component_contributions = defaultdict(list)

        for method, entropy in entropies.items():
            weight = weights.get(method, 0.0)
            if weight > 0:
                weighted_values.append(entropy.entropy_value * weight)
                weighted_confidences.append(entropy.confidence * weight)

                # Collect component contributions
                for component_name, component_value in entropy.components.items():
                    component_contributions[component_name].append(component_value * weight)

        # Aggregate results
        ensemble_value = sum(weighted_values)
        ensemble_confidence = sum(weighted_confidences)

        # Aggregate components
        ensemble_components = {}
        for component_name, contributions in component_contributions.items():
            ensemble_components[component_name] = sum(contributions)

        return SemanticEntropy(
            entropy_value=ensemble_value,
            entropy_type=EntropyType.SHANNON_ENTROPY,  # Default
            calculation_method=EntropyCalculationMethod.PROBABILITY_DISTRIBUTION,  # Default
            confidence=ensemble_confidence,
            components=ensemble_components,
            metadata={
                'ensemble_methods': list(entropies.keys()),
                'method_weights': weights,
                'individual_entropies': {method.value: entropy.entropy_value for method, entropy in entropies.items()}
            }
        )

    async def analyze_entropy_trends(
        self,
        time_window: float = 3600.0  # 1 hour
    ) -> Dict[str, Any]:
        """Analyze trends in semantic entropy over time."""
        current_time = time.time()
        recent_entropies = [
            entropy for entropy in self.entropy_history
            if current_time - entropy.timestamp <= time_window
        ]

        if not recent_entropies:
            return {'trend': 'insufficient_data'}

        # Calculate trends
        values = [entropy.entropy_value for entropy in recent_entropies]
        timestamps = [entropy.timestamp for entropy in recent_entropies]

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
        avg_entropy = np.mean(values)
        std_entropy = np.std(values)
        min_entropy = np.min(values)
        max_entropy = np.max(values)

        return {
            'trend_direction': trend_direction,
            'trend_strength': trend_strength,
            'correlation_coefficient': r_value,
            'average_entropy': avg_entropy,
            'entropy_volatility': std_entropy,
            'min_entropy': min_entropy,
            'max_entropy': max_entropy,
            'samples_analyzed': len(recent_entropies),
            'time_window_seconds': time_window
        }

    async def detect_entropy_anomalies(
        self,
        current_entropy: SemanticEntropy,
        historical_entropies: List[SemanticEntropy] = None,
        threshold_sigma: float = 2.0
    ) -> Dict[str, Any]:
        """Detect anomalous entropy patterns."""
        if historical_entropies is None:
            historical_entropies = self.entropy_history[-100:]  # Last 100 entropies

        if len(historical_entropies) < 10:
            return {'anomaly_detected': False, 'reason': 'insufficient_historical_data'}

        # Calculate statistical baseline
        historical_values = [ent.entropy_value for ent in historical_entropies]
        mean_value = np.mean(historical_values)
        std_value = np.std(historical_values)

        # Check if current entropy is anomalous
        z_score = (current_entropy.entropy_value - mean_value) / max(std_value, 0.001)
        is_anomalous = abs(z_score) > threshold_sigma

        anomaly_info = {
            'anomaly_detected': is_anomalous,
            'z_score': z_score,
            'threshold_sigma': threshold_sigma,
            'baseline_mean': mean_value,
            'baseline_std': std_value,
            'deviation_from_mean': current_entropy.entropy_value - mean_value
        }

        if is_anomalous:
            anomaly_info['anomaly_type'] = 'high_entropy' if z_score > 0 else 'low_entropy'
            anomaly_info['severity'] = abs(z_score) / threshold_sigma

        return anomaly_info

    def _create_cache_key(
        self,
        interpretations: List[Interpretation],
        method: EntropyCalculationMethod,
        context: Dict[str, Any] = None
    ) -> str:
        """Create cache key for entropy calculation."""
        # Create deterministic key based on entity IDs and parameters
        interp_ids = sorted([str(getattr(i, 'id', i)) for i in interpretations])
        context_hash = hash(str(sorted(context.items()))) if context else 0

        key_components = [
            ','.join(interp_ids),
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
                'entropies_calculated': len(self.entropy_history),
                'oldest_entropy': min([ent.timestamp for ent in self.entropy_history]) if self.entropy_history else None,
                'newest_entropy': max([ent.timestamp for ent in self.entropy_history]) if self.entropy_history else None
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
            for entropy in self.entropy_history:
                method_usage[entropy.calculation_method] += 1

            most_used = max(method_usage.items(), key=lambda x: x[1])

            optimizations.append({
                'optimization': 'prioritize_calculator',
                'method': most_used[0].value,
                'usage_percentage': most_used[1] / self.engine_stats['total_calculations']
            })

        return {'optimizations': optimizations}

# Global semantic entropy engine instance
semantic_entropy_engine = SemanticEntropyEngine()

# Convenience functions for external use
async def calculate_semantic_entropy(
    interpretations: List[Interpretation],
    method: EntropyCalculationMethod = EntropyCalculationMethod.PROBABILITY_DISTRIBUTION,
    context: Dict[str, Any] = None
) -> SemanticEntropy:
    """Calculate semantic entropy."""
    return await semantic_entropy_engine.calculate_semantic_entropy(
        interpretations, method, context
    )

async def calculate_ensemble_entropy(
    interpretations: List[Interpretation],
    context: Dict[str, Any] = None
) -> SemanticEntropy:
    """Calculate ensemble semantic entropy."""
    return await semantic_entropy_engine.calculate_ensemble_entropy(
        interpretations, context
    )

async def analyze_entropy_trends(time_window: float = 3600.0) -> Dict[str, Any]:
    """Analyze semantic entropy trends."""
    return await semantic_entropy_engine.analyze_entropy_trends(time_window)

async def detect_entropy_anomalies(
    current_entropy: SemanticEntropy,
    threshold_sigma: float = 2.0
) -> Dict[str, Any]:
    """Detect anomalous entropy."""
    return await semantic_entropy_engine.detect_entropy_anomalies(
        current_entropy, threshold_sigma=threshold_sigma
    )
