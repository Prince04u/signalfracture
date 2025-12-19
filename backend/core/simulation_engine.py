"""
SIGNALFRACTURE Simulation Engine
Ultra-high complexity simulation orchestration with timestep management,
scenario execution, cycle coordination, and system-wide state tracking.
"""

import asyncio
import logging
import math
import random
import time
import uuid
from typing import Dict, List, Optional, Any, Tuple, Set, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod
from concurrent.futures import ThreadPoolExecutor, as_completed
import json

from ..models import Simulation, SimulationStep, Scenario, Signal, Interpretation
from ..core.signal_engine import signal_engine, Signal
from ..core.emitter_engine import emitter_engine
from ..core.receiver_engine import receiver_engine, ReceiverConfig
from ..core.distortion_engine import distortion_engine
from ..core.fracture_engine import fracture_engine
from ..core.topology_engine import topology_engine, SignalTopology, TopologyType
from ..core.dynamics_engine import dynamics_engine, ReinforcementEvent, ReinforcementSignal, AdaptationType
from ..db import db_manager
from ..config import settings

logger = logging.getLogger(__name__)

class SimulationPhase(Enum):
    """Phases of simulation execution."""
    INITIALIZATION = "initialization"
    SIGNAL_EMISSION = "signal_emission"
    DISTORTION_APPLICATION = "distortion_application"
    INTERPRETATION_PROCESSING = "interpretation_processing"
    FRACTURE_ANALYSIS = "fracture_analysis"
    REINFORCEMENT_LEARNING = "reinforcement_learning"
    STATE_TRANSITION = "state_transition"
    METRICS_COLLECTION = "metrics_collection"
    COMPLETION_CHECK = "completion_check"

class ExecutionMode(Enum):
    """Simulation execution modes."""
    SYNCHRONOUS = "synchronous"
    ASYNCHRONOUS = "asynchronous"
    PARALLEL = "parallel"
    DISTRIBUTED = "distributed"
    REAL_TIME = "real_time"

@dataclass
class SimulationContext:
    """Context for simulation execution."""
    simulation_id: str
    scenario_id: str
    current_step: int = 0
    total_steps: int = 100
    execution_mode: ExecutionMode = ExecutionMode.ASYNCHRONOUS
    feedback_loops: int = 10
    snapshot_steps: List[int] = field(default_factory=list)
    active_entities: Dict[str, Any] = field(default_factory=dict)
    system_state: Dict[str, Any] = field(default_factory=dict)
    performance_metrics: Dict[str, float] = field(default_factory=dict)
    convergence_indicators: Dict[str, float] = field(default_factory=dict)

    def should_snapshot(self) -> bool:
        """Check if current step should be snapshotted."""
        return self.current_step in self.snapshot_steps

    def update_convergence(self, metric: str, value: float):
        """Update convergence indicator."""
        self.convergence_indicators[metric] = value

    def get_convergence_score(self) -> float:
        """Calculate overall convergence score."""
        if not self.convergence_indicators:
            return 0.0

        scores = list(self.convergence_indicators.values())
        return sum(scores) / len(scores)

@dataclass
class SimulationCycle:
    """Represents one complete simulation cycle."""
    cycle_id: str
    step_number: int
    phase_durations: Dict[str, float] = field(default_factory=dict)
    entity_states: Dict[str, Any] = field(default_factory=dict)
    signal_flows: List[Dict[str, Any]] = field(default_factory=list)
    distortion_events: List[Dict[str, Any]] = field(default_factory=list)
    fracture_events: List[Dict[str, Any]] = field(default_factory=list)
    reinforcement_events: List[ReinforcementEvent] = field(default_factory=list)
    metrics_snapshot: Dict[str, Any] = field(default_factory=dict)
    convergence_measures: Dict[str, float] = field(default_factory=dict)

class SimulationOrchestrator(ABC):
    """Abstract base class for simulation orchestration."""

    @abstractmethod
    async def execute_cycle(self, context: SimulationContext) -> SimulationCycle:
        """Execute one simulation cycle."""
        pass

    @abstractmethod
    async def initialize_simulation(self, context: SimulationContext) -> bool:
        """Initialize simulation state."""
        pass

    @abstractmethod
    async def finalize_simulation(self, context: SimulationContext) -> Dict[str, Any]:
        """Finalize simulation and return results."""
        pass

