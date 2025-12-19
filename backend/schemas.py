"""
SIGNALFRACTURE API Schemas
Ultra-high complexity Pydantic schemas for complete API contract validation.
All schemas include nested validation, custom validators, and comprehensive constraints.
"""

from datetime import datetime
from typing import Dict, List, Optional, Any, Union, Literal
from uuid import UUID
from pydantic import BaseModel, Field, validator, model_validator, constr
from pydantic.types import NonNegativeFloat, NonNegativeInt, confloat, conint
from enum import Enum

# Enum definitions matching database models
class SignalType(str, Enum):
    DIRECT = "direct"
    AMBIGUOUS = "ambiguous"
    COMPRESSED = "compressed"
    DISTORTED = "distorted"
    FRACTURED = "fractured"

class InterpretationState(str, Enum):
    INITIAL = "initial"
    BIASED = "biased"
    SCHEMA_FILTERED = "schema_filtered"
    EXPECTATION_MODIFIED = "expectation_modified"
    MISALIGNED = "misaligned"
    COLLAPSED = "collapsed"

class FractureType(str, Enum):
    SEMANTIC_DRIFT = "semantic_drift"
    MEANING_COLLAPSE = "meaning_collapse"
    INTERPRETATION_FRACTURE = "interpretation_fracture"
    ALIGNMENT_BREAKDOWN = "alignment_breakdown"

class SimulationStatus(str, Enum):
    CREATED = "created"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"

# Base schemas with common fields
class BaseEntity(BaseModel):
    """Base entity with common metadata fields."""
    id: UUID = Field(..., description="Unique entity identifier")
    created_at: datetime = Field(..., description="Entity creation timestamp")
    updated_at: datetime = Field(..., description="Entity last update timestamp")
    is_active: bool = Field(True, description="Whether entity is active")

    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            UUID: lambda v: str(v)
        }

class CognitiveProfile(BaseModel):
    """Cognitive profile schema with validation constraints."""
    intent_clarity: confloat(ge=0.0, le=1.0) = Field(0.5, description="Clarity of communication intent")
    expressiveness: confloat(ge=0.0, le=1.0) = Field(0.5, description="Expressiveness level")
    cognitive_bias_profile: Dict[str, Any] = Field(default_factory=dict, description="Cognitive bias profile")
    communication_style: Dict[str, Any] = Field(default_factory=dict, description="Communication style preferences")

    @validator('cognitive_bias_profile')
    def validate_bias_profile(cls, v):
        """Validate cognitive bias profile structure."""
        required_keys = ['confirmation_bias', 'anchoring_bias', 'availability_bias']
        for key in required_keys:
            if key not in v:
                v[key] = 0.0
            elif not (0.0 <= v[key] <= 1.0):
                raise ValueError(f"{key} must be between 0.0 and 1.0")
        return v

# Emitter schemas
class EmitterBase(BaseModel):
    """Base emitter schema."""
    name: constr(min_length=1, max_length=255) = Field(..., description="Emitter name")
    type: str = Field(..., description="Emitter type/category")

    # Cognitive profile
    intent_clarity: confloat(ge=0.0, le=1.0) = Field(0.5, description="Intent clarity level")
    expressiveness: confloat(ge=0.0, le=1.0) = Field(0.5, description="Expressiveness level")
    cognitive_bias_profile: Dict[str, Any] = Field(default_factory=dict, description="Cognitive bias profile")
    communication_style: Dict[str, Any] = Field(default_factory=dict, description="Communication style")

    # Psychological state
    emotional_state: Dict[str, confloat(ge=0.0, le=1.0)] = Field(
        default_factory=dict,
        description="Emotional state vector"
    )
    confidence_level: confloat(ge=0.0, le=1.0) = Field(0.7, description="Confidence level")
    authority_level: confloat(ge=0.0, le=1.0) = Field(0.5, description="Authority level")

    # Learning parameters
    adaptation_history: List[Dict[str, Any]] = Field(default_factory=list, description="Adaptation history")
    reinforcement_weights: Dict[str, confloat(ge=0.0, le=1.0)] = Field(
        default_factory=dict,
        description="Reinforcement learning weights"
    )

