"""
SIGNALFRACTURE Simulation Service
Comprehensive service for orchestrating complex signal interpretation simulations
with scenario management, timestep execution, and performance monitoring.
"""

import asyncio
import logging
from typing import List, Optional, Dict, Any, Tuple, Set
from uuid import UUID, uuid4
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
import json
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
import threading

from fastapi import BackgroundTasks

from ..models import Scenario, SimulationStatus, Interpretation, AnalyticsSnapshot
from ..schemas import (
    ScenarioCreate, ScenarioUpdate, Scenario as ScenarioSchema,
    ScenarioRunRequest, ScenarioRunResponse, ScenarioStateResponse,
    BulkCreateRequest, ExportRequest, ExportResponse,
    ImportRequest, ImportResponse
)
from ..db import db_manager, cache_manager
from ..core.emitter_engine import emitter_engine, emit_signal
from ..core.receiver_engine import receiver_engine, interpret_signal
from ..core.signal_engine import signal_engine, process_signal
from ..config import settings

logger = logging.getLogger(__name__)

class SimulationService:
    """Comprehensive simulation service for managing complex signal interpretation scenarios."""

    def __init__(self):
        self.active_simulations: Dict[str, asyncio.Task] = {}
        self.simulation_lock = asyncio.Lock()
        self.executor = ThreadPoolExecutor(max_workers=settings.SIMULATION_BATCH_SIZE)
        self.performance_monitor = SimulationPerformanceMonitor()

    async def create_scenario(self, db: Session, scenario_data: ScenarioCreate) -> Scenario:
        """Create a new simulation scenario."""
        try:
            # Validate scenario data
            await self._validate_scenario_data(scenario_data)

            # Create scenario instance
            scenario = Scenario(
                name=scenario_data.name,
                description=scenario_data.description,
                config=scenario_data.config or {},
                sfl_source=scenario_data.sfl_source,
                max_timesteps=scenario_data.max_timesteps,
                emitter_ids=scenario_data.emitter_ids,
                receiver_ids=scenario_data.receiver_ids,
                signal_ids=scenario_data.signal_ids,
                status=SimulationStatus.CREATED
            )

            # Add to database
            db.add(scenario)
            db.commit()
            db.refresh(scenario)

            # Initialize scenario analytics
            await self._initialize_scenario_analytics(db, scenario)

            logger.info(f"Created scenario: {scenario.name} (ID: {scenario.id})")
            return scenario

        except Exception as e:
            db.rollback()
            logger.error(f"Failed to create scenario: {e}")
            raise

    async def get_scenario(self, db: Session, scenario_id: str) -> Scenario:
        """Get scenario by ID."""
        scenario = db.query(Scenario).filter(Scenario.id == scenario_id).first()
        if not scenario:
            raise ValueError(f"Scenario not found: {scenario_id}")
        return scenario

    async def update_scenario(
        self,
        db: Session,
        scenario_id: str,
        scenario_update: ScenarioUpdate
    ) -> Scenario:
        """Update scenario."""
        try:
            scenario = await self.get_scenario(db, scenario_id)

            # Validate update (can't update running scenarios)
            if scenario.status == SimulationStatus.RUNNING:
                raise ValueError("Cannot update running scenario")

            # Apply updates
            update_data = scenario_update.dict(exclude_unset=True)
            for field, value in update_data.items():
                if hasattr(scenario, field):
                    setattr(scenario, field, value)

            scenario.updated_at = datetime.now(timezone.utc)
            db.commit()
            db.refresh(scenario)

            logger.info(f"Updated scenario: {scenario.name} (ID: {scenario.id})")
            return scenario

        except Exception as e:
            db.rollback()
            logger.error(f"Failed to update scenario {scenario_id}: {e}")
            raise

    async def delete_scenario(self, db: Session, scenario_id: str) -> None:
        """Delete scenario."""
        try:
            scenario = await self.get_scenario(db, scenario_id)

            # Can't delete running scenarios
            if scenario.status == SimulationStatus.RUNNING:
                raise ValueError("Cannot delete running scenario")

            # Soft delete
            db.delete(scenario)
            db.commit()

            logger.info(f"Deleted scenario: {scenario.name} (ID: {scenario.id})")

        except Exception as e:
            db.rollback()
            logger.error(f"Failed to delete scenario {scenario_id}: {e}")
            raise

    async def list_scenarios(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 50,
        status: Optional[str] = None,
        search: Optional[str] = None
    ) -> Tuple[List[Scenario], int]:
        """List scenarios with filtering."""
        query = db.query(Scenario)

        if status:
            query = query.filter(Scenario.status == SimulationStatus(status))

        if search:
            search_filter = f"%{search}%"
            query = query.filter(
                or_(
                    Scenario.name.ilike(search_filter),
                    Scenario.description.ilike(search_filter)
                )
            )

        total_count = query.count()
        scenarios = query.order_by(desc(Scenario.created_at)).offset(skip).limit(limit).all()

        return scenarios, total_count

    async def run_scenario(
        self,
        db: Session,
        request: ScenarioRunRequest,
        background_tasks: BackgroundTasks
    ) -> ScenarioRunResponse:
        """Run a scenario simulation."""
        async with self.simulation_lock:
            scenario = await self.get_scenario(db, str(request.scenario_id))

            # Validate scenario can be run
            if scenario.status == SimulationStatus.RUNNING:
                raise ValueError("Scenario is already running")

            if scenario.status == SimulationStatus.COMPLETED:
                raise ValueError("Scenario is already completed")

            # Update scenario status
            scenario.status = SimulationStatus.RUNNING
            scenario.started_at = datetime.now(timezone.utc)
            db.commit()

            # Start simulation in background
            simulation_task = asyncio.create_task(
                self._run_simulation_loop(db, scenario, request.steps)
            )
            self.active_simulations[str(scenario.id)] = simulation_task

            # Add cleanup task
            background_tasks.add_task(self._cleanup_simulation, str(scenario.id))

            return ScenarioRunResponse(
                success=True,
                scenario_id=request.scenario_id,
                steps_executed=0,
                current_timestep=scenario.current_timestep,
                status=scenario.status
            )

    async def get_scenario_state(
        self,
        db: Session,
        scenario_id: str,
        timestep: int
    ) -> ScenarioStateResponse:
        """Get scenario state at specific timestep."""
        scenario = await self.get_scenario(db, scenario_id)

        # Get interpretations for this timestep
        interpretations = db.query(Interpretation).filter(
            and_(
                Interpretation.scenario_id == scenario.id,
                Interpretation.timestep == timestep
            )
        ).all()

        # Get latest analytics
        analytics = db.query(AnalyticsSnapshot).filter(
            and_(
                AnalyticsSnapshot.scenario_id == scenario.id,
                AnalyticsSnapshot.timestep <= timestep
            )
        ).order_by(desc(AnalyticsSnapshot.timestep)).first()

        return ScenarioStateResponse(
            scenario=scenario,
            interpretations=interpretations,
            analytics=analytics,
            timestep=timestep
        )

    async def _run_simulation_loop(
        self,
        db: Session,
        scenario: Scenario,
        max_steps: Optional[int] = None
    ):
        """Main simulation execution loop."""
        try:
            logger.info(f"Starting simulation for scenario: {scenario.name}")

            steps_to_run = max_steps or (scenario.max_timesteps - scenario.current_timestep)

            for step in range(steps_to_run):
                current_timestep = scenario.current_timestep + 1

                # Check if scenario should stop
                if current_timestep > scenario.max_timesteps:
                    break

                # Execute simulation step
                await self._execute_simulation_step(db, scenario, current_timestep)

                # Update scenario progress
                scenario.current_timestep = current_timestep
                db.commit()

                # Small delay to prevent overwhelming the system
                await asyncio.sleep(0.01)

            # Mark scenario as completed
            scenario.status = SimulationStatus.COMPLETED
            scenario.completed_at = datetime.now(timezone.utc)
            db.commit()

            logger.info(f"Simulation completed for scenario: {scenario.name}")

        except Exception as e:
            logger.error(f"Simulation failed for scenario {scenario.name}: {e}")

            # Mark scenario as failed
            scenario.status = SimulationStatus.FAILED
            db.commit()

    async def _execute_simulation_step(
        self,
        db: Session,
        scenario: Scenario,
        timestep: int
    ):
        """Execute a single simulation step."""
        try:
            # Get scenario entities
            emitters = await self._get_scenario_emitters(db, scenario)
            receivers = await self._get_scenario_receivers(db, scenario)
            signals = await self._get_scenario_signals(db, scenario)

            # Step 1: Emitters generate signals
            emitted_signals = await self._execute_emission_phase(
                db, scenario, emitters, timestep
            )

            # Step 2: Process signals through the signal engine
            processed_signals = await self._execute_signal_processing_phase(
                db, scenario, emitted_signals, timestep
            )

            # Step 3: Receivers interpret signals
            interpretations = await self._execute_interpretation_phase(
                db, scenario, receivers, processed_signals, timestep
            )

            # Step 4: Update analytics
            await self._execute_analytics_phase(db, scenario, interpretations, timestep)

            # Step 5: Update global metrics
            await self._update_scenario_metrics(db, scenario, interpretations)

            # Record step performance
            await self.performance_monitor.record_simulation_step(
                str(scenario.id), timestep, len(interpretations), time.time()
            )

        except Exception as e:
            logger.error(f"Failed to execute simulation step {timestep}: {e}")
            raise

    async def _execute_emission_phase(
        self,
        db: Session,
        scenario: Scenario,
        emitters: List,
        timestep: int
    ) -> List:
        """Execute the signal emission phase."""
        emitted_signals = []

        # Determine emission strategy based on scenario config
        emission_strategy = scenario.config.get('emission_strategy', 'sequential')

        if emission_strategy == 'parallel':
            # Emit signals in parallel
            emission_tasks = []
            for emitter in emitters:
                task = self._emit_signal_for_emitter(db, scenario, emitter, timestep)
                emission_tasks.append(task)

            emission_results = await asyncio.gather(*emission_tasks, return_exceptions=True)

            for result in emission_results:
                if isinstance(result, Exception):
                    logger.warning(f"Emission failed: {result}")
                else:
                    emitted_signals.extend(result)

        else:  # sequential
            # Emit signals sequentially
            for emitter in emitters:
                try:
                    signals = await self._emit_signal_for_emitter(db, scenario, emitter, timestep)
                    emitted_signals.extend(signals)
                except Exception as e:
                    logger.warning(f"Emission failed for emitter {emitter.name}: {e}")

        return emitted_signals

    async def _emit_signal_for_emitter(
        self,
        db: Session,
        scenario: Scenario,
        emitter,
        timestep: int
    ) -> List:
        """Emit signals for a specific emitter."""
        signals = []

        # Get emitter's assigned signals
        emitter_signals = [s for s in scenario.signal_ids if str(s) in [str(sig.id) for sig in emitter.signals]]

        for signal_id in emitter_signals:
            signal = db.query(Signal).filter(Signal.id == signal_id).first()
            if signal:
                # Determine emission context
                emission_context = self._create_emission_context(scenario, emitter, signal, timestep)

                # Emit signal using emitter engine
                try:
                    emitted_signal = await emit_signal(
                        emitter, str(scenario.id), timestep, **emission_context
                    )

                    # Save emitted signal
                    db.add(emitted_signal)
                    signals.append(emitted_signal)

                except Exception as e:
                    logger.warning(f"Failed to emit signal {signal.name}: {e}")

        db.commit()
        return signals

    def _create_emission_context(
        self,
        scenario: Scenario,
        emitter,
        signal,
        timestep: int
    ) -> Dict[str, Any]:
        """Create emission context based on scenario configuration."""
        context = {}

        # Get cognitive state from scenario config
        cognitive_states = scenario.config.get('emitter_cognitive_states', {})
        emitter_key = str(emitter.id)
        if emitter_key in cognitive_states:
            context['cognitive_state'] = cognitive_states[emitter_key]
        else:
            # Default cognitive state based on timestep
            context['cognitive_state'] = 'focused' if timestep % 10 != 0 else 'creative'

        # Get communication intent
        communication_intents = scenario.config.get('communication_intents', {})
        if emitter_key in communication_intents:
            context['communication_intent'] = communication_intents[emitter_key]
        else:
            # Cycle through intents
            intents = ['inform', 'clarify', 'persuade', 'express_emotion']
            context['communication_intent'] = intents[timestep % len(intents)]

        # Add audience profile
        context['audience_profile'] = scenario.config.get('audience_profile', {})

        # Add environmental factors
        context['environmental_factors'] = scenario.config.get('environmental_factors', {})

        return context

    async def _execute_signal_processing_phase(
        self,
        db: Session,
        scenario: Scenario,
        signals: List,
        timestep: int
    ) -> List:
        """Execute signal processing phase."""
        processed_signals = []

        # Get processing configuration
        processing_config = scenario.config.get('signal_processing', {})

        # Apply transformations if specified
        transformations = processing_config.get('transformations', [])

        # Process signals (potentially in parallel)
        processing_tasks = []
        for signal in signals:
            task = self._process_signal(db, scenario, signal, timestep, transformations)
            processing_tasks.append(task)

        # Execute in batches to avoid overwhelming
        batch_size = settings.SIMULATION_BATCH_SIZE
        for i in range(0, len(processing_tasks), batch_size):
            batch = processing_tasks[i:i + batch_size]
            batch_results = await asyncio.gather(*batch, return_exceptions=True)

            for result in batch_results:
                if isinstance(result, Exception):
                    logger.warning(f"Signal processing failed: {result}")
                else:
                    processed_signals.append(result)

        return processed_signals

    async def _process_signal(
        self,
        db: Session,
        scenario: Scenario,
        signal,
        timestep: int,
        transformations: List = None
    ):
        """Process a single signal."""
        try:
            # Process signal through signal engine
            processed_signal = await process_signal(
                signal, str(scenario.id), timestep, transformations
            )

            # Update signal in database
            db.merge(processed_signal)
            db.commit()

            return processed_signal

        except Exception as e:
            logger.error(f"Signal processing failed for signal {signal.name}: {e}")
            return signal  # Return original signal on failure

    async def _execute_interpretation_phase(
        self,
        db: Session,
        scenario: Scenario,
        receivers: List,
        signals: List,
        timestep: int
    ) -> List[Interpretation]:
        """Execute the interpretation phase."""
        interpretations = []

        # Create all receiver-signal pairs
        interpretation_tasks = []
        for receiver in receivers:
            for signal in signals:
                task = self._interpret_signal_for_receiver(
                    db, scenario, receiver, signal, timestep
                )
                interpretation_tasks.append(task)

        # Execute interpretations (potentially in parallel)
        batch_size = settings.SIMULATION_BATCH_SIZE
        for i in range(0, len(interpretation_tasks), batch_size):
            batch = interpretation_tasks[i:i + batch_size]
            batch_results = await asyncio.gather(*batch, return_exceptions=True)

            for result in batch_results:
                if isinstance(result, Exception):
                    logger.warning(f"Interpretation failed: {result}")
                else:
                    interpretations.append(result)
                    db.add(result)

        db.commit()
        return interpretations

    async def _interpret_signal_for_receiver(
        self,
        db: Session,
        scenario: Scenario,
        receiver,
        signal,
        timestep: int
    ) -> Interpretation:
        """Interpret a signal for a specific receiver."""
        # Create interpretation context
        interpretation_context = self._create_interpretation_context(scenario, receiver, signal, timestep)

        # Interpret signal using receiver engine
        interpretation = await interpret_signal(
            receiver, signal, str(scenario.id), timestep, **interpretation_context
        )

        return interpretation

    def _create_interpretation_context(
        self,
        scenario: Scenario,
        receiver,
        signal,
        timestep: int
    ) -> Dict[str, Any]:
        """Create interpretation context."""
        context = {}

        # Get cognitive load from scenario config
        cognitive_loads = scenario.config.get('receiver_cognitive_loads', {})
        receiver_key = str(receiver.id)
        if receiver_key in cognitive_loads:
            context['cognitive_load'] = cognitive_loads[receiver_key]
        else:
            # Vary cognitive load based on timestep
            context['cognitive_load'] = 'moderate' if timestep % 5 != 0 else 'high'

        # Get trust level
        trust_levels = scenario.config.get('receiver_trust_levels', {})
        if receiver_key in trust_levels:
            context['trust_level'] = trust_levels[receiver_key]
        else:
            context['trust_level'] = 'moderate_trust'

        # Set processing capacity
        context['processing_capacity'] = 1.0  # Full capacity by default

        # Add attention level
        attention_levels = scenario.config.get('attention_levels', {})
        if receiver_key in attention_levels:
            context['attention_level'] = attention_levels[receiver_key]
        else:
            context['attention_level'] = 1.0

        # Add environmental distractions
        context['environmental_distractions'] = scenario.config.get('environmental_distractions', {})

        # Add social context
        context['social_context'] = scenario.config.get('social_context', {})

        # Add temporal pressure
        context['temporal_pressure'] = scenario.config.get('temporal_pressure', 0.0)

        return context

    async def _execute_analytics_phase(
        self,
        db: Session,
        scenario: Scenario,
        interpretations: List[Interpretation],
        timestep: int
    ):
        """Execute analytics computation phase."""
        try:
            # Create analytics snapshot
            analytics_snapshot = await self._compute_analytics_snapshot(
                db, scenario, interpretations, timestep
            )

            # Save analytics
            db.add(analytics_snapshot)
            db.commit()

        except Exception as e:
            logger.error(f"Analytics phase failed: {e}")

    async def _compute_analytics_snapshot(
        self,
        db: Session,
        scenario: Scenario,
        interpretations: List[Interpretation],
        timestep: int
    ) -> AnalyticsSnapshot:
        """Compute analytics snapshot for current timestep."""
        # Calculate misalignment index
        misalignment_index = await self._calculate_misalignment_index(interpretations)

        # Calculate semantic entropy
        semantic_entropy = await self._calculate_semantic_entropy(interpretations)

        # Calculate fracture depth
        fracture_depth = await self._calculate_fracture_depth(interpretations)

        # Calculate alignment half-life
        alignment_half_life = await self._calculate_alignment_half_life(scenario, timestep)

        # Get detailed metrics
        emitter_metrics = await self._calculate_emitter_metrics(db, scenario, interpretations)
        receiver_metrics = await self._calculate_receiver_metrics(db, scenario, interpretations)
        signal_metrics = await self._calculate_signal_metrics(db, scenario, interpretations)
        topology_metrics = await self._calculate_topology_metrics(db, scenario, interpretations)

        return AnalyticsSnapshot(
            scenario_id=scenario.id,
            timestep=timestep,
            snapshot_type="timestep",
            misalignment_index=misalignment_index,
            semantic_entropy=semantic_entropy,
            fracture_depth=fracture_depth,
            alignment_half_life=alignment_half_life,
            emitter_metrics=emitter_metrics,
            receiver_metrics=receiver_metrics,
            signal_metrics=signal_metrics,
            topology_metrics=topology_metrics
        )

    async def _calculate_misalignment_index(self, interpretations: List[Interpretation]) -> float:
        """Calculate overall misalignment index."""
        if not interpretations:
            return 0.0

        total_misalignment = sum(
            interp.misalignment_vector.get('overall', 0) for interp in interpretations
        )

        return total_misalignment / len(interpretations)

    async def _calculate_semantic_entropy(self, interpretations: List[Interpretation]) -> float:
        """Calculate semantic entropy across interpretations."""
        if not interpretations:
            return 0.0

        # Calculate distribution of interpretation states
        state_counts = {}
        for interp in interpretations:
            state = interp.state.value if hasattr(interp.state, 'value') else str(interp.state)
            state_counts[state] = state_counts.get(state, 0) + 1

        # Calculate entropy
        total = len(interpretations)
        entropy = 0.0

        for count in state_counts.values():
            probability = count / total
            entropy -= probability * math.log2(probability)

        # Normalize to 0-1 range (max entropy for 5 states would be ~2.32)
        return min(entropy / 3.0, 1.0)

    async def _calculate_fracture_depth(self, interpretations: List[Interpretation]) -> float:
        """Calculate meaning fracture depth."""
        if not interpretations:
            return 0.0

        fracture_indicators = [
            interp.fracture_indicators.get('fracture_risk', 0) for interp in interpretations
        ]

        avg_fracture_risk = sum(fracture_indicators) / len(fracture_indicators)

        # Also consider semantic drift
        semantic_drifts = [interp.semantic_drift for interp in interpretations]
        avg_drift = sum(semantic_drifts) / len(semantic_drifts)

        # Combine fracture risk and drift
        fracture_depth = (avg_fracture_risk + avg_drift) / 2

        return min(fracture_depth, 1.0)

    async def _calculate_alignment_half_life(self, scenario: Scenario, timestep: int) -> float:
        """Calculate alignment half-life for the scenario."""
        # Simplified calculation based on scenario duration
        if timestep <= 1:
            return float('inf')  # Infinite half-life at start

        # Get historical analytics
        # This would query the database for historical snapshots
        # For now, use a simplified model

        # Assume alignment decays exponentially
        decay_rate = scenario.config.get('alignment_decay_rate', 0.1)
        half_life = math.log(2) / decay_rate

        # Adjust based on current timestep
        time_factor = min(timestep / scenario.max_timesteps, 1.0)
        adjusted_half_life = half_life * (1 - time_factor * 0.5)

        return max(adjusted_half_life, 1.0)

    async def _calculate_emitter_metrics(self, db: Session, scenario: Scenario, interpretations: List[Interpretation]) -> Dict[str, Any]:
        """Calculate emitter-specific metrics."""
        metrics = {}

        for emitter_id in scenario.emitter_ids:
            emitter_interpretations = [
                interp for interp in interpretations
                if str(interp.signal.emitter_id) == str(emitter_id)
            ]

            if emitter_interpretations:
                avg_misalignment = sum(
                    interp.misalignment_vector.get('overall', 0)
                    for interp in emitter_interpretations
                ) / len(emitter_interpretations)

                avg_confidence = sum(
                    interp.confidence_score for interp in emitter_interpretations
                ) / len(emitter_interpretations)

                metrics[str(emitter_id)] = {
                    'signal_count': len(emitter_interpretations),
                    'avg_misalignment': avg_misalignment,
                    'avg_confidence': avg_confidence,
                    'communication_effectiveness': 1.0 - avg_misalignment
                }

        return metrics

    async def _calculate_receiver_metrics(self, db: Session, scenario: Scenario, interpretations: List[Interpretation]) -> Dict[str, Any]:
        """Calculate receiver-specific metrics."""
        metrics = {}

        for receiver_id in scenario.receiver_ids:
            receiver_interpretations = [
                interp for interp in interpretations
                if str(interp.receiver_id) == str(receiver_id)
            ]

            if receiver_interpretations:
                avg_confidence = sum(
                    interp.confidence_score for interp in receiver_interpretations
                ) / len(receiver_interpretations)

                fracture_rate = sum(
                    1 for interp in receiver_interpretations
                    if interp.fracture_indicators.get('fracture_risk', 0) > 0.5
                ) / len(receiver_interpretations)

                interpretation_consistency = await self._calculate_interpretation_consistency(
                    receiver_interpretations
                )

                metrics[str(receiver_id)] = {
                    'interpretation_count': len(receiver_interpretations),
                    'avg_confidence': avg_confidence,
                    'fracture_rate': fracture_rate,
                    'interpretation_consistency': interpretation_consistency
                }

        return metrics

    async def _calculate_signal_metrics(self, db: Session, scenario: Scenario, interpretations: List[Interpretation]) -> Dict[str, Any]:
        """Calculate signal-specific metrics."""
        metrics = {}

        for signal_id in scenario.signal_ids:
            signal_interpretations = [
                interp for interp in interpretations
                if str(interp.signal_id) == str(signal_id)
            ]

            if signal_interpretations:
                avg_misalignment = sum(
                    interp.misalignment_vector.get('overall', 0)
                    for interp in signal_interpretations
                ) / len(signal_interpretations)

                interpretation_variance = await self._calculate_interpretation_variance(
                    signal_interpretations
                )

                signal_resilience = 1.0 - avg_misalignment

                metrics[str(signal_id)] = {
                    'interpretation_count': len(signal_interpretations),
                    'avg_misalignment': avg_misalignment,
                    'interpretation_variance': interpretation_variance,
                    'signal_resilience': signal_resilience
                }

        return metrics

    async def _calculate_topology_metrics(self, db: Session, scenario: Scenario, interpretations: List[Interpretation]) -> Dict[str, Any]:
        """Calculate topology-related metrics."""
        # Calculate communication network density
        total_possible_connections = len(scenario.emitter_ids) * len(scenario.receiver_ids)
        actual_connections = len(set(
            (str(interp.signal.emitter_id), str(interp.receiver_id))
            for interp in interpretations
        ))

        network_density = actual_connections / max(total_possible_connections, 1)

        # Calculate information flow efficiency
        successful_interpretations = sum(
            1 for interp in interpretations if interp.confidence_score > 0.6
        )
        flow_efficiency = successful_interpretations / max(len(interpretations), 1)

        # Calculate cascade effects (simplified)
        high_misalignment_count = sum(
            1 for interp in interpretations
            if interp.misalignment_vector.get('overall', 0) > 0.7
        )
        cascade_potential = high_misalignment_count / max(len(interpretations), 1)

        return {
            'network_density': network_density,
            'flow_efficiency': flow_efficiency,
            'cascade_potential': cascade_potential,
            'communication_complexity': len(scenario.emitter_ids) * len(scenario.receiver_ids)
        }

    async def _calculate_interpretation_consistency(self, interpretations: List[Interpretation]) -> float:
        """Calculate consistency of interpretations."""
        if len(interpretations) < 2:
            return 1.0

        # Calculate variance in confidence scores
        confidences = [interp.confidence_score for interp in interpretations]
        mean_confidence = sum(confidences) / len(confidences)
        variance = sum((c - mean_confidence) ** 2 for c in confidences) / len(confidences)

        # Convert variance to consistency (lower variance = higher consistency)
        consistency = 1.0 - min(variance * 4, 1.0)  # Scale variance for 0-1 range

        return consistency

    async def _calculate_interpretation_variance(self, interpretations: List[Interpretation]) -> float:
        """Calculate variance in interpretations of the same signal."""
        if len(interpretations) < 2:
            return 0.0

        # Calculate variance in misalignment vectors
        misalignments = [interp.misalignment_vector.get('overall', 0) for interp in interpretations]
        mean_misalignment = sum(misalignments) / len(misalignments)
        variance = sum((m - mean_misalignment) ** 2 for m in misalignments) / len(misalignments)

        return variance

    async def _update_scenario_metrics(self, db: Session, scenario: Scenario, interpretations: List[Interpretation]):
        """Update scenario global metrics."""
        # Calculate current metrics
        current_misalignment = await self._calculate_misalignment_index(interpretations)
        current_entropy = await self._calculate_semantic_entropy(interpretations)
        current_fracture = await self._calculate_fracture_depth(interpretations)

        # Update global metrics with exponential moving average
        alpha = 0.1  # Smoothing factor

        if scenario.global_metrics:
            # Update existing metrics
            scenario.global_metrics['misalignment_index'] = (
                scenario.global_metrics.get('misalignment_index', current_misalignment) * (1 - alpha) +
                current_misalignment * alpha
            )
            scenario.global_metrics['semantic_entropy'] = (
                scenario.global_metrics.get('semantic_entropy', current_entropy) * (1 - alpha) +
                current_entropy * alpha
            )
            scenario.global_metrics['fracture_depth'] = (
                scenario.global_metrics.get('fracture_depth', current_fracture) * (1 - alpha) +
                current_fracture * alpha
            )
        else:
            # Initialize metrics
            scenario.global_metrics = {
                'misalignment_index': current_misalignment,
                'semantic_entropy': current_entropy,
                'fracture_depth': current_fracture,
                'total_interpretations': len(interpretations),
                'avg_confidence': sum(i.confidence_score for i in interpretations) / max(len(interpretations), 1)
            }

        # Update total interpretations
        scenario.global_metrics['total_interpretations'] = (
            scenario.global_metrics.get('total_interpretations', 0) + len(interpretations)
        )

    async def _initialize_scenario_analytics(self, db: Session, scenario: Scenario):
        """Initialize analytics for a new scenario."""
        # Create initial analytics snapshot
        initial_snapshot = AnalyticsSnapshot(
            scenario_id=scenario.id,
            timestep=0,
            snapshot_type="initialization",
            misalignment_index=0.0,
            semantic_entropy=0.0,
            fracture_depth=0.0,
            alignment_half_life=float('inf'),
            emitter_metrics={},
            receiver_metrics={},
            signal_metrics={},
            topology_metrics={
                'network_density': 0.0,
                'flow_efficiency': 0.0,
                'cascade_potential': 0.0,
                'communication_complexity': len(scenario.emitter_ids) * len(scenario.receiver_ids)
            }
        )

        db.add(initial_snapshot)
        db.commit()

    async def _get_scenario_emitters(self, db: Session, scenario: Scenario):
        """Get emitters for scenario."""
        from ..models import Emitter
        emitters = db.query(Emitter).filter(
            and_(Emitter.id.in_(scenario.emitter_ids), Emitter.is_active == True)
        ).all()
        return emitters

    async def _get_scenario_receivers(self, db: Session, scenario: Scenario):
        """Get receivers for scenario."""
        from ..models import Receiver
        receivers = db.query(Receiver).filter(
            and_(Receiver.id.in_(scenario.receiver_ids), Receiver.is_active == True)
        ).all()
        return receivers

    async def _get_scenario_signals(self, db: Session, scenario: Scenario):
        """Get signals for scenario."""
        from ..models import Signal
        signals = db.query(Signal).filter(
            and_(Signal.id.in_(scenario.signal_ids), Signal.is_active == True)
        ).all()
        return signals

    async def _validate_scenario_data(self, scenario_data: ScenarioCreate):
        """Validate scenario creation data."""
        if len(scenario_data.emitter_ids) == 0:
            raise ValueError("Scenario must have at least one emitter")

        if len(scenario_data.receiver_ids) == 0:
            raise ValueError("Scenario must have at least one receiver")

        if len(scenario_data.signal_ids) == 0:
            raise ValueError("Scenario must have at least one signal")

        if scenario_data.max_timesteps <= 0:
            raise ValueError("Maximum timesteps must be positive")

    async def _cleanup_simulation(self, scenario_id: str):
        """Clean up completed simulation."""
        if scenario_id in self.active_simulations:
            del self.active_simulations[scenario_id]

    async def start_runner(self):
        """Start the simulation runner service."""
        logger.info("Simulation runner started")

    async def get_active_simulations(self) -> List[str]:
        """Get list of active simulation IDs."""
        return list(self.active_simulations.keys())

    async def cancel_simulation(self, scenario_id: str) -> bool:
        """Cancel a running simulation."""
        if scenario_id in self.active_simulations:
            self.active_simulations[scenario_id].cancel()
            del self.active_simulations[scenario_id]
            return True
        return False

