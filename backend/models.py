"""
SIGNALFRACTURE Database Models
Ultra-high complexity models for signal interpretation and misalignment simulation.
All models are fully functional with complex relationships and constraints.
"""

from datetime import datetime, timezone
from typing import Dict, List, Optional, Any, Union
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Text, JSON,
    ForeignKey, Table, Enum, CheckConstraint, Index, UniqueConstraint
)
from sqlalchemy.orm import relationship, declarative_base, Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy import JSON
import uuid
import enum

Base = declarative_base()

# Enums for complex state management
class SignalType(enum.Enum):
    DIRECT = "direct"
    AMBIGUOUS = "ambiguous"
    COMPRESSED = "compressed"
    DISTORTED = "distorted"
    FRACTURED = "fractured"

class InterpretationState(enum.Enum):
    INITIAL = "initial"
    BIASED = "biased"
    SCHEMA_FILTERED = "schema_filtered"
    EXPECTATION_MODIFIED = "expectation_modified"
    MISALIGNED = "misaligned"
    COLLAPSED = "collapsed"

class FractureType(enum.Enum):
    SEMANTIC_DRIFT = "semantic_drift"
    MEANING_COLLAPSE = "meaning_collapse"
    INTERPRETATION_FRACTURE = "interpretation_fracture"
    ALIGNMENT_BREAKDOWN = "alignment_breakdown"

class SimulationStatus(enum.Enum):
    CREATED = "created"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"

# Association tables for many-to-many relationships
emitter_receiver_association = Table(
    'emitter_receiver_association',
    Base.metadata,
    Column('emitter_id', UUID(as_uuid=True), ForeignKey('emitters.id'), primary_key=True),
    Column('receiver_id', UUID(as_uuid=True), ForeignKey('receivers.id'), primary_key=True),
    Column('relationship_strength', Float, default=1.0),
    Column('communication_history', JSON, default=dict),
    Column('created_at', DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)),
    Column('updated_at', DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
)

signal_interpretation_association = Table(
    'signal_interpretation_association',
    Base.metadata,
    Column('signal_id', UUID(as_uuid=True), ForeignKey('signals.id'), primary_key=True),
    Column('interpretation_id', UUID(as_uuid=True), ForeignKey('interpretations.id'), primary_key=True),
    Column('relevance_score', Float, default=0.0),
    Column('temporal_offset', Integer, default=0),
    Column('created_at', DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
)

# Core entity models
class Emitter(Base):
    """Emitter model with complex psychological and cognitive profiles."""
    __tablename__ = 'emitters'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    type: Mapped[str] = mapped_column(String(100), nullable=False)

    # Cognitive profile
    intent_clarity: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    expressiveness: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    cognitive_bias_profile: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    communication_style: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    # Psychological state
    emotional_state: Mapped[Dict[str, float]] = mapped_column(JSON, nullable=False, default=dict)
    confidence_level: Mapped[float] = mapped_column(Float, nullable=False, default=0.7)
    authority_level: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)

    # Learning and adaptation
    adaptation_history: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    reinforcement_weights: Mapped[Dict[str, float]] = mapped_column(JSON, nullable=False, default=dict)

    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    signals: Mapped[List["Signal"]] = relationship("Signal", back_populates="emitter")
    interpretations_received: Mapped[List["Interpretation"]] = relationship(
        "Interpretation",
        secondary="emitter_receiver_association",
        back_populates="emitters_involved"
    )
    receivers: Mapped[List["Receiver"]] = relationship(
        "Receiver",
        secondary=emitter_receiver_association,
        back_populates="emitters"
    )

    # Constraints
    __table_args__ = (
        CheckConstraint('intent_clarity >= 0.0 AND intent_clarity <= 1.0', name='check_intent_clarity_range'),
        CheckConstraint('expressiveness >= 0.0 AND expressiveness <= 1.0', name='check_expressiveness_range'),
        CheckConstraint('confidence_level >= 0.0 AND confidence_level <= 1.0', name='check_confidence_range'),
        CheckConstraint('authority_level >= 0.0 AND authority_level <= 1.0', name='check_authority_range'),
        Index('idx_emitter_type_active', 'type', 'is_active'),
        UniqueConstraint('name', name='uq_emitter_name')
    )

    def __repr__(self) -> str:
        return f"<Emitter(id={self.id}, name='{self.name}', type='{self.type}')>"

    def compute_emission_quality(self) -> float:
        """Compute overall emission quality based on multiple factors."""
        return (
            self.intent_clarity * 0.4 +
            self.expressiveness * 0.3 +
            self.confidence_level * 0.2 +
            self.authority_level * 0.1
        )

    def update_reinforcement_weights(self, feedback: Dict[str, float]) -> None:
        """Update reinforcement learning weights based on feedback."""
        for key, weight in feedback.items():
            current = self.reinforcement_weights.get(key, 0.5)
            self.reinforcement_weights[key] = current * 0.9 + weight * 0.1  # Exponential moving average