class EmitterCreate(EmitterBase):
    """Schema for creating new emitters."""
    pass

class EmitterUpdate(BaseModel):
    """Schema for updating emitters."""
    name: Optional[constr(min_length=1, max_length=255)] = Field(None, description="Emitter name")
    type: Optional[str] = Field(None, description="Emitter type")
    intent_clarity: Optional[confloat(ge=0.0, le=1.0)] = Field(None, description="Intent clarity")
    expressiveness: Optional[confloat(ge=0.0, le=1.0)] = Field(None, description="Expressiveness")
    confidence_level: Optional[confloat(ge=0.0, le=1.0)] = Field(None, description="Confidence level")
    authority_level: Optional[confloat(ge=0.0, le=1.0)] = Field(None, description="Authority level")
    emotional_state: Optional[Dict[str, confloat(ge=0.0, le=1.0)]] = Field(None, description="Emotional state")
    cognitive_bias_profile: Optional[Dict[str, Any]] = Field(None, description="Bias profile")
    communication_style: Optional[Dict[str, Any]] = Field(None, description="Communication style")

class Emitter(EmitterBase, BaseEntity):
    """Full emitter schema with all fields."""
    pass

# Receiver schemas
class ReceiverBase(BaseModel):
    """Base receiver schema."""
    name: constr(min_length=1, max_length=255) = Field(..., description="Receiver name")
    type: str = Field(..., description="Receiver type/category")

    # Cognitive profile
    openness: confloat(ge=0.0, le=1.0) = Field(0.5, description="Openness to new information")
    cognitive_flexibility: confloat(ge=0.0, le=1.0) = Field(0.5, description="Cognitive flexibility")
    schema_complexity: conint(ge=1, le=100) = Field(10, description="Schema complexity level")

    # Interpretation frameworks
    interpretation_schemas: List[Dict[str, Any]] = Field(default_factory=list, description="Interpretation schemas")
    bias_profile: Dict[str, confloat(ge=0.0, le=1.0)] = Field(default_factory=dict, description="Bias profile")
    expectation_frames: List[Dict[str, Any]] = Field(default_factory=list, description="Expectation frames")

    # Psychological state
    trust_levels: Dict[str, confloat(ge=0.0, le=1.0)] = Field(default_factory=dict, description="Trust levels")
    emotional_resonance: Dict[str, confloat(ge=0.0, le=1.0)] = Field(
        default_factory=dict,
        description="Emotional resonance"
    )

    # Learning parameters
    interpretation_history: List[Dict[str, Any]] = Field(default_factory=list, description="Interpretation history")
    adaptation_weights: Dict[str, confloat(ge=0.0, le=1.0)] = Field(
        default_factory=dict,
        description="Adaptation weights"
    )

    @validator('interpretation_schemas')
    def validate_schemas(cls, v):
        """Validate interpretation schemas structure."""
        for schema in v:
            if 'name' not in schema:
                raise ValueError("Schema must have a name")
            if 'criteria' not in schema:
                schema['criteria'] = {}
        return v

    @validator('expectation_frames')
    def validate_frames(cls, v):
        """Validate expectation frames structure."""
        for frame in v:
            if 'name' not in frame:
                raise ValueError("Frame must have a name")
            if 'criteria' not in frame:
                frame['criteria'] = {}
        return v

class ReceiverCreate(ReceiverBase):
    """Schema for creating new receivers."""
    pass

class ReceiverUpdate(BaseModel):
    """Schema for updating receivers."""
    name: Optional[constr(min_length=1, max_length=255)] = Field(None, description="Receiver name")
    type: Optional[str] = Field(None, description="Receiver type")
    openness: Optional[confloat(ge=0.0, le=1.0)] = Field(None, description="Openness level")
    cognitive_flexibility: Optional[confloat(ge=0.0, le=1.0)] = Field(None, description="Cognitive flexibility")
    schema_complexity: Optional[conint(ge=1, le=100)] = Field(None, description="Schema complexity")
    bias_profile: Optional[Dict[str, confloat(ge=0.0, le=1.0)]] = Field(None, description="Bias profile")
    trust_levels: Optional[Dict[str, confloat(ge=0.0, le=1.0)]] = Field(None, description="Trust levels")

