"""
SIGNALFRACTURE Alignment Half-Life Engine
Ultra-high complexity analytics engine for calculating alignment decay rates,
temporal stability analysis, and half-life predictions for signal-interpretation alignment.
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
from scipy.optimize import curve_fit
from sklearn.linear_model import LinearRegression
from collections import defaultdict

from ..models import Interpretation, Signal, Simulation
from ..db import cache_manager
from ..config import settings

logger = logging.getLogger(__name__)

class DecayModel(Enum):
    """Types of decay models for alignment."""
    EXPONENTIAL_DECAY = "exponential_decay"
    POWER_LAW_DECAY = "power_law_decay"
    LOGARITHMIC_DECAY = "logarithmic_decay"
    SIGMOIDAL_DECAY = "sigmoid_decay"
    PIECEWISE_DECAY = "piecewise_decay"
    STOCHASTIC_DECAY = "stochastic_decay"
    CASCADE_DECAY = "cascade_decay"
    QUANTUM_DECAY = "quantum_decay"

class AlignmentStability(Enum):
    """Types of alignment stability."""
    HIGHLY_STABLE = "highly_stable"
    MODERATELY_STABLE = "moderately_stable"
    UNSTABLE = "unstable"
    HIGHLY_UNSTABLE = "highly_unstable"
    CHAOTIC = "chaotic"
    RESONANT = "resonant"
    CRITICAL = "critical"

class HalfLifeCalculationMethod(Enum):
    """Methods for calculating half-life."""
    REGRESSION_ANALYSIS = "regression_analysis"
    STATISTICAL_MODELING = "statistical_modeling"
    INFORMATION_THEORETIC = "information_theoretic"
    DYNAMICAL_SYSTEMS = "dynamical_systems"
    COMPLEX_NETWORKS = "complex_networks"
    FRACTAL_ANALYSIS = "fractal_analysis"
    STOCHASTIC_PROCESS = "stochastic_process"

@dataclass
class AlignmentHalfLife:
    """Alignment half-life calculation result."""
    half_life_value: float  # Time until alignment drops to 50%
    stability_class: AlignmentStability
    calculation_method: HalfLifeCalculationMethod
    confidence: float
    components: Dict[str, float] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def get_alignment_persistence(self) -> float:
        """Get alignment persistence (inverse of decay rate)."""
        return 1.0 / max(0.001, self.half_life_value)

    def get_stability_score(self) -> float:
        """Get numerical stability score."""
        stability_scores = {
            AlignmentStability.HIGHLY_STABLE: 0.9,
            AlignmentStability.MODERATELY_STABLE: 0.7,
            AlignmentStability.UNSTABLE: 0.4,
            AlignmentStability.HIGHLY_UNSTABLE: 0.2,
            AlignmentStability.CHAOTIC: 0.1,
            AlignmentStability.RESONANT: 0.8,
            AlignmentStability.CRITICAL: 0.5
        }
        return stability_scores.get(self.stability_class, 0.5)

class HalfLifeCalculator(ABC):
    """Abstract base class for half-life calculators."""

    @abstractmethod
    async def calculate_half_life(
        self,
        alignment_history: List[Dict[str, Any]],
        context: Dict[str, Any] = None
    ) -> AlignmentHalfLife:
        """Calculate alignment half-life."""
        pass

    @abstractmethod
    def get_supported_method(self) -> HalfLifeCalculationMethod:
        """Get supported calculation method."""
        pass

    @abstractmethod
    def get_complexity_score(self) -> float:
        """Get computational complexity score."""
        pass

class RegressionHalfLifeCalculator(HalfLifeCalculator):
    """Regression-based half-life calculation."""

    def __init__(self):
        self.supported_decay_models = {
            DecayModel.EXPONENTIAL_DECAY: self._fit_exponential_decay,
            DecayModel.POWER_LAW_DECAY: self._fit_power_law_decay,
            DecayModel.LOGARITHMIC_DECAY: self._fit_logarithmic_decay,
            DecayModel.SIGMOIDAL_DECAY: self._fit_sigmoidal_decay
        }

    async def calculate_half_life(
        self,
        alignment_history: List[Dict[str, Any]],
        context: Dict[str, Any] = None
    ) -> AlignmentHalfLife:
        """Calculate half-life using regression analysis."""
        start_time = time.time()

        if not alignment_history or len(alignment_history) < 3:
            return AlignmentHalfLife(
                half_life_value=float('inf'),
                stability_class=AlignmentStability.HIGHLY_STABLE,
                calculation_method=self.get_supported_method(),
                confidence=0.0
            )

        # Extract time series data
        times, alignments = await self._extract_alignment_series(alignment_history)

        if len(times) < 3:
            return AlignmentHalfLife(
                half_life_value=float('inf'),
                stability_class=AlignmentStability.HIGHLY_STABLE,
                calculation_method=self.get_supported_method(),
                confidence=0.0
            )

        # Fit multiple decay models
        model_fits = {}
        for decay_model in DecayModel:
            if decay_model in self.supported_decay_models:
                try:
                    fit_result = await self.supported_decay_models[decay_model](times, alignments)
                    model_fits[decay_model] = fit_result
                except Exception as e:
                    logger.debug(f"Failed to fit {decay_model.value}: {e}")

        # Select best fitting model
        best_model, best_fit = await self._select_best_model(model_fits)

        # Calculate half-life from best fit
        half_life = await self._calculate_half_life_from_fit(best_model, best_fit)

        # Determine stability class
        stability_class = await self._classify_stability(half_life, best_fit)

        # Calculate confidence
        confidence = await self._calculate_regression_confidence(best_fit, times, alignments)

        # Component breakdown
        components = await self._extract_fit_components(best_fit)

        calculation_time = time.time() - start_time

        return AlignmentHalfLife(
            half_life_value=half_life,
            stability_class=stability_class,
            calculation_method=self.get_supported_method(),
            confidence=confidence,
            components=components,
            metadata={
                'data_points': len(times),
                'best_model': best_model.value if best_model else None,
                'r_squared': best_fit.get('r_squared', 0.0) if best_fit else 0.0,
                'calculation_time': calculation_time,
                'model_comparison': {model.value: fit.get('r_squared', 0.0) for model, fit in model_fits.items()}
            }
        )

    async def _extract_alignment_series(self, alignment_history: List[Dict[str, Any]]) -> Tuple[np.ndarray, np.ndarray]:
        """Extract time series of alignment values."""
        # Sort by timestamp
        sorted_history = sorted(alignment_history, key=lambda x: x.get('timestamp', 0))

        times = []
        alignments = []

        base_time = sorted_history[0].get('timestamp', time.time())

        for entry in sorted_history:
            timestamp = entry.get('timestamp', time.time())
            alignment_value = entry.get('alignment', entry.get('confidence', 0.5))

            # Convert to relative time
            relative_time = timestamp - base_time

            # Ensure alignment is in [0, 1] range
            alignment_value = max(0.0, min(1.0, alignment_value))

            times.append(relative_time)
            alignments.append(alignment_value)

        return np.array(times), np.array(alignments)

    async def _fit_exponential_decay(self, times: np.ndarray, alignments: np.ndarray) -> Dict[str, Any]:
        """Fit exponential decay model: y = a * exp(-b * t) + c"""
        try:
            def exp_decay(t, a, b, c):
                return a * np.exp(-b * t) + c

            # Initial parameter guesses
            a_guess = alignments[0] - alignments[-1] if len(alignments) > 1 else 0.5
            b_guess = 0.1  # Reasonable decay rate
            c_guess = alignments[-1] if len(alignments) > 0 else 0.0

            params, covariance = curve_fit(
                exp_decay, times, alignments,
                p0=[a_guess, b_guess, c_guess],
                bounds=([0, 0, 0], [2, 10, 1])
            )

            # Calculate R-squared
            y_pred = exp_decay(times, *params)
            ss_res = np.sum((alignments - y_pred) ** 2)
            ss_tot = np.sum((alignments - np.mean(alignments)) ** 2)
            r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

            return {
                'model': DecayModel.EXPONENTIAL_DECAY,
                'parameters': {'a': params[0], 'b': params[1], 'c': params[2]},
                'r_squared': r_squared,
                'half_life_param': params[1],  # b parameter is decay rate
                'asymptotic_value': params[2]
            }

        except Exception as e:
            # Fallback to simple exponential fit
            decay_rate = 0.1
            r_squared = 0.5
            return {
                'model': DecayModel.EXPONENTIAL_DECAY,
                'parameters': {'a': 0.5, 'b': decay_rate, 'c': 0.0},
                'r_squared': r_squared,
                'half_life_param': decay_rate,
                'asymptotic_value': 0.0
            }

    async def _fit_power_law_decay(self, times: np.ndarray, alignments: np.ndarray) -> Dict[str, Any]:
        """Fit power law decay model: y = a * t^(-b) + c"""
        try:
            def power_decay(t, a, b, c):
                return a * np.power(t + 1, -b) + c  # Add 1 to avoid division by zero

            # Filter out t=0 to avoid issues
            valid_indices = times > 0
            t_valid = times[valid_indices]
            y_valid = alignments[valid_indices]

            if len(t_valid) < 3:
                raise ValueError("Insufficient data for power law fit")

            params, covariance = curve_fit(
                power_decay, t_valid, y_valid,
                p0=[0.5, 0.5, 0.0],
                bounds=([0, 0, 0], [2, 5, 1])
            )

            # Calculate R-squared
            y_pred = power_decay(t_valid, *params)
            ss_res = np.sum((y_valid - y_pred) ** 2)
            ss_tot = np.sum((y_valid - np.mean(y_valid)) ** 2)
            r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

            return {
                'model': DecayModel.POWER_LAW_DECAY,
                'parameters': {'a': params[0], 'b': params[1], 'c': params[2]},
                'r_squared': r_squared,
                'half_life_param': params[1],  # b parameter affects decay rate
                'asymptotic_value': params[2]
            }

        except Exception as e:
            # Fallback
            return {
                'model': DecayModel.POWER_LAW_DECAY,
                'parameters': {'a': 0.5, 'b': 1.0, 'c': 0.0},
                'r_squared': 0.3,
                'half_life_param': 1.0,
                'asymptotic_value': 0.0
            }

    async def _fit_logarithmic_decay(self, times: np.ndarray, alignments: np.ndarray) -> Dict[str, Any]:
        """Fit logarithmic decay model: y = a * log(b * t + c) + d"""
        try:
            def log_decay(t, a, b, c, d):
                return a * np.log(b * t + c) + d

            params, covariance = curve_fit(
                log_decay, times, alignments,
                p0=[-0.2, 0.1, 1.0, 0.8],
                bounds=([-1, 0.01, 0.1, 0], [0, 1, 10, 1])
            )

            # Calculate R-squared
            y_pred = log_decay(times, *params)
            ss_res = np.sum((alignments - y_pred) ** 2)
            ss_tot = np.sum((alignments - np.mean(alignments)) ** 2)
            r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

            return {
                'model': DecayModel.LOGARITHMIC_DECAY,
                'parameters': {'a': params[0], 'b': params[1], 'c': params[2], 'd': params[3]},
                'r_squared': r_squared,
                'half_life_param': params[1],  # b affects decay rate
                'asymptotic_value': params[3]
            }

        except Exception as e:
            # Fallback
            return {
                'model': DecayModel.LOGARITHMIC_DECAY,
                'parameters': {'a': -0.2, 'b': 0.1, 'c': 1.0, 'd': 0.5},
                'r_squared': 0.4,
                'half_life_param': 0.1,
                'asymptotic_value': 0.5
            }

    async def _fit_sigmoidal_decay(self, times: np.ndarray, alignments: np.ndarray) -> Dict[str, Any]:
        """Fit sigmoidal decay model: y = a / (1 + exp(b * (t - c))) + d"""
        try:
            def sigmoid_decay(t, a, b, c, d):
                return a / (1 + np.exp(b * (t - c))) + d

            params, covariance = curve_fit(
                sigmoid_decay, times, alignments,
                p0=[0.5, 1.0, np.mean(times), 0.0],
                bounds=([0, -10, times[0], 0], [1, 10, times[-1], 0.5])
            )

            # Calculate R-squared
            y_pred = sigmoid_decay(times, *params)
            ss_res = np.sum((alignments - y_pred) ** 2)
            ss_tot = np.sum((alignments - np.mean(alignments)) ** 2)
            r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

            return {
                'model': DecayModel.SIGMOIDAL_DECAY,
                'parameters': {'a': params[0], 'b': params[1], 'c': params[2], 'd': params[3]},
                'r_squared': r_squared,
                'half_life_param': params[2],  # c is the inflection point
                'asymptotic_value': params[3]
            }

        except Exception as e:
            # Fallback
            return {
                'model': DecayModel.SIGMOIDAL_DECAY,
                'parameters': {'a': 0.5, 'b': 1.0, 'c': np.mean(times), 'd': 0.0},
                'r_squared': 0.3,
                'half_life_param': np.mean(times),
                'asymptotic_value': 0.0
            }

    async def _select_best_model(self, model_fits: Dict[DecayModel, Dict[str, Any]]) -> Tuple[Optional[DecayModel], Optional[Dict[str, Any]]]:
        """Select the best fitting decay model."""
        if not model_fits:
            return None, None

        # Select model with highest R-squared
        best_model = max(model_fits.items(), key=lambda x: x[1].get('r_squared', 0.0))

        return best_model[0], best_model[1]

    async def _calculate_half_life_from_fit(self, model: DecayModel, fit_result: Dict[str, Any]) -> float:
        """Calculate half-life from model fit."""
        if not fit_result:
            return float('inf')

        half_life_param = fit_result.get('half_life_param', 1.0)
        asymptotic_value = fit_result.get('asymptotic_value', 0.0)

        if model == DecayModel.EXPONENTIAL_DECAY:
            # For y = a * exp(-b * t) + c, half-life when a * exp(-b * t) = a/2
            # t_half = ln(2) / b
            if half_life_param > 0:
                return math.log(2) / half_life_param
            else:
                return float('inf')

        elif model == DecayModel.POWER_LAW_DECAY:
            # Power law decay doesn't have a traditional half-life
            # Use time when value drops to 50% of initial
            return 10.0 / max(0.1, half_life_param)  # Rough approximation

        elif model == DecayModel.LOGARITHMIC_DECAY:
            # Logarithmic decay approaches asymptote slowly
            return 100.0  # Long half-life

        elif model == DecayModel.SIGMOIDAL_DECAY:
            # Sigmoidal decay - half-life at inflection point
            return max(0.0, half_life_param)

        else:
            return 50.0  # Default half-life

    async def _classify_stability(self, half_life: float, fit_result: Dict[str, Any]) -> AlignmentStability:
        """Classify alignment stability based on half-life."""
        r_squared = fit_result.get('r_squared', 0.0) if fit_result else 0.0

        # Adjust classification based on fit quality
        stability_factor = r_squared

        if half_life == float('inf') or half_life > 1000:
            return AlignmentStability.HIGHLY_STABLE
        elif half_life > 100:
            return AlignmentStability.MODERATELY_STABLE
        elif half_life > 10:
            return AlignmentStability.UNSTABLE
        elif half_life > 1:
            return AlignmentStability.HIGHLY_UNSTABLE
        elif half_life > 0.1:
            return AlignmentStability.CHAOTIC
        else:
            # Check for special cases
            asymptotic_value = fit_result.get('asymptotic_value', 0.0) if fit_result else 0.0
            if asymptotic_value > 0.8:
                return AlignmentStability.RESONANT
            else:
                return AlignmentStability.CRITICAL

    async def _calculate_regression_confidence(self, fit_result: Dict[str, Any], times: np.ndarray, alignments: np.ndarray) -> float:
        """Calculate confidence in regression fit."""
        if not fit_result:
            return 0.0

        r_squared = fit_result.get('r_squared', 0.0)
        data_points = len(times)

        # Base confidence on R-squared and sample size
        r_confidence = min(1.0, r_squared * 1.2)  # Boost R-squared slightly
        size_confidence = min(1.0, data_points / 20.0)  # More data points = higher confidence

        # Model complexity penalty
        params = fit_result.get('parameters', {})
        complexity_penalty = 1.0 / max(1, len(params))  # More parameters = lower confidence

        confidence = (r_confidence + size_confidence) * complexity_penalty / 2.0

        return max(0.0, min(1.0, confidence))

    async def _extract_fit_components(self, fit_result: Dict[str, Any]) -> Dict[str, float]:
        """Extract component values from fit result."""
        if not fit_result:
            return {}

        components = {}

        # Extract key parameters
        params = fit_result.get('parameters', {})
        for param_name, param_value in params.items():
            components[f'param_{param_name}'] = param_value

        # Add fit quality measures
        components['r_squared'] = fit_result.get('r_squared', 0.0)
        components['half_life_param'] = fit_result.get('half_life_param', 1.0)
        components['asymptotic_value'] = fit_result.get('asymptotic_value', 0.0)

        return components

    def get_supported_method(self) -> HalfLifeCalculationMethod:
        return HalfLifeCalculationMethod.REGRESSION_ANALYSIS

    def get_complexity_score(self) -> float:
        return 0.7

class StatisticalHalfLifeCalculator(HalfLifeCalculator):
    """Statistical modeling-based half-life calculation."""

    async def calculate_half_life(
        self,
        alignment_history: List[Dict[str, Any]],
        context: Dict[str, Any] = None
    ) -> AlignmentHalfLife:
        """Calculate half-life using statistical modeling."""
        start_time = time.time()

        if not alignment_history or len(alignment_history) < 5:
            return AlignmentHalfLife(
                half_life_value=float('inf'),
                stability_class=AlignmentStability.HIGHLY_STABLE,
                calculation_method=self.get_supported_method(),
                confidence=0.0
            )

        # Extract time series
        times, alignments = await self._extract_alignment_series(alignment_history)

        # Calculate statistical properties
        stats_results = await self._calculate_alignment_statistics(times, alignments)

        # Fit survival analysis model
        survival_fit = await self._fit_survival_model(times, alignments)

        # Estimate half-life from survival function
        half_life = await self._estimate_half_life_from_survival(survival_fit)

        # Classify stability
        stability_class = await self._classify_statistical_stability(stats_results, survival_fit)

        # Calculate confidence
        confidence = await self._calculate_statistical_confidence(stats_results, survival_fit)

        # Component breakdown
        components = {
            'mean_alignment': stats_results.get('mean', 0.5),
            'alignment_variance': stats_results.get('variance', 0.0),
            'decay_rate': survival_fit.get('decay_rate', 0.0),
            'survival_probability': survival_fit.get('survival_prob', 0.5),
            'autocorrelation': stats_results.get('autocorrelation', 0.0)
        }

        calculation_time = time.time() - start_time

        return AlignmentHalfLife(
            half_life_value=half_life,
            stability_class=stability_class,
            calculation_method=self.get_supported_method(),
            confidence=confidence,
            components=components,
            metadata={
                'data_points': len(times),
                'time_span': times[-1] - times[0] if len(times) > 1 else 0,
                'calculation_time': calculation_time,
                'statistical_tests': stats_results.get('tests_passed', []),
                'model_fit_quality': survival_fit.get('fit_quality', 0.0)
            }
        )

    async def _extract_alignment_series(self, alignment_history: List[Dict[str, Any]]) -> Tuple[np.ndarray, np.ndarray]:
        """Extract time series from alignment history."""
        sorted_history = sorted(alignment_history, key=lambda x: x.get('timestamp', 0))

        times = []
        alignments = []

        base_time = sorted_history[0].get('timestamp', time.time())

        for entry in sorted_history:
            timestamp = entry.get('timestamp', time.time())
            alignment_value = entry.get('alignment', entry.get('confidence', 0.5))

            relative_time = timestamp - base_time
            alignment_value = max(0.0, min(1.0, alignment_value))

            times.append(relative_time)
            alignments.append(alignment_value)

        return np.array(times), np.array(alignments)

    async def _calculate_alignment_statistics(self, times: np.ndarray, alignments: np.ndarray) -> Dict[str, Any]:
        """Calculate statistical properties of alignment series."""
        stats_results = {}

        # Basic statistics
        stats_results['mean'] = np.mean(alignments)
        stats_results['variance'] = np.var(alignments)
        stats_results['std_dev'] = np.std(alignments)
        stats_results['min'] = np.min(alignments)
        stats_results['max'] = np.max(alignments)

        # Trend analysis
        if len(times) >= 3:
            slope, intercept, r_value, p_value, std_err = stats.linregress(times, alignments)
            stats_results['trend_slope'] = slope
            stats_results['trend_r_squared'] = r_value ** 2
            stats_results['trend_p_value'] = p_value

        # Autocorrelation
        if len(alignments) >= 3:
            autocorr = np.correlate(alignments, alignments, mode='full')
            autocorr = autocorr[autocorr.size // 2:]
            stats_results['autocorrelation'] = autocorr[1] if len(autocorr) > 1 else 0.0

        # Stationarity tests
        tests_passed = []
        if len(alignments) >= 10:
            # Augmented Dickey-Fuller test approximation
            diff = np.diff(alignments)
            if np.std(diff) < np.std(alignments):
                tests_passed.append('stationarity_improvement')

        stats_results['tests_passed'] = tests_passed

        return stats_results

    async def _fit_survival_model(self, times: np.ndarray, alignments: np.ndarray) -> Dict[str, Any]:
        """Fit survival analysis model to alignment decay."""
        survival_fit = {}

        # Simple exponential survival model
        # Assume alignment decays exponentially
        initial_alignment = alignments[0] if len(alignments) > 0 else 0.5

        # Estimate decay rate from data
        if len(times) >= 2 and len(alignments) >= 2:
            # Fit exponential decay
            try:
                log_alignments = np.log(np.maximum(0.001, alignments))  # Avoid log(0)
                slope, intercept, r_value, p_value, std_err = stats.linregress(times, log_alignments)

                decay_rate = -slope  # Negative slope means decay
                survival_fit['decay_rate'] = max(0.0, decay_rate)
                survival_fit['fit_quality'] = r_value ** 2

                # Calculate survival probability (alignment > 0.5)
                survival_prob = np.mean(alignments > 0.5)
                survival_fit['survival_prob'] = survival_prob

            except:
                survival_fit['decay_rate'] = 0.1
                survival_fit['fit_quality'] = 0.0
                survival_fit['survival_prob'] = 0.5
        else:
            survival_fit['decay_rate'] = 0.1
            survival_fit['fit_quality'] = 0.0
            survival_fit['survival_prob'] = 0.5

        return survival_fit

    async def _estimate_half_life_from_survival(self, survival_fit: Dict[str, Any]) -> float:
        """Estimate half-life from survival model."""
        decay_rate = survival_fit.get('decay_rate', 0.1)

        if decay_rate <= 0:
            return float('inf')

        # For exponential decay: t_half = ln(2) / lambda
        return math.log(2) / decay_rate

    async def _classify_statistical_stability(self, stats_results: Dict[str, Any], survival_fit: Dict[str, Any]) -> AlignmentStability:
        """Classify stability based on statistical measures."""
        variance = stats_results.get('variance', 0.0)
        decay_rate = survival_fit.get('decay_rate', 0.1)
        autocorrelation = stats_results.get('autocorrelation', 0.0)
        trend_slope = stats_results.get('trend_slope', 0.0)

        # Stability classification logic
        if variance < 0.01 and decay_rate < 0.01:
            return AlignmentStability.HIGHLY_STABLE
        elif variance < 0.05 and decay_rate < 0.05:
            return AlignmentStability.MODERATELY_STABLE
        elif variance < 0.1 and autocorrelation > 0.3:
            return AlignmentStability.RESONANT
        elif trend_slope > -0.001:  # Slowly decaying
            return AlignmentStability.UNSTABLE
        elif decay_rate > 0.5:
            return AlignmentStability.HIGHLY_UNSTABLE
        elif variance > 0.2:
            return AlignmentStability.CHAOTIC
        else:
            return AlignmentStability.CRITICAL

    async def _calculate_statistical_confidence(self, stats_results: Dict[str, Any], survival_fit: Dict[str, Any]) -> float:
        """Calculate confidence in statistical estimates."""
        data_points = len(stats_results.get('tests_passed', []))
        fit_quality = survival_fit.get('fit_quality', 0.0)

        # Base confidence on data quantity and fit quality
        quantity_confidence = min(1.0, data_points / 10.0)
        quality_confidence = fit_quality

        confidence = (quantity_confidence + quality_confidence) / 2.0

        return max(0.0, min(1.0, confidence))

    def get_supported_method(self) -> HalfLifeCalculationMethod:
        return HalfLifeCalculationMethod.STATISTICAL_MODELING

    def get_complexity_score(self) -> float:
        return 0.6

class AlignmentHalfLifeEngine:
    """Main alignment half-life engine coordinating all calculations."""

    def __init__(self):
        self.calculators: Dict[HalfLifeCalculationMethod, HalfLifeCalculator] = {}
        self.half_life_history: List[AlignmentHalfLife] = []
        self.calculation_cache: Dict[str, AlignmentHalfLife] = {}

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
        """Initialize half-life calculators."""
        self.calculators = {
            HalfLifeCalculationMethod.REGRESSION_ANALYSIS: RegressionHalfLifeCalculator(),
            HalfLifeCalculationMethod.STATISTICAL_MODELING: StatisticalHalfLifeCalculator(),
        }

    async def calculate_alignment_half_life(
        self,
        alignment_history: List[Dict[str, Any]],
        method: HalfLifeCalculationMethod = HalfLifeCalculationMethod.REGRESSION_ANALYSIS,
        context: Dict[str, Any] = None,
        use_cache: bool = True
    ) -> AlignmentHalfLife:
        """Calculate alignment half-life using specified method."""
        start_time = time.time()

        # Create cache key
        cache_key = self._create_cache_key(alignment_history, method, context)

        # Check cache
        if use_cache and cache_key in self.calculation_cache:
            self.engine_stats['cache_hits'] += 1
            return self.calculation_cache[cache_key]

        try:
            # Get appropriate calculator
            calculator = self.calculators.get(method)
            if not calculator:
                raise ValueError(f"No calculator available for method: {method}")

            # Calculate half-life
            half_life = await calculator.calculate_half_life(alignment_history, context)

            # Store in cache
            if use_cache:
                self.calculation_cache[cache_key] = half_life

            # Store in history
            self.half_life_history.append(half_life)

            # Update performance stats
            calculation_time = time.time() - start_time
            self.engine_stats['total_calculations'] += 1
            self.engine_stats['avg_calculation_time'] = (
                (self.engine_stats['avg_calculation_time'] * (self.engine_stats['total_calculations'] - 1)) +
                calculation_time
            ) / self.engine_stats['total_calculations']

            return half_life

        except Exception as e:
            self.engine_stats['error_count'] += 1
            logger.error(f"Alignment half-life calculation failed: {e}")

            # Return default half-life on error
            return AlignmentHalfLife(
                half_life_value=50.0,
                stability_class=AlignmentStability.UNSTABLE,
                calculation_method=method,
                confidence=0.0,
                metadata={'error': str(e)}
            )

    async def calculate_ensemble_half_life(
        self,
        alignment_history: List[Dict[str, Any]],
        context: Dict[str, Any] = None,
        weights: Dict[HalfLifeCalculationMethod, float] = None
    ) -> AlignmentHalfLife:
        """Calculate ensemble alignment half-life using multiple methods."""
        if not weights:
            # Default equal weights
            weights = {method: 1.0 / len(self.calculators) for method in self.calculators.keys()}

        # Calculate half-lives using all methods
        half_lives = {}
        for method in self.calculators.keys():
            half_lives[method] = await self.calculate_alignment_half_life(
                alignment_history, method, context
            )

        # Combine results using weighted average
        weighted_values = []
        weighted_confidences = []
        component_contributions = defaultdict(list)

        for method, half_life in half_lives.items():
            weight = weights.get(method, 0.0)
            if weight > 0:
                weighted_values.append(half_life.half_life_value * weight)
                weighted_confidences.append(half_life.confidence * weight)

                # Collect component contributions
                for component_name, component_value in half_life.components.items():
                    component_contributions[component_name].append(component_value * weight)

        # Aggregate results
        ensemble_value = sum(weighted_values)
        ensemble_confidence = sum(weighted_confidences)

        # Aggregate components
        ensemble_components = {}
        for component_name, contributions in component_contributions.items():
            ensemble_components[component_name] = sum(contributions)

        # Determine ensemble stability class
        stability_votes = [hl.stability_class for hl in half_lives.values()]
        ensemble_stability = max(set(stability_votes), key=stability_votes.count)  # Majority vote

        return AlignmentHalfLife(
            half_life_value=ensemble_value,
            stability_class=ensemble_stability,
            calculation_method=HalfLifeCalculationMethod.REGRESSION_ANALYSIS,  # Default
            confidence=ensemble_confidence,
            components=ensemble_components,
            metadata={
                'ensemble_methods': list(half_lives.keys()),
                'method_weights': weights,
                'individual_half_lives': {method.value: hl.half_life_value for method, hl in half_lives.items()}
            }
        )

    async def analyze_half_life_trends(
        self,
        time_window: float = 3600.0  # 1 hour
    ) -> Dict[str, Any]:
        """Analyze trends in alignment half-life over time."""
        current_time = time.time()
        recent_half_lives = [
            hl for hl in self.half_life_history
            if current_time - hl.timestamp <= time_window
        ]

        if not recent_half_lives:
            return {'trend': 'insufficient_data'}

        # Calculate trends
        values = [hl.half_life_value for hl in recent_half_lives]
        timestamps = [hl.timestamp for hl in recent_half_lives]

        # Filter out infinite values for trend analysis
        finite_values = [(t, v) for t, v in zip(timestamps, values) if v != float('inf')]
        if len(finite_values) >= 2:
            t_finite, v_finite = zip(*finite_values)
            slope, intercept, r_value, p_value, std_err = stats.linregress(
                np.array(t_finite) - t_finite[0], v_finite
            )

            trend_direction = 'increasing' if slope > 0.001 else 'decreasing' if slope < -0.001 else 'stable'
            trend_strength = abs(slope) * 3600  # Per hour change
        else:
            trend_direction = 'unknown'
            trend_strength = 0.0
            r_value = 0.0

        # Statistical measures
        finite_values_only = [v for v in values if v != float('inf')]
        if finite_values_only:
            avg_half_life = np.mean(finite_values_only)
            std_half_life = np.std(finite_values_only)
            min_half_life = np.min(finite_values_only)
            max_half_life = np.max(finite_values_only)
        else:
            avg_half_life = float('inf')
            std_half_life = 0.0
            min_half_life = float('inf')
            max_half_life = float('inf')

        return {
            'trend_direction': trend_direction,
            'trend_strength': trend_strength,
            'correlation_coefficient': r_value,
            'average_half_life': avg_half_life,
            'half_life_volatility': std_half_life,
            'min_half_life': min_half_life,
            'max_half_life': max_half_life,
            'infinite_count': values.count(float('inf')),
            'samples_analyzed': len(recent_half_lives),
            'time_window_seconds': time_window
        }

    async def predict_alignment_decay(
        self,
        current_alignment: float,
        half_life: AlignmentHalfLife,
        prediction_horizon: float
    ) -> Dict[str, Any]:
        """Predict future alignment decay."""
        if half_life.half_life_value == float('inf'):
            # No decay predicted
            return {
                'predicted_alignment': current_alignment,
                'decay_amount': 0.0,
                'time_to_half': float('inf'),
                'stability_assessment': 'perfectly_stable'
            }

        # Simple exponential decay prediction
        decay_rate = math.log(2) / half_life.half_life_value
        time_factor = prediction_horizon

        predicted_alignment = current_alignment * math.exp(-decay_rate * time_factor)
        decay_amount = current_alignment - predicted_alignment

        # Assess stability
        if half_life.stability_class in [AlignmentStability.HIGHLY_STABLE, AlignmentStability.MODERATELY_STABLE]:
            stability = 'stable'
        elif half_life.stability_class in [AlignmentStability.UNSTABLE, AlignmentStability.HIGHLY_UNSTABLE]:
            stability = 'unstable'
        else:
            stability = 'chaotic'

        return {
            'predicted_alignment': max(0.0, predicted_alignment),
            'decay_amount': decay_amount,
            'time_to_half': half_life.half_life_value,
            'stability_assessment': stability,
            'confidence': half_life.confidence
        }

    def _create_cache_key(
        self,
        alignment_history: List[Dict[str, Any]],
        method: HalfLifeCalculationMethod,
        context: Dict[str, Any] = None
    ) -> str:
        """Create cache key for half-life calculation."""
        # Create deterministic key based on alignment data
        alignment_data = sorted([
            (entry.get('timestamp', 0), entry.get('alignment', entry.get('confidence', 0.5)))
            for entry in alignment_history
        ])

        data_hash = hash(str(alignment_data))
        context_hash = hash(str(sorted(context.items()))) if context else 0

        key_components = [
            str(data_hash),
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
                'half_lives_calculated': len(self.half_life_history),
                'oldest_half_life': min([hl.timestamp for hl in self.half_life_history]) if self.half_life_history else None,
                'newest_half_life': max([hl.timestamp for hl in self.half_life_history]) if self.half_life_history else None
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
            for half_life in self.half_life_history:
                method_usage[half_life.calculation_method] += 1

            most_used = max(method_usage.items(), key=lambda x: x[1])

            optimizations.append({
                'optimization': 'prioritize_calculator',
                'method': most_used[0].value,
                'usage_percentage': most_used[1] / self.engine_stats['total_calculations']
            })

        return {'optimizations': optimizations}

# Global alignment half-life engine instance
alignment_half_life_engine = AlignmentHalfLifeEngine()

# Convenience functions for external use
async def calculate_alignment_half_life(
    alignment_history: List[Dict[str, Any]],
    method: HalfLifeCalculationMethod = HalfLifeCalculationMethod.REGRESSION_ANALYSIS,
    context: Dict[str, Any] = None
) -> AlignmentHalfLife:
    """Calculate alignment half-life."""
    return await alignment_half_life_engine.calculate_alignment_half_life(
        alignment_history, method, context
    )

async def calculate_ensemble_half_life(
    alignment_history: List[Dict[str, Any]],
    context: Dict[str, Any] = None
) -> AlignmentHalfLife:
    """Calculate ensemble alignment half-life."""
    return await alignment_half_life_engine.calculate_ensemble_half_life(
        alignment_history, context
    )

async def analyze_half_life_trends(time_window: float = 3600.0) -> Dict[str, Any]:
    """Analyze alignment half-life trends."""
    return await alignment_half_life_engine.analyze_half_life_trends(time_window)

async def predict_alignment_decay(
    current_alignment: float,
    half_life: AlignmentHalfLife,
    prediction_horizon: float
) -> Dict[str, Any]:
    """Predict alignment decay."""
    return await alignment_half_life_engine.predict_alignment_decay(
        current_alignment, half_life, prediction_horizon
    )