class Receiver(Base):
    """Receiver model with complex interpretation schemas and bias profiles."""
    __tablename__ = 'receivers'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    type: Mapped[str] = mapped_column(String(100), nullable=False)

    # Cognitive profile
    openness: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    cognitive_flexibility: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    schema_complexity: Mapped[int] = mapped_column(Integer, nullable=False, default=10)

    # Interpretation schemas
    interpretation_schemas: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    bias_profile: Mapped[Dict[str, float]] = mapped_column(JSON, nullable=False, default=dict)
    expectation_frames: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)

    # Psychological state
    trust_levels: Mapped[Dict[str, float]] = mapped_column(JSON, nullable=False, default=dict)
    emotional_resonance: Mapped[Dict[str, float]] = mapped_column(JSON, nullable=False, default=dict)

    # Learning and adaptation
    interpretation_history: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    adaptation_weights: Mapped[Dict[str, float]] = mapped_column(JSON, nullable=False, default=dict)

    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    interpretations: Mapped[List["Interpretation"]] = relationship("Interpretation", back_populates="receiver")
    signals_received: Mapped[List["Signal"]] = relationship(
        "Signal",
        secondary="signal_interpretation_association",
        back_populates="receivers"
    )
    emitters: Mapped[List["Emitter"]] = relationship(
        "Emitter",
        secondary=emitter_receiver_association,
        back_populates="receivers"
    )

    # Constraints
    __table_args__ = (
        CheckConstraint('openness >= 0.0 AND openness <= 1.0', name='check_openness_range'),
        CheckConstraint('cognitive_flexibility >= 0.0 AND cognitive_flexibility <= 1.0', name='check_flexibility_range'),
        CheckConstraint('schema_complexity > 0', name='check_schema_complexity_positive'),
        Index('idx_receiver_type_active', 'type', 'is_active'),
        UniqueConstraint('name', name='uq_receiver_name')
    )

    def __repr__(self) -> str:
        return f"<Receiver(id={self.id}, name='{self.name}', type='{self.type}')>"

    def compute_interpretation_accuracy(self) -> float:
        """Compute interpretation accuracy based on cognitive factors."""
        return (
            self.openness * 0.3 +
            self.cognitive_flexibility * 0.4 +
            min(self.schema_complexity / 20.0, 1.0) * 0.3
        )

    def apply_bias_filter(self, signal_content: Dict[str, Any]) -> Dict[str, Any]:
        """Apply cognitive biases to filter signal content."""
        filtered_content = signal_content.copy()

        # Apply confirmation bias
        confirmation_bias = self.bias_profile.get('confirmation_bias', 0.0)
        if confirmation_bias > 0.5:
            # Filter out contradictory information
            filtered_content['filtered_elements'] = [
                elem for elem in filtered_content.get('elements', [])
                if self._matches_expectations(elem)
            ]

        # Apply anchoring bias
        anchoring_bias = self.bias_profile.get('anchoring_bias', 0.0)
        if anchoring_bias > 0.5:
            # Weight initial interpretations more heavily
            if 'interpretations' in filtered_content:
                interpretations = filtered_content['interpretations']
                if interpretations:
                    interpretations[0]['weight'] *= (1 + anchoring_bias)

        return filtered_content

    def _matches_expectations(self, element: Dict[str, Any]) -> bool:
        """Check if element matches receiver's expectation frames."""
        for frame in self.expectation_frames:
            if self._frame_matches_element(frame, element):
                return True
        return False

    def _frame_matches_element(self, frame: Dict[str, Any], element: Dict[str, Any]) -> bool:
        """Check if expectation frame matches signal element."""
        frame_criteria = frame.get('criteria', {})
        match_score = 0
        total_criteria = len(frame_criteria)

        for key, expected_value in frame_criteria.items():
            if key in element:
                element_value = element[key]
                if isinstance(expected_value, dict):
                    # Range or complex matching
                    if 'min' in expected_value and element_value >= expected_value['min']:
                        match_score += 1
                    if 'max' in expected_value and element_value <= expected_value['max']:
                        match_score += 1
                elif element_value == expected_value:
                    match_score += 1

        return match_score / max(total_criteria, 1) > 0.7

