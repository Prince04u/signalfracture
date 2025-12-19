"""
SIGNALFRACTURE Emitter Engine
Complex emitter behavior simulation with cognitive modeling and signal generation.
Implements psychological profiles, emission strategies, and adaptive behavior.
"""

import asyncio
import logging
import random
import math
import time
from typing import Dict, List, Optional, Any, Tuple, Set, Callable
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod

from ..models import Emitter, Signal, SignalType
from ..db import db_manager, cache_manager
from ..config import settings

logger = logging.getLogger(__name__)

class EmissionStrategy(Enum):
    """Emitter emission strategies."""
    DIRECT = "direct"
    GRADUAL = "gradual"
    BURST = "burst"
    ADAPTIVE = "adaptive"
    PROBABILISTIC = "probabilistic"
    CONTEXT_AWARE = "context_aware"

class CognitiveState(Enum):
    """Emitter cognitive states."""
    FOCUSED = "focused"
    DISTRACTED = "distracted"
    CREATIVE = "creative"
    ANALYTICAL = "analytical"
    EMOTIONAL = "emotional"
    RATIONAL = "rational"

class CommunicationIntent(Enum):
    """Communication intent types."""
    INFORM = "inform"
    PERSUADE = "persuade"
    CLARIFY = "clarify"
    QUESTION = "question"
    EXPRESS_EMOTION = "express_emotion"
    BUILD_RELATIONSHIP = "build_relationship"

@dataclass
class EmissionContext:
    """Context for signal emission."""
    emitter_id: str
    scenario_id: str
    timestep: int
    cognitive_state: CognitiveState = CognitiveState.FOCUSED
    communication_intent: CommunicationIntent = CommunicationIntent.INFORM
    audience_profile: Dict[str, Any] = field(default_factory=dict)
    environmental_factors: Dict[str, Any] = field(default_factory=dict)
    historical_context: List[Dict[str, Any]] = field(default_factory=list)
    performance_metrics: Dict[str, float] = field(default_factory=dict)

    def update_performance(self, metric: str, value: float):
        """Update performance metrics."""
        self.performance_metrics[metric] = value

class IntentProcessor:
    """Processes and refines communication intent."""

    def __init__(self):
        self.intent_templates = {
            CommunicationIntent.INFORM: {
                'clarity_weight': 0.8,
                'brevity_weight': 0.6,
                'accuracy_weight': 0.9,
                'emotional_weight': 0.3
            },
            CommunicationIntent.PERSUADE: {
                'clarity_weight': 0.7,
                'brevity_weight': 0.4,
                'accuracy_weight': 0.8,
                'emotional_weight': 0.8,
                'rhetorical_weight': 0.9
            },
            CommunicationIntent.CLARIFY: {
                'clarity_weight': 0.9,
                'brevity_weight': 0.8,
                'accuracy_weight': 0.9,
                'emotional_weight': 0.2,
                'precision_weight': 0.9
            },
            CommunicationIntent.QUESTION: {
                'clarity_weight': 0.8,
                'brevity_weight': 0.7,
                'accuracy_weight': 0.6,
                'emotional_weight': 0.4,
                'curiosity_weight': 0.8
            },
            CommunicationIntent.EXPRESS_EMOTION: {
                'clarity_weight': 0.5,
                'brevity_weight': 0.3,
                'accuracy_weight': 0.7,
                'emotional_weight': 0.9,
                'intensity_weight': 0.8
            },
            CommunicationIntent.BUILD_RELATIONSHIP: {
                'clarity_weight': 0.6,
                'brevity_weight': 0.5,
                'accuracy_weight': 0.7,
                'emotional_weight': 0.7,
                'warmth_weight': 0.9
            }
        }

    async def process_intent(
        self,
        raw_intent: Dict[str, Any],
        emitter_profile: Dict[str, Any],
        context: EmissionContext
    ) -> Dict[str, Any]:
        """Process and refine communication intent."""
        intent_type = context.communication_intent
        template = self.intent_templates.get(intent_type, {})

        # Apply emitter personality modifications
        personality_modifier = emitter_profile.get('personality_modifier', {})
        modified_template = self._apply_personality_modifier(template, personality_modifier)

        # Refine intent based on cognitive state
        cognitive_modifier = self._get_cognitive_modifier(context.cognitive_state)
        refined_intent = self._apply_cognitive_modifier(modified_template, cognitive_modifier)

        # Incorporate historical context
        historical_influence = self._calculate_historical_influence(context.historical_context)
        final_intent = self._incorporate_historical_context(refined_intent, historical_influence)

        # Validate intent coherence
        coherence_score = self._calculate_intent_coherence(final_intent)
        final_intent['coherence_score'] = coherence_score

        context.update_performance('intent_processing_time', time.time())
        return final_intent

    def _apply_personality_modifier(
        self,
        template: Dict[str, float],
        personality_modifier: Dict[str, float]
    ) -> Dict[str, float]:
        """Apply personality-based modifications to intent template."""
        modified = template.copy()

        for key, base_weight in modified.items():
            modifier_key = f"{key}_modifier"
            if modifier_key in personality_modifier:
                modifier = personality_modifier[modifier_key]
                modified[key] = max(0.0, min(1.0, base_weight * (1 + modifier)))

        return modified

    def _get_cognitive_modifier(self, cognitive_state: CognitiveState) -> Dict[str, float]:
        """Get cognitive state modifiers."""
        modifiers = {
            CognitiveState.FOCUSED: {
                'clarity_modifier': 0.2,
                'accuracy_modifier': 0.1,
                'brevity_modifier': 0.1
            },
            CognitiveState.DISTRACTED: {
                'clarity_modifier': -0.3,
                'accuracy_modifier': -0.2,
                'brevity_modifier': -0.4
            },
            CognitiveState.CREATIVE: {
                'emotional_modifier': 0.3,
                'rhetorical_modifier': 0.2,
                'brevity_modifier': -0.2
            },
            CognitiveState.ANALYTICAL: {
                'accuracy_modifier': 0.3,
                'clarity_modifier': 0.2,
                'precision_modifier': 0.4
            },
            CognitiveState.EMOTIONAL: {
                'emotional_modifier': 0.4,
                'intensity_modifier': 0.3,
                'clarity_modifier': -0.1
            },
            CognitiveState.RATIONAL: {
                'accuracy_modifier': 0.2,
                'brevity_modifier': 0.2,
                'emotional_modifier': -0.3
            }
        }

        return modifiers.get(cognitive_state, {})

    def _apply_cognitive_modifier(
        self,
        template: Dict[str, float],
        cognitive_modifier: Dict[str, float]
    ) -> Dict[str, float]:
        """Apply cognitive modifiers to intent template."""
        modified = template.copy()

        for modifier_key, modifier_value in cognitive_modifier.items():
            # Remove '_modifier' suffix to get base key
            base_key = modifier_key.replace('_modifier', '')
            if base_key in modified:
                modified[base_key] = max(0.0, min(1.0, modified[base_key] * (1 + modifier_value)))

        return modified

    def _calculate_historical_influence(self, historical_context: List[Dict[str, Any]]) -> Dict[str, float]:
        """Calculate influence from historical communication patterns."""
        if not historical_context:
            return {}

        influence = {}
        recent_history = historical_context[-10:]  # Last 10 communications

        # Analyze success patterns
        successful_communications = [h for h in recent_history if h.get('success', False)]

        if successful_communications:
            # Extract patterns from successful communications
            avg_clarity = sum(c.get('clarity_score', 0.5) for c in successful_communications) / len(successful_communications)
            avg_emotional = sum(c.get('emotional_score', 0.5) for c in successful_communications) / len(successful_communications)

            influence['clarity_trend'] = avg_clarity
            influence['emotional_trend'] = avg_emotional

        # Calculate adaptation pressure
        failure_rate = 1 - (len(successful_communications) / len(recent_history))
        influence['adaptation_pressure'] = failure_rate

        return influence

    def _incorporate_historical_context(
        self,
        intent: Dict[str, float],
        historical_influence: Dict[str, float]
    ) -> Dict[str, float]:
        """Incorporate historical context into intent."""
        modified_intent = intent.copy()

        # Apply trend adjustments
        if 'clarity_trend' in historical_influence:
            clarity_trend = historical_influence['clarity_trend']
            if 'clarity_weight' in modified_intent:
                # Adjust toward successful patterns
                current_clarity = modified_intent['clarity_weight']
                trend_influence = (clarity_trend - current_clarity) * 0.3
                modified_intent['clarity_weight'] += trend_influence

        # Apply adaptation pressure
        adaptation_pressure = historical_influence.get('adaptation_pressure', 0.0)
        if adaptation_pressure > 0.3:  # High failure rate
            # Increase clarity and reduce complexity when adaptation pressure is high
            modified_intent['clarity_weight'] = min(1.0, modified_intent.get('clarity_weight', 0.5) + 0.2)
            modified_intent['brevity_weight'] = min(1.0, modified_intent.get('brevity_weight', 0.5) + 0.1)

        return modified_intent

    def _calculate_intent_coherence(self, intent: Dict[str, float]) -> float:
        """Calculate coherence score for intent."""
        weights = list(intent.values())

        if not weights:
            return 0.0

        # Coherence is higher when weights are balanced and not extreme
        mean_weight = sum(weights) / len(weights)
        variance = sum((w - mean_weight) ** 2 for w in weights) / len(weights)
        std_dev = math.sqrt(variance)

        # Lower standard deviation indicates more coherent intent
        coherence = 1.0 - min(std_dev, 0.5) * 2

        # Penalize extreme values (very high or very low weights)
        extreme_penalty = sum(1 for w in weights if w < 0.1 or w > 0.9) * 0.1
        coherence -= extreme_penalty

        return max(0.0, coherence)

