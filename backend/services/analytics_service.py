"""
SIGNALFRACTURE Analytics Service
Comprehensive analytics engine for computing misalignment indices, semantic entropy,
fracture depth, and complex network analysis metrics.
"""

import asyncio
import logging
import math
import statistics
from typing import Dict, List, Optional, Any, Tuple, Set
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
import json
from datetime import datetime, timezone
from collections import defaultdict, Counter
import networkx as nx
import numpy as np

from ..models import Scenario, Interpretation, AnalyticsSnapshot
from ..schemas import AnalyticsQuery, AnalyticsResponse
from ..db import db_manager, cache_manager
from ..config import settings

logger = logging.getLogger(__name__)

class AnalyticsService:
    """Comprehensive analytics service for SIGNALFRACTURE metrics computation."""

    def __init__(self):
        self.cache_ttl = settings.ANALYTICS_CACHE_TTL
        self.snapshot_interval = settings.ANALYTICS_SNAPSHOT_INTERVAL
        self.processed_scenarios: Set[str] = set()
        self.analytics_cache: Dict[str, Dict[str, Any]] = {}

    async def get_scenario_analytics(
        self,
        db: Session,
        query: AnalyticsQuery
    ) -> AnalyticsResponse:
        """Get comprehensive analytics for a scenario."""
        try:
            scenario_id = str(query.scenario_id)
            timestep = query.timestep

            # Check cache
            cache_key = f"analytics:{scenario_id}:{timestep}"
            cached_result = await cache_manager.get(cache_key)

            if cached_result:
                cached_data = json.loads(cached_result)
                if self._is_cache_fresh(cached_data):
                    return AnalyticsResponse(
                        scenario_id=query.scenario_id,
                        timestep=cached_data['timestep'],
                        metrics=cached_data['metrics']
                    )

            # Get scenario
            scenario = db.query(Scenario).filter(Scenario.id == scenario_id).first()
            if not scenario:
                raise ValueError(f"Scenario not found: {scenario_id}")

            # Get interpretations for timestep
            interpretations = await self._get_timestep_interpretations(db, scenario_id, timestep)

            if not interpretations:
                # Return zero metrics if no interpretations
                return AnalyticsResponse(
                    scenario_id=query.scenario_id,
                    timestep=timestep or scenario.current_timestep,
                    metrics=self._get_zero_metrics()
                )

            # Compute all metrics
            metrics = await self._compute_all_metrics(scenario, interpretations, timestep or scenario.current_timestep)

            # Cache result
            cache_data = {
                'scenario_id': scenario_id,
                'timestep': timestep or scenario.current_timestep,
                'metrics': metrics,
                'computed_at': datetime.now(timezone.utc).isoformat()
            }
            await cache_manager.set(cache_key, json.dumps(cache_data), ttl=self.cache_ttl)

            return AnalyticsResponse(
                scenario_id=query.scenario_id,
                timestep=timestep or scenario.current_timestep,
                metrics=metrics
            )

        except Exception as e:
            logger.error(f"Analytics computation failed: {e}")
            raise

    async def _get_timestep_interpretations(
        self,
        db: Session,
        scenario_id: str,
        timestep: Optional[int]
    ) -> List[Interpretation]:
        """Get interpretations for a specific timestep."""
        query = db.query(Interpretation).filter(Interpretation.scenario_id == scenario_id)

        if timestep is not None:
            query = query.filter(Interpretation.timestep == timestep)
        else:
            # Get latest timestep
            max_timestep = db.query(func.max(Interpretation.timestep)).filter(
                Interpretation.scenario_id == scenario_id
            ).scalar()

            if max_timestep is not None:
                query = query.filter(Interpretation.timestep == max_timestep)

        return query.all()

    async def _compute_all_metrics(
        self,
        scenario: Scenario,
        interpretations: List[Interpretation],
        timestep: int
    ) -> Dict[str, Any]:
        """Compute all analytics metrics."""
        metrics = {}

        # Core misalignment metrics
        metrics['misalignment_index'] = await self._compute_misalignment_index(interpretations)
        metrics['semantic_entropy'] = await self._compute_semantic_entropy(interpretations)
        metrics['fracture_depth'] = await self._compute_fracture_depth(interpretations)
        metrics['alignment_half_life'] = await self._compute_alignment_half_life(scenario, timestep)

        # Advanced network metrics
        metrics['communication_density'] = await self._compute_communication_density(interpretations)
        metrics['interpretation_clustering'] = await self._compute_interpretation_clustering(interpretations)
        metrics['meaning_stability'] = await self._compute_meaning_stability(interpretations)

        # Temporal dynamics
        metrics['drift_velocity'] = await self._compute_drift_velocity(interpretations)
        metrics['fracture_acceleration'] = await self._compute_fracture_acceleration(interpretations)

        # Cognitive metrics
        metrics['collective_understanding'] = await self._compute_collective_understanding(interpretations)
        metrics['bias_amplification'] = await self._compute_bias_amplification(interpretations)

        # Information theory metrics
        metrics['mutual_information'] = await self._compute_mutual_information(interpretations)
        metrics['channel_capacity'] = await self._compute_channel_capacity(interpretations)

        # Network topology metrics
        topology_metrics = await self._compute_topology_metrics(interpretations)
        metrics.update(topology_metrics)

        # Add metadata
        metrics['_metadata'] = {
            'computed_at': datetime.now(timezone.utc).isoformat(),
            'timestep': timestep,
            'interpretation_count': len(interpretations),
            'computation_version': '1.0.0'
        }

        return metrics

    async def _compute_misalignment_index(self, interpretations: List[Interpretation]) -> float:
        """Compute the overall misalignment index."""
        if not interpretations:
            return 0.0

        # Average misalignment across all interpretations
        total_misalignment = sum(
            interp.misalignment_vector.get('overall', 0.0) for interp in interpretations
        )

        return total_misalignment / len(interpretations)

    async def _compute_semantic_entropy(self, interpretations: List[Interpretation]) -> float:
        """Compute semantic entropy across interpretations."""
        if not interpretations:
            return 0.0

        # Count interpretation states
        state_counts = Counter()
        for interp in interpretations:
            state = interp.state.value if hasattr(interp.state, 'value') else str(interp.state)
            state_counts[state] += 1

        # Calculate Shannon entropy
        total = len(interpretations)
        entropy = 0.0

        for count in state_counts.values():
            probability = count / total
            entropy -= probability * math.log2(probability)

        # Normalize to 0-1 scale (assuming max 5 states)
        return min(entropy / 3.0, 1.0)

    async def _compute_fracture_depth(self, interpretations: List[Interpretation]) -> float:
        """Compute meaning fracture depth."""
        if not interpretations:
            return 0.0

        # Average fracture risk across interpretations
        fracture_indicators = [
            interp.fracture_indicators.get('fracture_risk', 0.0)
            for interp in interpretations
        ]

        avg_fracture_risk = sum(fracture_indicators) / len(fracture_indicators)

        # Also consider semantic drift
        semantic_drifts = [interp.semantic_drift for interp in interpretations]
        avg_drift = sum(semantic_drifts) / len(semantic_drifts)

        # Combine fracture risk and drift
        fracture_depth = (avg_fracture_risk + avg_drift) / 2.0

        return min(fracture_depth, 1.0)

    async def _compute_alignment_half_life(self, scenario: Scenario, timestep: int) -> float:
        """Compute alignment half-life for the scenario."""
        if timestep <= 1:
            return float('inf')  # Infinite half-life at start

        # Get historical misalignment data
        # This would typically query historical analytics snapshots
        # For now, use scenario global metrics and timestep

        base_half_life = 100.0  # Base half-life in timesteps

        # Adjust based on current metrics
        if scenario.global_metrics:
            misalignment = scenario.global_metrics.get('misalignment_index', 0.0)
            entropy = scenario.global_metrics.get('semantic_entropy', 0.0)

            # Higher misalignment/entropy reduces half-life
            decay_factor = 1.0 + (misalignment + entropy) / 2.0
            adjusted_half_life = base_half_life / decay_factor
        else:
            adjusted_half_life = base_half_life

        # Adjust based on timestep progress
        time_factor = min(timestep / max(scenario.max_timesteps, 1), 1.0)
        final_half_life = adjusted_half_life * (1.0 - time_factor * 0.5)

        return max(final_half_life, 1.0)

    async def _compute_communication_density(self, interpretations: List[Interpretation]) -> float:
        """Compute communication network density."""
        if not interpretations:
            return 0.0

        # Create communication graph
        G = nx.Graph()

        # Add nodes (unique emitter-receiver pairs)
        edges = set()
        for interp in interpretations:
            emitter_id = str(interp.signal.emitter_id) if interp.signal else 'unknown'
            receiver_id = str(interp.receiver_id)
            edges.add((emitter_id, receiver_id))

        G.add_edges_from(edges)

        # Calculate density
        if G.number_of_nodes() <= 1:
            return 0.0

        density = nx.density(G)
        return density

    async def _compute_interpretation_clustering(self, interpretations: List[Interpretation]) -> float:
        """Compute interpretation clustering coefficient."""
        if not interpretations:
            return 0.0

        # Group interpretations by signal
        signal_groups = defaultdict(list)
        for interp in interpretations:
            signal_id = str(interp.signal_id) if interp.signal else 'unknown'
            signal_groups[signal_id].append(interp)

        # Calculate clustering within each signal group
        cluster_coefficients = []

        for signal_interps in signal_groups.values():
            if len(signal_interps) < 3:
                continue

            # Calculate agreement clustering
            agreements = []
            for i, interp1 in enumerate(signal_interps):
                for j, interp2 in enumerate(signal_interps[i+1:], i+1):
                    # Simple agreement measure based on confidence similarity
                    conf_diff = abs(interp1.confidence_score - interp2.confidence_score)
                    agreement = 1.0 - min(conf_diff, 1.0)
                    agreements.append(agreement)

            if agreements:
                cluster_coefficients.append(sum(agreements) / len(agreements))

        # Average clustering across signals
        if cluster_coefficients:
            return sum(cluster_coefficients) / len(cluster_coefficients)

        return 0.0

    async def _compute_meaning_stability(self, interpretations: List[Interpretation]) -> float:
        """Compute meaning stability across interpretations."""
        if not interpretations:
            return 0.0

        # Calculate variance in confidence scores as stability measure
        confidence_scores = [interp.confidence_score for interp in interpretations]

        if len(confidence_scores) < 2:
            return 1.0  # Perfect stability with single interpretation

        # Coefficient of variation (lower = more stable)
        mean_conf = statistics.mean(confidence_scores)
        if mean_conf == 0:
            return 0.0

        std_dev = statistics.stdev(confidence_scores)
        cv = std_dev / mean_conf

        # Convert to stability score (lower CV = higher stability)
        stability = 1.0 - min(cv, 1.0)

        return stability

    async def _compute_drift_velocity(self, interpretations: List[Interpretation]) -> float:
        """Compute semantic drift velocity."""
        if not interpretations:
            return 0.0

        # Calculate rate of change in semantic drift
        drifts = [interp.semantic_drift for interp in interpretations]
        mean_drift = sum(drifts) / len(drifts)

        # Velocity as deviation from expected drift
        # (This is simplified - real implementation would track historical drift)
        velocity = mean_drift * 2.0  # Arbitrary scaling for demonstration

        return min(velocity, 1.0)

    async def _compute_fracture_acceleration(self, interpretations: List[Interpretation]) -> float:
        """Compute fracture acceleration rate."""
        if not interpretations:
            return 0.0

        # Calculate acceleration in fracture indicators
        fracture_risks = [
            interp.fracture_indicators.get('fracture_risk', 0.0)
            for interp in interpretations
        ]

        mean_risk = sum(fracture_risks) / len(fracture_risks)

        # Acceleration as squared deviation (simplified)
        acceleration = mean_risk ** 2

        return min(acceleration, 1.0)

    async def _compute_collective_understanding(self, interpretations: List[Interpretation]) -> float:
        """Compute collective understanding level."""
        if not interpretations:
            return 0.0

        # Average confidence weighted by interpretation quality
        weighted_confidence = 0.0
        total_weight = 0.0

        for interp in interpretations:
            # Weight by inverse of misalignment
            misalignment = interp.misalignment_vector.get('overall', 1.0)
            weight = 1.0 - misalignment

            weighted_confidence += interp.confidence_score * weight
            total_weight += weight

        if total_weight == 0:
            return 0.0

        return weighted_confidence / total_weight

    async def _compute_bias_amplification(self, interpretations: List[Interpretation]) -> float:
        """Compute bias amplification factor."""
        if not interpretations:
            return 0.0

        # Calculate how much biases affect interpretation outcomes
        bias_impacts = []

        for interp in interpretations:
            bias_impact = interp.reconstructed_meaning.get('reconstruction_metadata', {}).get('bias_impact', 0.0)
            misalignment = interp.misalignment_vector.get('overall', 0.0)

            # Correlation between bias and misalignment
            if bias_impact > 0:
                amplification = misalignment / bias_impact
                bias_impacts.append(amplification)

        if bias_impacts:
            return sum(bias_impacts) / len(bias_impacts)

        return 0.0

    async def _compute_mutual_information(self, interpretations: List[Interpretation]) -> float:
        """Compute mutual information between signals and interpretations."""
        if not interpretations:
            return 0.0

        # Simplified mutual information calculation
        # Group by signal type and interpretation quality
        signal_types = []
        interp_qualities = []

        for interp in interpretations:
            signal_type = interp.signal.signal_type.value if interp.signal and hasattr(interp.signal.signal_type, 'value') else 'unknown'
            signal_types.append(signal_type)

            # Classify interpretation quality
            if interp.confidence_score > 0.8:
                quality = 'high'
            elif interp.confidence_score > 0.5:
                quality = 'medium'
            else:
                quality = 'low'
            interp_qualities.append(quality)

        # Calculate simple contingency-based mutual information
        if len(set(signal_types)) > 1 and len(set(interp_qualities)) > 1:
            # This is a simplified calculation - real MI would use proper information theory
            contingency = defaultdict(lambda: defaultdict(int))

            for sig_type, quality in zip(signal_types, interp_qualities):
                contingency[sig_type][quality] += 1

            # Calculate mutual information from contingency table
            total = sum(sum(row.values()) for row in contingency.values())

            if total > 0:
                mi = 0.0
                for sig_type in contingency:
                    for quality in contingency[sig_type]:
                        joint_prob = contingency[sig_type][quality] / total
                        if joint_prob > 0:
                            mi += joint_prob * math.log2(joint_prob / (
                                (sum(contingency[sig_type].values()) / total) *
                                (sum(contingency[s][quality] for s in contingency) / total)
                            ))

                return min(mi, 1.0)

        return 0.0

    async def _compute_channel_capacity(self, interpretations: List[Interpretation]) -> float:
        """Compute communication channel capacity."""
        if not interpretations:
            return 0.0

        # Simplified channel capacity based on successful communication rate
        successful_communications = sum(
            1 for interp in interpretations
            if interp.confidence_score > 0.7 and interp.misalignment_vector.get('overall', 1.0) < 0.3
        )

        capacity = successful_communications / len(interpretations)

        # Adjust for information complexity
        avg_ambiguity = sum(
            interp.signal.ambiguity_level if interp.signal else 0.0
            for interp in interpretations
        ) / len(interpretations)

        # Higher ambiguity reduces effective capacity
        effective_capacity = capacity * (1.0 - avg_ambiguity)

        return max(effective_capacity, 0.0)

    async def _compute_topology_metrics(self, interpretations: List[Interpretation]) -> Dict[str, float]:
        """Compute network topology metrics."""
        metrics = {
            'network_centrality': 0.0,
            'communication_efficiency': 0.0,
            'information_flow': 0.0,
            'cascade_potential': 0.0
        }

        if not interpretations:
            return metrics

        # Build communication network
        G = nx.DiGraph()  # Directed graph for communication flow

        # Add nodes and edges
        for interp in interpretations:
            emitter_id = str(interp.signal.emitter_id) if interp.signal else 'unknown_emitter'
            receiver_id = str(interp.receiver_id)

            # Edge weight based on communication success
            success_weight = interp.confidence_score * (1.0 - interp.misalignment_vector.get('overall', 0.0))

            if G.has_edge(emitter_id, receiver_id):
                # Average with existing weight
                current_weight = G[emitter_id][receiver_id]['weight']
                G[emitter_id][receiver_id]['weight'] = (current_weight + success_weight) / 2
            else:
                G.add_edge(emitter_id, receiver_id, weight=success_weight)

        if G.number_of_nodes() > 1:
            # Calculate centrality
            try:
                centrality = nx.degree_centrality(G)
                avg_centrality = sum(centrality.values()) / len(centrality)
                metrics['network_centrality'] = avg_centrality
            except:
                pass

            # Calculate efficiency (simplified)
            efficiency = nx.global_efficiency(G)
            metrics['communication_efficiency'] = efficiency

            # Calculate information flow (simplified)
            avg_edge_weight = sum(
                G[u][v]['weight'] for u, v in G.edges()
            ) / G.number_of_edges() if G.number_of_edges() > 0 else 0.0
            metrics['information_flow'] = avg_edge_weight

            # Calculate cascade potential (simplified)
            # High centrality + low efficiency = high cascade potential
            cascade_potential = avg_centrality * (1.0 - efficiency)
            metrics['cascade_potential'] = cascade_potential

        return metrics

    def _get_zero_metrics(self) -> Dict[str, Any]:
        """Get zero/empty metrics for cases with no data."""
        return {
            'misalignment_index': 0.0,
            'semantic_entropy': 0.0,
            'fracture_depth': 0.0,
            'alignment_half_life': float('inf'),
            'communication_density': 0.0,
            'interpretation_clustering': 0.0,
            'meaning_stability': 0.0,
            'drift_velocity': 0.0,
            'fracture_acceleration': 0.0,
            'collective_understanding': 0.0,
            'bias_amplification': 0.0,
            'mutual_information': 0.0,
            'channel_capacity': 0.0,
            'network_centrality': 0.0,
            'communication_efficiency': 0.0,
            'information_flow': 0.0,
            'cascade_potential': 0.0
        }

    def _is_cache_fresh(self, cached_data: Dict[str, Any]) -> bool:
        """Check if cached analytics data is still fresh."""
        if 'computed_at' not in cached_data:
            return False

        computed_at = datetime.fromisoformat(cached_data['computed_at'])
        cache_age = datetime.now(timezone.utc) - computed_at

        return cache_age.total_seconds() < self.cache_ttl

    async def start_processor(self):
        """Start the analytics processing service."""
        logger.info("Analytics processor started")

        # Start background analytics computation
        asyncio.create_task(self._analytics_processing_loop())

    async def _analytics_processing_loop(self):
        """Background analytics processing loop."""
        while True:
            try:
                # Process pending analytics every snapshot interval
                await asyncio.sleep(self.snapshot_interval)

                # This would process analytics for active scenarios
                # For now, just maintain the service
                pass

            except Exception as e:
                logger.error(f"Analytics processing error: {e}")
                await asyncio.sleep(5)

    async def compute_scenario_summary(self, db: Session, scenario_id: str) -> Dict[str, Any]:
        """Compute comprehensive scenario summary."""
        try:
            scenario = db.query(Scenario).filter(Scenario.id == scenario_id).first()
            if not scenario:
                raise ValueError(f"Scenario not found: {scenario_id}")

            # Get all interpretations
            all_interpretations = db.query(Interpretation).filter(
                Interpretation.scenario_id == scenario_id
            ).all()

            # Get all analytics snapshots
            snapshots = db.query(AnalyticsSnapshot).filter(
                AnalyticsSnapshot.scenario_id == scenario_id
            ).order_by(AnalyticsSnapshot.timestep).all()

            summary = {
                'scenario_info': {
                    'id': str(scenario.id),
                    'name': scenario.name,
                    'status': scenario.status.value,
                    'total_timesteps': scenario.current_timestep,
                    'max_timesteps': scenario.max_timesteps
                },
                'overall_metrics': await self._compute_scenario_averages(snapshots),
                'trends': await self._compute_scenario_trends(snapshots),
                'key_insights': await self._generate_scenario_insights(scenario, all_interpretations, snapshots),
                'entity_performance': await self._compute_entity_performance_summary(db, scenario)
            }

            return summary

        except Exception as e:
            logger.error(f"Scenario summary computation failed: {e}")
            raise

    async def _compute_scenario_averages(self, snapshots: List[AnalyticsSnapshot]) -> Dict[str, float]:
        """Compute average metrics across all snapshots."""
        if not snapshots:
            return self._get_zero_metrics()

        averages = defaultdict(float)

        for snapshot in snapshots:
            averages['misalignment_index'] += snapshot.misalignment_index
            averages['semantic_entropy'] += snapshot.semantic_entropy
            averages['fracture_depth'] += snapshot.fracture_depth
            averages['alignment_half_life'] += snapshot.alignment_half_life

        # Calculate averages
        num_snapshots = len(snapshots)
        for key in averages:
            averages[key] /= num_snapshots

        return dict(averages)

    async def _compute_scenario_trends(self, snapshots: List[AnalyticsSnapshot]) -> Dict[str, Any]:
        """Compute metric trends across scenario timeline."""
        if len(snapshots) < 2:
            return {'insufficient_data': True}

        trends = {}

        # Sort by timestep
        sorted_snapshots = sorted(snapshots, key=lambda s: s.timestep)

        # Compute trends for key metrics
        for metric in ['misalignment_index', 'semantic_entropy', 'fracture_depth']:
            values = [getattr(s, metric) for s in sorted_snapshots]

            if len(values) > 1:
                # Linear trend (simplified)
                trend = (values[-1] - values[0]) / len(values)
                trends[f'{metric}_trend'] = trend

                # Volatility (standard deviation of changes)
                changes = [values[i+1] - values[i] for i in range(len(values)-1)]
                if changes:
                    volatility = statistics.stdev(changes) if len(changes) > 1 else 0
                    trends[f'{metric}_volatility'] = volatility

        return trends

    async def _generate_scenario_insights(self, scenario: Scenario, interpretations: List[Interpretation], snapshots: List[AnalyticsSnapshot]) -> List[str]:
        """Generate key insights from scenario analysis."""
        insights = []

        # Check for fracture escalation
        if snapshots:
            latest_fracture = snapshots[-1].fracture_depth
            if latest_fracture > 0.8:
                insights.append("Critical fracture levels detected - meaning collapse imminent")
            elif latest_fracture > 0.5:
                insights.append("High fracture risk - monitor for meaning collapse")

        # Check for persistent misalignment
        if scenario.global_metrics:
            misalignment = scenario.global_metrics.get('misalignment_index', 0)
            if misalignment > 0.7:
                insights.append("Chronic misalignment - fundamental communication issues")
            elif misalignment < 0.3:
                insights.append("Strong alignment maintained throughout scenario")

        # Check for entropy trends
        if snapshots and len(snapshots) > 1:
            entropy_trend = snapshots[-1].semantic_entropy - snapshots[0].semantic_entropy
            if entropy_trend > 0.2:
                insights.append("Increasing semantic entropy - growing interpretation diversity")
            elif entropy_trend < -0.2:
                insights.append("Decreasing semantic entropy - converging interpretations")

        # Default insights
        if not insights:
            insights.append("Scenario completed with stable communication patterns")

        return insights

    async def _compute_entity_performance_summary(self, db: Session, scenario: Scenario) -> Dict[str, Any]:
        """Compute performance summary for all entities in scenario."""
        summary = {
            'emitters': {},
            'receivers': {},
            'signals': {}
        }

        # This would compute detailed performance metrics for each entity type
        # Simplified implementation for now

        summary['emitters']['count'] = len(scenario.emitter_ids)
        summary['receivers']['count'] = len(scenario.receiver_ids)
        summary['signals']['count'] = len(scenario.signal_ids)

        return summary

# Service instance
analytics_service = AnalyticsService()