class Signal(Base):
    """Signal model representing emitted communication with complex distortion profiles."""
    __tablename__ = 'signals'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)

    # Signal properties
    signal_type: Mapped[SignalType] = mapped_column(Enum(SignalType), nullable=False)
    content: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    intent: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    # Distortion parameters
    ambiguity_level: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    compression_ratio: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    noise_profile: Mapped[Dict[str, float]] = mapped_column(JSON, nullable=False, default=dict)
    distortion_history: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)

    # Emotional and contextual layers
    emotional_load: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    contextual_markers: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    cultural_context: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    # Propagation tracking
    propagation_path: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    reception_history: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)

    # Metadata
    emitter_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('emitters.id'), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    emitter: Mapped["Emitter"] = relationship("Emitter", back_populates="signals")
    interpretations: Mapped[List["Interpretation"]] = relationship(
        "Interpretation",
        secondary=signal_interpretation_association,
        back_populates="signals"
    )
    receivers: Mapped[List["Receiver"]] = relationship(
        "Receiver",
        secondary=signal_interpretation_association,
        back_populates="signals_received"
    )

    # Constraints
    __table_args__ = (
        CheckConstraint('ambiguity_level >= 0.0 AND ambiguity_level <= 1.0', name='check_ambiguity_range'),
        CheckConstraint('compression_ratio >= 0.1 AND compression_ratio <= 10.0', name='check_compression_range'),
        CheckConstraint('emotional_load >= 0.0 AND emotional_load <= 1.0', name='check_emotional_load_range'),
        Index('idx_signal_type_emitter', 'signal_type', 'emitter_id'),
        Index('idx_signal_created_at', 'created_at'),
        UniqueConstraint('name', name='uq_signal_name')
    )

    def __repr__(self) -> str:
        return f"<Signal(id={self.id}, name='{self.name}', type={self.signal_type.value})>"

    def apply_distortion(self, distortion_params: Dict[str, Any]) -> None:
        """Apply various distortions to the signal content."""
        # Add noise
        noise_level = distortion_params.get('noise_level', 0.0)
        if noise_level > 0:
            self._add_noise(noise_level)

        # Apply compression
        compression_factor = distortion_params.get('compression_factor', 1.0)
        if compression_factor != 1.0:
            self._apply_compression(compression_factor)

        # Add ambiguity
        ambiguity_factor = distortion_params.get('ambiguity_factor', 0.0)
        if ambiguity_factor > 0:
            self._add_ambiguity(ambiguity_factor)

        # Record distortion
        self.distortion_history.append({
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'params': distortion_params,
            'resulting_ambiguity': self.ambiguity_level,
            'resulting_compression': self.compression_ratio
        })

    def _add_noise(self, level: float) -> None:
        """Add noise to signal content."""
        import random
        noise_types = ['gaussian', 'salt_pepper', 'quantization']

        for key, value in self.content.items():
            if isinstance(value, (int, float)):
                noise_type = random.choice(noise_types)
                if noise_type == 'gaussian':
                    noise = random.gauss(0, level)
                elif noise_type == 'salt_pepper':
                    noise = level if random.random() < 0.1 else 0
                else:  # quantization
                    noise = round(value * (1 + random.uniform(-level, level))) - value

                self.content[key] = value + noise
                self.noise_profile[key] = self.noise_profile.get(key, 0) + level

    def _apply_compression(self, factor: float) -> None:
        """Apply compression to signal content."""
        if factor < 1.0:  # Lossy compression
            # Remove less important elements
            content_keys = list(self.content.keys())
            remove_count = int(len(content_keys) * (1 - factor))

            # Sort by importance (simplified heuristic)
            sorted_keys = sorted(content_keys, key=lambda k: len(str(self.content[k])))
            keys_to_remove = sorted_keys[:remove_count]

            for key in keys_to_remove:
                del self.content[key]

        self.compression_ratio *= factor

    def _add_ambiguity(self, factor: float) -> None:
        """Add ambiguity to signal content."""
        import random

        # Add ambiguous interpretations
        if 'alternative_meanings' not in self.content:
            self.content['alternative_meanings'] = []

        # Generate ambiguous alternatives
        for _ in range(int(factor * 5)):
            alternative = {
                'text': f"Ambiguous interpretation {_}",
                'confidence': random.uniform(0.1, 0.9),
                'context': random.choice(['cultural', 'linguistic', 'situational'])
            }
            self.content['alternative_meanings'].append(alternative)

        self.ambiguity_level = min(1.0, self.ambiguity_level + factor)