class Receiver(ReceiverBase, BaseEntity):
    """Full receiver schema with all fields."""
    pass

# Signal schemas
class SignalBase(BaseModel):
    """Base signal schema."""
    name: constr(min_length=1, max_length=255) = Field(..., description="Signal name")
    signal_type: SignalType = Field(..., description="Type of signal")
    content: Dict[str, Any] = Field(..., description="Signal content/payload")
    intent: Dict[str, Any] = Field(default_factory=dict, description="Original intent")

    # Distortion parameters
    ambiguity_level: confloat(ge=0.0, le=1.0) = Field(0.0, description="Ambiguity level")
    compression_ratio: confloat(ge=0.1, le=10.0) = Field(1.0, description="Compression ratio")
    noise_profile: Dict[str, confloat(ge=0.0, le=1.0)] = Field(
        default_factory=dict,
        description="Noise profile"
    )

    # Emotional/contextual layers
    emotional_load: confloat(ge=0.0, le=1.0) = Field(0.0, description="Emotional load")
    contextual_markers: Dict[str, Any] = Field(default_factory=dict, description="Contextual markers")
    cultural_context: Dict[str, Any] = Field(default_factory=dict, description="Cultural context")

    # Propagation tracking
    propagation_path: List[Dict[str, Any]] = Field(default_factory=list, description="Propagation path")
    reception_history: List[Dict[str, Any]] = Field(default_factory=list, description="Reception history")

    emitter_id: UUID = Field(..., description="ID of emitting entity")

class SignalCreate(SignalBase):
    """Schema for creating new signals."""
    pass

class SignalUpdate(BaseModel):
    """Schema for updating signals."""
    name: Optional[constr(min_length=1, max_length=255)] = Field(None, description="Signal name")
    signal_type: Optional[SignalType] = Field(None, description="Signal type")
    content: Optional[Dict[str, Any]] = Field(None, description="Signal content")
    ambiguity_level: Optional[confloat(ge=0.0, le=1.0)] = Field(None, description="Ambiguity level")
    compression_ratio: Optional[confloat(ge=0.1, le=10.0)] = Field(None, description="Compression ratio")
    emotional_load: Optional[confloat(ge=0.0, le=1.0)] = Field(None, description="Emotional load")

class Signal(SignalBase, BaseEntity):
    """Full signal schema with all fields."""
    distortion_history: List[Dict[str, Any]] = Field(default_factory=list, description="Distortion history")

# Interpretation schemas
class InterpretationBase(BaseModel):
    """Base interpretation schema."""
    state: InterpretationState = Field(..., description="Interpretation state")
    reconstructed_meaning: Dict[str, Any] = Field(..., description="Reconstructed meaning")
    confidence_score: confloat(ge=0.0, le=1.0) = Field(0.5, description="Confidence score")

    # Processing metadata
    processing_steps: List[Dict[str, Any]] = Field(default_factory=list, description="Processing steps")
    bias_applications: List[Dict[str, Any]] = Field(default_factory=list, description="Bias applications")
    schema_matches: List[Dict[str, Any]] = Field(default_factory=list, description="Schema matches")

    # Misalignment tracking
    misalignment_vector: Dict[str, confloat(ge=0.0, le=1.0)] = Field(
        default_factory=dict,
        description="Misalignment vector"
    )
    semantic_drift: NonNegativeFloat = Field(0.0, description="Semantic drift measure")
    fracture_indicators: Dict[str, Any] = Field(default_factory=dict, description="Fracture indicators")

    # Emotional/cognitive state
    emotional_response: Dict[str, confloat(ge=0.0, le=1.0)] = Field(
        default_factory=dict,
        description="Emotional response"
    )
    cognitive_load: confloat(ge=0.0, le=1.0) = Field(0.0, description="Cognitive load")

    # Temporal tracking
    timestep: NonNegativeInt = Field(..., description="Simulation timestep")
    processing_time: NonNegativeFloat = Field(0.0, description="Processing time")

    # Foreign keys
    receiver_id: UUID = Field(..., description="Receiver ID")
    signal_id: UUID = Field(..., description="Signal ID")
    scenario_id: UUID = Field(..., description="Scenario ID")