class StandardSimulationOrchestrator(SimulationOrchestrator):
    """Standard simulation orchestrator with comprehensive cycle management."""

    def __init__(self):
        self.phase_handlers: Dict[SimulationPhase, Callable] = {}
        self._initialize_phase_handlers()

        # Performance tracking
        self.orchestrator_stats = {
            'cycles_executed': 0,
            'total_execution_time': 0.0,
            'phase_execution_times': defaultdict(float),
            'error_count': 0,
            'convergence_achieved': 0
        }

    def _initialize_phase_handlers(self):
        """Initialize phase handlers."""
        self.phase_handlers = {
            SimulationPhase.INITIALIZATION: self._handle_initialization,
            SimulationPhase.SIGNAL_EMISSION: self._handle_signal_emission,
            SimulationPhase.DISTORTION_APPLICATION: self._handle_distortion_application,
            SimulationPhase.INTERPRETATION_PROCESSING: self._handle_interpretation_processing,
            SimulationPhase.FRACTURE_ANALYSIS: self._handle_fracture_analysis,
            SimulationPhase.REINFORCEMENT_LEARNING: self._handle_reinforcement_learning,
            SimulationPhase.STATE_TRANSITION: self._handle_state_transition,
            SimulationPhase.METRICS_COLLECTION: self._handle_metrics_collection,
            SimulationPhase.COMPLETION_CHECK: self._handle_completion_check
        }

    async def execute_cycle(self, context: SimulationContext) -> SimulationCycle:
        """Execute one complete simulation cycle."""
        cycle_start_time = time.time()
        cycle = SimulationCycle(
            cycle_id=str(uuid.uuid4()),
            step_number=context.current_step
        )

        # Execute each phase
        for phase in SimulationPhase:
            phase_start = time.time()

            try:
                phase_result = await self.phase_handlers[phase](context, cycle)
                cycle.phase_durations[phase.value] = time.time() - phase_start

                # Store phase results in cycle
                if hasattr(cycle, f"{phase.value}_result"):
                    setattr(cycle, f"{phase.value}_result", phase_result)

            except Exception as e:
                logger.error(f"Phase {phase.value} failed: {e}")
                cycle.phase_durations[phase.value] = time.time() - phase_start
                self.orchestrator_stats['error_count'] += 1

        # Update orchestrator statistics
        cycle_duration = time.time() - cycle_start_time
        self.orchestrator_stats['cycles_executed'] += 1
        self.orchestrator_stats['total_execution_time'] += cycle_duration

        for phase, duration in cycle.phase_durations.items():
            self.orchestrator_stats['phase_execution_times'][phase] += duration

        return cycle

    async def initialize_simulation(self, context: SimulationContext) -> bool:
        """Initialize simulation state."""
        try:
            # Initialize entity registries
            context.active_entities = {
                'emitters': {},
                'receivers': {},
                'signals': {},
                'interpretations': {},
                'topology': None
            }

            # Initialize system state
            context.system_state = {
                'global_alignment': 1.0,
                'system_coherence': 1.0,
                'emergence_potential': 0.0,
                'fracture_risk': 0.0,
                'learning_progress': 0.0
            }

            # Initialize performance metrics
            context.performance_metrics = {
                'cycle_execution_time': 0.0,
                'entity_processing_rate': 0.0,
                'memory_usage': 0.0,
                'error_rate': 0.0
            }

            # Create topology if needed
            if not context.active_entities['topology']:
                topology = SignalTopology(TopologyType.MESH)
                await topology.create_topology(20)  # Default 20 nodes
                context.active_entities['topology'] = topology

            return True

        except Exception as e:
            logger.error(f"Simulation initialization failed: {e}")
            return False

    async def finalize_simulation(self, context: SimulationContext) -> Dict[str, Any]:
        """Finalize simulation and return comprehensive results."""
        finalization_start = time.time()

        # Collect final metrics
        final_metrics = {
            'total_cycles': context.current_step,
            'final_convergence_score': context.get_convergence_score(),
            'system_final_state': context.system_state.copy(),
            'entity_final_counts': {
                'emitters': len(context.active_entities.get('emitters', {})),
                'receivers': len(context.active_entities.get('receivers', {})),
                'signals': len(context.active_entities.get('signals', {})),
                'interpretations': len(context.active_entities.get('interpretations', {}))
            },
            'performance_summary': context.performance_metrics.copy(),
            'topology_analysis': await context.active_entities['topology'].analyze_topology() if context.active_entities.get('topology') else {},
            'dynamics_status': await dynamics_engine.get_dynamics_status(),
            'finalization_time': time.time() - finalization_start
        }

        # Check convergence achievement
        convergence_threshold = 0.8
        if final_metrics['final_convergence_score'] >= convergence_threshold:
            self.orchestrator_stats['convergence_achieved'] += 1

        return final_metrics

    # Phase handlers
    async def _handle_initialization(self, context: SimulationContext, cycle: SimulationCycle) -> Dict[str, Any]:
        """Handle initialization phase."""
        # Ensure all required entities are present
        entities_initialized = 0

        if not context.active_entities.get('emitters'):
            # Create default emitters
            for i in range(3):
                emitter_id = f"sim_emitter_{i}"
                emitter_config = await emitter_engine.create_emitter(
                    name=f"Simulation Emitter {i}",
                    expressiveness=0.5 + random.uniform(-0.2, 0.2)
                )
                context.active_entities['emitters'][emitter_id] = emitter_config
                entities_initialized += 1

        if not context.active_entities.get('receivers'):
            # Create default receivers
            for i in range(3):
                receiver_id = f"sim_receiver_{i}"
                receiver_config = await receiver_engine.create_receiver(
                    name=f"Simulation Receiver {i}",
                    openness=0.5 + random.uniform(-0.2, 0.2)
                )
                context.active_entities['receivers'][receiver_id] = receiver_config
                entities_initialized += 1

        cycle.entity_states['initialization'] = {
            'entities_initialized': entities_initialized,
            'topology_ready': context.active_entities.get('topology') is not None
        }

        return {'success': True, 'entities_initialized': entities_initialized}

    async def _handle_signal_emission(self, context: SimulationContext, cycle: SimulationCycle) -> Dict[str, Any]:
        """Handle signal emission phase."""
        signals_emitted = []

        # Each emitter emits a signal
        for emitter_id, emitter_config in context.active_entities['emitters'].items():
            try:
                signal_id = f"signal_{context.current_step}_{emitter_id}"

                # Emit signal using emitter engine
                signal_state = await emitter_engine.emit_signal(
                    emitter_id=str(emitter_config.emitter_id),
                    signal_id=signal_id,
                    desired_intent=f"Communication at step {context.current_step}",
                    ambiguity_override=random.uniform(0.1, 0.5),
                    compression_override=random.uniform(0.1, 0.4),
                    emotional_load_override=random.uniform(-0.5, 0.5)
                )

                context.active_entities['signals'][signal_id] = signal_state
                signals_emitted.append(signal_id)

                # Add to topology flow
                if context.active_entities.get('topology'):
                    flow = await topology_engine.initiate_signal_flow(
                        signal_id=signal_id,
                        source_node=emitter_id,
                        target_nodes=list(context.active_entities['receivers'].keys())[:2],  # First 2 receivers
                        flow_type=topology_engine.FlowType.MULTICAST
                    )
                    if flow:
                        cycle.signal_flows.append({
                            'flow_id': flow.flow_id,
                            'signal_id': signal_id,
                            'path': flow.path
                        })

            except Exception as e:
                logger.error(f"Signal emission failed for {emitter_id}: {e}")

        cycle.entity_states['signals_active'] = len(signals_emitted)

        return {
            'signals_emitted': len(signals_emitted),
            'flows_initiated': len(cycle.signal_flows)
        }

    async def _handle_distortion_application(self, context: SimulationContext, cycle: SimulationCycle) -> Dict[str, Any]:
        """Handle distortion application phase."""
        distortions_applied = []

        # Apply distortions to active signals
        for signal_id, signal_state in context.active_entities['signals'].items():
            try:
                # Select random distortion based on context
                distortion_profiles = ['light_noise', 'heavy_compression', 'semantic_ambiguity']
                selected_profile = random.choice(distortion_profiles)

                # Apply distortion
                distorted_signal = await distortion_engine.apply_distortion(
                    signal_state.current_content,
                    selected_profile,
                    {
                        'distortion_factors': {
                            'environmental_noise': random.uniform(0.1, 0.8),
                            'signal_complexity': random.uniform(0.2, 0.9),
                            'temporal_instability': random.uniform(0.0, 0.6)
                        }
                    }
                )

                # Update signal state
                signal_state.current_content = distorted_signal
                distortions_applied.append(signal_id)

                # Record distortion event
                cycle.distortion_events.append({
                    'signal_id': signal_id,
                    'distortion_type': selected_profile,
                    'intensity': distorted_signal.distortion_level if hasattr(distorted_signal, 'distortion_level') else 0.5
                })

                # Update topology flow progress
                if context.active_entities.get('topology'):
                    for flow_info in cycle.signal_flows:
                        if flow_info['signal_id'] == signal_id:
                            await topology_engine.update_flow_progress(flow_info['flow_id'], 0.3)

            except Exception as e:
                logger.error(f"Distortion application failed for {signal_id}: {e}")

        return {
            'distortions_applied': len(distortions_applied),
            'distortion_events': cycle.distortion_events.copy()
        }

    async def _handle_interpretation_processing(self, context: SimulationContext, cycle: SimulationCycle) -> Dict[str, Any]:
        """Handle interpretation processing phase."""
        interpretations_created = []

        # Each receiver interprets available signals
        for receiver_id, receiver_config in context.active_entities['receivers'].items():
            for signal_id, signal_state in context.active_entities['signals'].items():
                try:
                    # Create interpretation
                    interpretation_result = await receiver_engine.interpret_signal(
                        receiver_id=str(receiver_config.receiver_id),
                        signal_state=signal_state
                    )

                    interpretation_id = f"interp_{context.current_step}_{receiver_id}_{signal_id}"
                    context.active_entities['interpretations'][interpretation_id] = interpretation_result
                    interpretations_created.append(interpretation_id)

                    # Update topology flow progress
                    if context.active_entities.get('topology'):
                        for flow_info in cycle.signal_flows:
                            if flow_info['signal_id'] == signal_id:
                                await topology_engine.update_flow_progress(flow_info['flow_id'], 0.7)

                except Exception as e:
                    logger.error(f"Interpretation failed for {receiver_id}-{signal_id}: {e}")

        cycle.entity_states['interpretations_active'] = len(interpretations_created)

        return {'interpretations_created': len(interpretations_created)}

    async def _handle_fracture_analysis(self, context: SimulationContext, cycle: SimulationCycle) -> Dict[str, Any]:
        """Handle fracture analysis phase."""
        fractures_analyzed = []

        # Analyze interpretations for fracture potential
        for interp_id, interpretation in context.active_entities['interpretations'].items():
            try:
                # Apply fracture analysis
                fracture_profile = 'gentle_drift' if random.random() < 0.7 else 'sudden_collapse'

                fractured_interpretation = await fracture_engine.apply_fracture(
                    interpretation,
                    fracture_profile,
                    {
                        'fracture_factors': {
                            'cognitive_load': random.uniform(0.2, 0.9),
                            'temporal_pressure': random.uniform(0.0, 0.7),
                            'social_pressure': random.uniform(0.0, 0.5)
                        }
                    }
                )

                # Update interpretation
                context.active_entities['interpretations'][interp_id] = fractured_interpretation
                fractures_analyzed.append(interp_id)

                # Record fracture event
                cycle.fracture_events.append({
                    'interpretation_id': interp_id,
                    'fracture_type': fracture_profile,
                    'confidence_change': fractured_interpretation.confidence_score - interpretation.confidence_score,
                    'semantic_drift': getattr(fractured_interpretation, 'semantic_drift', 0.0)
                })

            except Exception as e:
                logger.error(f"Fracture analysis failed for {interp_id}: {e}")

        return {
            'fractures_analyzed': len(fractures_analyzed),
            'fracture_events': cycle.fracture_events.copy()
        }

    async def _handle_reinforcement_learning(self, context: SimulationContext, cycle: SimulationCycle) -> Dict[str, Any]:
        """Handle reinforcement learning phase."""
        reinforcement_events = []

        # Generate reinforcement events based on system performance
        for interp_id, interpretation in context.active_entities['interpretations'].items():
            try:
                # Determine reinforcement signal type
                confidence = interpretation.confidence_score
                drift = getattr(interpretation, 'semantic_drift', 0.0)

                if confidence > 0.8 and drift < 0.2:
                    signal_type = ReinforcementSignal.POSITIVE_REWARD
                    signal_value = confidence
                elif confidence < 0.3 or drift > 0.7:
                    signal_type = ReinforcementSignal.NEGATIVE_PENALTY
                    signal_value = -abs(confidence - 0.5)
                else:
                    signal_type = ReinforcementSignal.NEUTRAL_FEEDBACK
                    signal_value = 0.0

                # Create reinforcement event
                event = ReinforcementEvent(
                    event_id=str(uuid.uuid4()),
                    signal_type=signal_type,
                    source_entity=interp_id,
                    target_entity="system",
                    signal_value=signal_value,
                    context={
                        'confidence': confidence,
                        'drift': drift,
                        'step': context.current_step,
                        'interpretation_complexity': len(str(interpretation.reconstructed_meaning))
                    }
                )

                # Process reinforcement event
                result = await dynamics_engine.process_reinforcement_event(event)
                reinforcement_events.append(event)
                cycle.reinforcement_events.append(event)

            except Exception as e:
                logger.error(f"Reinforcement learning failed for {interp_id}: {e}")

        return {
            'reinforcement_events': len(reinforcement_events),
            'learning_results': len([e for e in reinforcement_events if e.signal_value > 0])
        }

    async def _handle_state_transition(self, context: SimulationContext, cycle: SimulationCycle) -> Dict[str, Any]:
        """Handle state transition phase."""
        # Update system state based on cycle results
        state_updates = {}

        # Calculate alignment from interpretation confidence
        confidences = [interp.confidence_score for interp in context.active_entities['interpretations'].values()]
        if confidences:
            avg_confidence = sum(confidences) / len(confidences)
            context.system_state['global_alignment'] = max(0.0, min(1.0, avg_confidence))

        # Calculate coherence from signal integrity
        signal_integrity = []
        for signal_state in context.active_entities['signals'].values():
            integrity = getattr(signal_state, 'integrity_score', 1.0)
            signal_integrity.append(integrity)

        if signal_integrity:
            avg_integrity = sum(signal_integrity) / len(signal_integrity)
            context.system_state['system_coherence'] = avg_integrity

        # Update emergence potential
        fracture_events = len(cycle.fracture_events)
        context.system_state['emergence_potential'] = min(1.0, fracture_events / 10.0)

        # Update fracture risk
        drift_values = [getattr(interp, 'semantic_drift', 0.0) for interp in context.active_entities['interpretations'].values()]
        if drift_values:
            avg_drift = sum(drift_values) / len(drift_values)
            context.system_state['fracture_risk'] = avg_drift

        state_updates.update(context.system_state)

        return state_updates

    async def _handle_metrics_collection(self, context: SimulationContext, cycle: SimulationCycle) -> Dict[str, Any]:
        """Handle metrics collection phase."""
        # Collect comprehensive metrics
        metrics = {
            'cycle_execution_time': sum(cycle.phase_durations.values()),
            'entity_counts': {
                'emitters': len(context.active_entities['emitters']),
                'receivers': len(context.active_entities['receivers']),
                'signals': len(context.active_entities['signals']),
                'interpretations': len(context.active_entities['interpretations'])
            },
            'signal_flow_metrics': {
                'flows_active': len(cycle.signal_flows),
                'avg_flow_progress': sum(flow.get('progress', 0) for flow in cycle.signal_flows) / max(1, len(cycle.signal_flows))
            },
            'distortion_metrics': {
                'events_count': len(cycle.distortion_events),
                'avg_intensity': sum(event.get('intensity', 0) for event in cycle.distortion_events) / max(1, len(cycle.distortion_events))
            },
            'fracture_metrics': {
                'events_count': len(cycle.fracture_events),
                'avg_confidence_change': sum(event.get('confidence_change', 0) for event in cycle.fracture_events) / max(1, len(cycle.fracture_events))
            },
            'reinforcement_metrics': {
                'events_count': len(cycle.reinforcement_events),
                'positive_signals': len([e for e in cycle.reinforcement_events if e.signal_value > 0]),
                'negative_signals': len([e for e in cycle.reinforcement_events if e.signal_value < 0])
            },
            'system_state_snapshot': context.system_state.copy(),
            'convergence_measures': context.convergence_indicators.copy()
        }

        cycle.metrics_snapshot = metrics

        # Update convergence indicators
        context.update_convergence('alignment_stability', context.system_state['global_alignment'])
        context.update_convergence('coherence_stability', context.system_state['system_coherence'])
        context.update_convergence('learning_progress', context.system_state.get('learning_progress', 0.0))

        cycle.convergence_measures = context.convergence_indicators.copy()

        return metrics

    async def _handle_completion_check(self, context: SimulationContext, cycle: SimulationCycle) -> Dict[str, Any]:
        """Handle completion check phase."""
        # Check various completion criteria
        completion_checks = {
            'step_limit_reached': context.current_step >= context.total_steps,
            'convergence_achieved': context.get_convergence_score() >= 0.85,
            'system_stability': context.system_state.get('system_coherence', 1.0) >= 0.9,
            'fracture_critical': context.system_state.get('fracture_risk', 0.0) >= 0.95,
            'emergence_saturated': context.system_state.get('emergence_potential', 0.0) >= 0.9
        }

        # Determine if simulation should complete
        should_complete = (
            completion_checks['step_limit_reached'] or
            completion_checks['convergence_achieved'] or
            completion_checks['fracture_critical']
        )

        # Check for forced completion conditions
        forced_completion = completion_checks['emergence_saturated']

        return {
            'completion_checks': completion_checks,
            'should_complete': should_complete,
            'forced_completion': forced_completion,
            'completion_reason': 'step_limit' if completion_checks['step_limit_reached'] else
                               'convergence' if completion_checks['convergence_achieved'] else
                               'fracture_critical' if completion_checks['fracture_critical'] else
                               'emergence_saturated' if forced_completion else 'ongoing'
        }