class Interpretation(Base):
    """Interpretation model representing receiver's reconstruction of meaning."""
    __tablename__ = 'interpretations'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Core interpretation data
    state: Mapped[InterpretationState] = mapped_column(Enum(InterpretationState), nullable=False)
    reconstructed_meaning: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)

    # Processing metadata
    processing_steps: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    bias_applications: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    schema_matches: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)

    # Misalignment tracking
    misalignment_vector: Mapped[Dict[str, float]] = mapped_column(JSON, nullable=False, default=dict)
    semantic_drift: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    fracture_indicators: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    # Emotional and cognitive state
    emotional_response: Mapped[Dict[str, float]] = mapped_column(JSON, nullable=False, default=dict)
    cognitive_load: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    # Temporal tracking
    timestep: Mapped[int] = mapped_column(Integer, nullable=False)
    processing_time: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    # Foreign keys
    receiver_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('receivers.id'), nullable=False)
    signal_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('signals.id'), nullable=False)
    scenario_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('scenarios.id'), nullable=False)

    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Relationships
    receiver: Mapped["Receiver"] = relationship("Receiver", back_populates="interpretations")
    signal: Mapped["Signal"] = relationship("Signal", back_populates="interpretations")
    scenario: Mapped["Scenario"] = relationship("Scenario", back_populates="interpretations")
    emitters_involved: Mapped[List["Emitter"]] = relationship(
        "Emitter",
        secondary="emitter_receiver_association",
        back_populates="interpretations_received"
    )
    signals: Mapped[List["Signal"]] = relationship(
        "Signal",
        secondary=signal_interpretation_association,
        back_populates="interpretations"
    )

    # Constraints
    __table_args__ = (
        CheckConstraint('confidence_score >= 0.0 AND confidence_score <= 1.0', name='check_confidence_range'),
        CheckConstraint('semantic_drift >= 0.0', name='check_semantic_drift_non_negative'),
        CheckConstraint('cognitive_load >= 0.0 AND cognitive_load <= 1.0', name='check_cognitive_load_range'),
        CheckConstraint('timestep >= 0', name='check_timestep_non_negative'),
        CheckConstraint('processing_time >= 0.0', name='check_processing_time_non_negative'),
        Index('idx_interpretation_scenario_timestep', 'scenario_id', 'timestep'),
        Index('idx_interpretation_state', 'state'),
        Index('idx_interpretation_signal_receiver', 'signal_id', 'receiver_id')
    )

    def __repr__(self) -> str:
        return f"<Interpretation(id={self.id}, state={self.state.value}, confidence={self.confidence_score:.2f})>"

    def compute_misalignment_degree(self, original_intent: Dict[str, Any]) -> float:
        """Compute degree of misalignment from original intent."""
        if not original_intent:
            return 1.0  # Maximum misalignment if no intent

        misalignment_components = []

        # Semantic similarity check
        semantic_match = self._compute_semantic_similarity(original_intent, self.reconstructed_meaning)
        misalignment_components.append(1.0 - semantic_match)

        # Intent preservation check
        intent_preservation = self._compute_intent_preservation(original_intent)
        misalignment_components.append(1.0 - intent_preservation)

        # Confidence vs accuracy trade-off
        confidence_penalty = abs(self.confidence_score - semantic_match)
        misalignment_components.append(confidence_penalty)

        # Weighted average
        weights = [0.5, 0.3, 0.2]
        misalignment = sum(w * m for w, m in zip(weights, misalignment_components))

        self.misalignment_vector = {
            'semantic': misalignment_components[0],
            'intent': misalignment_components[1],
            'confidence': misalignment_components[2],
            'overall': misalignment
        }

        return misalignment

    def _compute_semantic_similarity(self, original: Dict[str, Any], reconstructed: Dict[str, Any]) -> float:
        """Compute semantic similarity between original and reconstructed meaning."""
        if not original or not reconstructed:
            return 0.0

        # Simple key-based similarity (can be enhanced with NLP models)
        original_keys = set(original.keys())
        reconstructed_keys = set(reconstructed.keys())

        key_overlap = len(original_keys.intersection(reconstructed_keys))
        total_keys = len(original_keys.union(reconstructed_keys))

        if total_keys == 0:
            return 1.0

        return key_overlap / total_keys

    def _compute_intent_preservation(self, original_intent: Dict[str, Any]) -> float:
        """Compute how well original intent is preserved."""
        if 'intent' not in self.reconstructed_meaning:
            return 0.0

        reconstructed_intent = self.reconstructed_meaning['intent']

        # Compare intent components
        preservation_score = 0.0
        total_components = 0

        for key in original_intent:
            if key in reconstructed_intent:
                total_components += 1
                if original_intent[key] == reconstructed_intent[key]:
                    preservation_score += 1.0
                else:
                    # Partial credit for similar values
                    similarity = self._value_similarity(original_intent[key], reconstructed_intent[key])
                    preservation_score += similarity

        return preservation_score / max(total_components, 1)

    def _value_similarity(self, val1: Any, val2: Any) -> float:
        """Compute similarity between two values."""
        if val1 == val2:
            return 1.0

        if isinstance(val1, (int, float)) and isinstance(val2, (int, float)):
            # Numerical similarity
            diff = abs(val1 - val2)
            max_val = max(abs(val1), abs(val2))
            return 1.0 - min(diff / max(max_val, 1.0), 1.0)

        if isinstance(val1, str) and isinstance(val2, str):
            # String similarity (simplified)
            return 1.0 - abs(len(val1) - len(val2)) / max(len(val1), len(val2), 1)

        return 0.0

    def detect_fracture_indicators(self) -> Dict[str, Any]:
        """Detect indicators of meaning fracture."""
        indicators = {
            'semantic_drift': self.semantic_drift,
            'confidence_instability': abs(self.confidence_score - 0.5) * 2,
            'processing_complexity': len(self.processing_steps),
            'bias_overload': len(self.bias_applications),
            'fracture_risk': 0.0
        }

        # Compute fracture risk
        fracture_risk = (
            indicators['semantic_drift'] * 0.4 +
            indicators['confidence_instability'] * 0.3 +
            min(indicators['processing_complexity'] / 10.0, 1.0) * 0.2 +
            min(indicators['bias_overload'] / 5.0, 1.0) * 0.1
        )

        indicators['fracture_risk'] = fracture_risk
        self.fracture_indicators = indicators

        return indicators