class InterpretationCreate(InterpretationBase):
    """Schema for creating new interpretations."""
    pass

class InterpretationUpdate(BaseModel):
    """Schema for updating interpretations."""
    state: Optional[InterpretationState] = Field(None, description="Interpretation state")
    reconstructed_meaning: Optional[Dict[str, Any]] = Field(None, description="Reconstructed meaning")
    confidence_score: Optional[confloat(ge=0.0, le=1.0)] = Field(None, description="Confidence score")
    semantic_drift: Optional[NonNegativeFloat] = Field(None, description="Semantic drift")

class Interpretation(InterpretationBase, BaseEntity):
    """Full interpretation schema with all fields."""
    created_at: datetime = Field(..., description="Creation timestamp")

# Scenario schemas
class ScenarioBase(BaseModel):
    """Base scenario schema."""
    name: constr(min_length=1, max_length=255) = Field(..., description="Scenario name")
    description: Optional[str] = Field(None, description="Scenario description")

    # Configuration
    config: Dict[str, Any] = Field(default_factory=dict, description="Scenario configuration")
    sfl_source: Optional[str] = Field(None, description="SFL source code")

    # Execution parameters
    max_timesteps: conint(ge=1, le=10000) = Field(..., description="Maximum simulation timesteps")

    # Entity assignments
    emitter_ids: List[UUID] = Field(default_factory=list, description="Emitter IDs in scenario")
    receiver_ids: List[UUID] = Field(default_factory=list, description="Receiver IDs in scenario")
    signal_ids: List[UUID] = Field(default_factory=list, description="Signal IDs in scenario")

    @model_validator(mode='after')
    def validate_entity_counts(self):
        """Validate that scenario has minimum required entities."""
        if len(self.emitter_ids) < 1:
            raise ValueError("Scenario must have at least 1 emitter")
        if len(self.receiver_ids) < 1:
            raise ValueError("Scenario must have at least 1 receiver")
        if len(self.signal_ids) < 1:
            raise ValueError("Scenario must have at least 1 signal")

        return self

class ScenarioCreate(ScenarioBase):
    """Schema for creating new scenarios."""
    pass

class ScenarioUpdate(BaseModel):
    """Schema for updating scenarios."""
    name: Optional[constr(min_length=1, max_length=255)] = Field(None, description="Scenario name")
    description: Optional[str] = Field(None, description="Scenario description")
    config: Optional[Dict[str, Any]] = Field(None, description="Scenario configuration")
    max_timesteps: Optional[conint(ge=1, le=10000)] = Field(None, description="Maximum timesteps")
    emitter_ids: Optional[List[UUID]] = Field(None, description="Emitter IDs")
    receiver_ids: Optional[List[UUID]] = Field(None, description="Receiver IDs")
    signal_ids: Optional[List[UUID]] = Field(None, description="Signal IDs")

class Scenario(ScenarioBase, BaseEntity):
    """Full scenario schema with all fields."""
    status: SimulationStatus = Field(..., description="Simulation status")
    current_timestep: NonNegativeInt = Field(0, description="Current timestep")
    global_metrics: Dict[str, Any] = Field(default_factory=dict, description="Global metrics")
    snapshot_history: List[Dict[str, Any]] = Field(default_factory=list, description="Snapshot history")
    started_at: Optional[datetime] = Field(None, description="Simulation start time")
    completed_at: Optional[datetime] = Field(None, description="Simulation completion time")

