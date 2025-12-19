"""
SIGNALFRACTURE Receiver Engine
Complex receiver behavior simulation with interpretation, bias application, and schema filtering.
Implements cognitive processing, meaning reconstruction, and adaptive interpretation.
"""

import asyncio
import logging
import random
import math
import time
from typing import Dict, List, Optional, Any, Tuple, Set, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod

from ..models import Receiver, Signal, Interpretation, InterpretationState
from ..db import db_manager, cache_manager
from ..config import settings

logger = logging.getLogger(__name__)

class InterpretationStrategy(Enum):
    """Receiver interpretation strategies."""
    SCHEMA_BASED = "schema_based"
    PATTERN_MATCHING = "pattern_matching"
    BAYESIAN = "bayesian"
    CONNECTIONIST = "connectionist"
    HYBRID = "hybrid"
    ADAPTIVE = "adaptive"

class CognitiveLoad(Enum):
    """Cognitive load levels."""
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    OVERLOADED = "overloaded"

class TrustLevel(Enum):
    """Trust levels for signal sources."""
    HIGH_TRUST = "high_trust"
    MODERATE_TRUST = "moderate_trust"
    LOW_TRUST = "low_trust"
    SUSPICIOUS = "suspicious"
    DISTRUSTED = "distrusted"

@dataclass
class InterpretationContext:
    """Context for signal interpretation."""
    receiver_id: str
    signal_id: str
    scenario_id: str
    timestep: int
    cognitive_load: CognitiveLoad = CognitiveLoad.MODERATE
    trust_level: TrustLevel = TrustLevel.MODERATE_TRUST
    attention_level: float = 1.0
    processing_capacity: float = 1.0
    environmental_distractions: Dict[str, float] = field(default_factory=dict)
    social_context: Dict[str, Any] = field(default_factory=dict)
    temporal_pressure: float = 0.0
    interpretation_history: List[Dict[str, Any]] = field(default_factory=list)
    performance_metrics: Dict[str, float] = field(default_factory=dict)

    def update_performance(self, metric: str, value: float):
        """Update performance metrics."""
        self.performance_metrics[metric] = value

    def get_effective_capacity(self) -> float:
        """Get effective processing capacity considering all factors."""
        base_capacity = self.processing_capacity * self.attention_level

        # Apply cognitive load penalty
        load_multiplier = {
            CognitiveLoad.LOW: 1.0,
            CognitiveLoad.MODERATE: 0.8,
            CognitiveLoad.HIGH: 0.6,
            CognitiveLoad.OVERLOADED: 0.3
        }[self.cognitive_load]

        # Apply temporal pressure
        pressure_penalty = self.temporal_pressure * 0.3

        # Apply environmental distractions
        distraction_penalty = sum(self.environmental_distractions.values()) * 0.2

        effective_capacity = base_capacity * load_multiplier
        effective_capacity -= pressure_penalty
        effective_capacity -= distraction_penalty

        return max(0.1, min(1.0, effective_capacity))

