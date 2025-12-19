"""
SIGNALFRACTURE Receiver Service
Comprehensive service layer for receiver management with full CRUD operations,
validation, caching, and performance monitoring.
"""

import logging
from typing import List, Optional, Dict, Any, Tuple
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
import json
from datetime import datetime, timezone

from ..models import Receiver
from ..schemas import (
    ReceiverCreate, ReceiverUpdate, Receiver as ReceiverSchema,
    PaginationInfo, ValidationErrorResponse
)
from ..db import cache_manager
from ..core.receiver_engine import receiver_engine
from ..config import settings

logger = logging.getLogger(__name__)

class ReceiverService:
    """Comprehensive receiver service with all business logic."""

    def __init__(self):
        self.cache_ttl = settings.CACHE_TTL
        self.max_page_size = 100
        self.default_page_size = 50

    async def create_receiver(self, db: Session, receiver_data: ReceiverCreate) -> Receiver:
        """Create a new receiver with validation and caching."""
        try:
            # Validate receiver data
            await self._validate_receiver_data(receiver_data)

            # Create receiver instance
            receiver = Receiver(
                name=receiver_data.name,
                type=receiver_data.type,
                openness=receiver_data.openness,
                cognitive_flexibility=receiver_data.cognitive_flexibility,
                schema_complexity=receiver_data.schema_complexity,
                interpretation_schemas=receiver_data.interpretation_schemas or [],
                bias_profile=receiver_data.bias_profile or {},
                expectation_frames=receiver_data.expectation_frames or [],
                trust_levels=receiver_data.trust_levels or {},
                emotional_resonance=receiver_data.emotional_resonance or {},
                interpretation_history=receiver_data.interpretation_history or [],
                adaptation_weights=receiver_data.adaptation_weights or {}
            )

            # Add to database
            db.add(receiver)
            db.commit()
            db.refresh(receiver)

            # Initialize receiver in engine
            await receiver_engine.reset_receiver_state(receiver)

            # Cache the receiver
            await self._cache_receiver(receiver)

            logger.info(f"Created receiver: {receiver.name} (ID: {receiver.id})")
            return receiver

        except Exception as e:
            db.rollback()
            logger.error(f"Failed to create receiver: {e}")
            raise

    async def get_receiver(self, db: Session, receiver_id: str) -> Receiver:
        """Get receiver by ID with caching."""
        # Try cache first
        cache_key = f"receiver:{receiver_id}"
        cached_receiver = await cache_manager.get(cache_key)

        if cached_receiver:
            # Return cached data as Receiver object
            receiver_data = json.loads(cached_receiver)
            receiver = Receiver(**receiver_data)
            return receiver

        # Query database
        receiver = db.query(Receiver).filter(
            and_(Receiver.id == receiver_id, Receiver.is_active == True)
        ).first()

        if not receiver:
            raise ValueError(f"Receiver not found: {receiver_id}")

        # Cache the result
        await self._cache_receiver(receiver)

        return receiver

    async def update_receiver(
        self,
        db: Session,
        receiver_id: str,
        receiver_update: ReceiverUpdate
    ) -> Receiver:
        """Update receiver with validation and cache invalidation."""
        try:
            # Get existing receiver
            receiver = await self.get_receiver(db, receiver_id)

            # Validate update data
            await self._validate_receiver_update(receiver, receiver_update)

            # Apply updates
            update_data = receiver_update.dict(exclude_unset=True)

            for field, value in update_data.items():
                if hasattr(receiver, field):
                    setattr(receiver, field, value)

            # Update timestamp
            receiver.updated_at = datetime.now(timezone.utc)

            # Commit changes
            db.commit()
            db.refresh(receiver)

            # Invalidate cache
            await self._invalidate_receiver_cache(receiver_id)

            # Re-cache updated receiver
            await self._cache_receiver(receiver)

            logger.info(f"Updated receiver: {receiver.name} (ID: {receiver.id})")
            return receiver

        except Exception as e:
            db.rollback()
            logger.error(f"Failed to update receiver {receiver_id}: {e}")
            raise

    async def delete_receiver(self, db: Session, receiver_id: str) -> None:
        """Soft delete receiver."""
        try:
            receiver = await self.get_receiver(db, receiver_id)

            # Soft delete
            receiver.is_active = False
            receiver.updated_at = datetime.now(timezone.utc)

            db.commit()

            # Invalidate cache
            await self._invalidate_receiver_cache(receiver_id)

            # Clean up engine state
            await receiver_engine.reset_receiver_state(receiver)

            logger.info(f"Deleted receiver: {receiver.name} (ID: {receiver.id})")

        except Exception as e:
            db.rollback()
            logger.error(f"Failed to delete receiver {receiver_id}: {e}")
            raise

    async def list_receivers(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 50,
        search: Optional[str] = None,
        type_filter: Optional[str] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc"
    ) -> Tuple[List[Receiver], int]:
        """List receivers with filtering, sorting, and pagination."""
        try:
            # Build query
            query = db.query(Receiver).filter(Receiver.is_active == True)

            # Apply filters
            if search:
                search_filter = f"%{search}%"
                query = query.filter(
                    or_(
                        Receiver.name.ilike(search_filter),
                        Receiver.type.ilike(search_filter)
                    )
                )

            if type_filter:
                query = query.filter(Receiver.type == type_filter)

            # Get total count
            total_count = query.count()

            # Apply sorting
            if sort_order == "desc":
                query = query.order_by(desc(getattr(Receiver, sort_by)))
            else:
                query = query.order_by(getattr(Receiver, sort_by))

            # Apply pagination
            receivers = query.offset(skip).limit(limit).all()

            # Cache individual receivers
            for receiver in receivers:
                await self._cache_receiver(receiver)

            return receivers, total_count

        except Exception as e:
            logger.error(f"Failed to list receivers: {e}")
            raise

    async def get_receiver_stats(self, db: Session, receiver_id: str) -> Dict[str, Any]:
        """Get comprehensive receiver statistics."""
        # Get receiver
        receiver = await self.get_receiver(db, receiver_id)

        # Get engine stats
        engine_stats = await receiver_engine.get_receiver_stats(str(receiver_id))

        # Combine with database stats
        db_stats = await self._get_receiver_db_stats(db, receiver_id)

        return {
            'receiver_info': {
                'id': str(receiver.id),
                'name': receiver.name,
                'type': receiver.type,
                'created_at': receiver.created_at.isoformat(),
                'interpretations_processed': len(receiver.interpretations) if receiver.interpretations else 0
            },
            'performance_stats': engine_stats,
            'database_stats': db_stats
        }

    async def _validate_receiver_data(self, receiver_data: ReceiverCreate) -> None:
        """Validate receiver creation data."""
        # Validate cognitive parameters
        if receiver_data.openness < 0 or receiver_data.openness > 1:
            raise ValueError("Openness must be between 0 and 1")

        if receiver_data.cognitive_flexibility < 0 or receiver_data.cognitive_flexibility > 1:
            raise ValueError("Cognitive flexibility must be between 0 and 1")

        if receiver_data.schema_complexity < 1 or receiver_data.schema_complexity > 100:
            raise ValueError("Schema complexity must be between 1 and 100")

        # Validate bias profile
        if receiver_data.bias_profile:
            cognitive_biases = [
                'confirmation_bias', 'anchoring_bias', 'availability_bias',
                'halo_effect', 'false_consensus', 'optimism_bias', 'pessimism_bias'
            ]
            for bias in cognitive_biases:
                if bias not in receiver_data.bias_profile:
                    receiver_data.bias_profile[bias] = 0.0
                elif not (0.0 <= receiver_data.bias_profile[bias] <= 1.0):
                    raise ValueError(f"{bias} must be between 0 and 1")

        # Validate interpretation schemas
        if receiver_data.interpretation_schemas:
            for schema in receiver_data.interpretation_schemas:
                if 'id' not in schema:
                    schema['id'] = f"schema_{len(receiver_data.interpretation_schemas)}"
                if 'criteria' not in schema:
                    schema['criteria'] = {}

        # Validate expectation frames
        if receiver_data.expectation_frames:
            for frame in receiver_data.expectation_frames:
                if 'name' not in frame:
                    raise ValueError("Expectation frames must have names")
                if 'criteria' not in frame:
                    frame['criteria'] = {}

    async def _validate_receiver_update(self, receiver: Receiver, update_data: ReceiverUpdate) -> None:
        """Validate receiver update data."""
        # Check name uniqueness if name is being updated
        if update_data.name and update_data.name != receiver.name:
            # Note: In a real implementation, check database for uniqueness
            pass

        # Validate numeric fields
        numeric_fields = ['openness', 'cognitive_flexibility']
        for field in numeric_fields:
            value = getattr(update_data, field, None)
            if value is not None and not (0.0 <= value <= 1.0):
                raise ValueError(f"{field} must be between 0 and 1")

        if update_data.schema_complexity is not None and not (1 <= update_data.schema_complexity <= 100):
            raise ValueError("Schema complexity must be between 1 and 100")

    async def _cache_receiver(self, receiver: Receiver) -> None:
        """Cache receiver data."""
        cache_key = f"receiver:{receiver.id}"
        receiver_data = {
            'id': str(receiver.id),
            'name': receiver.name,
            'type': receiver.type,
            'openness': receiver.openness,
            'cognitive_flexibility': receiver.cognitive_flexibility,
            'schema_complexity': receiver.schema_complexity,
            'interpretation_schemas': receiver.interpretation_schemas,
            'bias_profile': receiver.bias_profile,
            'expectation_frames': receiver.expectation_frames,
            'trust_levels': receiver.trust_levels,
            'emotional_resonance': receiver.emotional_resonance,
            'created_at': receiver.created_at.isoformat() if receiver.created_at else None,
            'updated_at': receiver.updated_at.isoformat() if receiver.updated_at else None,
            'is_active': receiver.is_active
        }

        await cache_manager.set(cache_key, json.dumps(receiver_data), ttl=self.cache_ttl)

    async def _invalidate_receiver_cache(self, receiver_id: str) -> None:
        """Invalidate receiver cache."""
        cache_key = f"receiver:{receiver_id}"
        await cache_manager.delete(cache_key)

        # Also invalidate related caches
        await cache_manager.delete(f"receiver_stats:{receiver_id}")
        await cache_manager.delete(f"receiver_list:*")  # Invalidate list caches

    async def _get_receiver_db_stats(self, db: Session, receiver_id: str) -> Dict[str, Any]:
        """Get database statistics for receiver."""
        try:
            # Count interpretations by this receiver
            from ..models import Interpretation
            interpretation_count = db.query(func.count(Interpretation.id)).filter(
                Interpretation.receiver_id == receiver_id
            ).scalar()

            # Get recent activity
            recent_interpretations = db.query(Interpretation).filter(
                Interpretation.receiver_id == receiver_id
            ).order_by(desc(Interpretation.created_at)).limit(10).all()

            # Calculate activity metrics
            if recent_interpretations:
                avg_confidence = sum(i.confidence_score for i in recent_interpretations) / len(recent_interpretations)
                avg_semantic_drift = sum(i.semantic_drift for i in recent_interpretations) / len(recent_interpretations)
                state_distribution = {}
                for interp in recent_interpretations:
                    state = interp.state.value if hasattr(interp.state, 'value') else str(interp.state)
                    state_distribution[state] = state_distribution.get(state, 0) + 1
            else:
                avg_confidence = avg_semantic_drift = 0.0
                state_distribution = {}

            return {
                'total_interpretations': interpretation_count,
                'recent_activity': {
                    'interpretation_count': len(recent_interpretations),
                    'avg_confidence_score': avg_confidence,
                    'avg_semantic_drift': avg_semantic_drift,
                    'state_distribution': state_distribution
                },
                'last_activity': recent_interpretations[0].created_at.isoformat() if recent_interpretations else None
            }

        except Exception as e:
            logger.warning(f"Failed to get receiver DB stats: {e}")
            return {'error': 'Failed to retrieve database statistics'}

    async def bulk_create_receivers(self, db: Session, receivers_data: List[ReceiverCreate]) -> List[Receiver]:
        """Bulk create receivers."""
        try:
            receivers = []

            for receiver_data in receivers_data:
                receiver = await self.create_receiver(db, receiver_data)
                receivers.append(receiver)

            logger.info(f"Bulk created {len(receivers)} receivers")
            return receivers

        except Exception as e:
            db.rollback()
            logger.error(f"Failed to bulk create receivers: {e}")
            raise

    async def get_receiver_recommendations(self, db: Session, scenario_context: Dict[str, Any]) -> List[Receiver]:
        """Get receiver recommendations based on scenario context."""
        try:
            # Analyze scenario context
            required_traits = scenario_context.get('required_traits', {})
            interpretation_complexity = scenario_context.get('interpretation_complexity', 'moderate')

            # Build query based on requirements
            query = db.query(Receiver).filter(Receiver.is_active == True)

            # Filter by cognitive traits if specified
            if 'min_openness' in required_traits:
                query = query.filter(Receiver.openness >= required_traits['min_openness'])

            if 'min_cognitive_flexibility' in required_traits:
                query = query.filter(Receiver.cognitive_flexibility >= required_traits['min_cognitive_flexibility'])

            # Filter by interpretation complexity needs
            if interpretation_complexity == 'low':
                query = query.filter(Receiver.schema_complexity <= 30)
            elif interpretation_complexity == 'high':
                query = query.filter(Receiver.schema_complexity >= 70)

            # Order by suitability score
            receivers = query.all()

            # Calculate and sort by suitability
            scored_receivers = []
            for receiver in receivers:
                suitability_score = self._calculate_receiver_suitability(receiver, scenario_context)
                scored_receivers.append((receiver, suitability_score))

            scored_receivers.sort(key=lambda x: x[1], reverse=True)

            recommended_receivers = [receiver for receiver, score in scored_receivers[:10]]  # Top 10

            return recommended_receivers

        except Exception as e:
            logger.error(f"Failed to get receiver recommendations: {e}")
            return []

    def _calculate_receiver_suitability(self, receiver: Receiver, scenario_context: Dict[str, Any]) -> float:
        """Calculate how suitable a receiver is for a scenario."""
        score = 0.0
        total_weight = 0.0

        # Openness match
        required_openness = scenario_context.get('required_traits', {}).get('openness', 0.5)
        openness_match = 1.0 - abs(receiver.openness - required_openness)
        score += openness_match * 0.25
        total_weight += 0.25

        # Cognitive flexibility match
        required_flexibility = scenario_context.get('required_traits', {}).get('cognitive_flexibility', 0.5)
        flexibility_match = 1.0 - abs(receiver.cognitive_flexibility - required_flexibility)
        score += flexibility_match * 0.25
        total_weight += 0.25

        # Schema complexity appropriateness
        scenario_complexity = scenario_context.get('interpretation_complexity', 'moderate')
        if scenario_complexity == 'low' and receiver.schema_complexity <= 40:
            complexity_score = 0.8
        elif scenario_complexity == 'moderate' and 30 <= receiver.schema_complexity <= 70:
            complexity_score = 0.9
        elif scenario_complexity == 'high' and receiver.schema_complexity >= 60:
            complexity_score = 0.8
        else:
            complexity_score = 0.4

        score += complexity_score * 0.3
        total_weight += 0.3

        # Trust adaptability (generally positive trait)
        avg_trust = sum(receiver.trust_levels.values()) / max(len(receiver.trust_levels), 1)
        score += min(avg_trust, 0.8) * 0.2  # Cap at 0.8 to not over-weight
        total_weight += 0.2

        return score / total_weight if total_weight > 0 else 0.0

    async def analyze_receiver_performance(self, db: Session, receiver_id: str, time_range: str = "7d") -> Dict[str, Any]:
        """Analyze receiver performance over time."""
        try:
            receiver = await self.get_receiver(db, receiver_id)

            # Get engine performance stats
            engine_stats = await receiver_engine.get_receiver_stats(receiver_id)

            # Get interpretation history
            from ..models import Interpretation
            from datetime import timedelta

            # Parse time range
            if time_range == "1d":
                days = 1
            elif time_range == "7d":
                days = 7
            elif time_range == "30d":
                days = 30
            else:
                days = 7

            cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)

            interpretations = db.query(Interpretation).filter(
                and_(
                    Interpretation.receiver_id == receiver_id,
                    Interpretation.created_at >= cutoff_date
                )
            ).order_by(Interpretation.created_at).all()

            # Analyze interpretation characteristics over time
            interpretation_analysis = self._analyze_interpretation_history(interpretations)

            # Combine analyses
            analysis = {
                'receiver_info': {
                    'id': str(receiver.id),
                    'name': receiver.name,
                    'type': receiver.type
                },
                'time_range': time_range,
                'performance_metrics': engine_stats,
                'interpretation_analysis': interpretation_analysis,
                'trends': self._calculate_performance_trends(engine_stats, interpretation_analysis),
                'recommendations': self._generate_performance_recommendations(engine_stats, interpretation_analysis)
            }

            return analysis

        except Exception as e:
            logger.error(f"Failed to analyze receiver performance: {e}")
            return {'error': 'Analysis failed'}

    def _analyze_interpretation_history(self, interpretations: List['Interpretation']) -> Dict[str, Any]:
        """Analyze historical interpretation data."""
        if not interpretations:
            return {'no_interpretations': True}

        # Calculate averages
        avg_confidence = sum(i.confidence_score for i in interpretations) / len(interpretations)
        avg_semantic_drift = sum(i.semantic_drift for i in interpretations) / len(interpretations)
        avg_misalignment = sum(i.misalignment_vector.get('overall', 0) for i in interpretations) / len(interpretations)

        # State distribution
        state_distribution = {}
        for interp in interpretations:
            state = interp.state.value if hasattr(interp.state, 'value') else str(interp.state)
            state_distribution[state] = state_distribution.get(state, 0) + 1

        # Fracture analysis
        fracture_indicators = []
        for interp in interpretations:
            fracture_indicators.append(interp.fracture_indicators.get('fracture_risk', 0))

        avg_fracture_risk = sum(fracture_indicators) / len(fracture_indicators) if fracture_indicators else 0

        # Trends
        if len(interpretations) > 1:
            early_interps = interpretations[:len(interpretations)//2]
            late_interps = interpretations[len(interpretations)//2:]

            early_confidence = sum(i.confidence_score for i in early_interps) / len(early_interps)
            late_confidence = sum(i.confidence_score for i in late_interps) / len(late_interps)
            confidence_trend = late_confidence - early_confidence
        else:
            confidence_trend = 0.0

        return {
            'total_interpretations': len(interpretations),
            'average_metrics': {
                'confidence_score': avg_confidence,
                'semantic_drift': avg_semantic_drift,
                'misalignment': avg_misalignment,
                'fracture_risk': avg_fracture_risk
            },
            'state_distribution': state_distribution,
            'trends': {
                'confidence_change': confidence_trend
            },
            'time_span': {
                'start': interpretations[0].created_at.isoformat() if interpretations else None,
                'end': interpretations[-1].created_at.isoformat() if interpretations else None
            }
        }

    def _calculate_performance_trends(self, engine_stats: Dict[str, Any], interpretation_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate performance trends."""
        trends = {}

        # Extract trend data from engine stats
        if 'performance_trends' in engine_stats:
            perf_trends = engine_stats['performance_trends']
            trends.update(perf_trends)

        # Add interpretation-based trends
        if 'trends' in interpretation_analysis:
            interp_trends = interpretation_analysis['trends']
            trends['interpretation_trends'] = interp_trends

        return trends

    def _generate_performance_recommendations(self, engine_stats: Dict[str, Any], interpretation_analysis: Dict[str, Any]) -> List[str]:
        """Generate performance improvement recommendations."""
        recommendations = []

        # Analyze confidence trends
        if 'performance_trends' in engine_stats and 'confidence_score' in engine_stats['performance_trends']:
            confidence_trend = engine_stats['performance_trends']['confidence_score']
            if len(confidence_trend) > 1:
                recent_avg = sum(confidence_trend[-3:]) / min(3, len(confidence_trend))
                earlier_avg = sum(confidence_trend[:3]) / min(3, len(confidence_trend))

                if recent_avg < earlier_avg * 0.9:
                    recommendations.append("Confidence levels are declining. Consider simplifying interpretation schemas.")
                elif recent_avg > earlier_avg * 1.1:
                    recommendations.append("Confidence levels are improving. Current interpretation strategy is effective.")

        # Analyze interpretation quality
        if 'average_metrics' in interpretation_analysis:
            metrics = interpretation_analysis['average_metrics']

            if metrics.get('misalignment', 0) > 0.7:
                recommendations.append("High misalignment detected. Consider adjusting cognitive biases or schemas.")

            if metrics.get('semantic_drift', 0) > 0.6:
                recommendations.append("Significant semantic drift occurring. Consider increasing cognitive flexibility.")

            if metrics.get('fracture_risk', 0) > 0.5:
                recommendations.append("High fracture risk detected. Consider reducing cognitive load or complexity.")

        # Analyze state distribution
        if 'state_distribution' in interpretation_analysis:
            states = interpretation_analysis['state_distribution']
            total = sum(states.values())

            if states.get('collapsed', 0) / total > 0.3:
                recommendations.append("High rate of collapsed interpretations. Consider fundamental changes to approach.")

            if states.get('misaligned', 0) / total > 0.5:
                recommendations.append("Most interpretations are misaligned. Consider recalibrating expectation frames.")

        # General recommendations
        if not recommendations:
            recommendations.append("Performance is stable. Continue current interpretation strategy.")

        return recommendations

    async def export_receiver_data(self, db: Session, receiver_id: str, format: str = "json") -> Dict[str, Any]:
        """Export receiver data for backup or analysis."""
        try:
            receiver = await self.get_receiver(db, receiver_id)
            stats = await self.get_receiver_stats(db, receiver_id)

            export_data = {
                'receiver': {
                    'id': str(receiver.id),
                    'name': receiver.name,
                    'type': receiver.type,
                    'openness': receiver.openness,
                    'cognitive_flexibility': receiver.cognitive_flexibility,
                    'schema_complexity': receiver.schema_complexity,
                    'interpretation_schemas': receiver.interpretation_schemas,
                    'bias_profile': receiver.bias_profile,
                    'expectation_frames': receiver.expectation_frames,
                    'trust_levels': receiver.trust_levels,
                    'emotional_resonance': receiver.emotional_resonance,
                    'created_at': receiver.created_at.isoformat(),
                    'updated_at': receiver.updated_at.isoformat()
                },
                'statistics': stats,
                'export_timestamp': datetime.now(timezone.utc).isoformat(),
                'export_format': format
            }

            return export_data

        except Exception as e:
            logger.error(f"Failed to export receiver data: {e}")
            raise

# Service instance
receiver_service = ReceiverService()