# Analytics schemas
class AnalyticsSnapshotBase(BaseModel):
    """Base analytics snapshot schema."""
    scenario_id: UUID = Field(..., description="Scenario ID")
    timestep: NonNegativeInt = Field(..., description="Snapshot timestep")
    snapshot_type: str = Field(..., description="Snapshot type")

    # Core metrics
    misalignment_index: confloat(ge=0.0, le=1.0) = Field(0.0, description="Misalignment index")
    semantic_entropy: NonNegativeFloat = Field(0.0, description="Semantic entropy")
    fracture_depth: confloat(ge=0.0, le=1.0) = Field(0.0, description="Fracture depth")
    alignment_half_life: NonNegativeFloat = Field(0.0, description="Alignment half-life")

    # Detailed metrics
    emitter_metrics: Dict[str, Any] = Field(default_factory=dict, description="Emitter metrics")
    receiver_metrics: Dict[str, Any] = Field(default_factory=dict, description="Receiver metrics")
    signal_metrics: Dict[str, Any] = Field(default_factory=dict, description="Signal metrics")
    topology_metrics: Dict[str, Any] = Field(default_factory=dict, description="Topology metrics")

class SimulationBase(BaseModel):
    """Base schema for simulations."""
    scenario_id: UUID = Field(..., description="Scenario ID")
    current_step: NonNegativeInt = Field(0, description="Current simulation step")
    total_steps: conint(gt=0) = Field(..., description="Total simulation steps")
    progress_percentage: confloat(ge=0, le=100) = Field(0.0, description="Progress percentage")

class SimulationCreate(SimulationBase):
    """Schema for creating simulations."""
    pass

class Simulation(SimulationBase, BaseEntity):
    """Full simulation schema."""
    status: SimulationStatus = Field(..., description="Simulation status")
    start_time: datetime = Field(..., description="Start timestamp")
    end_time: Optional[datetime] = Field(None, description="End timestamp")

class SimulationSummary(BaseModel):
    """Summary schema for simulation listings."""
    id: UUID = Field(..., description="Simulation ID")
    scenario_id: UUID = Field(..., description="Scenario ID")
    scenario_name: str = Field(..., description="Scenario name")
    status: SimulationStatus = Field(..., description="Simulation status")
    current_step: int = Field(..., description="Current step")
    total_steps: int = Field(..., description="Total steps")
    progress_percentage: float = Field(..., description="Progress percentage")
    start_time: datetime = Field(..., description="Start time")
    end_time: Optional[datetime] = Field(None, description="End time")
    duration_seconds: Optional[float] = Field(None, description="Duration in seconds")

class AnalyticsSnapshotCreate(AnalyticsSnapshotBase):
    """Schema for creating analytics snapshots."""
    pass

class AnalyticsSnapshot(AnalyticsSnapshotBase, BaseEntity):
    """Full analytics snapshot schema."""
    created_at: datetime = Field(..., description="Creation timestamp")

# SFL compilation schemas
class SFLCompileRequest(BaseModel):
    """Schema for SFL compilation requests."""
    source: str = Field(..., description="SFL source code")
    validate_only: bool = Field(False, description="Only validate, don't execute")

class SFLCompileResponse(BaseModel):
    """Schema for SFL compilation responses."""
    success: bool = Field(..., description="Compilation success")
    scenario: Optional[Scenario] = Field(None, description="Compiled scenario")
    errors: List[str] = Field(default_factory=list, description="Compilation errors")
    warnings: List[str] = Field(default_factory=list, description="Compilation warnings")

# Simulation control schemas
class ScenarioRunRequest(BaseModel):
    """Schema for scenario run requests."""
    scenario_id: UUID = Field(..., description="Scenario ID to run")
    steps: Optional[conint(ge=1, le=1000)] = Field(None, description="Steps to run (None = all remaining)")
    real_time: bool = Field(False, description="Run in real-time mode")

class ScenarioRunResponse(BaseModel):
    """Schema for scenario run responses."""
    success: bool = Field(..., description="Execution success")
    scenario_id: UUID = Field(..., description="Scenario ID")
    steps_executed: int = Field(..., description="Steps executed")
    current_timestep: int = Field(..., description="Current timestep")
    status: SimulationStatus = Field(..., description="Scenario status")

class ScenarioStateResponse(BaseModel):
    """Schema for scenario state queries."""
    scenario: Scenario = Field(..., description="Scenario metadata")
    interpretations: List[Interpretation] = Field(..., description="Current interpretations")
    analytics: Optional[AnalyticsSnapshot] = Field(None, description="Latest analytics")
    timestep: int = Field(..., description="Current timestep")