class SchemaProcessor:
    """Processes and applies interpretation schemas."""

    def __init__(self):
        self.schema_cache: Dict[str, Dict[str, Any]] = {}
        self.schema_performance_history: Dict[str, List[Dict[str, Any]]] = {}

    async def apply_schemas(
        self,
        signal_content: Dict[str, Any],
        receiver_schemas: List[Dict[str, Any]],
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Apply interpretation schemas to signal content."""
        start_time = time.time()

        schema_matches = []
        processed_content = signal_content.copy()

        # Limit schemas based on cognitive capacity
        effective_capacity = context.get_effective_capacity()
        max_schemas = int(len(receiver_schemas) * effective_capacity)
        active_schemas = receiver_schemas[:max_schemas]

        for schema in active_schemas:
            schema_start_time = time.time()

            # Apply individual schema
            match_result = await self._apply_single_schema(
                processed_content, schema, context
            )

            if match_result['matched']:
                schema_matches.append(match_result)

                # Update processed content based on schema
                processed_content = await self._update_content_with_schema(
                    processed_content, schema, match_result
                )

            # Record schema performance
            schema_time = time.time() - schema_start_time
            await self._record_schema_performance(schema['id'], match_result, schema_time)

        # Apply schema integration
        if len(schema_matches) > 1:
            processed_content = await self._integrate_schema_results(
                processed_content, schema_matches, context
            )

        context.update_performance('schema_processing_time', time.time() - start_time)
        context.update_performance('schemas_applied', len(schema_matches))

        return {
            'processed_content': processed_content,
            'schema_matches': schema_matches,
            'processing_metadata': {
                'total_schemas': len(receiver_schemas),
                'active_schemas': len(active_schemas),
                'effective_capacity': effective_capacity,
                'integration_applied': len(schema_matches) > 1
            }
        }

    async def _apply_single_schema(
        self,
        content: Dict[str, Any],
        schema: Dict[str, Any],
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Apply a single interpretation schema."""
        schema_id = schema.get('id', 'unknown')
        criteria = schema.get('criteria', {})
        weights = schema.get('weights', {})

        match_score = 0.0
        total_weight = 0.0
        matched_criteria = []
        partial_matches = []

        # Evaluate each criterion
        for criterion_key, criterion_value in criteria.items():
            criterion_weight = weights.get(criterion_key, 1.0)
            total_weight += criterion_weight

            match_result = await self._evaluate_criterion(
                content, criterion_key, criterion_value, context
            )

            if match_result['full_match']:
                match_score += criterion_weight
                matched_criteria.append({
                    'criterion': criterion_key,
                    'expected': criterion_value,
                    'actual': match_result['actual_value'],
                    'match_score': 1.0
                })
            elif match_result['partial_match']:
                partial_score = match_result['partial_score'] * criterion_weight
                match_score += partial_score
                partial_matches.append({
                    'criterion': criterion_key,
                    'expected': criterion_value,
                    'actual': match_result['actual_value'],
                    'match_score': match_result['partial_score']
                })

        # Calculate final match score
        final_score = match_score / max(total_weight, 1.0)

        # Apply trust adjustment
        trust_multiplier = self._get_trust_multiplier(context.trust_level)
        adjusted_score = final_score * trust_multiplier

        return {
            'schema_id': schema_id,
            'matched': adjusted_score > 0.5,  # Threshold for match
            'match_score': adjusted_score,
            'raw_score': final_score,
            'matched_criteria': matched_criteria,
            'partial_matches': partial_matches,
            'trust_adjustment': trust_multiplier,
            'applied_criteria': len(matched_criteria) + len(partial_matches),
            'total_criteria': len(criteria)
        }

    async def _evaluate_criterion(
        self,
        content: Dict[str, Any],
        criterion_key: str,
        criterion_value: Any,
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Evaluate a single schema criterion."""
        # Extract actual value from content
        actual_value = self._extract_value_from_content(content, criterion_key)

        # Handle different criterion types
        if isinstance(criterion_value, dict):
            # Complex criterion with ranges or conditions
            return await self._evaluate_complex_criterion(
                actual_value, criterion_value, context
            )
        else:
            # Simple equality check
            return self._evaluate_simple_criterion(actual_value, criterion_value)

    def _extract_value_from_content(self, content: Dict[str, Any], key: str) -> Any:
        """Extract value from content using dot notation or direct access."""
        if '.' in key:
            # Handle nested keys (e.g., "metadata.type")
            parts = key.split('.')
            current = content
            for part in parts:
                if isinstance(current, dict) and part in current:
                    current = current[part]
                else:
                    return None
            return current
        else:
            return content.get(key)

    async def _evaluate_complex_criterion(
        self,
        actual_value: Any,
        criterion: Dict[str, Any],
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Evaluate complex criterion with ranges or conditions."""
        result = {
            'actual_value': actual_value,
            'full_match': False,
            'partial_match': False,
            'partial_score': 0.0
        }

        # Range checking
        if 'min' in criterion and 'max' in criterion:
            if actual_value is not None and isinstance(actual_value, (int, float)):
                min_val = criterion['min']
                max_val = criterion['max']

                if min_val <= actual_value <= max_val:
                    result['full_match'] = True
                    result['partial_score'] = 1.0
                elif actual_value < min_val:
                    # Partial match below range
                    distance = min_val - actual_value
                    max_distance = min_val * 0.5  # Allow 50% below
                    if distance <= max_distance:
                        result['partial_match'] = True
                        result['partial_score'] = 1.0 - (distance / max_distance)
                elif actual_value > max_val:
                    # Partial match above range
                    distance = actual_value - max_val
                    max_distance = max_val * 0.5  # Allow 50% above
                    if distance <= max_distance:
                        result['partial_match'] = True
                        result['partial_score'] = 1.0 - (distance / max_distance)

        # Pattern matching
        elif 'pattern' in criterion:
            pattern = criterion['pattern']
            if actual_value is not None:
                match_score = self._calculate_pattern_match(str(actual_value), pattern)
                result['partial_score'] = match_score
                result['partial_match'] = match_score > 0.3
                result['full_match'] = match_score > 0.8

        # Type checking
        elif 'type' in criterion:
            expected_type = criterion['type']
            actual_type = type(actual_value).__name__

            if actual_type == expected_type:
                result['full_match'] = True
                result['partial_score'] = 1.0
            elif self._types_compatible(actual_type, expected_type):
                result['partial_match'] = True
                result['partial_score'] = 0.5

        return result

    def _evaluate_simple_criterion(self, actual_value: Any, expected_value: Any) -> Dict[str, Any]:
        """Evaluate simple equality criterion."""
        result = {
            'actual_value': actual_value,
            'full_match': False,
            'partial_match': False,
            'partial_score': 0.0
        }

        if actual_value == expected_value:
            result['full_match'] = True
            result['partial_score'] = 1.0
        elif actual_value is not None and expected_value is not None:
            # Check for partial matches (e.g., string similarity)
            if isinstance(actual_value, str) and isinstance(expected_value, str):
                similarity = self._calculate_string_similarity(actual_value, expected_value)
                if similarity > 0.8:
                    result['full_match'] = True
                    result['partial_score'] = 1.0
                elif similarity > 0.5:
                    result['partial_match'] = True
                    result['partial_score'] = similarity

        return result

    def _calculate_pattern_match(self, text: str, pattern: str) -> float:
        """Calculate pattern match score."""
        # Simple keyword matching (could be enhanced with regex)
        pattern_words = pattern.lower().split()
        text_words = text.lower().split()

        matches = sum(1 for word in pattern_words if word in text_words)
        return matches / max(len(pattern_words), 1)

    def _calculate_string_similarity(self, str1: str, str2: str) -> float:
        """Calculate string similarity using simple metrics."""
        # Jaccard similarity of words
        words1 = set(str1.lower().split())
        words2 = set(str2.lower().split())

        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))

        return intersection / max(union, 1)

    def _types_compatible(self, type1: str, type2: str) -> bool:
        """Check if types are compatible."""
        compatible_pairs = [
            ('int', 'float'),
            ('float', 'int'),
            ('str', 'unicode'),  # Python 2 compatibility
        ]

        return (type1, type2) in compatible_pairs or (type2, type1) in compatible_pairs

    def _get_trust_multiplier(self, trust_level: TrustLevel) -> float:
        """Get trust multiplier for schema matching."""
        multipliers = {
            TrustLevel.HIGH_TRUST: 1.2,
            TrustLevel.MODERATE_TRUST: 1.0,
            TrustLevel.LOW_TRUST: 0.8,
            TrustLevel.SUSPICIOUS: 0.6,
            TrustLevel.DISTRUSTED: 0.4
        }

        return multipliers.get(trust_level, 1.0)

    async def _update_content_with_schema(
        self,
        content: Dict[str, Any],
        schema: Dict[str, Any],
        match_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Update content based on schema application."""
        updated_content = content.copy()

        # Add schema interpretation
        schema_id = schema.get('id', 'unknown')
        if 'schema_interpretations' not in updated_content:
            updated_content['schema_interpretations'] = {}

        updated_content['schema_interpretations'][schema_id] = {
            'match_score': match_result['match_score'],
            'applied_transformations': schema.get('transformations', []),
            'confidence': match_result['match_score']
        }

        # Apply schema transformations
        transformations = schema.get('transformations', [])
        for transformation in transformations:
            updated_content = await self._apply_transformation(
                updated_content, transformation, match_result
            )

        return updated_content

    async def _apply_transformation(
        self,
        content: Dict[str, Any],
        transformation: Dict[str, Any],
        match_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply a single transformation to content."""
        transformation_type = transformation.get('type')
        parameters = transformation.get('parameters', {})

        if transformation_type == 'add_field':
            field_name = parameters.get('field_name')
            field_value = parameters.get('field_value')
            if field_name:
                content[field_name] = field_value

        elif transformation_type == 'modify_field':
            field_name = parameters.get('field_name')
            modification = parameters.get('modification')
            if field_name and field_name in content:
                content[field_name] = await self._apply_field_modification(
                    content[field_name], modification
                )

        elif transformation_type == 'filter_content':
            filter_criteria = parameters.get('criteria', {})
            content = await self._apply_content_filter(content, filter_criteria)

        elif transformation_type == 'restructure':
            new_structure = parameters.get('structure', {})
            content = await self._restructure_content(content, new_structure)

        return content

    async def _apply_field_modification(self, field_value: Any, modification: Dict[str, Any]) -> Any:
        """Apply modification to a field value."""
        mod_type = modification.get('type')

        if mod_type == 'multiply' and isinstance(field_value, (int, float)):
            factor = modification.get('factor', 1.0)
            return field_value * factor

        elif mod_type == 'add' and isinstance(field_value, (int, float)):
            value = modification.get('value', 0)
            return field_value + value

        elif mod_type == 'append' and isinstance(field_value, str):
            suffix = modification.get('suffix', '')
            return field_value + suffix

        elif mod_type == 'transform':
            transform_func = modification.get('function')
            if transform_func == 'uppercase' and isinstance(field_value, str):
                return field_value.upper()
            elif transform_func == 'lowercase' and isinstance(field_value, str):
                return field_value.lower()

        return field_value

    async def _apply_content_filter(self, content: Dict[str, Any], criteria: Dict[str, Any]) -> Dict[str, Any]:
        """Apply content filtering based on criteria."""
        filtered = {}

        for key, value in content.items():
            should_include = True

            # Apply each filter criterion
            for filter_key, filter_value in criteria.items():
                if filter_key == 'min_length' and isinstance(value, (str, list, dict)):
                    if len(value) < filter_value:
                        should_include = False
                        break
                elif filter_key == 'max_complexity':
                    complexity = self._calculate_content_complexity(value)
                    if complexity > filter_value:
                        should_include = False
                        break

            if should_include:
                filtered[key] = value

        return filtered

    async def _restructure_content(self, content: Dict[str, Any], new_structure: Dict[str, Any]) -> Dict[str, Any]:
        """Restructure content according to new structure."""
        restructured = {}

        for new_key, source_spec in new_structure.items():
            if isinstance(source_spec, str):
                # Direct mapping
                if source_spec in content:
                    restructured[new_key] = content[source_spec]
            elif isinstance(source_spec, dict):
                # Complex mapping
                operation = source_spec.get('operation', 'copy')
                sources = source_spec.get('sources', [])

                if operation == 'combine':
                    combined_value = await self._combine_values(
                        [content.get(src) for src in sources if src in content]
                    )
                    restructured[new_key] = combined_value
                elif operation == 'transform':
                    source = source_spec.get('source')
                    transform = source_spec.get('transform')
                    if source in content:
                        restructured[new_key] = await self._apply_field_modification(
                            content[source], transform
                        )

        return restructured

    async def _combine_values(self, values: List[Any]) -> Any:
        """Combine multiple values into one."""
        if not values:
            return None

        # Type-based combination
        if all(isinstance(v, (int, float)) for v in values):
            return sum(values) / len(values)  # Average
        elif all(isinstance(v, str) for v in values):
            return ' '.join(values)  # Concatenate
        elif all(isinstance(v, list) for v in values):
            combined = []
            for v in values:
                combined.extend(v)
            return combined
        else:
            # Return first non-None value
            for v in values:
                if v is not None:
                    return v

        return values[0] if values else None

    async def _integrate_schema_results(
        self,
        content: Dict[str, Any],
        schema_matches: List[Dict[str, Any]],
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Integrate results from multiple schema applications."""
        integrated = content.copy()

        # Calculate weighted consensus for conflicting interpretations
        interpretation_conflicts = await self._identify_interpretation_conflicts(schema_matches)

        if interpretation_conflicts:
            resolved_interpretations = await self._resolve_interpretation_conflicts(
                interpretation_conflicts, schema_matches, context
            )
            integrated['resolved_interpretations'] = resolved_interpretations

        # Calculate overall confidence based on schema agreement
        schema_agreement = self._calculate_schema_agreement(schema_matches)
        integrated['schema_agreement_score'] = schema_agreement

        # Add integration metadata
        integrated['integration_metadata'] = {
            'schemas_integrated': len(schema_matches),
            'conflicts_resolved': len(interpretation_conflicts),
            'agreement_level': schema_agreement,
            'integration_method': 'weighted_consensus'
        }

        return integrated

    async def _identify_interpretation_conflicts(self, schema_matches: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify conflicts between schema interpretations."""
        conflicts = []

        # Check for contradictory interpretations of the same elements
        interpretations_by_element = {}

        for match in schema_matches:
            schema_id = match['schema_id']
            for criterion_match in match.get('matched_criteria', []):
                element = criterion_match['criterion']
                interpretation = criterion_match.get('interpretation', {})

                if element not in interpretations_by_element:
                    interpretations_by_element[element] = []

                interpretations_by_element[element].append({
                    'schema_id': schema_id,
                    'interpretation': interpretation,
                    'confidence': match['match_score']
                })

        # Find elements with conflicting interpretations
        for element, interpretations in interpretations_by_element.items():
            if len(interpretations) > 1:
                # Check for significant conflicts
                if self._has_significant_conflict(interpretations):
                    conflicts.append({
                        'element': element,
                        'conflicting_interpretations': interpretations,
                        'conflict_severity': self._calculate_conflict_severity(interpretations)
                    })

        return conflicts

    def _has_significant_conflict(self, interpretations: List[Dict[str, Any]]) -> bool:
        """Check if interpretations have significant conflicts."""
        if len(interpretations) < 2:
            return False

        # Simple conflict detection based on different values
        values = [interp['interpretation'] for interp in interpretations]
        unique_values = set(str(v) for v in values)

        return len(unique_values) > 1

    def _calculate_conflict_severity(self, interpretations: List[Dict[str, Any]]) -> float:
        """Calculate severity of interpretation conflict."""
        if len(interpretations) < 2:
            return 0.0

        # Severity based on confidence differences and value differences
        confidences = [interp['confidence'] for interp in interpretations]
        confidence_range = max(confidences) - min(confidences)

        # Simple severity calculation
        severity = confidence_range * 0.5

        # Increase severity for more interpretations
        severity += (len(interpretations) - 2) * 0.1

        return min(1.0, severity)

    async def _resolve_interpretation_conflicts(
        self,
        conflicts: List[Dict[str, Any]],
        schema_matches: List[Dict[str, Any]],
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Resolve interpretation conflicts using various strategies."""
        resolutions = {}

        for conflict in conflicts:
            element = conflict['element']
            interpretations = conflict['conflicting_interpretations']

            # Choose resolution strategy based on context
            if context.cognitive_load == CognitiveLoad.LOW:
                # Detailed resolution when capacity allows
                resolution = await self._detailed_conflict_resolution(interpretations, context)
            elif context.trust_level == TrustLevel.HIGH_TRUST:
                # Trust-based resolution
                resolution = self._trust_based_resolution(interpretations)
            else:
                # Simple majority vote
                resolution = self._majority_vote_resolution(interpretations)

            resolutions[element] = resolution

        return resolutions

    async def _detailed_conflict_resolution(
        self,
        interpretations: List[Dict[str, Any]],
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Detailed conflict resolution with evidence evaluation."""
        # Evaluate evidence strength for each interpretation
        evidence_scores = []

        for interp in interpretations:
            evidence_score = await self._evaluate_interpretation_evidence(
                interp, context
            )
            evidence_scores.append({
                'interpretation': interp,
                'evidence_score': evidence_score,
                'combined_score': interp['confidence'] * evidence_score
            })

        # Select interpretation with highest combined score
        best_interpretation = max(evidence_scores, key=lambda x: x['combined_score'])

        return {
            'resolved_value': best_interpretation['interpretation']['interpretation'],
            'confidence': best_interpretation['combined_score'],
            'method': 'evidence_based',
            'alternatives_considered': len(interpretations)
        }

    async def _evaluate_interpretation_evidence(
        self,
        interpretation: Dict[str, Any],
        context: InterpretationContext
    ) -> float:
        """Evaluate evidence strength for an interpretation."""
        evidence_score = 0.5  # Base score

        # Historical performance evidence
        schema_id = interpretation['schema_id']
        historical_performance = self.schema_performance_history.get(schema_id, [])

        if historical_performance:
            recent_performance = historical_performance[-10:]  # Last 10 uses
            avg_accuracy = sum(p.get('accuracy', 0.5) for p in recent_performance) / len(recent_performance)
            evidence_score += (avg_accuracy - 0.5) * 0.4

        # Contextual fit evidence
        contextual_fit = await self._calculate_contextual_fit(interpretation, context)
        evidence_score += contextual_fit * 0.3

        # Coherence with other interpretations
        coherence_score = await self._calculate_interpretation_coherence(interpretation, context)
        evidence_score += coherence_score * 0.3

        return max(0.0, min(1.0, evidence_score))

    async def _calculate_contextual_fit(
        self,
        interpretation: Dict[str, Any],
        context: InterpretationContext
    ) -> float:
        """Calculate how well interpretation fits the context."""
        fit_score = 0.5

        # Trust level fit
        if context.trust_level == TrustLevel.HIGH_TRUST:
            fit_score += 0.2
        elif context.trust_level == TrustLevel.DISTRUSTED:
            fit_score -= 0.2

        # Cognitive load fit
        if context.cognitive_load == CognitiveLoad.LOW:
            # Complex interpretations preferred when capacity allows
            if interpretation.get('complexity', 0.5) > 0.6:
                fit_score += 0.1

        # Temporal pressure fit
        if context.temporal_pressure > 0.7:
            # Simpler interpretations preferred under time pressure
            if interpretation.get('complexity', 0.5) < 0.4:
                fit_score += 0.1

        return max(0.0, min(1.0, fit_score))

    async def _calculate_interpretation_coherence(
        self,
        interpretation: Dict[str, Any],
        context: InterpretationContext
    ) -> float:
        """Calculate coherence with other active interpretations."""
        # Simplified coherence calculation
        # In practice, this would check consistency across all interpretations
        return 0.7  # Placeholder

    def _trust_based_resolution(self, interpretations: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Resolve conflict based on trust levels."""
        # Prefer interpretations from high-trust schemas
        # Simplified implementation
        highest_confidence = max(interpretations, key=lambda x: x['confidence'])

        return {
            'resolved_value': highest_confidence['interpretation']['interpretation'],
            'confidence': highest_confidence['confidence'],
            'method': 'trust_based',
            'alternatives_considered': len(interpretations)
        }

    def _majority_vote_resolution(self, interpretations: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Resolve conflict with majority vote."""
        # Simple majority based on confidence
        sorted_interpretations = sorted(interpretations, key=lambda x: x['confidence'], reverse=True)
        winner = sorted_interpretations[0]

        return {
            'resolved_value': winner['interpretation']['interpretation'],
            'confidence': winner['confidence'],
            'method': 'majority_vote',
            'alternatives_considered': len(interpretations)
        }

    def _calculate_schema_agreement(self, schema_matches: List[Dict[str, Any]]) -> float:
        """Calculate agreement level between schemas."""
        if len(schema_matches) < 2:
            return 1.0

        # Calculate average pairwise agreement
        total_agreement = 0.0
        pairs_checked = 0

        for i, match1 in enumerate(schema_matches):
            for j, match2 in enumerate(schema_matches[i+1:], i+1):
                agreement = 1.0 - abs(match1['match_score'] - match2['match_score'])
                total_agreement += agreement
                pairs_checked += 1

        return total_agreement / max(pairs_checked, 1)

    def _calculate_content_complexity(self, content: Any) -> float:
        """Calculate complexity of content."""
        if isinstance(content, dict):
            return min(len(content) / 10.0, 1.0)
        elif isinstance(content, (list, tuple)):
            return min(len(content) / 20.0, 1.0)
        elif isinstance(content, str):
            return min(len(content) / 1000.0, 1.0)
        else:
            return 0.1

    async def _record_schema_performance(
        self,
        schema_id: str,
        match_result: Dict[str, Any],
        processing_time: float
    ):
        """Record schema performance for learning."""
        performance_record = {
            'timestamp': time.time(),
            'match_score': match_result['match_score'],
            'matched': match_result['matched'],
            'processing_time': processing_time,
            'criteria_applied': match_result['applied_criteria'],
            'accuracy': match_result['match_score']  # Placeholder for actual accuracy
        }

        if schema_id not in self.schema_performance_history:
            self.schema_performance_history[schema_id] = []

        self.schema_performance_history[schema_id].append(performance_record)

        # Keep only recent performance history
        max_history = 100
        if len(self.schema_performance_history[schema_id]) > max_history:
            self.schema_performance_history[schema_id] = self.schema_performance_history[schema_id][-max_history:]

class BiasProcessor:
    """Processes and applies cognitive biases to interpretation."""

    def __init__(self):
        self.bias_types = {
            'confirmation_bias': self._apply_confirmation_bias,
            'anchoring_bias': self._apply_anchoring_bias,
            'availability_bias': self._apply_availability_bias,
            'halo_effect': self._apply_halo_effect,
            'false_consensus': self._apply_false_consensus,
            'optimism_bias': self._apply_optimism_bias,
            'pessimism_bias': self._apply_pessimism_bias,
            'status_quo_bias': self._apply_status_quo_bias
        }

    async def apply_biases(
        self,
        interpretation: Dict[str, Any],
        receiver_biases: Dict[str, float],
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Apply cognitive biases to interpretation."""
        start_time = time.time()

        biased_interpretation = interpretation.copy()
        bias_applications = []

        # Apply each active bias
        for bias_type, bias_strength in receiver_biases.items():
            if bias_strength > 0.1:  # Only apply significant biases
                bias_start_time = time.time()

                bias_application = await self._apply_single_bias(
                    biased_interpretation, bias_type, bias_strength, context
                )

                bias_time = time.time() - bias_start_time
                bias_applications.append({
                    'bias_type': bias_type,
                    'strength': bias_strength,
                    'applied': bias_application['applied'],
                    'processing_time': bias_time,
                    'modifications': bias_application.get('modifications', [])
                })

                # Update interpretation with bias modifications
                if bias_application['applied']:
                    biased_interpretation = await self._merge_bias_modifications(
                        biased_interpretation, bias_application
                    )

        # Calculate overall bias impact
        total_bias_impact = sum(app['strength'] for app in bias_applications if app['applied'])

        biased_interpretation['bias_metadata'] = {
            'biases_applied': len([app for app in bias_applications if app['applied']]),
            'total_bias_impact': total_bias_impact,
            'bias_applications': bias_applications,
            'processing_time': time.time() - start_time
        }

        context.update_performance('bias_processing_time', time.time() - start_time)
        return biased_interpretation

    async def _apply_single_bias(
        self,
        interpretation: Dict[str, Any],
        bias_type: str,
        strength: float,
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Apply a single cognitive bias."""
        if bias_type not in self.bias_types:
            return {'applied': False, 'reason': 'unknown_bias_type'}

        bias_function = self.bias_types[bias_type]

        try:
            result = await bias_function(interpretation, strength, context)
            result['applied'] = True
            return result
        except Exception as e:
            logger.warning(f"Failed to apply bias {bias_type}: {e}")
            return {
                'applied': False,
                'reason': f'application_error: {str(e)}',
                'modifications': []
            }

    async def _apply_confirmation_bias(
        self,
        interpretation: Dict[str, Any],
        strength: float,
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Apply confirmation bias - prefer information that confirms existing beliefs."""
        modifications = []

        # Access existing beliefs from context
        existing_beliefs = context.interpretation_history
        if existing_beliefs:
            # Strengthen interpretations that align with past beliefs
            recent_beliefs = existing_beliefs[-5:]  # Last 5 interpretations

            for key, value in interpretation.items():
                if isinstance(value, dict) and 'confidence' in value:
                    alignment_score = await self._calculate_belief_alignment(
                        value, recent_beliefs, key
                    )

                    if alignment_score > 0.6:  # Strong alignment
                        confidence_boost = strength * alignment_score * 0.3
                        value['confidence'] = min(1.0, value['confidence'] + confidence_boost)

                        modifications.append({
                            'field': key,
                            'modification': 'confidence_boost',
                            'amount': confidence_boost,
                            'reason': 'confirmation_bias'
                        })

        return {'modifications': modifications}

    async def _apply_anchoring_bias(
        self,
        interpretation: Dict[str, Any],
        strength: float,
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Apply anchoring bias - rely heavily on first piece of information."""
        modifications = []

        # Find initial interpretations in history
        if context.interpretation_history:
            first_interpretation = context.interpretation_history[0]

            # Apply anchoring to current interpretation
            for key, value in interpretation.items():
                if key in first_interpretation:
                    anchor_value = first_interpretation[key]

                    # Pull current interpretation toward anchor
                    if isinstance(value, dict) and isinstance(anchor_value, dict):
                        if 'confidence' in value and 'confidence' in anchor_value:
                            anchor_pull = strength * 0.4
                            current_confidence = value['confidence']
                            anchor_confidence = anchor_value['confidence']

                            # Move toward anchor
                            new_confidence = current_confidence + (anchor_confidence - current_confidence) * anchor_pull
                            value['confidence'] = max(0.0, min(1.0, new_confidence))

                            modifications.append({
                                'field': key,
                                'modification': 'anchored_confidence',
                                'original': current_confidence,
                                'anchored': new_confidence,
                                'anchor_value': anchor_confidence
                            })

        return {'modifications': modifications}

    async def _apply_availability_bias(
        self,
        interpretation: Dict[str, Any],
        strength: float,
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Apply availability bias - overweight easily recalled information."""
        modifications = []

        # Check for recently processed similar content
        recent_similar = await self._find_recent_similar_interpretations(context)

        if recent_similar:
            # Boost confidence for interpretations similar to recent ones
            for key, value in interpretation.items():
                if isinstance(value, dict) and 'confidence' in value:
                    similarity_boost = strength * len(recent_similar) * 0.1
                    value['confidence'] = min(1.0, value['confidence'] + similarity_boost)

                    modifications.append({
                        'field': key,
                        'modification': 'availability_boost',
                        'amount': similarity_boost,
                        'recent_similar_count': len(recent_similar)
                    })

        return {'modifications': modifications}

    async def _apply_halo_effect(
        self,
        interpretation: Dict[str, Any],
        strength: float,
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Apply halo effect - positive impressions influence other judgments."""
        modifications = []

        # Find positively interpreted elements
        positive_elements = []
        for key, value in interpretation.items():
            if isinstance(value, dict) and value.get('confidence', 0) > 0.7:
                positive_elements.append(key)

        # Apply halo effect to related elements
        if positive_elements:
            for key, value in interpretation.items():
                if key not in positive_elements and isinstance(value, dict) and 'confidence' in value:
                    halo_boost = strength * len(positive_elements) * 0.05
                    value['confidence'] = min(1.0, value['confidence'] + halo_boost)

                    modifications.append({
                        'field': key,
                        'modification': 'halo_boost',
                        'amount': halo_boost,
                        'positive_elements': positive_elements
                    })

        return {'modifications': modifications}

    async def _apply_false_consensus(
        self,
        interpretation: Dict[str, Any],
        strength: float,
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Apply false consensus bias - assume others agree with us."""
        modifications = []

        # This bias affects social interpretation aspects
        social_elements = [k for k, v in interpretation.items()
                          if isinstance(v, dict) and 'social_context' in str(v)]

        for element in social_elements:
            value = interpretation[element]
            if 'agreement_level' in value:
                consensus_boost = strength * 0.2
                value['agreement_level'] = min(1.0, value.get('agreement_level', 0.5) + consensus_boost)

                modifications.append({
                    'field': element,
                    'modification': 'consensus_boost',
                    'amount': consensus_boost
                })

        return {'modifications': modifications}

    async def _apply_optimism_bias(
        self,
        interpretation: Dict[str, Any],
        strength: float,
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Apply optimism bias - expect positive outcomes."""
        modifications = []

        for key, value in interpretation.items():
            if isinstance(value, dict) and 'expected_outcome' in value:
                optimism_boost = strength * 0.15
                current_positive = value.get('positive_probability', 0.5)
                value['positive_probability'] = min(1.0, current_positive + optimism_boost)

                modifications.append({
                    'field': key,
                    'modification': 'optimism_boost',
                    'amount': optimism_boost
                })

        return {'modifications': modifications}

    async def _apply_pessimism_bias(
        self,
        interpretation: Dict[str, Any],
        strength: float,
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Apply pessimism bias - expect negative outcomes."""
        modifications = []

        for key, value in interpretation.items():
            if isinstance(value, dict) and 'expected_outcome' in value:
                pessimism_penalty = strength * 0.15
                current_positive = value.get('positive_probability', 0.5)
                value['positive_probability'] = max(0.0, current_positive - pessimism_penalty)

                modifications.append({
                    'field': key,
                    'modification': 'pessimism_penalty',
                    'amount': pessimism_penalty
                })

        return {'modifications': modifications}

    async def _apply_status_quo_bias(
        self,
        interpretation: Dict[str, Any],
        strength: float,
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Apply status quo bias - prefer maintaining current state."""
        modifications = []

        # Reduce confidence in interpretations that suggest change
        for key, value in interpretation.items():
            if isinstance(value, dict) and 'change_indicated' in value:
                if value.get('change_indicated', False):
                    status_quo_penalty = strength * 0.2
                    value['confidence'] = max(0.0, value.get('confidence', 0.5) - status_quo_penalty)

                    modifications.append({
                        'field': key,
                        'modification': 'status_quo_penalty',
                        'amount': status_quo_penalty
                    })

        return {'modifications': modifications}

    async def _calculate_belief_alignment(
        self,
        current_value: Dict[str, Any],
        past_beliefs: List[Dict[str, Any]],
        field_key: str
    ) -> float:
        """Calculate alignment between current interpretation and past beliefs."""
        alignment_scores = []

        for past_belief in past_beliefs:
            if field_key in past_belief:
                past_value = past_belief[field_key]

                # Compare confidence levels
                if isinstance(past_value, dict) and 'confidence' in past_value:
                    current_confidence = current_value.get('confidence', 0.5)
                    past_confidence = past_value['confidence']

                    # Alignment based on confidence similarity
                    confidence_alignment = 1.0 - abs(current_confidence - past_confidence)
                    alignment_scores.append(confidence_alignment)

        return sum(alignment_scores) / max(len(alignment_scores), 1) if alignment_scores else 0.5

    async def _find_recent_similar_interpretations(self, context: InterpretationContext) -> List[Dict[str, Any]]:
        """Find recently processed similar interpretations."""
        # Simplified similarity check
        recent_history = context.interpretation_history[-10:] if context.interpretation_history else []

        # In practice, this would use more sophisticated similarity measures
        similar = []
        for past in recent_history:
            # Simple check: if same keys exist
            if any(key in past for key in ['processed_content', 'schema_matches']):
                similar.append(past)

        return similar

    async def _merge_bias_modifications(
        self,
        interpretation: Dict[str, Any],
        bias_application: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Merge bias modifications into interpretation."""
        # Modifications are already applied in-place to the interpretation
        # This method can be used for additional processing if needed
        return interpretation

class MeaningReconstructor:
    """Reconstructs meaning from biased interpretation."""

    def __init__(self):
        self.reconstruction_strategies = {
            'holistic': self._holistic_reconstruction,
            'componential': self._componential_reconstruction,
            'prototype': self._prototype_reconstruction,
            'exemplar': self._exemplar_reconstruction,
            'connectionist': self._connectionist_reconstruction
        }

    async def reconstruct_meaning(
        self,
        biased_interpretation: Dict[str, Any],
        context: InterpretationContext,
        strategy: str = 'holistic'
    ) -> Dict[str, Any]:
        """Reconstruct meaning from biased interpretation."""
        start_time = time.time()

        reconstruction_method = self.reconstruction_strategies.get(strategy, self._holistic_reconstruction)

        reconstructed_meaning = await reconstruction_method(biased_interpretation, context)

        # Add reconstruction metadata
        reconstructed_meaning['reconstruction_metadata'] = {
            'strategy': strategy,
            'processing_time': time.time() - start_time,
            'input_complexity': self._calculate_interpretation_complexity(biased_interpretation),
            'output_coherence': self._calculate_meaning_coherence(reconstructed_meaning),
            'bias_impact': biased_interpretation.get('bias_metadata', {}).get('total_bias_impact', 0.0)
        }

        context.update_performance('meaning_reconstruction_time', time.time() - start_time)
        return reconstructed_meaning

    async def _holistic_reconstruction(
        self,
        interpretation: Dict[str, Any],
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Holistic meaning reconstruction - consider the whole interpretation."""
        meaning = {
            'core_meaning': await self._extract_core_meaning(interpretation),
            'contextual_nuances': await self._extract_contextual_nuances(interpretation, context),
            'emotional_valence': await self._calculate_emotional_valence(interpretation),
            'confidence_assessment': await self._assess_confidence(interpretation),
            'alternative_interpretations': await self._generate_alternatives(interpretation, context)
        }

        # Integrate bias-aware elements
        meaning['bias_aware_elements'] = await self._extract_bias_aware_elements(interpretation)

        return meaning

    async def _componential_reconstruction(
        self,
        interpretation: Dict[str, Any],
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Componential reconstruction - break down into semantic components."""
        components = await self._decompose_into_components(interpretation)

        meaning = {
            'semantic_components': components,
            'component_relations': await self._analyze_component_relations(components),
            'dominant_components': await self._identify_dominant_components(components),
            'component_confidence': await self._calculate_component_confidence(components)
        }

        return meaning

    async def _prototype_reconstruction(
        self,
        interpretation: Dict[str, Any],
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Prototype-based reconstruction using prototypical categories."""
        prototypes = await self._identify_prototypes(interpretation, context)

        meaning = {
            'prototype_category': await self._select_best_prototype(prototypes),
            'prototype_fit': await self._calculate_prototype_fit(interpretation, prototypes),
            'prototype_features': await self._extract_prototype_features(prototypes),
            'deviations': await self._identify_prototype_deviations(interpretation, prototypes)
        }

        return meaning

    async def _exemplar_reconstruction(
        self,
        interpretation: Dict[str, Any],
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Exemplar-based reconstruction using specific remembered instances."""
        exemplars = await self._retrieve_exemplars(interpretation, context)

        meaning = {
            'best_exemplar': await self._select_best_exemplar(exemplars),
            'exemplar_similarity': await self._calculate_exemplar_similarity(interpretation, exemplars),
            'exemplar_features': await self._extract_exemplar_features(exemplars),
            'adaptation_needed': await self._calculate_adaptation_needed(interpretation, exemplars)
        }

        return meaning

    async def _connectionist_reconstruction(
        self,
        interpretation: Dict[str, Any],
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Connectionist reconstruction using neural network-like processing."""
        # Simplified connectionist approach
        activation_patterns = await self._calculate_activation_patterns(interpretation)

        meaning = {
            'activation_patterns': activation_patterns,
            'connection_strengths': await self._calculate_connection_strengths(interpretation),
            'network_stability': await self._assess_network_stability(activation_patterns),
            'emergent_meaning': await self._extract_emergent_meaning(activation_patterns)
        }

        return meaning

    async def _extract_core_meaning(self, interpretation: Dict[str, Any]) -> Dict[str, Any]:
        """Extract the core meaning from interpretation."""
        core_elements = {}

        # Identify high-confidence elements
        for key, value in interpretation.items():
            if isinstance(value, dict) and value.get('confidence', 0) > 0.7:
                core_elements[key] = {
                    'value': value.get('content', value),
                    'confidence': value['confidence'],
                    'centrality': await self._calculate_element_centrality(key, interpretation)
                }

        return core_elements

    async def _extract_contextual_nuances(
        self,
        interpretation: Dict[str, Any],
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Extract contextual nuances from interpretation."""
        nuances = {}

        # Social context nuances
        if context.social_context:
            nuances['social_implications'] = await self._extract_social_nuances(
                interpretation, context.social_context
            )

        # Environmental context nuances
        if context.environmental_distractions:
            nuances['environmental_influence'] = await self._calculate_environmental_influence(
                interpretation, context.environmental_distractions
            )

        # Temporal context nuances
        nuances['temporal_context'] = {
            'urgency_level': context.temporal_pressure,
            'processing_sequence': context.timestep,
            'historical_weight': len(context.interpretation_history)
        }

        return nuances

    async def _calculate_emotional_valence(self, interpretation: Dict[str, Any]) -> float:
        """Calculate overall emotional valence of interpretation."""
        emotional_elements = []

        for key, value in interpretation.items():
            if isinstance(value, dict):
                if 'emotional_intensity' in value:
                    emotional_elements.append(value['emotional_intensity'])
                elif 'sentiment' in value:
                    # Convert sentiment to valence
                    sentiment = value['sentiment']
                    if sentiment == 'positive':
                        emotional_elements.append(0.8)
                    elif sentiment == 'negative':
                        emotional_elements.append(0.2)
                    else:
                        emotional_elements.append(0.5)

        if emotional_elements:
            return sum(emotional_elements) / len(emotional_elements)

        return 0.5  # Neutral default

    async def _assess_confidence(self, interpretation: Dict[str, Any]) -> Dict[str, Any]:
        """Assess overall confidence in interpretation."""
        confidence_scores = []

        for key, value in interpretation.items():
            if isinstance(value, dict) and 'confidence' in value:
                confidence_scores.append(value['confidence'])

        if confidence_scores:
            avg_confidence = sum(confidence_scores) / len(confidence_scores)
            confidence_variance = sum((c - avg_confidence) ** 2 for c in confidence_scores) / len(confidence_scores)

            return {
                'average_confidence': avg_confidence,
                'confidence_variance': confidence_variance,
                'confidence_consistency': 1.0 - min(confidence_variance, 0.5) * 2,
                'high_confidence_elements': len([c for c in confidence_scores if c > 0.8]),
                'low_confidence_elements': len([c for c in confidence_scores if c < 0.3])
            }

        return {'average_confidence': 0.5, 'insufficient_data': True}

    async def _generate_alternatives(
        self,
        interpretation: Dict[str, Any],
        context: InterpretationContext
    ) -> List[Dict[str, Any]]:
        """Generate alternative interpretations."""
        alternatives = []

        # Generate alternatives based on different confidence thresholds
        confidence_thresholds = [0.8, 0.6, 0.4]

        for threshold in confidence_thresholds:
            alternative = await self._create_threshold_based_alternative(
                interpretation, threshold
            )
            if alternative:
                alternatives.append(alternative)

        # Generate bias-modified alternatives
        bias_alternative = await self._create_bias_modified_alternative(interpretation)
        if bias_alternative:
            alternatives.append(bias_alternative)

        return alternatives[:5]  # Limit to 5 alternatives

    async def _extract_bias_aware_elements(self, interpretation: Dict[str, Any]) -> Dict[str, Any]:
        """Extract elements that show bias influence."""
        bias_metadata = interpretation.get('bias_metadata', {})
        bias_applications = bias_metadata.get('bias_applications', [])

        bias_aware_elements = {}

        for application in bias_applications:
            if application.get('applied', False):
                for modification in application.get('modifications', []):
                    field = modification['field']
                    if field not in bias_aware_elements:
                        bias_aware_elements[field] = []

                    bias_aware_elements[field].append({
                        'bias_type': application['bias_type'],
                        'modification': modification,
                        'strength': application['strength']
                    })

        return bias_aware_elements

    async def _decompose_into_components(self, interpretation: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Decompose interpretation into semantic components."""
        components = []

        for key, value in interpretation.items():
            if isinstance(value, dict) and 'content' in value:
                component = {
                    'name': key,
                    'content': value['content'],
                    'confidence': value.get('confidence', 0.5),
                    'semantic_weight': await self._calculate_semantic_weight(key, value),
                    'relations': await self._identify_component_relations(key, interpretation)
                }
                components.append(component)

        return components

    async def _analyze_component_relations(self, components: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze relations between components."""
        relations = {}

        for i, comp1 in enumerate(components):
            for j, comp2 in enumerate(components[i+1:], i+1):
                relation_strength = await self._calculate_component_relation(comp1, comp2)
                if relation_strength > 0.3:
                    relation_key = f"{comp1['name']}_{comp2['name']}"
                    relations[relation_key] = {
                        'components': [comp1['name'], comp2['name']],
                        'strength': relation_strength,
                        'type': await self._classify_relation(comp1, comp2)
                    }

        return relations

    async def _identify_dominant_components(self, components: List[Dict[str, Any]]) -> List[str]:
        """Identify the most dominant components."""
        if not components:
            return []

        # Sort by combined score of confidence and semantic weight
        scored_components = []
        for comp in components:
            combined_score = (comp['confidence'] + comp.get('semantic_weight', 0.5)) / 2
            scored_components.append((comp['name'], combined_score))

        scored_components.sort(key=lambda x: x[1], reverse=True)

        # Return top components (up to 3)
        return [name for name, score in scored_components[:3]]

    async def _calculate_component_confidence(self, components: List[Dict[str, Any]]) -> Dict[str, float]:
        """Calculate confidence for each component."""
        confidence_map = {}

        for comp in components:
            # Component confidence based on individual element confidence and relations
            base_confidence = comp['confidence']
            relation_bonus = await self._calculate_relation_bonus(comp, components)

            confidence_map[comp['name']] = min(1.0, base_confidence + relation_bonus)

        return confidence_map

    async def _identify_prototypes(self, interpretation: Dict[str, Any], context: InterpretationContext) -> List[Dict[str, Any]]:
        """Identify relevant prototypes for interpretation."""
        # Simplified prototype identification
        # In practice, this would access a prototype database
        prototypes = [
            {'category': 'informational', 'features': ['clarity', 'accuracy', 'structure']},
            {'category': 'emotional', 'features': ['sentiment', 'intensity', 'expression']},
            {'category': 'social', 'features': ['relationship', 'context', 'interaction']},
            {'category': 'practical', 'features': ['action', 'consequence', 'feasibility']}
        ]

        return prototypes

    async def _select_best_prototype(self, prototypes: List[Dict[str, Any]]) -> str:
        """Select the best matching prototype."""
        # Simplified selection based on random choice
        # In practice, would use sophisticated matching
        return random.choice(prototypes)['category'] if prototypes else 'unknown'

    async def _calculate_prototype_fit(self, interpretation: Dict[str, Any], prototypes: List[Dict[str, Any]]) -> float:
        """Calculate fit with prototypes."""
        # Simplified fit calculation
        return random.uniform(0.5, 0.9)

    async def _extract_prototype_features(self, prototypes: List[Dict[str, Any]]) -> List[str]:
        """Extract features from prototypes."""
        all_features = []
        for prototype in prototypes:
            all_features.extend(prototype.get('features', []))
        return list(set(all_features))

    async def _identify_prototype_deviations(self, interpretation: Dict[str, Any], prototypes: List[Dict[str, Any]]) -> List[str]:
        """Identify deviations from prototypes."""
        # Simplified deviation identification
        return ['slight_structural_deviation', 'emotional_intensity_variance']

    async def _retrieve_exemplars(self, interpretation: Dict[str, Any], context: InterpretationContext) -> List[Dict[str, Any]]:
        """Retrieve relevant exemplars from memory."""
        # Simplified exemplar retrieval
        # In practice, would access episodic memory
        exemplars = [
            {'content': 'previous_similar_interpretation_1', 'similarity': 0.8},
            {'content': 'previous_similar_interpretation_2', 'similarity': 0.6},
            {'content': 'previous_similar_interpretation_3', 'similarity': 0.4}
        ]

        return exemplars

    async def _select_best_exemplar(self, exemplars: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Select the best matching exemplar."""
        if not exemplars:
            return {}

        return max(exemplars, key=lambda x: x.get('similarity', 0))

    async def _calculate_exemplar_similarity(self, interpretation: Dict[str, Any], exemplars: List[Dict[str, Any]]) -> float:
        """Calculate similarity to exemplars."""
        if not exemplars:
            return 0.0

        similarities = [ex.get('similarity', 0) for ex in exemplars]
        return sum(similarities) / len(similarities)

    async def _extract_exemplar_features(self, exemplars: List[Dict[str, Any]]) -> List[str]:
        """Extract features from exemplars."""
        features = []
        for ex in exemplars:
            content_str = str(ex.get('content', ''))
            features.extend(content_str.split()[:5])  # Extract first 5 words as features

        return list(set(features))

    async def _calculate_adaptation_needed(self, interpretation: Dict[str, Any], exemplars: List[Dict[str, Any]]) -> float:
        """Calculate adaptation needed from exemplars."""
        if not exemplars:
            return 1.0

        best_similarity = max(ex.get('similarity', 0) for ex in exemplars)
        return 1.0 - best_similarity

    async def _calculate_activation_patterns(self, interpretation: Dict[str, Any]) -> Dict[str, float]:
        """Calculate activation patterns for connectionist processing."""
        patterns = {}

        for key, value in interpretation.items():
            if isinstance(value, dict):
                # Calculate activation based on confidence and other factors
                base_activation = value.get('confidence', 0.5)
                complexity_factor = self._calculate_content_complexity(value) * 0.1
                patterns[key] = min(1.0, base_activation + complexity_factor)

        return patterns

    async def _calculate_connection_strengths(self, interpretation: Dict[str, Any]) -> Dict[str, float]:
        """Calculate connection strengths between elements."""
        strengths = {}

        keys = list(interpretation.keys())
        for i, key1 in enumerate(keys):
            for key2 in keys[i+1:]:
                # Calculate connection based on semantic similarity
                similarity = await self._calculate_semantic_similarity(
                    interpretation[key1], interpretation[key2]
                )
                connection_key = f"{key1}_{key2}"
                strengths[connection_key] = similarity

        return strengths

    async def _assess_network_stability(self, activation_patterns: Dict[str, float]) -> float:
        """Assess stability of the activation network."""
        if not activation_patterns:
            return 0.0

        activations = list(activation_patterns.values())
        mean_activation = sum(activations) / len(activations)
        variance = sum((a - mean_activation) ** 2 for a in activations) / len(activations)

        # Lower variance indicates more stable network
        return 1.0 - min(variance, 0.5) * 2

    async def _extract_emergent_meaning(self, activation_patterns: Dict[str, float]) -> Dict[str, Any]:
        """Extract emergent meaning from activation patterns."""
        # Find strongly activated elements
        strong_activations = {k: v for k, v in activation_patterns.items() if v > 0.7}

        emergent = {
            'dominant_elements': list(strong_activations.keys()),
            'activation_centroid': sum(strong_activations.values()) / max(len(strong_activations), 1),
            'pattern_coherence': await self._calculate_pattern_coherence(activation_patterns)
        }

        return emergent

    # Helper methods
    async def _calculate_element_centrality(self, key: str, interpretation: Dict[str, Any]) -> float:
        """Calculate centrality of an element in the interpretation."""
        # Simplified centrality based on connections to other elements
        connections = sum(1 for k, v in interpretation.items()
                         if k != key and isinstance(v, dict) and 'relations' in v
                         and key in str(v['relations']))
        return connections / max(len(interpretation) - 1, 1)

    async def _extract_social_nuances(self, interpretation: Dict[str, Any], social_context: Dict[str, Any]) -> Dict[str, Any]:
        """Extract social nuances from interpretation."""
        return {'social_implications': 'interpreted_with_social_context'}

    async def _calculate_environmental_influence(self, interpretation: Dict[str, Any], distractions: Dict[str, float]) -> float:
        """Calculate environmental influence on interpretation."""
        return sum(distractions.values()) / max(len(distractions), 1)

    async def _create_threshold_based_alternative(self, interpretation: Dict[str, Any], threshold: float) -> Optional[Dict[str, Any]]:
        """Create alternative interpretation based on confidence threshold."""
        filtered_elements = {k: v for k, v in interpretation.items()
                           if isinstance(v, dict) and v.get('confidence', 0) >= threshold}

        if filtered_elements:
            return {
                'threshold': threshold,
                'elements': filtered_elements,
                'element_count': len(filtered_elements)
            }

        return None

    async def _create_bias_modified_alternative(self, interpretation: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Create alternative with reduced bias influence."""
        # Simplified bias reduction
        return {'type': 'bias_reduced', 'confidence_adjustment': -0.1}

    async def _calculate_semantic_weight(self, key: str, value: Dict[str, Any]) -> float:
        """Calculate semantic weight of a component."""
        return value.get('confidence', 0.5) * 0.8 + len(str(value.get('content', ''))) / 1000.0 * 0.2

    async def _identify_component_relations(self, key: str, interpretation: Dict[str, Any]) -> List[str]:
        """Identify relations for a component."""
        # Simplified relation identification
        related = []
        for other_key in interpretation.keys():
            if other_key != key and random.random() > 0.7:  # Random relation
                related.append(other_key)
        return related

    async def _calculate_component_relation(self, comp1: Dict[str, Any], comp2: Dict[str, Any]) -> float:
        """Calculate relation strength between components."""
        # Simplified relation calculation
        content_similarity = await self._calculate_semantic_similarity(comp1, comp2)
        confidence_similarity = 1.0 - abs(comp1['confidence'] - comp2['confidence'])
        return (content_similarity + confidence_similarity) / 2

    async def _classify_relation(self, comp1: Dict[str, Any], comp2: Dict[str, Any]) -> str:
        """Classify the type of relation between components."""
        relation_types = ['complementary', 'contradictory', 'supportive', 'independent']
        return random.choice(relation_types)

    async def _calculate_relation_bonus(self, component: Dict[str, Any], all_components: List[Dict[str, Any]]) -> float:
        """Calculate confidence bonus from component relations."""
        relations = component.get('relations', [])
        bonus = len(relations) * 0.05  # Small bonus per relation
        return min(bonus, 0.2)  # Cap bonus

    async def _calculate_semantic_similarity(self, comp1: Dict[str, Any], comp2: Dict[str, Any]) -> float:
        """Calculate semantic similarity between components."""
        # Simplified similarity calculation
        content1 = str(comp1.get('content', ''))
        content2 = str(comp2.get('content', ''))
        return 1.0 - abs(len(content1) - len(content2)) / max(len(content1), len(content2), 1)

    async def _calculate_pattern_coherence(self, patterns: Dict[str, float]) -> float:
        """Calculate coherence of activation patterns."""
        if len(patterns) < 2:
            return 1.0

        values = list(patterns.values())
        mean = sum(values) / len(values)
        variance = sum((v - mean) ** 2 for v in values) / len(values)
        return 1.0 - min(variance, 0.25) * 4  # Convert variance to coherence

    def _calculate_interpretation_complexity(self, interpretation: Dict[str, Any]) -> float:
        """Calculate complexity of interpretation."""
        element_count = len([v for v in interpretation.values() if isinstance(v, dict)])
        nested_complexity = sum(self._calculate_content_complexity(v)
                               for v in interpretation.values() if isinstance(v, dict))
        return min((element_count + nested_complexity) / 20.0, 1.0)

    def _calculate_meaning_coherence(self, meaning: Dict[str, Any]) -> float:
        """Calculate coherence of reconstructed meaning."""
        # Simplified coherence based on structure completeness
        required_keys = ['core_meaning', 'contextual_nuances', 'emotional_valence']
        present_keys = sum(1 for key in required_keys if key in meaning)
        return present_keys / len(required_keys)

    def _calculate_content_complexity(self, content: Any) -> float:
        """Calculate complexity of content."""
        if isinstance(content, dict):
            return min(len(content) / 10.0, 1.0)
        elif isinstance(content, (list, tuple)):
            return min(len(content) / 20.0, 1.0)
        elif isinstance(content, str):
            return min(len(content) / 1000.0, 1.0)
        else:
            return 0.1

class ReceiverEngine:
    """Main receiver engine coordinating interpretation and meaning reconstruction."""

    def __init__(self):
        self.schema_processor = SchemaProcessor()
        self.bias_processor = BiasProcessor()
        self.meaning_reconstructor = MeaningReconstructor()
        self.interpretation_strategies: Dict[str, InterpretationStrategy] = {}
        self.performance_monitor = ReceiverPerformanceMonitor()

        # Initialize default strategies
        self._register_default_strategies()

    def _register_default_strategies(self):
        """Register default interpretation strategies."""
        self.interpretation_strategies = {strategy.value: strategy for strategy in InterpretationStrategy}

    async def interpret_signal(
        self,
        receiver: Receiver,
        signal: Signal,
        scenario_id: str,
        timestep: int,
        cognitive_load: CognitiveLoad = None,
        trust_level: TrustLevel = None,
        attention_level: float = 1.0,
        processing_capacity: float = 1.0,
        environmental_distractions: Dict[str, float] = None,
        social_context: Dict[str, Any] = None,
        temporal_pressure: float = 0.0
    ) -> Interpretation:
        """Interpret a signal through the receiver engine."""
        start_time = time.time()

        # Create interpretation context
        context = InterpretationContext(
            receiver_id=str(receiver.id),
            signal_id=str(signal.id),
            scenario_id=scenario_id,
            timestep=timestep,
            cognitive_load=cognitive_load or CognitiveLoad.MODERATE,
            trust_level=trust_level or TrustLevel.MODERATE_TRUST,
            attention_level=attention_level,
            processing_capacity=processing_capacity,
            environmental_distractions=environmental_distractions or {},
            social_context=social_context or {},
            temporal_pressure=temporal_pressure,
            interpretation_history=receiver.interpretation_history[-20:] if receiver.interpretation_history else []
        )

        try:
            # Step 1: Apply interpretation schemas
            schema_results = await self.schema_processor.apply_schemas(
                signal.content, receiver.interpretation_schemas, context
            )

            # Step 2: Apply cognitive biases
            biased_interpretation = await self.bias_processor.apply_biases(
                schema_results['processed_content'], receiver.bias_profile, context
            )

            # Step 3: Determine interpretation strategy
            strategy = self._select_interpretation_strategy(receiver, signal, context)

            # Step 4: Reconstruct meaning
            reconstructed_meaning = await self.meaning_reconstructor.reconstruct_meaning(
                biased_interpretation, context, strategy.value
            )

            # Step 5: Calculate interpretation quality metrics
            quality_metrics = await self._calculate_interpretation_quality(
                reconstructed_meaning, signal.intent, context
            )

            # Step 6: Create final interpretation
            interpretation = Interpretation(
                receiver_id=receiver.id,
                signal_id=signal.id,
                scenario_id=uuid.UUID(scenario_id),
                timestep=timestep,
                state=InterpretationState.MISALIGNED,  # Default state
                reconstructed_meaning=reconstructed_meaning,
                confidence_score=quality_metrics.get('overall_confidence', 0.5),
                processing_steps=[
                    {'phase': 'schema_application', 'timestamp': time.time()},
                    {'phase': 'bias_application', 'timestamp': time.time()},
                    {'phase': 'meaning_reconstruction', 'timestamp': time.time()}
                ],
                bias_applications=context.performance_metrics.get('bias_applications', []),
                schema_matches=schema_results.get('schema_matches', []),
                misalignment_vector=await self._calculate_misalignment_vector(
                    reconstructed_meaning, signal.intent
                ),
                semantic_drift=await self._calculate_semantic_drift(
                    reconstructed_meaning, signal.intent, context
                ),
                fracture_indicators=await self._detect_fracture_indicators(
                    reconstructed_meaning, context
                ),
                emotional_response=await self._calculate_emotional_response(
                    reconstructed_meaning, receiver, context
                ),
                cognitive_load=context.get_effective_capacity(),
                processing_time=time.time() - start_time
            )

            # Step 7: Update interpretation state based on quality
            interpretation.state = self._determine_interpretation_state(interpretation, quality_metrics)

            # Step 8: Update receiver state and learning
            await self._update_receiver_state(receiver, interpretation, context)

            # Step 9: Record performance metrics
            context.update_performance('total_interpretation_time', time.time() - start_time)

            await self.performance_monitor.record_interpretation(
                receiver.id, interpretation, context, time.time() - start_time
            )

            logger.info(f"Signal interpreted by {receiver.name}: confidence={interpretation.confidence_score:.2f}")
            return interpretation

        except Exception as e:
            context.record_error(f"Interpretation failed: {str(e)}")
            logger.error(f"Signal interpretation failed for receiver {receiver.name}: {e}")
            raise

    def _select_interpretation_strategy(
        self,
        receiver: Receiver,
        signal: Signal,
        context: InterpretationContext
    ) -> InterpretationStrategy:
        """Select appropriate interpretation strategy."""
        capacity = context.get_effective_capacity()

        # High capacity allows complex strategies
        if capacity > 0.8:
            if receiver.cognitive_flexibility > 0.7:
                return InterpretationStrategy.CONNECTIONIST
            else:
                return InterpretationStrategy.HYBRID

        # Moderate capacity uses adaptive strategies
        elif capacity > 0.5:
            return InterpretationStrategy.ADAPTIVE

        # Low capacity falls back to simple strategies
        elif capacity > 0.3:
            return InterpretationStrategy.SCHEMA_BASED

        # Very low capacity uses basic pattern matching
        else:
            return InterpretationStrategy.PATTERN_MATCHING

    async def _calculate_interpretation_quality(
        self,
        reconstructed_meaning: Dict[str, Any],
        original_intent: Dict[str, Any],
        context: InterpretationContext
    ) -> Dict[str, float]:
        """Calculate quality metrics for interpretation."""
        quality = {}

        # Confidence assessment
        confidence_assessment = reconstructed_meaning.get('confidence_assessment', {})
        quality['confidence_score'] = confidence_assessment.get('average_confidence', 0.5)
        quality['confidence_consistency'] = confidence_assessment.get('confidence_consistency', 0.5)

        # Semantic accuracy
        quality['semantic_accuracy'] = await self._calculate_semantic_accuracy(
            reconstructed_meaning, original_intent
        )

        # Coherence
        reconstruction_metadata = reconstructed_meaning.get('reconstruction_metadata', {})
        quality['coherence'] = reconstruction_metadata.get('output_coherence', 0.5)

        # Bias impact (lower is better for accuracy)
        bias_impact = reconstruction_metadata.get('bias_impact', 0.0)
        quality['bias_penalty'] = min(bias_impact, 0.5)  # Cap penalty

        # Contextual appropriateness
        quality['contextual_fit'] = await self._calculate_contextual_fit(
            reconstructed_meaning, context
        )

        # Overall quality (weighted combination)
        quality['overall_quality'] = (
            quality['confidence_score'] * 0.25 +
            quality['semantic_accuracy'] * 0.35 +
            quality['coherence'] * 0.20 +
            quality['contextual_fit'] * 0.15 -
            quality['bias_penalty'] * 0.10
        )

        # Overall confidence for interpretation
        quality['overall_confidence'] = quality['overall_quality']

        return quality

    async def _calculate_semantic_accuracy(
        self,
        reconstructed_meaning: Dict[str, Any],
        original_intent: Dict[str, Any]
    ) -> float:
        """Calculate semantic accuracy compared to original intent."""
        if not original_intent:
            return 0.5  # Neutral accuracy when no intent available

        core_meaning = reconstructed_meaning.get('core_meaning', {})

        # Compare key elements
        intent_keys = set(original_intent.keys())
        meaning_keys = set(core_meaning.keys())

        # Key overlap
        key_overlap = len(intent_keys.intersection(meaning_keys))
        key_recall = key_overlap / max(len(intent_keys), 1)
        key_precision = key_overlap / max(len(meaning_keys), 1)
        key_f1 = 2 * key_recall * key_precision / max(key_recall + key_precision, 0.001)

        # Value similarity for overlapping keys
        value_similarities = []
        for key in intent_keys.intersection(meaning_keys):
            intent_value = original_intent[key]
            meaning_value = core_meaning[key]

            if isinstance(meaning_value, dict) and 'value' in meaning_value:
                meaning_value = meaning_value['value']

            similarity = self._calculate_value_similarity(intent_value, meaning_value)
            value_similarities.append(similarity)

        value_similarity = sum(value_similarities) / max(len(value_similarities), 1)

        # Combined accuracy
        return (key_f1 * 0.6 + value_similarity * 0.4)

    def _calculate_value_similarity(self, val1: Any, val2: Any) -> float:
        """Calculate similarity between two values."""
        if val1 == val2:
            return 1.0

        if isinstance(val1, (int, float)) and isinstance(val2, (int, float)):
            diff = abs(val1 - val2)
            max_val = max(abs(val1), abs(val2))
            return 1.0 - min(diff / max(max_val, 1.0), 1.0)

        if isinstance(val1, str) and isinstance(val2, str):
            return 1.0 - abs(len(val1) - len(val2)) / max(len(val1), len(val2), 1)

        return 0.0

    async def _calculate_contextual_fit(
        self,
        reconstructed_meaning: Dict[str, Any],
        context: InterpretationContext
    ) -> float:
        """Calculate how well interpretation fits the context."""
        fit_score = 0.5

        contextual_nuances = reconstructed_meaning.get('contextual_nuances', {})

        # Temporal fit
        temporal_context = contextual_nuances.get('temporal_context', {})
        if temporal_context.get('urgency_level', 0) > context.temporal_pressure:
            fit_score += 0.1  # Appropriate urgency
        elif temporal_context.get('urgency_level', 0) < context.temporal_pressure * 0.5:
            fit_score -= 0.1  # Underestimating urgency

        # Cognitive load fit
        if context.cognitive_load == CognitiveLoad.LOW:
            # Complex interpretations should be preferred
            reconstruction_metadata = reconstructed_meaning.get('reconstruction_metadata', {})
            if reconstruction_metadata.get('input_complexity', 0) > 0.6:
                fit_score += 0.1

        # Social context fit
        if context.social_context and 'social_implications' in contextual_nuances:
            fit_score += 0.1

        return max(0.0, min(1.0, fit_score))

    async def _calculate_misalignment_vector(
        self,
        reconstructed_meaning: Dict[str, Any],
        original_intent: Dict[str, Any]
    ) -> Dict[str, float]:
        """Calculate detailed misalignment vector."""
        vector = {
            'semantic': 0.0,
            'pragmatic': 0.0,
            'emotional': 0.0,
            'contextual': 0.0,
            'overall': 0.0
        }

        # Semantic misalignment
        semantic_accuracy = await self._calculate_semantic_accuracy(reconstructed_meaning, original_intent)
        vector['semantic'] = 1.0 - semantic_accuracy

        # Pragmatic misalignment (intent preservation)
        core_meaning = reconstructed_meaning.get('core_meaning', {})
        pragmatic_alignment = self._calculate_pragmatic_alignment(core_meaning, original_intent)
        vector['pragmatic'] = 1.0 - pragmatic_alignment

        # Emotional misalignment
        emotional_valence = reconstructed_meaning.get('emotional_valence', 0.5)
        # Assume neutral intent emotional valence
        vector['emotional'] = abs(emotional_valence - 0.5) * 2

        # Contextual misalignment
        contextual_fit = await self._calculate_contextual_fit(reconstructed_meaning,
            InterpretationContext(timestep=0, receiver_id='', signal_id='', scenario_id=''))
        vector['contextual'] = 1.0 - contextual_fit

        # Overall misalignment
        weights = [0.4, 0.3, 0.15, 0.15]  # Weights for each component
        vector['overall'] = sum(w * v for w, v in zip(weights, [vector['semantic'], vector['pragmatic'], vector['emotional'], vector['contextual']]))

        return vector

    def _calculate_pragmatic_alignment(self, core_meaning: Dict[str, Any], original_intent: Dict[str, Any]) -> float:
        """Calculate pragmatic alignment (intent preservation)."""
        if not original_intent:
            return 0.5

        alignment_scores = []

        for intent_key, intent_value in original_intent.items():
            if intent_key in core_meaning:
                meaning_element = core_meaning[intent_key]
                if isinstance(meaning_element, dict) and 'value' in meaning_element:
                    meaning_value = meaning_element['value']
                    similarity = self._calculate_value_similarity(intent_value, meaning_value)
                    alignment_scores.append(similarity)

        return sum(alignment_scores) / max(len(alignment_scores), 1) if alignment_scores else 0.0

    async def _calculate_semantic_drift(
        self,
        reconstructed_meaning: Dict[str, Any],
        original_intent: Dict[str, Any],
        context: InterpretationContext
    ) -> float:
        """Calculate semantic drift from original intent."""
        base_drift = 0.0

        # Drift increases with time and repeated interpretations
        temporal_drift = min(context.timestep / 100.0, 0.5)  # Max 0.5 drift from time

        # Drift from repeated processing
        repetition_drift = min(len(context.interpretation_history) / 50.0, 0.3)

        # Accuracy-based drift
        semantic_accuracy = await self._calculate_semantic_accuracy(reconstructed_meaning, original_intent)
        accuracy_drift = (1.0 - semantic_accuracy) * 0.4

        # Bias-induced drift
        bias_impact = reconstructed_meaning.get('reconstruction_metadata', {}).get('bias_impact', 0.0)
        bias_drift = bias_impact * 0.2

        total_drift = temporal_drift + repetition_drift + accuracy_drift + bias_drift
        return min(total_drift, 1.0)

    async def _detect_fracture_indicators(
        self,
        reconstructed_meaning: Dict[str, Any],
        context: InterpretationContext
    ) -> Dict[str, Any]:
        """Detect indicators of meaning fracture."""
        indicators = {
            'semantic_drift': await self._calculate_semantic_drift(reconstructed_meaning, {}, context),
            'confidence_instability': 0.0,
            'processing_complexity': len(reconstructed_meaning),
            'bias_overload': reconstructed_meaning.get('reconstruction_metadata', {}).get('bias_impact', 0.0),
            'fracture_risk': 0.0
        }

        # Calculate confidence instability
        confidence_assessment = reconstructed_meaning.get('confidence_assessment', {})
        confidence_variance = confidence_assessment.get('confidence_variance', 0.0)
        indicators['confidence_instability'] = min(confidence_variance * 2, 1.0)

        # Calculate fracture risk
        fracture_risk = (
            indicators['semantic_drift'] * 0.35 +
            indicators['confidence_instability'] * 0.25 +
            min(indicators['processing_complexity'] / 50.0, 1.0) * 0.20 +
            min(indicators['bias_overload'], 1.0) * 0.20
        )

        indicators['fracture_risk'] = fracture_risk

        return indicators

    async def _calculate_emotional_response(
        self,
        reconstructed_meaning: Dict[str, Any],
        receiver: Receiver,
        context: InterpretationContext
    ) -> Dict[str, float]:
        """Calculate receiver's emotional response to interpretation."""
        response = {}

        # Base emotional valence from meaning
        emotional_valence = reconstructed_meaning.get('emotional_valence', 0.5)

        # Receiver's emotional baseline
        emotional_baseline = sum(receiver.emotional_state.values()) / max(len(receiver.emotional_state), 1)

        # Emotional response
        response['valence'] = emotional_valence
        response['arousal'] = min(abs(emotional_valence - emotional_baseline) * 2, 1.0)
        response['dominance'] = context.attention_level  # Attention affects sense of control

        # Specific emotions based on interpretation quality
        quality_metrics = reconstructed_meaning.get('quality_metrics', {})
        overall_quality = quality_metrics.get('overall_quality', 0.5)

        if overall_quality > 0.8:
            response['satisfaction'] = 0.8
            response['confidence'] = 0.7
        elif overall_quality > 0.6:
            response['satisfaction'] = 0.5
            response['confidence'] = 0.5
        else:
            response['frustration'] = 0.6
            response['confusion'] = 0.7

        # Context-specific emotions
        if context.temporal_pressure > 0.7:
            response['stress'] = min(context.temporal_pressure, 1.0)

        if context.environmental_distractions:
            distraction_level = sum(context.environmental_distractions.values()) / len(context.environmental_distractions)
            response['distraction'] = distraction_level

        return response

    def _determine_interpretation_state(
        self,
        interpretation: Interpretation,
        quality_metrics: Dict[str, float]
    ) -> InterpretationState:
        """Determine the interpretation state based on quality metrics."""
        overall_quality = quality_metrics.get('overall_quality', 0.5)
        fracture_risk = interpretation.fracture_indicators.get('fracture_risk', 0.0)
        semantic_drift = interpretation.semantic_drift

        # Collapse state (highest priority)
        if fracture_risk > 0.8 or semantic_drift > 0.9:
            return InterpretationState.COLLAPSED

        # Misaligned state
        if overall_quality < 0.4 or semantic_drift > 0.7:
            return InterpretationState.MISALIGNED

        # Expectation modified
        if fracture_risk > 0.5 or semantic_drift > 0.5:
            return InterpretationState.EXPECTATION_MODIFIED

        # Schema filtered
        if overall_quality < 0.7:
            return InterpretationState.SCHEMA_FILTERED

        # Biased
        if quality_metrics.get('bias_penalty', 0) > 0.3:
            return InterpretationState.BIASED

        # Initial (default for good interpretations)
        return InterpretationState.INITIAL

    async def _update_receiver_state(
        self,
        receiver: Receiver,
        interpretation: Interpretation,
        context: InterpretationContext
    ):
        """Update receiver state based on interpretation."""
        # Add to interpretation history
        history_entry = {
            'timestep': context.timestep,
            'interpretation_id': str(interpretation.id),
            'confidence': interpretation.confidence_score,
            'state': interpretation.state.value,
            'semantic_drift': interpretation.semantic_drift,
            'processing_time': interpretation.processing_time,
            'performance_metrics': context.performance_metrics.copy(),
            'timestamp': time.time()
        }

        receiver.interpretation_history.append(history_entry)

        # Update adaptation weights based on interpretation success
        success_score = interpretation.confidence_score
        state_penalty = {
            InterpretationState.COLLAPSED: 0.5,
            InterpretationState.MISALIGNED: 0.3,
            InterpretationState.EXPECTATION_MODIFIED: 0.2,
            InterpretationState.SCHEMA_FILTERED: 0.1,
            InterpretationState.BIASED: 0.1,
            InterpretationState.INITIAL: 0.0
        }.get(interpretation.state, 0.0)

        adjusted_success = max(0.0, success_score - state_penalty)

        # Reinforcement learning update
        learning_rate = 0.1
        for key in receiver.adaptation_weights:
            if 'interpretation' in key:
                current_weight = receiver.adaptation_weights[key]
                receiver.adaptation_weights[key] = current_weight * (1 - learning_rate) + adjusted_success * learning_rate

        # Limit history size
        max_history = 200
        if len(receiver.interpretation_history) > max_history:
            receiver.interpretation_history = receiver.interpretation_history[-max_history:]

    async def get_receiver_stats(self, receiver_id: str) -> Dict[str, Any]:
        """Get receiver performance statistics."""
        return await self.performance_monitor.get_receiver_stats(receiver_id)

    async def reset_receiver_state(self, receiver: Receiver):
        """Reset receiver to initial state."""
        receiver.interpretation_history.clear()
        receiver.adaptation_weights.clear()
        await self.performance_monitor.reset_receiver_stats(receiver.id)

class ReceiverPerformanceMonitor:
    """Monitor receiver performance and provide analytics."""

    def __init__(self):
        self.interpretation_history: Dict[str, List[Dict[str, Any]]] = {}
        self.performance_cache: Dict[str, Dict[str, Any]] = {}

    async def record_interpretation(
        self,
        receiver_id: str,
        interpretation: Interpretation,
        context: InterpretationContext,
        interpretation_time: float
    ):
        """Record interpretation performance data."""
        record = {
            'interpretation_id': str(interpretation.id),
            'timestep': context.timestep,
            'interpretation_time': interpretation_time,
            'confidence_score': interpretation.confidence_score,
            'state': interpretation.state.value,
            'semantic_drift': interpretation.semantic_drift,
            'misalignment_vector': interpretation.misalignment_vector.copy(),
            'fracture_indicators': interpretation.fracture_indicators.copy(),
            'cognitive_load': context.get_effective_capacity(),
            'trust_level': context.trust_level.value,
            'attention_level': context.attention_level,
            'processing_capacity': context.processing_capacity,
            'performance_metrics': context.performance_metrics.copy(),
            'timestamp': time.time()
        }

        if receiver_id not in self.interpretation_history:
            self.interpretation_history[receiver_id] = []

        self.interpretation_history[receiver_id].append(record)

        # Keep only recent history
        if len(self.interpretation_history[receiver_id]) > 1000:
            self.interpretation_history[receiver_id] = self.interpretation_history[receiver_id][-1000:]

        # Invalidate cache
        self.performance_cache.pop(receiver_id, None)

    async def get_receiver_stats(self, receiver_id: str) -> Dict[str, Any]:
        """Get comprehensive receiver statistics."""
        if receiver_id in self.performance_cache:
            return self.performance_cache[receiver_id]

        history = self.interpretation_history.get(receiver_id, [])
        if not history:
            return {'error': 'No interpretation history available'}

        stats = {
            'total_interpretations': len(history),
            'average_interpretation_time': sum(h['interpretation_time'] for h in history) / len(history),
            'average_confidence': sum(h['confidence_score'] for h in history) / len(history),
            'state_distribution': self._calculate_state_distribution(history, 'state'),
            'cognitive_load_distribution': self._calculate_cognitive_load_distribution(history),
            'performance_trends': self._calculate_performance_trends(history),
            'misalignment_trends': self._calculate_misalignment_trends(history),
            'fracture_indicators_trends': self._calculate_fracture_trends(history),
            'learning_progress': self._calculate_learning_progress(history),
            'success_rate': self._calculate_success_rate(history)
        }

        # Cache results
        self.performance_cache[receiver_id] = stats
        return stats

    def _calculate_state_distribution(self, history: List[Dict[str, Any]], field: str) -> Dict[str, int]:
        """Calculate distribution of interpretation states."""
        distribution = {}
        for record in history:
            value = record[field]
            distribution[value] = distribution.get(value, 0) + 1
        return distribution

    def _calculate_cognitive_load_distribution(self, history: List[Dict[str, Any]]) -> Dict[str, int]:
        """Calculate distribution of cognitive load levels."""
        distribution = {'low': 0, 'moderate': 0, 'high': 0, 'overloaded': 0}

        for record in history:
            load = record['cognitive_load']
            if load > 0.8:
                distribution['low'] += 1
            elif load > 0.6:
                distribution['moderate'] += 1
            elif load > 0.4:
                distribution['high'] += 1
            else:
                distribution['overloaded'] += 1

        return distribution

    def _calculate_performance_trends(self, history: List[Dict[str, Any]]) -> Dict[str, List[float]]:
        """Calculate performance trends over time."""
        if len(history) < 2:
            return {}

        # Sort by timestep
        sorted_history = sorted(history, key=lambda x: x['timestep'])

        # Calculate rolling averages
        window_size = min(10, len(sorted_history))
        trends = {
            'confidence_score': [],
            'interpretation_time': [],
            'cognitive_load': []
        }

        for i in range(window_size, len(sorted_history) + 1):
            window = sorted_history[i-window_size:i]

            avg_confidence = sum(h['confidence_score'] for h in window) / len(window)
            trends['confidence_score'].append(avg_confidence)

            avg_time = sum(h['interpretation_time'] for h in window) / len(window)
            trends['interpretation_time'].append(avg_time)

            avg_load = sum(h['cognitive_load'] for h in window) / len(window)
            trends['cognitive_load'].append(avg_load)

        return trends

    def _calculate_misalignment_trends(self, history: List[Dict[str, Any]]) -> Dict[str, List[float]]:
        """Calculate misalignment trends."""
        if len(history) < 2:
            return {}

        sorted_history = sorted(history, key=lambda x: x['timestep'])

        window_size = min(10, len(sorted_history))
        trends = {
            'semantic_misalignment': [],
            'overall_misalignment': [],
            'semantic_drift': []
        }

        for i in range(window_size, len(sorted_history) + 1):
            window = sorted_history[i-window_size:i]

            avg_semantic = sum(h['misalignment_vector'].get('semantic', 0) for h in window) / len(window)
            trends['semantic_misalignment'].append(avg_semantic)

            avg_overall = sum(h['misalignment_vector'].get('overall', 0) for h in window) / len(window)
            trends['overall_misalignment'].append(avg_overall)

            avg_drift = sum(h['semantic_drift'] for h in window) / len(window)
            trends['semantic_drift'].append(avg_drift)

        return trends

    def _calculate_fracture_trends(self, history: List[Dict[str, Any]]) -> Dict[str, List[float]]:
        """Calculate fracture indicator trends."""
        if len(history) < 2:
            return {}

        sorted_history = sorted(history, key=lambda x: x['timestep'])

        window_size = min(10, len(sorted_history))
        trends = {
            'fracture_risk': [],
            'confidence_instability': [],
            'semantic_drift': []
        }

        for i in range(window_size, len(sorted_history) + 1):
            window = sorted_history[i-window_size:i]

            avg_fracture = sum(h['fracture_indicators'].get('fracture_risk', 0) for h in window) / len(window)
            trends['fracture_risk'].append(avg_fracture)

            avg_instability = sum(h['fracture_indicators'].get('confidence_instability', 0) for h in window) / len(window)
            trends['confidence_instability'].append(avg_instability)

            avg_drift = sum(h['semantic_drift'] for h in window) / len(window)
            trends['semantic_drift'].append(avg_drift)

        return trends

    def _calculate_learning_progress(self, history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate learning progress indicators."""
        if len(history) < 10:
            return {'insufficient_data': True}

        # Split into early and late periods
        midpoint = len(history) // 2
        early_period = history[:midpoint]
        late_period = history[midpoint:]

        early_avg_confidence = sum(h['confidence_score'] for h in early_period) / len(early_period)
        late_avg_confidence = sum(h['confidence_score'] for h in late_period) / len(late_period)

        early_avg_time = sum(h['interpretation_time'] for h in early_period) / len(early_period)
        late_avg_time = sum(h['interpretation_time'] for h in late_period) / len(late_period)

        confidence_improvement = late_avg_confidence - early_avg_confidence
        time_improvement = early_avg_time - late_avg_time  # Lower time is better

        return {
            'early_performance': early_avg_confidence,
            'late_performance': late_avg_confidence,
            'confidence_improvement': confidence_improvement,
            'time_improvement': time_improvement,
            'learning_efficiency': (confidence_improvement + time_improvement) / 2,
            'consistency_improvement': self._calculate_consistency_improvement(history)
        }

    def _calculate_success_rate(self, history: List[Dict[str, Any]]) -> float:
        """Calculate interpretation success rate."""
        if not history:
            return 0.0

        # Define success criteria
        successful_interpretations = sum(1 for h in history if
                                       h['confidence_score'] > 0.6 and
                                       h['state'] in ['initial', 'biased'] and
                                       h['interpretation_time'] < 2.0)

        return successful_interpretations / len(history)

    def _calculate_consistency_improvement(self, history: List[Dict[str, Any]]) -> float:
        """Calculate improvement in interpretation consistency."""
        if len(history) < 5:
            return 0.0

        # Calculate variance in confidence scores
        confidences = [h['confidence_score'] for h in history]
        overall_variance = sum((c - sum(confidences)/len(confidences))**2 for c in confidences) / len(confidences)

        # Calculate variance in first half vs second half
        midpoint = len(confidences) // 2
        first_half = confidences[:midpoint]
        second_half = confidences[midpoint:]

        first_variance = sum((c - sum(first_half)/len(first_half))**2 for c in first_half) / len(first_half) if first_half else 0
        second_variance = sum((c - sum(second_half)/len(second_half))**2 for c in second_half) / len(second_half) if second_half else 0

        # Consistency improvement (lower variance is better)
        if first_variance > 0:
            improvement = (first_variance - second_variance) / first_variance
            return max(-1.0, min(1.0, improvement))  # Clamp to [-1, 1]

        return 0.0

    async def reset_receiver_stats(self, receiver_id: str):
        """Reset statistics for a receiver."""
        self.interpretation_history.pop(receiver_id, None)
        self.performance_cache.pop(receiver_id, None)

# Global receiver engine instance
receiver_engine = ReceiverEngine()

# Convenience functions for external use
async def interpret_signal(
    receiver: Receiver,
    signal: Signal,
    scenario_id: str,
    timestep: int,
    cognitive_load: CognitiveLoad = None,
    trust_level: TrustLevel = None,
    attention_level: float = 1.0,
    processing_capacity: float = 1.0,
    environmental_distractions: Dict[str, float] = None,
    social_context: Dict[str, Any] = None,
    temporal_pressure: float = 0.0
) -> Interpretation:
    """Convenience function to interpret a signal."""
    return await receiver_engine.interpret_signal(
        receiver, signal, scenario_id, timestep, cognitive_load,
        trust_level, attention_level, processing_capacity,
        environmental_distractions, social_context, temporal_pressure
    )