class ContentGenerator:
    """Generates signal content based on intent and context."""

    def __init__(self):
        self.content_templates = {
            'inform': {
                'structure': ['introduction', 'main_content', 'conclusion'],
                'complexity_range': (0.3, 0.7),
                'emotional_range': (0.2, 0.5)
            },
            'persuade': {
                'structure': ['attention_grabber', 'argument', 'evidence', 'call_to_action'],
                'complexity_range': (0.5, 0.8),
                'emotional_range': (0.4, 0.8)
            },
            'clarify': {
                'structure': ['problem_statement', 'explanation', 'examples', 'summary'],
                'complexity_range': (0.4, 0.6),
                'emotional_range': (0.1, 0.3)
            },
            'question': {
                'structure': ['context', 'question', 'rationale'],
                'complexity_range': (0.2, 0.5),
                'emotional_range': (0.3, 0.6)
            },
            'express_emotion': {
                'structure': ['emotional_expression', 'context', 'impact'],
                'complexity_range': (0.3, 0.6),
                'emotional_range': (0.7, 1.0)
            },
            'build_relationship': {
                'structure': ['greeting', 'shared_context', 'personal_touch', 'closing'],
                'complexity_range': (0.2, 0.5),
                'emotional_range': (0.5, 0.8)
            }
        }

    async def generate_content(
        self,
        intent: Dict[str, Any],
        emitter_profile: Dict[str, Any],
        context: EmissionContext
    ) -> Dict[str, Any]:
        """Generate signal content based on intent."""
        intent_type = context.communication_intent.value
        template = self.content_templates.get(intent_type, self.content_templates['inform'])

        # Generate base content structure
        content_structure = await self._generate_structure(template, intent, context)

        # Apply emitter personality
        personalized_content = await self._personalize_content(content_structure, emitter_profile, context)

        # Add contextual elements
        contextualized_content = await self._add_contextual_elements(personalized_content, context)

        # Apply cognitive state influence
        cognitive_influenced_content = await self._apply_cognitive_influence(
            contextualized_content, context.cognitive_state
        )

        # Calculate content quality metrics
        quality_metrics = self._calculate_content_quality(contextualized_content, intent)

        final_content = {
            'content': contextualized_content,
            'quality_metrics': quality_metrics,
            'generation_metadata': {
                'intent_type': intent_type,
                'template_used': template,
                'cognitive_state': context.cognitive_state.value,
                'personalization_applied': True,
                'contextualization_applied': True
            }
        }

        return final_content

    async def _generate_structure(
        self,
        template: Dict[str, Any],
        intent: Dict[str, Any],
        context: EmissionContext
    ) -> Dict[str, Any]:
        """Generate basic content structure."""
        structure = template['structure']
        complexity_range = template['complexity_range']
        emotional_range = template['emotional_range']

        content = {}

        for section in structure:
            # Generate section content based on intent weights
            section_content = await self._generate_section_content(
                section, intent, complexity_range, emotional_range
            )
            content[section] = section_content

        return content

    async def _generate_section_content(
        self,
        section_type: str,
        intent: Dict[str, Any],
        complexity_range: Tuple[float, float],
        emotional_range: Tuple[float, float]
    ) -> Dict[str, Any]:
        """Generate content for a specific section."""
        # Calculate section parameters based on intent
        clarity_weight = intent.get('clarity_weight', 0.5)
        emotional_weight = intent.get('emotional_weight', 0.5)
        brevity_weight = intent.get('brevity_weight', 0.5)

        # Generate complexity within range
        complexity = complexity_range[0] + (complexity_range[1] - complexity_range[0]) * clarity_weight

        # Generate emotional intensity within range
        emotional_intensity = emotional_range[0] + (emotional_range[1] - emotional_range[0]) * emotional_weight

        # Generate content length based on brevity
        base_length = 100
        content_length = int(base_length * (2 - brevity_weight))  # Higher brevity = shorter content

        section_content = {
            'type': section_type,
            'complexity': complexity,
            'emotional_intensity': emotional_intensity,
            'content_length': content_length,
            'text': await self._generate_section_text(section_type, complexity, emotional_intensity, content_length),
            'metadata': {
                'clarity_influence': clarity_weight,
                'emotional_influence': emotional_weight,
                'brevity_influence': brevity_weight
            }
        }

        return section_content

    async def _generate_section_text(
        self,
        section_type: str,
        complexity: float,
        emotional_intensity: float,
        length: int
    ) -> str:
        """Generate actual text content for a section."""
        # This is a simplified text generation - in practice, would use NLP models
        base_templates = {
            'introduction': [
                "I would like to begin by stating that",
                "Let me start by explaining that",
                "To begin with, I should mention that"
            ],
            'main_content': [
                "The core idea is that",
                "The main point to understand is",
                "The key concept here is"
            ],
            'conclusion': [
                "In summary,",
                "To conclude,",
                "In conclusion,"
            ],
            'attention_grabber': [
                "Imagine this scenario:",
                "Consider the following:",
                "Here's something important:"
            ],
            'argument': [
                "The reason for this is",
                "This happens because",
                "The explanation is"
            ],
            'evidence': [
                "Supporting this are the facts that",
                "Evidence shows that",
                "Research indicates that"
            ],
            'call_to_action': [
                "Therefore, I recommend that",
                "So, the next step is to",
                "Consequently, you should"
            ]
        }

        templates = base_templates.get(section_type, ["Content: "])

        # Select template based on complexity
        if complexity > 0.6:
            # Use more complex template
            template = templates[0] if templates else "Complex content: "
        else:
            # Use simpler template
            template = templates[-1] if len(templates) > 1 else (templates[0] if templates else "Content: ")

        # Add emotional markers based on intensity
        emotional_markers = []
        if emotional_intensity > 0.7:
            emotional_markers = ["!", "truly", "really", "absolutely"]
        elif emotional_intensity > 0.4:
            emotional_markers = ["importantly", "significantly", "notably"]
        else:
            emotional_markers = ["generally", "typically", "usually"]

        # Generate text of appropriate length
        words = template.split()
        while len(' '.join(words)) < length:
            if random.random() < 0.3:  # 30% chance to add emotional marker
                words.append(random.choice(emotional_markers))
            else:
                words.append(f"additional_content_{len(words)}")

        return ' '.join(words[:length//10])  # Rough word count limit

    async def _personalize_content(
        self,
        content: Dict[str, Any],
        emitter_profile: Dict[str, Any],
        context: EmissionContext
    ) -> Dict[str, Any]:
        """Apply emitter personality to content."""
        personalized = content.copy()

        # Apply communication style modifications
        style_modifiers = emitter_profile.get('communication_style', {})

        formality_level = style_modifiers.get('formality', 0.5)
        verbosity_level = style_modifiers.get('verbosity', 0.5)
        directness_level = style_modifiers.get('directness', 0.5)

        for section_key, section_content in personalized.items():
            if isinstance(section_content, dict) and 'text' in section_content:
                # Modify text based on personality
                modified_text = await self._apply_style_modifications(
                    section_content['text'],
                    formality_level,
                    verbosity_level,
                    directness_level
                )
                section_content['text'] = modified_text
                section_content['personalization_applied'] = {
                    'formality': formality_level,
                    'verbosity': verbosity_level,
                    'directness': directness_level
                }

        return personalized

    async def _apply_style_modifications(
        self,
        text: str,
        formality: float,
        verbosity: float,
        directness: float
    ) -> str:
        """Apply style modifications to text."""
        modified = text

        # Formality modifications
        if formality > 0.7:
            formal_replacements = {
                "I think": "I believe",
                "kinda": "somewhat",
                "really": "quite",
                "stuff": "matters"
            }
            for informal, formal in formal_replacements.items():
                modified = modified.replace(informal, formal)

        # Verbosity modifications
        if verbosity > 0.7:
            # Add elaborating phrases
            elaboration_phrases = ["in other words,", "to put it differently,", "that is to say,"]
            if random.random() < 0.3:
                modified = f"{random.choice(elaboration_phrases)} {modified}"

        # Directness modifications
        if directness < 0.3:
            # Add hedging language
            hedging_phrases = ["I believe that", "It seems that", "Perhaps", "Maybe"]
            if not modified.startswith(tuple(hedging_phrases)):
                modified = f"{random.choice(hedging_phrases)} {modified}"

        return modified

    async def _add_contextual_elements(
        self,
        content: Dict[str, Any],
        context: EmissionContext
    ) -> Dict[str, Any]:
        """Add contextual elements to content."""
        contextualized = content.copy()

        # Add audience awareness
        audience_profile = context.audience_profile
        if audience_profile:
            expertise_level = audience_profile.get('expertise_level', 0.5)

            # Adjust complexity based on audience expertise
            for section_key, section_content in contextualized.items():
                if isinstance(section_content, dict):
                    current_complexity = section_content.get('complexity', 0.5)
                    # Adjust complexity toward audience level
                    adjusted_complexity = current_complexity * 0.7 + expertise_level * 0.3
                    section_content['complexity'] = adjusted_complexity
                    section_content['audience_adjustment'] = expertise_level

        # Add environmental context
        environmental_factors = context.environmental_factors
        if environmental_factors:
            urgency_level = environmental_factors.get('urgency', 0.0)
            if urgency_level > 0.5:
                # Add urgency markers
                contextualized['urgency_markers'] = ['important', 'time-sensitive', 'immediate']

        return contextualized

    async def _apply_cognitive_influence(
        self,
        content: Dict[str, Any],
        cognitive_state: CognitiveState
    ) -> Dict[str, Any]:
        """Apply cognitive state influence to content."""
        influenced = content.copy()

        cognitive_modifiers = {
            CognitiveState.CREATIVE: {
                'add_metaphors': True,
                'increase_complexity': 0.1,
                'add_unconventional_elements': True
            },
            CognitiveState.ANALYTICAL: {
                'add_structure': True,
                'increase_precision': 0.2,
                'add_logical_connectors': True
            },
            CognitiveState.EMOTIONAL: {
                'amplify_emotion': 0.3,
                'add_personal_elements': True,
                'reduce_objectivity': 0.2
            },
            CognitiveState.DISTRACTED: {
                'reduce_focus': 0.3,
                'add_tangents': True,
                'decrease_coherence': 0.2
            }
        }

        modifier = cognitive_modifiers.get(cognitive_state, {})

        for section_key, section_content in influenced.items():
            if isinstance(section_content, dict):
                # Apply cognitive modifiers
                if modifier.get('add_metaphors', False):
                    section_content['metaphors_added'] = True

                if modifier.get('add_structure', False):
                    section_content['structure_enhanced'] = True

                if 'complexity' in section_content:
                    complexity_boost = modifier.get('increase_complexity', 0.0)
                    section_content['complexity'] += complexity_boost

                if 'emotional_intensity' in section_content:
                    emotion_boost = modifier.get('amplify_emotion', 0.0)
                    section_content['emotional_intensity'] += emotion_boost

        influenced['cognitive_influence'] = cognitive_state.value
        return influenced

    def _calculate_content_quality(
        self,
        content: Dict[str, Any],
        intent: Dict[str, Any]
    ) -> Dict[str, float]:
        """Calculate quality metrics for generated content."""
        quality_metrics = {}

        # Coherence score
        coherence_score = self._calculate_coherence(content)
        quality_metrics['coherence'] = coherence_score

        # Relevance score (alignment with intent)
        relevance_score = self._calculate_relevance(content, intent)
        quality_metrics['relevance'] = relevance_score

        # Clarity score
        clarity_score = self._calculate_clarity(content)
        quality_metrics['clarity'] = clarity_score

        # Engagement score
        engagement_score = self._calculate_engagement(content)
        quality_metrics['engagement'] = engagement_score

        # Overall quality (weighted average)
        quality_metrics['overall_quality'] = (
            coherence_score * 0.3 +
            relevance_score * 0.3 +
            clarity_score * 0.2 +
            engagement_score * 0.2
        )

        return quality_metrics

    def _calculate_coherence(self, content: Dict[str, Any]) -> float:
        """Calculate content coherence."""
        # Simple coherence based on structure consistency
        sections = [k for k in content.keys() if isinstance(content[k], dict)]
        if len(sections) < 2:
            return 0.5

        # Check if sections flow logically
        coherence_indicators = 0
        total_checks = 0

        for i in range(len(sections) - 1):
            current_section = sections[i]
            next_section = sections[i + 1]

            # Check if there's logical flow (simplified)
            total_checks += 1
            if self._sections_flow_logically(current_section, next_section):
                coherence_indicators += 1

        return coherence_indicators / max(total_checks, 1)

    def _calculate_relevance(self, content: Dict[str, Any], intent: Dict[str, Any]) -> float:
        """Calculate content relevance to intent."""
        intent_weights = {k.replace('_weight', ''): v for k, v in intent.items() if k.endswith('_weight')}

        relevance_scores = []

        for section_key, section_content in content.items():
            if isinstance(section_content, dict):
                section_relevance = 0.0
                checks = 0

                # Check complexity alignment
                if 'complexity' in section_content and 'clarity' in intent_weights:
                    expected_complexity = 1 - intent_weights['clarity']  # Inverse relationship
                    actual_complexity = section_content['complexity']
                    complexity_match = 1 - abs(expected_complexity - actual_complexity)
                    section_relevance += complexity_match
                    checks += 1

                # Check emotional alignment
                if 'emotional_intensity' in section_content and 'emotional' in intent_weights:
                    expected_emotion = intent_weights['emotional']
                    actual_emotion = section_content['emotional_intensity']
                    emotion_match = 1 - abs(expected_emotion - actual_emotion)
                    section_relevance += emotion_match
                    checks += 1

                if checks > 0:
                    relevance_scores.append(section_relevance / checks)

        return sum(relevance_scores) / max(len(relevance_scores), 1) if relevance_scores else 0.5

    def _calculate_clarity(self, content: Dict[str, Any]) -> float:
        """Calculate content clarity."""
        clarity_scores = []

        for section_key, section_content in content.items():
            if isinstance(section_content, dict):
                section_clarity = 0.5  # Base clarity

                # Higher complexity reduces clarity
                if 'complexity' in section_content:
                    complexity_penalty = section_content['complexity'] * 0.3
                    section_clarity -= complexity_penalty

                # Clear structure improves clarity
                if section_content.get('structure_enhanced', False):
                    section_clarity += 0.2

                # Personalization can affect clarity
                personalization = section_content.get('personalization_applied', {})
                directness = personalization.get('directness', 0.5)
                section_clarity += (directness - 0.5) * 0.4  # Directness improves clarity

                clarity_scores.append(max(0.0, min(1.0, section_clarity)))

        return sum(clarity_scores) / max(len(clarity_scores), 1) if clarity_scores else 0.5

    def _calculate_engagement(self, content: Dict[str, Any]) -> float:
        """Calculate content engagement potential."""
        engagement_score = 0.0

        # Check for emotional elements
        emotional_sections = sum(1 for s in content.values()
                               if isinstance(s, dict) and s.get('emotional_intensity', 0) > 0.5)
        engagement_score += min(emotional_sections / len(content), 1.0) * 0.4

        # Check for personalization
        personalized_sections = sum(1 for s in content.values()
                                  if isinstance(s, dict) and s.get('personalization_applied'))
        engagement_score += min(personalized_sections / len(content), 1.0) * 0.3

        # Check for cognitive engagement elements
        cognitive_elements = sum(1 for s in content.values()
                               if isinstance(s, dict) and (
                                   s.get('metaphors_added', False) or
                                   s.get('structure_enhanced', False)
                               ))
        engagement_score += min(cognitive_elements / len(content), 1.0) * 0.3

        return engagement_score

    def _sections_flow_logically(self, section1: str, section2: str) -> bool:
        """Check if two sections flow logically."""
        logical_flows = {
            'introduction': ['main_content', 'argument', 'context'],
            'main_content': ['conclusion', 'examples', 'evidence'],
            'argument': ['evidence', 'call_to_action'],
            'evidence': ['call_to_action', 'conclusion'],
            'attention_grabber': ['argument', 'main_content'],
            'context': ['question', 'main_content']
        }

        return section2 in logical_flows.get(section1, [])

class SignalAssembler:
    """Assembles final signal from processed components."""

    def __init__(self):
        self.assembly_strategies = {
            EmissionStrategy.DIRECT: self._direct_assembly,
            EmissionStrategy.GRADUAL: self._gradual_assembly,
            EmissionStrategy.BURST: self._burst_assembly,
            EmissionStrategy.ADAPTIVE: self._adaptive_assembly,
            EmissionStrategy.PROBABILISTIC: self._probabilistic_assembly,
            EmissionStrategy.CONTEXT_AWARE: self._context_aware_assembly
        }

    async def assemble_signal(
        self,
        intent: Dict[str, Any],
        content: Dict[str, Any],
        emitter: Emitter,
        context: EmissionContext,
        strategy: EmissionStrategy = EmissionStrategy.DIRECT
    ) -> Signal:
        """Assemble final signal."""
        assembly_method = self.assembly_strategies.get(strategy, self._direct_assembly)

        signal = await assembly_method(intent, content, emitter, context)

        # Apply final quality checks and adjustments
        await self._apply_final_adjustments(signal, context)

        # Record assembly metadata
        signal.assembly_metadata = {
            'strategy': strategy.value,
            'assembly_time': time.time(),
            'quality_checks_passed': True,
            'final_adjustments_applied': True
        }

        context.update_performance('signal_assembly_time', time.time())
        return signal

    async def _direct_assembly(
        self,
        intent: Dict[str, Any],
        content: Dict[str, Any],
        emitter: Emitter,
        context: EmissionContext
    ) -> Signal:
        """Direct signal assembly - straightforward combination."""
        signal = Signal(
            name=f"signal_{emitter.name}_{context.timestep}",
            signal_type=SignalType.DIRECT,
            content=content['content'],
            intent=intent,
            emitter_id=emitter.id
        )

        # Set basic distortion parameters
        signal.ambiguity_level = random.uniform(0.0, 0.2)
        signal.compression_ratio = 1.0
        signal.emotional_load = content['quality_metrics'].get('engagement', 0.5)

        return signal

    async def _gradual_assembly(
        self,
        intent: Dict[str, Any],
        content: Dict[str, Any],
        emitter: Emitter,
        context: EmissionContext
    ) -> Signal:
        """Gradual signal assembly - build up complexity over time."""
        # Start with simple structure
        base_content = content['content'].copy()

        # Add layers gradually based on emitter confidence
        layers_to_add = int(emitter.confidence_level * 3)

        for layer in range(layers_to_add):
            layer_content = await self._generate_layer_content(layer, intent, emitter)
            base_content[f'layer_{layer}'] = layer_content

        signal = Signal(
            name=f"gradual_signal_{emitter.name}_{context.timestep}",
            signal_type=SignalType.AMBIGUOUS,
            content=base_content,
            intent=intent,
            emitter_id=emitter.id
        )

        signal.ambiguity_level = 0.1 + (layers_to_add * 0.1)
        signal.compression_ratio = 0.9 - (layers_to_add * 0.05)
        signal.emotional_load = content['quality_metrics'].get('engagement', 0.5)

        return signal

    async def _burst_assembly(
        self,
        intent: Dict[str, Any],
        content: Dict[str, Any],
        emitter: Emitter,
        context: EmissionContext
    ) -> Signal:
        """Burst signal assembly - high intensity, compressed information."""
        compressed_content = await self._compress_content(content['content'], compression_factor=0.7)

        signal = Signal(
            name=f"burst_signal_{emitter.name}_{context.timestep}",
            signal_type=SignalType.COMPRESSED,
            content=compressed_content,
            intent=intent,
            emitter_id=emitter.id
        )

        signal.ambiguity_level = 0.3
        signal.compression_ratio = 0.7
        signal.emotional_load = 0.8  # High intensity

        return signal

    async def _adaptive_assembly(
        self,
        intent: Dict[str, Any],
        content: Dict[str, Any],
        emitter: Emitter,
        context: EmissionContext
    ) -> Signal:
        """Adaptive signal assembly - adjust based on historical performance."""
        base_content = content['content'].copy()

        # Analyze historical performance
        historical_performance = await self._analyze_historical_performance(emitter, context)

        # Adapt content based on performance
        if historical_performance.get('clarity_improvement_needed', False):
            base_content = await self._enhance_clarity(base_content)

        if historical_performance.get('engagement_improvement_needed', False):
            base_content = await self._enhance_engagement(base_content)

        signal_type = SignalType.AMBIGUOUS if historical_performance.get('needs_adaptation', False) else SignalType.DIRECT

        signal = Signal(
            name=f"adaptive_signal_{emitter.name}_{context.timestep}",
            signal_type=signal_type,
            content=base_content,
            intent=intent,
            emitter_id=emitter.id
        )

        signal.ambiguity_level = 0.2 if signal_type == SignalType.AMBIGUOUS else 0.1
        signal.compression_ratio = 0.95
        signal.emotional_load = content['quality_metrics'].get('engagement', 0.5)

        return signal

    async def _probabilistic_assembly(
        self,
        intent: Dict[str, Any],
        content: Dict[str, Any],
        emitter: Emitter,
        context: EmissionContext
    ) -> Signal:
        """Probabilistic signal assembly - random variations."""
        base_content = content['content'].copy()

        # Apply random modifications based on probabilities
        if random.random() < 0.3:  # 30% chance
            base_content = await self._add_random_elements(base_content)

        if random.random() < 0.2:  # 20% chance
            base_content = await self._remove_random_elements(base_content)

        signal_type = random.choice([SignalType.DIRECT, SignalType.AMBIGUOUS, SignalType.COMPRESSED])

        signal = Signal(
            name=f"probabilistic_signal_{emitter.name}_{context.timestep}",
            signal_type=signal_type,
            content=base_content,
            intent=intent,
            emitter_id=emitter.id
        )

        signal.ambiguity_level = random.uniform(0.0, 0.5)
        signal.compression_ratio = random.uniform(0.7, 1.0)
        signal.emotional_load = random.uniform(0.2, 0.8)

        return signal

    async def _context_aware_assembly(
        self,
        intent: Dict[str, Any],
        content: Dict[str, Any],
        emitter: Emitter,
        context: EmissionContext
    ) -> Signal:
        """Context-aware signal assembly - adjust based on environmental factors."""
        base_content = content['content'].copy()

        # Apply environmental adjustments
        environmental_factors = context.environmental_factors

        if environmental_factors.get('noise_level', 0.0) > 0.5:
            # High noise environment - make signal clearer
            base_content = await self._enhance_clarity(base_content)
            signal_type = SignalType.DIRECT
            ambiguity_level = 0.1
        else:
            signal_type = SignalType.AMBIGUOUS
            ambiguity_level = 0.3

        if environmental_factors.get('time_pressure', 0.0) > 0.7:
            # High time pressure - compress signal
            base_content = await self._compress_content(base_content, compression_factor=0.8)
            compression_ratio = 0.8
        else:
            compression_ratio = 0.95

        signal = Signal(
            name=f"context_aware_signal_{emitter.name}_{context.timestep}",
            signal_type=signal_type,
            content=base_content,
            intent=intent,
            emitter_id=emitter.id
        )

        signal.ambiguity_level = ambiguity_level
        signal.compression_ratio = compression_ratio
        signal.emotional_load = content['quality_metrics'].get('engagement', 0.5)

        return signal

    async def _generate_layer_content(self, layer: int, intent: Dict[str, Any], emitter: Emitter) -> Dict[str, Any]:
        """Generate content for a specific layer."""
        return {
            'layer_number': layer,
            'complexity': min(0.3 + layer * 0.1, 1.0),
            'content': f"Layer {layer} content based on {intent.get('coherence_score', 0.5):.2f} coherence",
            'emitter_influence': emitter.intent_clarity
        }

    async def _compress_content(self, content: Dict[str, Any], compression_factor: float) -> Dict[str, Any]:
        """Compress content dictionary."""
        compressed = {}

        # Simple compression: keep only essential elements
        for key, value in content.items():
            if isinstance(value, dict):
                # Compress nested dictionaries
                if len(value) > 2:
                    # Keep only the most important keys
                    important_keys = ['text', 'type', 'complexity']  # Prioritized keys
                    compressed_value = {k: value[k] for k in important_keys if k in value}
                    if len(compressed_value) < len(value):
                        compressed_value['compression_applied'] = True
                    compressed[key] = compressed_value
                else:
                    compressed[key] = value
            else:
                compressed[key] = value

        return compressed

    async def _analyze_historical_performance(self, emitter: Emitter, context: EmissionContext) -> Dict[str, Any]:
        """Analyze historical performance for adaptation."""
        # Simplified analysis based on emitter's adaptation history
        recent_adaptations = emitter.adaptation_history[-5:] if emitter.adaptation_history else []

        analysis = {
            'needs_adaptation': len(recent_adaptations) > 0,
            'clarity_improvement_needed': any(a.get('clarity_issue', False) for a in recent_adaptations),
            'engagement_improvement_needed': any(a.get('engagement_issue', False) for a in recent_adaptations),
            'historical_success_rate': sum(1 for a in recent_adaptations if a.get('success', False)) / max(len(recent_adaptations), 1)
        }

        return analysis

    async def _enhance_clarity(self, content: Dict[str, Any]) -> Dict[str, Any]:
        """Enhance clarity of content."""
        enhanced = content.copy()

        for key, value in enhanced.items():
            if isinstance(value, dict) and 'text' in value:
                # Add clarity markers
                value['text'] = f"Clearly: {value['text']}"
                value['clarity_enhanced'] = True

        return enhanced

    async def _enhance_engagement(self, content: Dict[str, Any]) -> Dict[str, Any]:
        """Enhance engagement of content."""
        enhanced = content.copy()

        for key, value in enhanced.items():
            if isinstance(value, dict) and 'emotional_intensity' in value:
                value['emotional_intensity'] = min(1.0, value['emotional_intensity'] + 0.2)
                value['engagement_enhanced'] = True

        return enhanced

    async def _add_random_elements(self, content: Dict[str, Any]) -> Dict[str, Any]:
        """Add random elements to content."""
        enhanced = content.copy()
        enhanced['random_element'] = f"Random content {random.randint(1, 100)}"
        return enhanced

    async def _remove_random_elements(self, content: Dict[str, Any]) -> Dict[str, Any]:
        """Remove random elements from content."""
        if not content:
            return content

        # Remove a random key
        keys = list(content.keys())
        if keys:
            key_to_remove = random.choice(keys)
            del content[key_to_remove]

        return content

    async def _apply_final_adjustments(self, signal: Signal, context: EmissionContext):
        """Apply final adjustments to assembled signal."""
        # Ensure signal meets minimum quality standards
        if signal.ambiguity_level < 0.0:
            signal.ambiguity_level = 0.0
        elif signal.ambiguity_level > 1.0:
            signal.ambiguity_level = 1.0

        if signal.compression_ratio < 0.1:
            signal.compression_ratio = 0.1
        elif signal.compression_ratio > 1.0:
            signal.compression_ratio = 1.0

        if signal.emotional_load < 0.0:
            signal.emotional_load = 0.0
        elif signal.emotional_load > 1.0:
            signal.emotional_load = 1.0

        # Add final metadata
        signal.final_metadata = {
            'assembly_complete': True,
            'quality_checks_passed': True,
            'final_adjustments_applied': True,
            'context_snapshot': {
                'cognitive_state': context.cognitive_state.value,
                'communication_intent': context.communication_intent.value,
                'timestep': context.timestep
            }
        }

class EmitterEngine:
    """Main emitter engine coordinating signal emission."""

    def __init__(self):
        self.intent_processor = IntentProcessor()
        self.content_generator = ContentGenerator()
        self.signal_assembler = SignalAssembler()
        self.emission_strategies: Dict[str, EmissionStrategy] = {}
        self.performance_monitor = EmitterPerformanceMonitor()

        # Initialize default strategies
        self._register_default_strategies()

    def _register_default_strategies(self):
        """Register default emission strategies."""
        self.emission_strategies = {strategy.value: strategy for strategy in EmissionStrategy}

    async def emit_signal(
        self,
        emitter: Emitter,
        scenario_id: str,
        timestep: int,
        cognitive_state: CognitiveState = None,
        communication_intent: CommunicationIntent = None,
        audience_profile: Dict[str, Any] = None,
        environmental_factors: Dict[str, Any] = None
    ) -> Signal:
        """Emit a signal from an emitter."""
        start_time = time.time()

        # Create emission context
        context = EmissionContext(
            emitter_id=str(emitter.id),
            scenario_id=scenario_id,
            timestep=timestep,
            cognitive_state=cognitive_state or CognitiveState.FOCUSED,
            communication_intent=communication_intent or CommunicationIntent.INFORM,
            audience_profile=audience_profile or {},
            environmental_factors=environmental_factors or {},
            historical_context=emitter.adaptation_history[-10:] if emitter.adaptation_history else []
        )

        try:
            # Step 1: Process communication intent
            raw_intent = {
                'clarity_weight': emitter.intent_clarity,
                'brevity_weight': 1.0 - emitter.expressiveness,  # Inverse relationship
                'accuracy_weight': 0.9,  # High default accuracy
                'emotional_weight': sum(emitter.emotional_state.values()) / max(len(emitter.emotional_state), 1)
            }

            processed_intent = await self.intent_processor.process_intent(
                raw_intent, emitter.__dict__, context
            )

            # Step 2: Generate content
            content = await self.content_generator.generate_content(
                processed_intent, emitter.__dict__, context
            )

            # Step 3: Determine emission strategy
            strategy = self._select_emission_strategy(emitter, context)

            # Step 4: Assemble final signal
            signal = await self.signal_assembler.assemble_signal(
                processed_intent, content, emitter, context, strategy
            )

            # Step 5: Update emitter state and learning
            await self._update_emitter_state(emitter, signal, context)

            # Step 6: Record performance metrics
            emission_time = time.time() - start_time
            context.update_performance('total_emission_time', emission_time)

            await self.performance_monitor.record_emission(
                emitter.id, signal, context, emission_time
            )

            logger.info(f"Signal emitted by {emitter.name}: {signal.name}")
            return signal

        except Exception as e:
            context.record_error(f"Emission failed: {str(e)}")
            logger.error(f"Signal emission failed for emitter {emitter.name}: {e}")
            raise

    def _select_emission_strategy(self, emitter: Emitter, context: EmissionContext) -> EmissionStrategy:
        """Select appropriate emission strategy."""
        # Base strategy on emitter personality and context
        confidence = emitter.confidence_level
        cognitive_state = context.cognitive_state
        intent = context.communication_intent

        # High confidence + focused state -> direct emission
        if confidence > 0.7 and cognitive_state == CognitiveState.FOCUSED:
            return EmissionStrategy.DIRECT

        # Low confidence + analytical state -> gradual emission
        if confidence < 0.4 and cognitive_state == CognitiveState.ANALYTICAL:
            return EmissionStrategy.GRADUAL

        # Emotional intent + high emotional state -> burst emission
        if intent == CommunicationIntent.EXPRESS_EMOTION and context.environmental_factors.get('emotional_intensity', 0) > 0.6:
            return EmissionStrategy.BURST

        # Time pressure -> context-aware emission
        if context.environmental_factors.get('time_pressure', 0) > 0.7:
            return EmissionStrategy.CONTEXT_AWARE

        # Complex audience -> adaptive emission
        if context.audience_profile.get('complexity', 0) > 0.6:
            return EmissionStrategy.ADAPTIVE

        # Default to probabilistic for variety
        return EmissionStrategy.PROBABILISTIC

    async def _update_emitter_state(self, emitter: Emitter, signal: Signal, context: EmissionContext):
        """Update emitter state based on emission."""
        # Update adaptation history
        adaptation_record = {
            'timestep': context.timestep,
            'signal_id': str(signal.id),
            'strategy_used': context.get('emission_strategy', 'unknown'),
            'intent_processed': True,
            'content_generated': True,
            'performance_metrics': context.performance_metrics.copy(),
            'timestamp': time.time()
        }

        emitter.adaptation_history.append(adaptation_record)

        # Update reinforcement weights based on emission quality
        quality_score = context.performance_metrics.get('overall_quality', 0.5)
        strategy_reward = 0.1 if quality_score > 0.7 else -0.1

        # Simple reinforcement learning update
        strategy_key = f"strategy_{context.get('emission_strategy', 'unknown')}"
        current_weight = emitter.reinforcement_weights.get(strategy_key, 0.5)
        emitter.reinforcement_weights[strategy_key] = current_weight + strategy_reward * 0.1

        # Limit history size
        if len(emitter.adaptation_history) > 100:
            emitter.adaptation_history = emitter.adaptation_history[-100:]

    async def get_emitter_stats(self, emitter_id: str) -> Dict[str, Any]:
        """Get emitter performance statistics."""
        return await self.performance_monitor.get_emitter_stats(emitter_id)

    async def reset_emitter_state(self, emitter: Emitter):
        """Reset emitter to initial state."""
        emitter.adaptation_history.clear()
        emitter.reinforcement_weights.clear()
        emitter.emotional_state = {}
        await self.performance_monitor.reset_emitter_stats(emitter.id)

class EmitterPerformanceMonitor:
    """Monitor emitter performance and provide analytics."""

    def __init__(self):
        self.emission_history: Dict[str, List[Dict[str, Any]]] = {}
        self.performance_cache: Dict[str, Dict[str, Any]] = {}

    async def record_emission(
        self,
        emitter_id: str,
        signal: Signal,
        context: EmissionContext,
        emission_time: float
    ):
        """Record emission performance data."""
        record = {
            'signal_id': str(signal.id),
            'timestep': context.timestep,
            'emission_time': emission_time,
            'strategy': getattr(context, 'emission_strategy', 'unknown'),
            'cognitive_state': context.cognitive_state.value,
            'communication_intent': context.communication_intent.value,
            'performance_metrics': context.performance_metrics.copy(),
            'signal_quality': {
                'ambiguity_level': signal.ambiguity_level,
                'compression_ratio': signal.compression_ratio,
                'emotional_load': signal.emotional_load
            },
            'timestamp': time.time()
        }

        if emitter_id not in self.emission_history:
            self.emission_history[emitter_id] = []

        self.emission_history[emitter_id].append(record)

        # Keep only recent history
        if len(self.emission_history[emitter_id]) > 1000:
            self.emission_history[emitter_id] = self.emission_history[emitter_id][-1000:]

        # Invalidate cache
        self.performance_cache.pop(emitter_id, None)

    async def get_emitter_stats(self, emitter_id: str) -> Dict[str, Any]:
        """Get comprehensive emitter statistics."""
        if emitter_id in self.performance_cache:
            return self.performance_cache[emitter_id]

        history = self.emission_history.get(emitter_id, [])
        if not history:
            return {'error': 'No emission history available'}

        stats = {
            'total_emissions': len(history),
            'average_emission_time': sum(h['emission_time'] for h in history) / len(history),
            'strategy_distribution': self._calculate_strategy_distribution(history),
            'cognitive_state_distribution': self._calculate_state_distribution(history, 'cognitive_state'),
            'intent_distribution': self._calculate_state_distribution(history, 'communication_intent'),
            'performance_trends': self._calculate_performance_trends(history),
            'signal_quality_trends': self._calculate_quality_trends(history),
            'success_rate': self._calculate_success_rate(history),
            'learning_progress': self._calculate_learning_progress(history)
        }

        # Cache results
        self.performance_cache[emitter_id] = stats
        return stats

    def _calculate_strategy_distribution(self, history: List[Dict[str, Any]]) -> Dict[str, int]:
        """Calculate emission strategy distribution."""
        distribution = {}
        for record in history:
            strategy = record['strategy']
            distribution[strategy] = distribution.get(strategy, 0) + 1
        return distribution

    def _calculate_state_distribution(self, history: List[Dict[str, Any]], field: str) -> Dict[str, int]:
        """Calculate distribution of a field."""
        distribution = {}
        for record in history:
            value = record[field]
            distribution[value] = distribution.get(value, 0) + 1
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
            'emission_time': [],
            'overall_quality': []
        }

        for i in range(window_size, len(sorted_history) + 1):
            window = sorted_history[i-window_size:i]

            avg_emission_time = sum(h['emission_time'] for h in window) / len(window)
            trends['emission_time'].append(avg_emission_time)

            avg_quality = sum(h['performance_metrics'].get('overall_quality', 0.5) for h in window) / len(window)
            trends['overall_quality'].append(avg_quality)

        return trends

    def _calculate_quality_trends(self, history: List[Dict[str, Any]]) -> Dict[str, List[float]]:
        """Calculate signal quality trends."""
        if len(history) < 2:
            return {}

        sorted_history = sorted(history, key=lambda x: x['timestep'])

        trends = {
            'ambiguity_level': [],
            'compression_ratio': [],
            'emotional_load': []
        }

        window_size = min(10, len(sorted_history))

        for i in range(window_size, len(sorted_history) + 1):
            window = sorted_history[i-window_size:i]

            for metric in trends.keys():
                avg_value = sum(h['signal_quality'][metric] for h in window) / len(window)
                trends[metric].append(avg_value)

        return trends

    def _calculate_success_rate(self, history: List[Dict[str, Any]]) -> float:
        """Calculate emission success rate."""
        if not history:
            return 0.0

        # Define success criteria (simplified)
        successful_emissions = sum(1 for h in history if
                                 h['performance_metrics'].get('overall_quality', 0.5) > 0.6 and
                                 h['emission_time'] < 1.0)  # Under 1 second

        return successful_emissions / len(history)

    def _calculate_learning_progress(self, history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate learning progress indicators."""
        if len(history) < 10:
            return {'insufficient_data': True}

        # Split into early and late periods
        midpoint = len(history) // 2
        early_period = history[:midpoint]
        late_period = history[midpoint:]

        early_avg_quality = sum(h['performance_metrics'].get('overall_quality', 0.5) for h in early_period) / len(early_period)
        late_avg_quality = sum(h['performance_metrics'].get('overall_quality', 0.5) for h in late_period) / len(late_period)

        improvement = late_avg_quality - early_avg_quality

        return {
            'early_performance': early_avg_quality,
            'late_performance': late_avg_quality,
            'improvement': improvement,
            'learning_rate': improvement / max(len(history), 1),
            'consistency_improvement': self._calculate_consistency_improvement(history)
        }

    def _calculate_consistency_improvement(self, history: List[Dict[str, Any]]) -> float:
        """Calculate improvement in emission consistency."""
        if len(history) < 5:
            return 0.0

        # Calculate variance in emission times
        emission_times = [h['emission_time'] for h in history]
        overall_variance = sum((t - sum(emission_times)/len(emission_times))**2 for t in emission_times) / len(emission_times)

        # Calculate variance in first half vs second half
        midpoint = len(emission_times) // 2
        first_half = emission_times[:midpoint]
        second_half = emission_times[midpoint:]

        first_variance = sum((t - sum(first_half)/len(first_half))**2 for t in first_half) / len(first_half) if first_half else 0
        second_variance = sum((t - sum(second_half)/len(second_half))**2 for t in second_half) / len(second_half) if second_half else 0

        # Consistency improvement (lower variance is better)
        if first_variance > 0:
            improvement = (first_variance - second_variance) / first_variance
            return max(-1.0, min(1.0, improvement))  # Clamp to [-1, 1]

        return 0.0

    async def reset_emitter_stats(self, emitter_id: str):
        """Reset statistics for an emitter."""
        self.emission_history.pop(emitter_id, None)
        self.performance_cache.pop(emitter_id, None)

# Global emitter engine instance
emitter_engine = EmitterEngine()

# Convenience functions for external use
async def emit_signal(
    emitter: Emitter,
    scenario_id: str,
    timestep: int,
    cognitive_state: CognitiveState = None,
    communication_intent: CommunicationIntent = None,
    audience_profile: Dict[str, Any] = None,
    environmental_factors: Dict[str, Any] = None
) -> Signal:
    """Convenience function to emit a signal."""
    return await emitter_engine.emit_signal(
        emitter, scenario_id, timestep, cognitive_state,
        communication_intent, audience_profile, environmental_factors
    )
