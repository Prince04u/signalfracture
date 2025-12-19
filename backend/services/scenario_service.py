"""
SIGNALFRACTURE Scenario Service
Comprehensive service for scenario management, bulk operations, and data export/import.
Handles complex scenario orchestration and entity relationships.
"""

import logging
from typing import List, Optional, Dict, Any, Tuple
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
import json
import csv
import io
from datetime import datetime, timezone
from pathlib import Path

from ..models import Scenario, Emitter, Receiver, Signal, SimulationStatus
from ..schemas import (
    ScenarioCreate, ScenarioUpdate, Scenario as ScenarioSchema,
    EmitterCreate, ReceiverCreate, SignalCreate,
    BulkCreateRequest, ExportRequest, ExportResponse,
    ImportRequest, ImportResponse
)
from ..db import db_manager, cache_manager
from ..services.emitter_service import emitter_service
from ..services.receiver_service import receiver_service
from ..services.signal_service import signal_service
from ..config import settings

logger = logging.getLogger(__name__)

class ScenarioService:
    """Comprehensive scenario service with bulk operations and data management."""

    def __init__(self):
        self.cache_ttl = settings.CACHE_TTL
        self.bulk_operation_timeout = 300  # 5 minutes

    async def create_scenario(self, db: Session, scenario_data: ScenarioCreate) -> Scenario:
        """Create a new scenario with validation."""
        # Delegate to simulation service
        from .simulation_service import simulation_service
        return await simulation_service.create_scenario(db, scenario_data)

    async def get_scenario(self, db: Session, scenario_id: str) -> Scenario:
        """Get scenario by ID."""
        from .simulation_service import simulation_service
        return await simulation_service.get_scenario(db, scenario_id)

    async def update_scenario(
        self,
        db: Session,
        scenario_id: str,
        scenario_update: ScenarioUpdate
    ) -> Scenario:
        """Update scenario."""
        from .simulation_service import simulation_service
        return await simulation_service.update_scenario(db, scenario_id, scenario_update)

    async def delete_scenario(self, db: Session, scenario_id: str) -> None:
        """Delete scenario."""
        from .simulation_service import simulation_service
        return await simulation_service.delete_scenario(db, scenario_id)

    async def list_scenarios(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 50,
        status: Optional[str] = None,
        search: Optional[str] = None
    ) -> Tuple[List[Scenario], int]:
        """List scenarios with filtering."""
        from .simulation_service import simulation_service
        return await simulation_service.list_scenarios(db, skip, limit, status, search)

    async def bulk_create_entities(
        self,
        db: Session,
        request: BulkCreateRequest,
        background_tasks = None
    ) -> Dict[str, Any]:
        """Bulk create entities for scenarios."""
        try:
            results = {
                'emitters_created': 0,
                'receivers_created': 0,
                'signals_created': 0,
                'errors': []
            }

            # Create emitters
            if request.emitters:
                try:
                    emitters = await emitter_service.bulk_create_emitters(db, request.emitters)
                    results['emitters_created'] = len(emitters)
                except Exception as e:
                    results['errors'].append(f"Emitters creation failed: {str(e)}")

            # Create receivers
            if request.receivers:
                try:
                    receivers = await receiver_service.bulk_create_receivers(db, request.receivers)
                    results['receivers_created'] = len(receivers)
                except Exception as e:
                    results['errors'].append(f"Receivers creation failed: {str(e)}")

            # Create signals
            if request.signals:
                try:
                    signals = await signal_service.bulk_create_signals(db, request.signals)
                    results['signals_created'] = len(signals)
                except Exception as e:
                    results['errors'].append(f"Signals creation failed: {str(e)}")

            # Create default scenario if entities were created
            if (results['emitters_created'] > 0 or results['receivers_created'] > 0 or results['signals_created'] > 0):
                try:
                    await self._create_bulk_scenario(db, request, results)
                except Exception as e:
                    results['errors'].append(f"Scenario creation failed: {str(e)}")

            logger.info(f"Bulk creation completed: {results}")
            return results

        except Exception as e:
            logger.error(f"Bulk creation failed: {e}")
            raise

    async def _create_bulk_scenario(
        self,
        db: Session,
        request: BulkCreateRequest,
        results: Dict[str, Any]
    ):
        """Create a scenario from bulk-created entities."""
        # Get the created entities (this is simplified - in practice would track IDs)
        # For now, create a scenario with placeholder entity counts

        scenario_config = {
            'bulk_created': True,
            'creation_timestamp': datetime.now(timezone.utc).isoformat(),
            'entity_counts': {
                'emitters': results['emitters_created'],
                'receivers': results['receivers_created'],
                'signals': results['signals_created']
            }
        }

        # This would need to be implemented to actually link the created entities
        # For the bulk operation response, we just note the creation
        pass

    async def export_scenario(
        self,
        db: Session,
        request: ExportRequest
    ) -> ExportResponse:
        """Export scenario data."""
        try:
            scenario = await self.get_scenario(db, str(request.scenario_id))

            if request.format == "json":
                data = await self._export_scenario_json(db, scenario, request.include_history)
            elif request.format == "sfl":
                data = await self._export_scenario_sfl(db, scenario, request.include_history)
            elif request.format == "csv":
                data = await self._export_scenario_csv(db, scenario, request.include_history)
            else:
                raise ValueError(f"Unsupported export format: {request.format}")

            return ExportResponse(
                scenario_id=request.scenario_id,
                data=data,
                format=request.format
            )

        except Exception as e:
            logger.error(f"Export failed for scenario {request.scenario_id}: {e}")
            raise

    async def import_scenario(
        self,
        db: Session,
        request: ImportRequest
    ) -> ImportResponse:
        """Import scenario data."""
        try:
            if request.validate_only:
                # Just validate the data
                validation_result = await self._validate_import_data(request.data, request.format)
                return ImportResponse(
                    success=validation_result['valid'],
                    errors=validation_result.get('errors', []),
                    scenario=None
                )

            # Perform actual import
            if request.format == "json":
                scenario = await self._import_scenario_json(db, request.data)
            elif request.format == "sfl":
                scenario = await self._import_scenario_sfl(db, request.data)
            else:
                raise ValueError(f"Unsupported import format: {request.format}")

            return ImportResponse(
                success=True,
                scenario=scenario,
                errors=[]
            )

        except Exception as e:
            logger.error(f"Import failed: {e}")
            return ImportResponse(
                success=False,
                errors=[str(e)],
                scenario=None
            )

    async def _export_scenario_json(
        self,
        db: Session,
        scenario: Scenario,
        include_history: bool
    ) -> Dict[str, Any]:
        """Export scenario as JSON."""
        export_data = {
            'scenario': {
                'id': str(scenario.id),
                'name': scenario.name,
                'description': scenario.description,
                'config': scenario.config,
                'sfl_source': scenario.sfl_source,
                'status': scenario.status.value,
                'current_timestep': scenario.current_timestep,
                'max_timesteps': scenario.max_timesteps,
                'global_metrics': scenario.global_metrics,
                'created_at': scenario.created_at.isoformat(),
                'updated_at': scenario.updated_at.isoformat(),
                'started_at': scenario.started_at.isoformat() if scenario.started_at else None,
                'completed_at': scenario.completed_at.isoformat() if scenario.completed_at else None
            },
            'entities': {
                'emitters': [],
                'receivers': [],
                'signals': []
            }
        }

        # Export emitters
        for emitter_id in scenario.emitter_ids:
            try:
                emitter_data = await emitter_service.export_emitter_data(db, str(emitter_id))
                export_data['entities']['emitters'].append(emitter_data)
            except Exception as e:
                logger.warning(f"Failed to export emitter {emitter_id}: {e}")

        # Export receivers
        for receiver_id in scenario.receiver_ids:
            try:
                receiver_data = await receiver_service.export_receiver_data(db, str(receiver_id))
                export_data['entities']['receivers'].append(receiver_data)
            except Exception as e:
                logger.warning(f"Failed to export receiver {receiver_id}: {e}")

        # Export signals
        for signal_id in scenario.signal_ids:
            try:
                signal_data = await signal_service.export_signal_data(db, str(signal_id))
                export_data['entities']['signals'].append(signal_data)
            except Exception as e:
                logger.warning(f"Failed to export signal {signal_id}: {e}")

        # Include history if requested
        if include_history:
            export_data['history'] = await self._export_scenario_history(db, scenario)

        return export_data

    async def _export_scenario_sfl(
        self,
        db: Session,
        scenario: Scenario,
        include_history: bool
    ) -> str:
        """Export scenario as SFL source code."""
        # This is a simplified SFL export - full implementation would be complex
        sfl_lines = [
            f"SCENARIO {scenario.name.replace(' ', '_')} {{",
            f"DESCRIPTION \"{scenario.description or 'Exported scenario'}\"",
            ""
        ]

        # Add emitters
        for emitter_id in scenario.emitter_ids:
            try:
                emitter = db.query(Emitter).filter(Emitter.id == emitter_id).first()
                if emitter:
                    sfl_lines.extend([
                        f"EMITTER {emitter.name.replace(' ', '_')} AS E{len(sfl_lines)//3} {{",
                        f"INTENT {emitter.intent_clarity}",
                        f"EXPRESSIVENESS {emitter.expressiveness}",
                        "}",
                        ""
                    ])
            except Exception as e:
                logger.warning(f"Failed to export emitter {emitter_id} to SFL: {e}")

        # Add receivers (similar pattern)
        # Add signals (similar pattern)

        sfl_lines.extend([
            f"RUN {{",
            f"STEPS {scenario.max_timesteps}",
            "}",
            "",
            "EXPORT {",
            "METRICS [",
            "\"misalignment_index\",",
            "\"semantic_entropy\",",
            "\"fracture_depth\",",
            "\"alignment_half_life\"",
            "]",
            f"SNAPSHOTS {[i for i in range(0, scenario.current_timestep + 1, max(1, scenario.current_timestep // 10))]}",
            "}",
            "}"
        ])

        return "\n".join(sfl_lines)

    async def _export_scenario_csv(
        self,
        db: Session,
        scenario: Scenario,
        include_history: bool
    ) -> str:
        """Export scenario as CSV data."""
        output = io.StringIO()

        # Export scenario metadata
        writer = csv.writer(output)
        writer.writerow(['Scenario Metadata'])
        writer.writerow(['ID', 'Name', 'Status', 'Current Timestep', 'Max Timesteps'])
        writer.writerow([
            str(scenario.id),
            scenario.name,
            scenario.status.value,
            scenario.current_timestep,
            scenario.max_timesteps
        ])

        writer.writerow([])
        writer.writerow(['Global Metrics'])
        if scenario.global_metrics:
            for key, value in scenario.global_metrics.items():
                writer.writerow([key, value])

        # This is a simplified CSV export - full implementation would export all entities
        return output.getvalue()

    async def _export_scenario_history(
        self,
        db: Session,
        scenario: Scenario
    ) -> Dict[str, Any]:
        """Export scenario execution history."""
        from ..models import Interpretation, AnalyticsSnapshot

        history = {
            'interpretations': [],
            'analytics_snapshots': [],
            'snapshot_history': scenario.snapshot_history
        }

        # Export interpretations
        interpretations = db.query(Interpretation).filter(
            Interpretation.scenario_id == scenario.id
        ).order_by(Interpretation.timestep, Interpretation.created_at).all()

        for interp in interpretations:
            history['interpretations'].append({
                'id': str(interp.id),
                'timestep': interp.timestep,
                'receiver_id': str(interp.receiver_id),
                'signal_id': str(interp.signal_id),
                'state': interp.state.value if hasattr(interp.state, 'value') else str(interp.state),
                'confidence_score': interp.confidence_score,
                'misalignment_vector': interp.misalignment_vector,
                'semantic_drift': interp.semantic_drift,
                'created_at': interp.created_at.isoformat()
            })

        # Export analytics snapshots
        snapshots = db.query(AnalyticsSnapshot).filter(
            AnalyticsSnapshot.scenario_id == scenario.id
        ).order_by(AnalyticsSnapshot.timestep).all()

        for snapshot in snapshots:
            history['analytics_snapshots'].append({
                'timestep': snapshot.timestep,
                'misalignment_index': snapshot.misalignment_index,
                'semantic_entropy': snapshot.semantic_entropy,
                'fracture_depth': snapshot.fracture_depth,
                'alignment_half_life': snapshot.alignment_half_life,
                'created_at': snapshot.created_at.isoformat()
            })

        return history

    async def _validate_import_data(self, data: Dict[str, Any], format: str) -> Dict[str, Any]:
        """Validate import data structure."""
        validation = {
            'valid': True,
            'errors': []
        }

        try:
            if format == "json":
                validation.update(await self._validate_json_import(data))
            elif format == "sfl":
                validation.update(await self._validate_sfl_import(data))
            else:
                validation['valid'] = False
                validation['errors'].append(f"Unsupported format: {format}")

        except Exception as e:
            validation['valid'] = False
            validation['errors'].append(f"Validation failed: {str(e)}")

        return validation

    async def _validate_json_import(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate JSON import data."""
        validation = {'valid': True, 'errors': []}

        # Check required fields
        if 'scenario' not in data:
            validation['valid'] = False
            validation['errors'].append("Missing 'scenario' field")
            return validation

        scenario = data['scenario']

        required_fields = ['name', 'max_timesteps']
        for field in required_fields:
            if field not in scenario:
                validation['valid'] = False
                validation['errors'].append(f"Missing required field: {field}")

        # Validate max_timesteps
        if 'max_timesteps' in scenario and scenario['max_timesteps'] <= 0:
            validation['valid'] = False
            validation['errors'].append("max_timesteps must be positive")

        # Check entities
        if 'entities' in data:
            entities = data['entities']

            if 'emitters' in entities and not isinstance(entities['emitters'], list):
                validation['errors'].append("'emitters' must be a list")

            if 'receivers' in entities and not isinstance(entities['receivers'], list):
                validation['errors'].append("'receivers' must be a list")

            if 'signals' in entities and not isinstance(entities['signals'], list):
                validation['errors'].append("'signals' must be a list")

        return validation

    async def _validate_sfl_import(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate SFL import data."""
        # Simplified SFL validation - would need full SFL parser
        validation = {'valid': True, 'errors': []}

        if 'source' not in data:
            validation['valid'] = False
            validation['errors'].append("Missing 'source' field for SFL import")
            return validation

        source = data['source']

        # Basic checks for SFL structure
        if 'SCENARIO' not in source:
            validation['errors'].append("SFL source must contain SCENARIO declaration")

        if 'RUN' not in source:
            validation['errors'].append("SFL source must contain RUN block")

        # More detailed validation would be implemented here

        return validation

    async def _import_scenario_json(self, db: Session, data: Dict[str, Any]) -> Scenario:
        """Import scenario from JSON data."""
        scenario_data = data['scenario']

        # Create scenario
        scenario_create = ScenarioCreate(
            name=scenario_data['name'],
            description=scenario_data.get('description'),
            config=scenario_data.get('config', {}),
            sfl_source=scenario_data.get('sfl_source'),
            max_timesteps=scenario_data['max_timesteps'],
            emitter_ids=[],  # Will be populated from entities
            receiver_ids=[],
            signal_ids=[]
        )

        scenario = await self.create_scenario(db, scenario_create)

        # Import entities
        if 'entities' in data:
            await self._import_scenario_entities(db, scenario, data['entities'])

        return scenario

    async def _import_scenario_sfl(self, db: Session, data: Dict[str, Any]) -> Scenario:
        """Import scenario from SFL source."""
        # This would require the full SFL compiler
        # For now, create a basic scenario
        source = data['source']

        # Extract basic info from SFL (simplified)
        lines = source.split('\n')
        scenario_name = "Imported_Scenario"

        for line in lines:
            if line.strip().startswith('SCENARIO'):
                # Extract name from SCENARIO declaration
                parts = line.split()
                if len(parts) > 1:
                    scenario_name = parts[1]

        scenario_create = ScenarioCreate(
            name=scenario_name,
            description="Imported from SFL",
            sfl_source=source,
            max_timesteps=100,  # Default
            emitter_ids=[],
            receiver_ids=[],
            signal_ids=[]
        )

        scenario = await self.create_scenario(db, scenario_create)
        return scenario

    async def _import_scenario_entities(
        self,
        db: Session,
        scenario: Scenario,
        entities: Dict[str, List[Dict[str, Any]]]
    ):
        """Import entities for scenario."""
        emitter_ids = []
        receiver_ids = []
        signal_ids = []

        # Import emitters
        if 'emitters' in entities:
            for emitter_data in entities['emitters']:
                try:
                    # Create emitter from data
                    emitter_create = self._create_emitter_from_import_data(emitter_data['emitter'])
                    emitter = await emitter_service.create_emitter(db, emitter_create)
                    emitter_ids.append(emitter.id)
                except Exception as e:
                    logger.warning(f"Failed to import emitter: {e}")

        # Import receivers
        if 'receivers' in entities:
            for receiver_data in entities['receivers']:
                try:
                    receiver_create = self._create_receiver_from_import_data(receiver_data['receiver'])
                    receiver = await receiver_service.create_receiver(db, receiver_create)
                    receiver_ids.append(receiver.id)
                except Exception as e:
                    logger.warning(f"Failed to import receiver: {e}")

        # Import signals
        if 'signals' in entities:
            for signal_data in entities['signals']:
                try:
                    signal_create = self._create_signal_from_import_data(signal_data['signal'])
                    signal = await signal_service.create_signal(db, signal_create)
                    signal_ids.append(signal.id)
                except Exception as e:
                    logger.warning(f"Failed to import signal: {e}")

        # Update scenario with entity IDs
        scenario.emitter_ids = emitter_ids
        scenario.receiver_ids = receiver_ids
        scenario.signal_ids = signal_ids
        db.commit()

    def _create_emitter_from_import_data(self, data: Dict[str, Any]) -> EmitterCreate:
        """Create emitter from import data."""
        return EmitterCreate(
            name=data['name'],
            type=data['type'],
            intent_clarity=data['intent_clarity'],
            expressiveness=data['expressiveness'],
            cognitive_bias_profile=data['cognitive_bias_profile'],
            communication_style=data['communication_style'],
            emotional_state=data['emotional_state'],
            confidence_level=data['confidence_level'],
            authority_level=data['authority_level'],
            adaptation_history=data['adaptation_history'],
            reinforcement_weights=data['reinforcement_weights']
        )

    def _create_receiver_from_import_data(self, data: Dict[str, Any]) -> ReceiverCreate:
        """Create receiver from import data."""
        return ReceiverCreate(
            name=data['name'],
            type=data['type'],
            openness=data['openness'],
            cognitive_flexibility=data['cognitive_flexibility'],
            schema_complexity=data['schema_complexity'],
            interpretation_schemas=data['interpretation_schemas'],
            bias_profile=data['bias_profile'],
            expectation_frames=data['expectation_frames'],
            trust_levels=data['trust_levels'],
            emotional_resonance=data['emotional_resonance'],
            interpretation_history=data['interpretation_history'],
            adaptation_weights=data['adaptation_weights']
        )

    def _create_signal_from_import_data(self, data: Dict[str, Any]) -> SignalCreate:
        """Create signal from import data."""
        return SignalCreate(
            name=data['name'],
            signal_type=data['signal_type'],
            content=data['content'],
            intent=data['intent'],
            ambiguity_level=data['ambiguity_level'],
            compression_ratio=data['compression_ratio'],
            noise_profile=data['noise_profile'],
            emotional_load=data['emotional_load'],
            contextual_markers=data['contextual_markers'],
            cultural_context=data['cultural_context'],
            emitter_id=data['emitter_id']
        )

    async def get_scenario_recommendations(
        self,
        db: Session,
        criteria: Dict[str, Any]
    ) -> List[Scenario]:
        """Get scenario recommendations based on criteria."""
        try:
            # Analyze criteria
            complexity_level = criteria.get('complexity', 'moderate')
            duration_preference = criteria.get('duration', 'medium')
            entity_scale = criteria.get('scale', 'small')

            # Build query based on criteria
            query = db.query(Scenario).filter(Scenario.status != SimulationStatus.FAILED)

            # Filter by complexity (inferred from entity counts)
            if complexity_level == 'low':
                query = query.filter(
                    func.array_length(Scenario.emitter_ids, 1) <= 3,
                    func.array_length(Scenario.receiver_ids, 1) <= 5,
                    func.array_length(Scenario.signal_ids, 1) <= 5
                )
            elif complexity_level == 'high':
                query = query.filter(
                    func.array_length(Scenario.emitter_ids, 1) >= 5,
                    func.array_length(Scenario.receiver_ids, 1) >= 10,
                    func.array_length(Scenario.signal_ids, 1) >= 10
                )

            # Filter by duration
            if duration_preference == 'short':
                query = query.filter(Scenario.max_timesteps <= 50)
            elif duration_preference == 'long':
                query = query.filter(Scenario.max_timesteps >= 200)

            # Order by relevance score
            scenarios = query.limit(20).all()

            # Calculate and sort by recommendation score
            scored_scenarios = []
            for scenario in scenarios:
                score = self._calculate_scenario_recommendation_score(scenario, criteria)
                scored_scenarios.append((scenario, score))

            scored_scenarios.sort(key=lambda x: x[1], reverse=True)

            return [scenario for scenario, score in scored_scenarios[:10]]

        except Exception as e:
            logger.error(f"Failed to get scenario recommendations: {e}")
            return []

    def _calculate_scenario_recommendation_score(self, scenario: Scenario, criteria: Dict[str, Any]) -> float:
        """Calculate recommendation score for a scenario."""
        score = 0.5  # Base score

        # Success rate bonus
        if scenario.status == SimulationStatus.COMPLETED:
            score += 0.3
        elif scenario.status == SimulationStatus.RUNNING:
            score += 0.1

        # Performance bonus based on global metrics
        if scenario.global_metrics:
            misalignment = scenario.global_metrics.get('misalignment_index', 0.5)
            entropy = scenario.global_metrics.get('semantic_entropy', 0.5)

            # Prefer scenarios with moderate complexity (not too chaotic, not too simple)
            complexity_score = 1.0 - abs((misalignment + entropy) / 2 - 0.5)
            score += complexity_score * 0.2

        # Recency bonus (prefer newer scenarios)
        days_since_creation = (datetime.now(timezone.utc) - scenario.created_at).days
        recency_score = max(0, 1.0 - days_since_creation / 365.0)  # Decay over year
        score += recency_score * 0.1

        return min(score, 1.0)

# Service instance
scenario_service = ScenarioService()