class SimulationEngine:
    """Main simulation engine coordinating all simulation activities."""

    def __init__(self):
        self.orchestrators: Dict[str, SimulationOrchestrator] = {}
        self.active_simulations: Dict[str, SimulationContext] = {}
        self.completed_simulations: Dict[str, Dict[str, Any]] = {}

        # Initialize default orchestrator
        self.orchestrators['standard'] = StandardSimulationOrchestrator()

        # Performance tracking
        self.engine_stats = {
            'simulations_started': 0,
            'simulations_completed': 0,
            'total_cycles_executed': 0,
            'avg_simulation_time': 0.0,
            'error_rate': 0.0,
            'convergence_rate': 0.0
        }

    async def start_simulation(
        self,
        scenario_id: str,
        total_steps: int = 100,
        execution_mode: ExecutionMode = ExecutionMode.ASYNCHRONOUS,
        feedback_loops: int = 10,
        snapshot_steps: Optional[List[int]] = None,
        orchestrator_type: str = 'standard'
    ) -> str:
        """Start a new simulation."""
        simulation_id = str(uuid.uuid4())

        # Create simulation context
        context = SimulationContext(
            simulation_id=simulation_id,
            scenario_id=scenario_id,
            total_steps=total_steps,
            execution_mode=execution_mode,
            feedback_loops=feedback_loops,
            snapshot_steps=snapshot_steps or []
        )

        # Initialize simulation
        orchestrator = self.orchestrators.get(orchestrator_type, self.orchestrators['standard'])
        initialization_success = await orchestrator.initialize_simulation(context)

        if not initialization_success:
            raise RuntimeError(f"Failed to initialize simulation {simulation_id}")

        # Store active simulation
        self.active_simulations[simulation_id] = context
        self.engine_stats['simulations_started'] += 1

        logger.info(f"Started simulation {simulation_id} for scenario {scenario_id}")

        return simulation_id

    async def execute_simulation_step(self, simulation_id: str) -> Optional[SimulationCycle]:
        """Execute one step of the simulation."""
        if simulation_id not in self.active_simulations:
            return None

        context = self.active_simulations[simulation_id]
        orchestrator = self.orchestrators.get('standard')

        # Execute cycle
        cycle = await orchestrator.execute_cycle(context)

        # Update context
        context.current_step += 1
        self.engine_stats['total_cycles_executed'] += 1

        # Check for completion
        completion_check = cycle.completion_check_result
        if completion_check and completion_check.get('should_complete', False):
            await self._complete_simulation(simulation_id, completion_check['completion_reason'])

        return cycle

    async def run_simulation_to_completion(
        self,
        simulation_id: str,
        max_steps: Optional[int] = None
    ) -> Dict[str, Any]:
        """Run simulation to completion."""
        if simulation_id not in self.active_simulations:
            return {'error': 'Simulation not found'}

        context = self.active_simulations[simulation_id]
        max_steps = max_steps or context.total_steps * 2  # Safety limit

        cycles_executed = 0
        start_time = time.time()

        while context.current_step < max_steps:
            cycle = await self.execute_simulation_step(simulation_id)

            if cycle is None:
                break

            cycles_executed += 1

            # Check if simulation completed
            if simulation_id not in self.active_simulations:
                break

            # Small delay to prevent overwhelming the system
            await asyncio.sleep(0.01)

        execution_time = time.time() - start_time

        return {
            'simulation_id': simulation_id,
            'cycles_executed': cycles_executed,
            'execution_time': execution_time,
            'avg_cycle_time': execution_time / max(1, cycles_executed),
            'final_step': context.current_step,
            'completion_status': 'completed' if simulation_id in self.completed_simulations else 'running'
        }

    async def get_simulation_status(self, simulation_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a simulation."""
        if simulation_id in self.active_simulations:
            context = self.active_simulations[simulation_id]
            return {
                'status': 'running',
                'current_step': context.current_step,
                'total_steps': context.total_steps,
                'progress': context.current_step / context.total_steps,
                'convergence_score': context.get_convergence_score(),
                'system_state': context.system_state.copy(),
                'active_entities': {
                    'emitters': len(context.active_entities.get('emitters', {})),
                    'receivers': len(context.active_entities.get('receivers', {})),
                    'signals': len(context.active_entities.get('signals', {})),
                    'interpretations': len(context.active_entities.get('interpretations', {}))
                }
            }
        elif simulation_id in self.completed_simulations:
            return self.completed_simulations[simulation_id]
        else:
            return None

    async def pause_simulation(self, simulation_id: str) -> bool:
        """Pause a running simulation."""
        if simulation_id not in self.active_simulations:
            return False

        # Implementation would involve setting a pause flag
        # For now, just mark as paused in context
        context = self.active_simulations[simulation_id]
        context.system_state['paused'] = True

        return True

    async def resume_simulation(self, simulation_id: str) -> bool:
        """Resume a paused simulation."""
        if simulation_id not in self.active_simulations:
            return False

        context = self.active_simulations[simulation_id]
        context.system_state['paused'] = False

        return True

    async def stop_simulation(self, simulation_id: str) -> bool:
        """Stop a simulation."""
        if simulation_id not in self.active_simulations:
            return False

        await self._complete_simulation(simulation_id, 'manually_stopped')
        return True

    async def _complete_simulation(self, simulation_id: str, reason: str):
        """Complete a simulation."""
        if simulation_id not in self.active_simulations:
            return

        context = self.active_simulations[simulation_id]
        orchestrator = self.orchestrators.get('standard')

        # Finalize simulation
        final_results = await orchestrator.finalize_simulation(context)

        # Store completion results
        completion_data = {
            'status': 'completed',
            'completion_reason': reason,
            'final_step': context.current_step,
            'total_steps': context.total_steps,
            'final_convergence_score': context.get_convergence_score(),
            'execution_summary': final_results,
            'completion_time': time.time()
        }

        self.completed_simulations[simulation_id] = completion_data
        del self.active_simulations[simulation_id]

        # Update engine statistics
        self.engine_stats['simulations_completed'] += 1

        convergence_score = completion_data['final_convergence_score']
        if convergence_score >= 0.8:
            self.engine_stats['convergence_rate'] = (
                (self.engine_stats['convergence_rate'] * (self.engine_stats['simulations_completed'] - 1)) +
                1.0
            ) / self.engine_stats['simulations_completed']
        else:
            self.engine_stats['convergence_rate'] = (
                (self.engine_stats['convergence_rate'] * (self.engine_stats['simulations_completed'] - 1)) +
                0.0
            ) / self.engine_stats['simulations_completed']

        logger.info(f"Completed simulation {simulation_id}: {reason}")

    async def get_engine_stats(self) -> Dict[str, Any]:
        """Get engine performance statistics."""
        return {
            'active_simulations': len(self.active_simulations),
            'completed_simulations': len(self.completed_simulations),
            'performance': self.engine_stats.copy(),
            'orchestrators_available': list(self.orchestrators.keys()),
            'system_load': {
                'total_active_entities': sum(
                    len(context.active_entities.get('emitters', {})) +
                    len(context.active_entities.get('receivers', {})) +
                    len(context.active_entities.get('signals', {})) +
                    len(context.active_entities.get('interpretations', {}))
                    for context in self.active_simulations.values()
                )
            }
        }

    async def optimize_simulation_parameters(self) -> Dict[str, Any]:
        """Optimize simulation parameters based on performance history."""
        # Analyze completed simulations for optimization opportunities
        if not self.completed_simulations:
            return {'optimizations': []}

        optimizations = []

        # Analyze convergence patterns
        convergence_scores = [
            data['final_convergence_score']
            for data in self.completed_simulations.values()
            if 'final_convergence_score' in data
        ]

        if convergence_scores:
            avg_convergence = sum(convergence_scores) / len(convergence_scores)

            if avg_convergence < 0.7:
                optimizations.append({
                    'parameter': 'feedback_loops',
                    'action': 'increase',
                    'reason': 'Low convergence suggests need for more feedback',
                    'expected_improvement': 0.15
                })

            if avg_convergence > 0.9:
                optimizations.append({
                    'parameter': 'total_steps',
                    'action': 'decrease',
                    'reason': 'High convergence suggests faster convergence possible',
                    'expected_improvement': 0.1
                })

        # Analyze performance patterns
        avg_cycle_times = [
            data['execution_summary'].get('performance_summary', {}).get('cycle_execution_time', 0.0)
            for data in self.completed_simulations.values()
            if 'execution_summary' in data
        ]

        if avg_cycle_times:
            avg_time = sum(avg_cycle_times) / len(avg_cycle_times)

            if avg_time > 0.5:  # Slow cycles
                optimizations.append({
                    'parameter': 'execution_mode',
                    'action': 'switch_to_parallel',
                    'reason': 'Slow cycle times suggest parallel execution needed',
                    'expected_improvement': 0.3
                })

        return {'optimizations': optimizations}

# Global simulation engine instance
simulation_engine = SimulationEngine()

# Convenience functions for external use
async def start_simulation(
    scenario_id: str,
    total_steps: int = 100,
    execution_mode: ExecutionMode = ExecutionMode.ASYNCHRONOUS,
    feedback_loops: int = 10,
    snapshot_steps: Optional[List[int]] = None
) -> str:
    """Start a new simulation."""
    return await simulation_engine.start_simulation(
        scenario_id, total_steps, execution_mode, feedback_loops, snapshot_steps
    )

async def run_simulation_step(simulation_id: str) -> Optional[SimulationCycle]:
    """Execute one simulation step."""
    return await simulation_engine.execute_simulation_step(simulation_id)

async def run_to_completion(simulation_id: str, max_steps: Optional[int] = None) -> Dict[str, Any]:
    """Run simulation to completion."""
    return await simulation_engine.run_simulation_to_completion(simulation_id, max_steps)

async def get_simulation_status(simulation_id: str) -> Optional[Dict[str, Any]]:
    """Get simulation status."""
    return await simulation_engine.get_simulation_status(simulation_id)

async def stop_simulation(simulation_id: str) -> bool:
    """Stop a simulation."""
    return await simulation_engine.stop_simulation(simulation_id)

async def get_simulation_stats() -> Dict[str, Any]:
    """Get simulation engine statistics."""
    return await simulation_engine.get_engine_stats()