# Analytics query schemas
class AnalyticsQuery(BaseModel):
    """Schema for analytics queries."""
    scenario_id: UUID = Field(..., description="Scenario ID")
    timestep: Optional[int] = Field(None, description="Specific timestep (None = latest)")
    metrics: List[str] = Field(..., description="Metrics to include")

class AnalyticsResponse(BaseModel):
    """Schema for analytics responses."""
    scenario_id: UUID = Field(..., description="Scenario ID")
    timestep: int = Field(..., description="Timestep")
    metrics: Dict[str, Any] = Field(..., description="Computed metrics")
    snapshots: List[AnalyticsSnapshot] = Field(..., description="Historical snapshots")

# Error response schemas
class ErrorResponse(BaseModel):
    """Standard error response schema."""
    error: str = Field(..., description="Error message")
    error_code: str = Field(..., description="Error code")
    details: Optional[Dict[str, Any]] = Field(None, description="Error details")

class ValidationErrorResponse(BaseModel):
    """Validation error response schema."""
    errors: List[Dict[str, Any]] = Field(..., description="Validation errors")
    error_code: str = Field("VALIDATION_ERROR", description="Error code")

# Bulk operation schemas
class BulkCreateRequest(BaseModel):
    """Schema for bulk create operations."""
    emitters: List[EmitterCreate] = Field(default_factory=list, description="Emitters to create")
    receivers: List[ReceiverCreate] = Field(default_factory=list, description="Receivers to create")
    signals: List[SignalCreate] = Field(default_factory=list, description="Signals to create")

class BulkCreateResponse(BaseModel):
    """Schema for bulk create responses."""
    emitters_created: int = Field(..., description="Number of emitters created")
    receivers_created: int = Field(..., description="Number of receivers created")
    signals_created: int = Field(..., description="Number of signals created")
    errors: List[str] = Field(default_factory=list, description="Creation errors")

# Export/Import schemas
class ExportRequest(BaseModel):
    """Schema for export requests."""
    scenario_id: UUID = Field(..., description="Scenario to export")
    include_history: bool = Field(True, description="Include full history")
    format: Literal["json", "sfl", "csv"] = Field("json", description="Export format")

class ExportResponse(BaseModel):
    """Schema for export responses."""
    scenario_id: UUID = Field(..., description="Exported scenario ID")
    data: Dict[str, Any] = Field(..., description="Exported data")
    format: str = Field(..., description="Export format")

class ImportRequest(BaseModel):
    """Schema for import requests."""
    data: Dict[str, Any] = Field(..., description="Import data")
    format: Literal["json", "sfl"] = Field(..., description="Import format")
    validate_only: bool = Field(False, description="Only validate, don't import")

class ImportResponse(BaseModel):
    """Schema for import responses."""
    success: bool = Field(..., description="Import success")
    scenario: Optional[Scenario] = Field(None, description="Imported scenario")
    errors: List[str] = Field(default_factory=list, description="Import errors")

# List response schemas with pagination
class PaginationInfo(BaseModel):
    """Pagination information schema."""
    page: int = Field(..., description="Current page")
    page_size: int = Field(..., description="Page size")
    total_items: int = Field(..., description="Total items")
    total_pages: int = Field(..., description="Total pages")

class EmitterListResponse(BaseModel):
    """Paginated emitter list response."""
    items: List[Emitter] = Field(..., description="Emitter items")
    pagination: PaginationInfo = Field(..., description="Pagination info")

class ReceiverListResponse(BaseModel):
    """Paginated receiver list response."""
    items: List[Receiver] = Field(..., description="Receiver items")
    pagination: PaginationInfo = Field(..., description="Pagination info")

class SignalListResponse(BaseModel):
    """Paginated signal list response."""
    items: List[Signal] = Field(..., description="Signal items")
    pagination: PaginationInfo = Field(..., description="Pagination info")

class ScenarioListResponse(BaseModel):
    """Paginated scenario list response."""
    items: List[Scenario] = Field(..., description="Scenario items")
    pagination: PaginationInfo = Field(..., description="Pagination info")