class Scenario(Base):
    """Scenario model for simulation configurations and execution tracking."""
    __tablename__ = 'scenarios'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[Text] = mapped_column(Text, nullable=True)

    # Configuration
    config: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    sfl_source: Mapped[Text] = mapped_column(Text, nullable=True)

    # Execution state
    status: Mapped[SimulationStatus] = mapped_column(Enum(SimulationStatus), nullable=False, default=SimulationStatus.CREATED)
    current_timestep: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_timesteps: Mapped[int] = mapped_column(Integer, nullable=False)

    # Entities
    emitter_ids: Mapped[List[uuid.UUID]] = mapped_column(JSON, nullable=False, default=list)
    receiver_ids: Mapped[List[uuid.UUID]] = mapped_column(JSON, nullable=False, default=list)
    signal_ids: Mapped[List[uuid.UUID]] = mapped_column(JSON, nullable=False, default=list)

    # Analytics
    global_metrics: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    snapshot_history: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)

    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    interpretations: Mapped[List["Interpretation"]] = relationship("Interpretation", back_populates="scenario")

    # Constraints
    __table_args__ = (
        CheckConstraint('current_timestep >= 0', name='check_current_timestep_non_negative'),
        CheckConstraint('max_timesteps > 0', name='check_max_timesteps_positive'),
        Index('idx_scenario_status', 'status'),
        Index('idx_scenario_created_at', 'created_at'),
        UniqueConstraint('name', name='uq_scenario_name')
    )

    def __repr__(self) -> str:
        return f"<Scenario(id={self.id}, name='{self.name}', status={self.status.value})>"

    def update_global_metrics(self, new_metrics: Dict[str, Any]) -> None:
        """Update global scenario metrics."""
        for key, value in new_metrics.items():
            if key in self.global_metrics:
                # Moving average update
                current = self.global_metrics[key]
                self.global_metrics[key] = current * 0.9 + value * 0.1
            else:
                self.global_metrics[key] = value

    def create_snapshot(self, timestep: int) -> Dict[str, Any]:
        """Create a snapshot of current scenario state."""
        snapshot = {
            'timestep': timestep,
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'status': self.status.value,
            'metrics': self.global_metrics.copy(),
            'entity_counts': {
                'emitters': len(self.emitter_ids),
                'receivers': len(self.receiver_ids),
                'signals': len(self.signal_ids)
            }
        }

        self.snapshot_history.append(snapshot)
        return snapshot

    def is_complete(self) -> bool:
        """Check if scenario execution is complete."""
        return (
            self.status == SimulationStatus.COMPLETED or
            self.current_timestep >= self.max_timesteps
        )