class SimulationPerformanceMonitor:
    """Monitor simulation performance and collect metrics."""

    def __init__(self):
        self.step_metrics: Dict[str, List[Dict[str, Any]]] = {}
        self.simulation_metrics: Dict[str, Dict[str, Any]] = {}

    async def record_simulation_step(
        self,
        scenario_id: str,
        timestep: int,
        interpretation_count: int,
        step_duration: float
    ):
        """Record metrics for a simulation step."""
        if scenario_id not in self.step_metrics:
            self.step_metrics[scenario_id] = []

        step_record = {
            'timestep': timestep,
            'interpretation_count': interpretation_count,
            'step_duration': step_duration,
            'throughput': interpretation_count / max(step_duration, 0.001),
            'timestamp': time.time()
        }

        self.step_metrics[scenario_id].append(step_record)

        # Keep only recent steps
        if len(self.step_metrics[scenario_id]) > 1000:
            self.step_metrics[scenario_id] = self.step_metrics[scenario_id][-1000:]

    async def get_simulation_performance(self, scenario_id: str) -> Dict[str, Any]:
        """Get performance metrics for a simulation."""
        if scenario_id not in self.step_metrics:
            return {'error': 'No performance data available'}

        steps = self.step_metrics[scenario_id]
        if not steps:
            return {'error': 'No performance data available'}

        # Calculate aggregate metrics
        total_steps = len(steps)
        total_duration = sum(step['step_duration'] for step in steps)
        total_interpretations = sum(step['interpretation_count'] for step in steps)
        avg_throughput = total_interpretations / max(total_duration, 0.001)

        # Calculate trends
        if total_steps > 1:
            recent_steps = steps[-min(10, total_steps):]
            recent_duration = sum(step['step_duration'] for step in recent_steps)
            recent_interpretations = sum(step['interpretation_count'] for step in recent_steps)
            recent_throughput = recent_interpretations / max(recent_duration, 0.001)

            throughput_trend = recent_throughput - (total_interpretations / total_steps / max(total_duration / total_steps, 0.001))
        else:
            throughput_trend = 0.0

        return {
            'total_steps': total_steps,
            'total_duration': total_duration,
            'total_interpretations': total_interpretations,
            'average_throughput': avg_throughput,
            'throughput_trend': throughput_trend,
            'average_step_duration': total_duration / total_steps,
            'performance_rating': 'excellent' if avg_throughput > 100 else 'good' if avg_throughput > 50 else 'fair' if avg_throughput > 10 else 'poor'
        }

# Service instance
simulation_service = SimulationService()