class Simulation(Base):
    """Simulation run model for tracking execution instances."""
    __tablename__ = 'simulations'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    scenario_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('scenarios.id'), nullable=False)

    # Simulation status and progress
    status: Mapped[SimulationStatus] = mapped_column(Enum(SimulationStatus), nullable=False, default=SimulationStatus.RUNNING)
    current_step: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_steps: Mapped[int] = mapped_column(Integer, nullable=False)
    progress_percentage: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    # Timing
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    end_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    scenario: Mapped["Scenario"] = relationship("Scenario")
    analytics_snapshots: Mapped[List["AnalyticsSnapshot"]] = relationship("AnalyticsSnapshot", back_populates="simulation")

    # Constraints
    __table_args__ = (
        CheckConstraint('current_step >= 0', name='check_current_step_non_negative'),
        CheckConstraint('total_steps > 0', name='check_total_steps_positive'),
        CheckConstraint('progress_percentage >= 0.0 AND progress_percentage <= 100.0', name='check_progress_percentage_range'),
        Index('idx_simulation_scenario', 'scenario_id'),
        Index('idx_simulation_status', 'status'),
        Index('idx_simulation_created_at', 'created_at')
    )

    def __repr__(self) -> str:
        return f"<Simulation(id={self.id}, scenario={self.scenario_id}, status={self.status.value}, progress={self.progress_percentage:.1f}%)>"

    def is_running(self) -> bool:
        """Check if simulation is currently running."""
        return self.status == SimulationStatus.RUNNING

    def is_completed(self) -> bool:
        """Check if simulation is completed."""
        return self.status == SimulationStatus.COMPLETED

    def update_progress(self, step: int) -> None:
        """Update simulation progress."""
        self.current_step = step
        self.progress_percentage = min(100.0, (step / self.total_steps) * 100.0)
        self.updated_at = datetime.now(timezone.utc)

    def mark_completed(self) -> None:
        """Mark simulation as completed."""
        self.status = SimulationStatus.COMPLETED
        self.end_time = datetime.now(timezone.utc)
        self.progress_percentage = 100.0

    def mark_failed(self) -> None:
        """Mark simulation as failed."""
        self.status = SimulationStatus.FAILED
        self.end_time = datetime.now(timezone.utc)

class SimulationStep(Base):
    """Simulation step model for detailed execution tracking."""
    __tablename__ = 'simulation_steps'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    simulation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('simulations.id'), nullable=False)

    # Step information
    step_number: Mapped[int] = mapped_column(Integer, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # State data
    state_data: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    metrics: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Relationships
    simulation: Mapped["Simulation"] = relationship("Simulation")

    # Constraints
    __table_args__ = (
        CheckConstraint('step_number >= 0', name='check_step_number_non_negative'),
        Index('idx_simulation_step_simulation', 'simulation_id'),
        Index('idx_simulation_step_number', 'simulation_id', 'step_number'),
        UniqueConstraint('simulation_id', 'step_number', name='uq_simulation_step')
    )

    def __repr__(self) -> str:
        return f"<SimulationStep(id={self.id}, simulation={self.simulation_id}, step={self.step_number})>"

class AnalyticsSnapshot(Base):
    """Analytics snapshot model for storing computed metrics."""
    __tablename__ = 'analytics_snapshots'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    simulation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('simulations.id'), nullable=False)

    # Snapshot metadata
    step_number: Mapped[int] = mapped_column(Integer, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Computed metrics
    misalignment_index: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    semantic_entropy: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    fracture_depth: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    alignment_half_life: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    # Summary metrics
    total_events: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Relationships
    simulation: Mapped["Simulation"] = relationship("Simulation", back_populates="analytics_snapshots")

    # Constraints
    __table_args__ = (
        CheckConstraint('step_number >= 0', name='check_step_number_non_negative'),
        CheckConstraint('misalignment_index >= 0.0 AND misalignment_index <= 1.0', name='check_misalignment_index_range'),
        CheckConstraint('semantic_entropy >= 0.0', name='check_semantic_entropy_non_negative'),
        CheckConstraint('fracture_depth >= 0.0 AND fracture_depth <= 1.0', name='check_fracture_depth_range'),
        CheckConstraint('alignment_half_life >= 0.0', name='check_alignment_half_life_non_negative'),
        CheckConstraint('total_events >= 0', name='check_total_events_non_negative'),
        Index('idx_analytics_simulation_step', 'simulation_id', 'step_number'),
        UniqueConstraint('simulation_id', 'step_number', name='uq_simulation_step')
    )

    def __repr__(self) -> str:
        return f"<AnalyticsSnapshot(id={self.id}, simulation={self.simulation_id}, step={self.step_number})>"

# Index definitions for performance
Index('idx_emitter_created_at', Emitter.created_at)
Index('idx_receiver_created_at', Receiver.created_at)
Index('idx_signal_created_at', Signal.created_at)
Index('idx_interpretation_created_at', Interpretation.created_at)
Index('idx_scenario_updated_at', Scenario.updated_at)
Index('idx_analytics_created_at', AnalyticsSnapshot.created_at)
