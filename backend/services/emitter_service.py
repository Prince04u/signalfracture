"""
SIGNALFRACTURE Emitter Service
Comprehensive service layer for emitter management with full CRUD operations,
validation, caching, and performance monitoring.
"""

import logging
from typing import List, Optional, Dict, Any, Tuple
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
import json
from datetime import datetime, timezone

from ..models import Emitter
from ..schemas import (
    EmitterCreate, EmitterUpdate, Emitter as EmitterSchema,
    PaginationInfo, ValidationErrorResponse
)
from ..db import cache_manager
from ..core.emitter_engine import emitter_engine
from ..config import settings

logger = logging.getLogger(__name__)

class EmitterService:
    """Comprehensive emitter service with all business logic."""

    def __init__(self):
        self.cache_ttl = settings.CACHE_TTL
        self.max_page_size = 100
        self.default_page_size = 50

    async def create_emitter(self, db: Session, emitter_data: EmitterCreate) -> Emitter:
        """Create a new emitter with validation and caching."""
        try:
            # Validate emitter data
            await self._validate_emitter_data(emitter_data)

            # Create emitter instance
            emitter = Emitter(
                name=emitter_data.name,
                type=emitter_data.type,
                intent_clarity=emitter_data.intent_clarity,
                expressiveness=emitter_data.expressiveness,
                cognitive_bias_profile=emitter_data.cognitive_bias_profile or {},
                communication_style=emitter_data.communication_style or {},
                emotional_state=emitter_data.emotional_state or {},
                confidence_level=emitter_data.confidence_level,
                authority_level=emitter_data.authority_level,
                adaptation_history=emitter_data.adaptation_history or [],
                reinforcement_weights=emitter_data.reinforcement_weights or {}
            )

            # Add to database
            db.add(emitter)
            db.commit()
            db.refresh(emitter)

            # Initialize emitter in engine
            await emitter_engine.reset_emitter_state(emitter)

            # Cache the emitter
            await self._cache_emitter(emitter)

            logger.info(f"Created emitter: {emitter.name} (ID: {emitter.id})")
            return emitter

        except Exception as e:
            db.rollback()
            logger.error(f"Failed to create emitter: {e}")
            raise

    async def get_emitter(self, db: Session, emitter_id: str) -> Emitter:
        """Get emitter by ID with caching."""
        # Try cache first
        cache_key = f"emitter:{emitter_id}"
        cached_emitter = await cache_manager.get(cache_key)

        if cached_emitter:
            # Return cached data as Emitter object
            emitter_data = json.loads(cached_emitter)
            emitter = Emitter(**emitter_data)
            return emitter

        # Query database
        emitter = db.query(Emitter).filter(
            and_(Emitter.id == emitter_id, Emitter.is_active == True)
        ).first()

        if not emitter:
            raise ValueError(f"Emitter not found: {emitter_id}")

        # Cache the result
        await self._cache_emitter(emitter)

        return emitter

    async def update_emitter(
        self,
        db: Session,
        emitter_id: str,
        emitter_update: EmitterUpdate
    ) -> Emitter:
        """Update emitter with validation and cache invalidation."""
        try:
            # Get existing emitter
            emitter = await self.get_emitter(db, emitter_id)

            # Validate update data
            await self._validate_emitter_update(emitter, emitter_update)

            # Apply updates
            update_data = emitter_update.dict(exclude_unset=True)

            for field, value in update_data.items():
                if hasattr(emitter, field):
                    setattr(emitter, field, value)

            # Update timestamp
            emitter.updated_at = datetime.now(timezone.utc)

            # Commit changes
            db.commit()
            db.refresh(emitter)

            # Invalidate cache
            await self._invalidate_emitter_cache(emitter_id)

            # Re-cache updated emitter
            await self._cache_emitter(emitter)

            logger.info(f"Updated emitter: {emitter.name} (ID: {emitter.id})")
            return emitter

        except Exception as e:
            db.rollback()
            logger.error(f"Failed to update emitter {emitter_id}: {e}")
            raise

    async def delete_emitter(self, db: Session, emitter_id: str) -> None:
        """Soft delete emitter."""
        try:
            emitter = await self.get_emitter(db, emitter_id)

            # Soft delete
            emitter.is_active = False
            emitter.updated_at = datetime.now(timezone.utc)

            db.commit()

            # Invalidate cache
            await self._invalidate_emitter_cache(emitter_id)

            # Clean up engine state
            await emitter_engine.reset_emitter_state(emitter)

            logger.info(f"Deleted emitter: {emitter.name} (ID: {emitter.id})")

        except Exception as e:
            db.rollback()
            logger.error(f"Failed to delete emitter {emitter_id}: {e}")
            raise

    async def list_emitters(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 50,
        search: Optional[str] = None,
        type_filter: Optional[str] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc"
    ) -> Tuple[List[Emitter], int]:
        """List emitters with filtering, sorting, and pagination."""
        try:
            # Build query
            query = db.query(Emitter).filter(Emitter.is_active == True)

            # Apply filters
            if search:
                search_filter = f"%{search}%"
                query = query.filter(
                    or_(
                        Emitter.name.ilike(search_filter),
                        Emitter.type.ilike(search_filter)
                    )
                )

            if type_filter:
                query = query.filter(Emitter.type == type_filter)

            # Get total count
            total_count = query.count()

            # Apply sorting
            if sort_order == "desc":
                query = query.order_by(desc(getattr(Emitter, sort_by)))
            else:
                query = query.order_by(getattr(Emitter, sort_by))

            # Apply pagination
            emitters = query.offset(skip).limit(limit).all()

            # Cache individual emitters
            for emitter in emitters:
                await self._cache_emitter(emitter)

            return emitters, total_count

        except Exception as e:
            logger.error(f"Failed to list emitters: {e}")
            raise

    async def get_emitter_stats(self, db: Session, emitter_id: str) -> Dict[str, Any]:
        """Get comprehensive emitter statistics."""
        # Get emitter
        emitter = await self.get_emitter(db, emitter_id)

        # Get engine stats
        engine_stats = await emitter_engine.get_emitter_stats(str(emitter_id))

        # Combine with database stats
        db_stats = await self._get_emitter_db_stats(db, emitter_id)

        return {
            'emitter_info': {
                'id': str(emitter.id),
                'name': emitter.name,
                'type': emitter.type,
                'created_at': emitter.created_at.isoformat(),
                'signals_sent': len(emitter.signals) if emitter.signals else 0
            },
            'performance_stats': engine_stats,
            'database_stats': db_stats
        }

    async def _validate_emitter_data(self, emitter_data: EmitterCreate) -> None:
        """Validate emitter creation data."""
        # Check name uniqueness
        # Note: In a real implementation, this would check against the database

        # Validate cognitive parameters
        if emitter_data.intent_clarity < 0 or emitter_data.intent_clarity > 1:
            raise ValueError("Intent clarity must be between 0 and 1")

        if emitter_data.expressiveness < 0 or emitter_data.expressiveness > 1:
            raise ValueError("Expressiveness must be between 0 and 1")

        if emitter_data.confidence_level < 0 or emitter_data.confidence_level > 1:
            raise ValueError("Confidence level must be between 0 and 1")

        if emitter_data.authority_level < 0 or emitter_data.authority_level > 1:
            raise ValueError("Authority level must be between 0 and 1")

        # Validate bias profile
        if emitter_data.cognitive_bias_profile:
            required_biases = ['confirmation_bias', 'anchoring_bias', 'availability_bias']
            for bias in required_biases:
                if bias not in emitter_data.cognitive_bias_profile:
                    emitter_data.cognitive_bias_profile[bias] = 0.0
                elif not (0.0 <= emitter_data.cognitive_bias_profile[bias] <= 1.0):
                    raise ValueError(f"{bias} must be between 0 and 1")

    async def _validate_emitter_update(self, emitter: Emitter, update_data: EmitterUpdate) -> None:
        """Validate emitter update data."""
        # Check name uniqueness if name is being updated
        if update_data.name and update_data.name != emitter.name:
            # Note: In a real implementation, check database for uniqueness
            pass

        # Validate numeric fields
        numeric_fields = ['intent_clarity', 'expressiveness', 'confidence_level', 'authority_level']
        for field in numeric_fields:
            value = getattr(update_data, field, None)
            if value is not None and not (0.0 <= value <= 1.0):
                raise ValueError(f"{field} must be between 0 and 1")

    async def _cache_emitter(self, emitter: Emitter) -> None:
        """Cache emitter data."""
        cache_key = f"emitter:{emitter.id}"
        emitter_data = {
            'id': str(emitter.id),
            'name': emitter.name,
            'type': emitter.type,
            'intent_clarity': emitter.intent_clarity,
            'expressiveness': emitter.expressiveness,
            'cognitive_bias_profile': emitter.cognitive_bias_profile,
            'communication_style': emitter.communication_style,
            'emotional_state': emitter.emotional_state,
            'confidence_level': emitter.confidence_level,
            'authority_level': emitter.authority_level,
            'created_at': emitter.created_at.isoformat() if emitter.created_at else None,
            'updated_at': emitter.updated_at.isoformat() if emitter.updated_at else None,
            'is_active': emitter.is_active
        }

        await cache_manager.set(cache_key, json.dumps(emitter_data), ttl=self.cache_ttl)

    async def _invalidate_emitter_cache(self, emitter_id: str) -> None:
        """Invalidate emitter cache."""
        cache_key = f"emitter:{emitter_id}"
        await cache_manager.delete(cache_key)

        # Also invalidate related caches
        await cache_manager.delete(f"emitter_stats:{emitter_id}")
        await cache_manager.delete(f"emitter_list:*")  # Invalidate list caches

    async def _get_emitter_db_stats(self, db: Session, emitter_id: str) -> Dict[str, Any]:
        """Get database statistics for emitter."""
        try:
            # Count signals sent by this emitter
            from ..models import Signal
            signal_count = db.query(func.count(Signal.id)).filter(
                and_(Signal.emitter_id == emitter_id, Signal.is_active == True)
            ).scalar()

            # Get recent activity
            recent_signals = db.query(Signal).filter(
                and_(Signal.emitter_id == emitter_id, Signal.is_active == True)
            ).order_by(desc(Signal.created_at)).limit(10).all()

            # Calculate activity metrics
            if recent_signals:
                avg_ambiguity = sum(s.ambiguity_level for s in recent_signals) / len(recent_signals)
                avg_compression = sum(s.compression_ratio for s in recent_signals) / len(recent_signals)
                avg_emotional_load = sum(s.emotional_load for s in recent_signals) / len(recent_signals)
            else:
                avg_ambiguity = avg_compression = avg_emotional_load = 0.0

            return {
                'total_signals_sent': signal_count,
                'recent_activity': {
                    'signal_count': len(recent_signals),
                    'avg_ambiguity_level': avg_ambiguity,
                    'avg_compression_ratio': avg_compression,
                    'avg_emotional_load': avg_emotional_load
                },
                'last_activity': recent_signals[0].created_at.isoformat() if recent_signals else None
            }

        except Exception as e:
            logger.warning(f"Failed to get emitter DB stats: {e}")
            return {'error': 'Failed to retrieve database statistics'}

    async def bulk_create_emitters(self, db: Session, emitters_data: List[EmitterCreate]) -> List[Emitter]:
        """Bulk create emitters."""
        try:
            emitters = []

            for emitter_data in emitters_data:
                emitter = await self.create_emitter(db, emitter_data)
                emitters.append(emitter)

            logger.info(f"Bulk created {len(emitters)} emitters")
            return emitters

        except Exception as e:
            db.rollback()
            logger.error(f"Failed to bulk create emitters: {e}")
            raise

    async def get_emitter_recommendations(self, db: Session, scenario_context: Dict[str, Any]) -> List[Emitter]:
        """Get emitter recommendations based on scenario context."""
        try:
            # Analyze scenario context
            required_traits = scenario_context.get('required_traits', {})
            communication_style = scenario_context.get('communication_style', 'balanced')

            # Build query based on requirements
            query = db.query(Emitter).filter(Emitter.is_active == True)

            # Filter by intent clarity if specified
            if 'min_intent_clarity' in required_traits:
                query = query.filter(Emitter.intent_clarity >= required_traits['min_intent_clarity'])

            if 'max_intent_clarity' in required_traits:
                query = query.filter(Emitter.intent_clarity <= required_traits['max_intent_clarity'])

            # Filter by communication style match
            if communication_style == 'clear':
                query = query.filter(Emitter.intent_clarity >= 0.7)
            elif communication_style == 'expressive':
                query = query.filter(Emitter.expressiveness >= 0.7)
            elif communication_style == 'authoritative':
                query = query.filter(Emitter.authority_level >= 0.7)

            # Order by suitability score
            emitters = query.all()

            # Calculate and sort by suitability
            scored_emitters = []
            for emitter in emitters:
                suitability_score = self._calculate_emitter_suitability(emitter, scenario_context)
                scored_emitters.append((emitter, suitability_score))

            scored_emitters.sort(key=lambda x: x[1], reverse=True)

            recommended_emitters = [emitter for emitter, score in scored_emitters[:10]]  # Top 10

            return recommended_emitters

        except Exception as e:
            logger.error(f"Failed to get emitter recommendations: {e}")
            return []

    def _calculate_emitter_suitability(self, emitter: Emitter, scenario_context: Dict[str, Any]) -> float:
        """Calculate how suitable an emitter is for a scenario."""
        score = 0.0
        total_weight = 0.0

        # Intent clarity match
        required_clarity = scenario_context.get('required_traits', {}).get('intent_clarity', 0.5)
        clarity_match = 1.0 - abs(emitter.intent_clarity - required_clarity)
        score += clarity_match * 0.3
        total_weight += 0.3

        # Expressiveness match
        required_expressiveness = scenario_context.get('required_traits', {}).get('expressiveness', 0.5)
        expressiveness_match = 1.0 - abs(emitter.expressiveness - required_expressiveness)
        score += expressiveness_match * 0.2
        total_weight += 0.2

        # Authority match
        required_authority = scenario_context.get('required_traits', {}).get('authority', 0.5)
        authority_match = 1.0 - abs(emitter.authority_level - required_authority)
        score += authority_match * 0.2
        total_weight += 0.2

        # Confidence level (generally better to have confident emitters)
        score += emitter.confidence_level * 0.3
        total_weight += 0.3

        return score / total_weight if total_weight > 0 else 0.0

    async def analyze_emitter_performance(self, db: Session, emitter_id: str, time_range: str = "7d") -> Dict[str, Any]:
        """Analyze emitter performance over time."""
        try:
            emitter = await self.get_emitter(db, emitter_id)

            # Get engine performance stats
            engine_stats = await emitter_engine.get_emitter_stats(emitter_id)

            # Get signal history
            from ..models import Signal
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

            signals = db.query(Signal).filter(
                and_(
                    Signal.emitter_id == emitter_id,
                    Signal.created_at >= cutoff_date,
                    Signal.is_active == True
                )
            ).order_by(Signal.created_at).all()

            # Analyze signal characteristics over time
            signal_analysis = self._analyze_signal_history(signals)

            # Combine analyses
            analysis = {
                'emitter_info': {
                    'id': str(emitter.id),
                    'name': emitter.name,
                    'type': emitter.type
                },
                'time_range': time_range,
                'performance_metrics': engine_stats,
                'signal_analysis': signal_analysis,
                'trends': self._calculate_performance_trends(engine_stats, signal_analysis),
                'recommendations': self._generate_performance_recommendations(engine_stats, signal_analysis)
            }

            return analysis

        except Exception as e:
            logger.error(f"Failed to analyze emitter performance: {e}")
            return {'error': 'Analysis failed'}

    def _analyze_signal_history(self, signals: List['Signal']) -> Dict[str, Any]:
        """Analyze historical signal data."""
        if not signals:
            return {'no_signals': True}

        # Calculate averages
        avg_ambiguity = sum(s.ambiguity_level for s in signals) / len(signals)
        avg_compression = sum(s.compression_ratio for s in signals) / len(signals)
        avg_emotion = sum(s.emotional_load for s in signals) / len(signals)

        # Calculate trends
        if len(signals) > 1:
            early_signals = signals[:len(signals)//2]
            late_signals = signals[len(signals)//2:]

            early_ambiguity = sum(s.ambiguity_level for s in early_signals) / len(early_signals)
            late_ambiguity = sum(s.ambiguity_level for s in late_signals) / len(late_signals)
            ambiguity_trend = late_ambiguity - early_ambiguity
        else:
            ambiguity_trend = 0.0

        # Signal type distribution
        from ..models import SignalType
        type_distribution = {}
        for signal in signals:
            signal_type = signal.signal_type.value if hasattr(signal.signal_type, 'value') else str(signal.signal_type)
            type_distribution[signal_type] = type_distribution.get(signal_type, 0) + 1

        return {
            'total_signals': len(signals),
            'average_metrics': {
                'ambiguity_level': avg_ambiguity,
                'compression_ratio': avg_compression,
                'emotional_load': avg_emotion
            },
            'trends': {
                'ambiguity_change': ambiguity_trend
            },
            'type_distribution': type_distribution,
            'time_span': {
                'start': signals[0].created_at.isoformat() if signals else None,
                'end': signals[-1].created_at.isoformat() if signals else None
            }
        }

    def _calculate_performance_trends(self, engine_stats: Dict[str, Any], signal_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate performance trends."""
        trends = {}

        # Extract trend data from engine stats
        if 'performance_trends' in engine_stats:
            perf_trends = engine_stats['performance_trends']
            trends.update(perf_trends)

        # Add signal-based trends
        if 'trends' in signal_analysis:
            signal_trends = signal_analysis['trends']
            trends['signal_quality_trends'] = signal_trends

        return trends

    def _generate_performance_recommendations(self, engine_stats: Dict[str, Any], signal_analysis: Dict[str, Any]) -> List[str]:
        """Generate performance improvement recommendations."""
        recommendations = []

        # Analyze confidence trends
        if 'performance_trends' in engine_stats and 'confidence_score' in engine_stats['performance_trends']:
            confidence_trend = engine_stats['performance_trends']['confidence_score']
            if len(confidence_trend) > 1:
                recent_avg = sum(confidence_trend[-3:]) / min(3, len(confidence_trend))
                earlier_avg = sum(confidence_trend[:3]) / min(3, len(confidence_trend))

                if recent_avg < earlier_avg * 0.9:
                    recommendations.append("Confidence levels are declining. Consider adjusting communication parameters.")
                elif recent_avg > earlier_avg * 1.1:
                    recommendations.append("Confidence levels are improving. Current strategy is effective.")

        # Analyze signal quality
        if 'average_metrics' in signal_analysis:
            metrics = signal_analysis['average_metrics']

            if metrics.get('ambiguity_level', 0) > 0.7:
                recommendations.append("High signal ambiguity detected. Consider improving clarity in communication.")

            if metrics.get('compression_ratio', 1) < 0.8:
                recommendations.append("Signals are heavily compressed. Consider reducing information loss.")

            if metrics.get('emotional_load', 0) < 0.3:
                recommendations.append("Low emotional engagement. Consider increasing expressiveness.")

        # General recommendations
        if not recommendations:
            recommendations.append("Performance is stable. Continue current communication strategy.")

        return recommendations

    async def export_emitter_data(self, db: Session, emitter_id: str, format: str = "json") -> Dict[str, Any]:
        """Export emitter data for backup or analysis."""
        try:
            emitter = await self.get_emitter(db, emitter_id)
            stats = await self.get_emitter_stats(db, emitter_id)

            export_data = {
                'emitter': {
                    'id': str(emitter.id),
                    'name': emitter.name,
                    'type': emitter.type,
                    'intent_clarity': emitter.intent_clarity,
                    'expressiveness': emitter.expressiveness,
                    'cognitive_bias_profile': emitter.cognitive_bias_profile,
                    'communication_style': emitter.communication_style,
                    'emotional_state': emitter.emotional_state,
                    'confidence_level': emitter.confidence_level,
                    'authority_level': emitter.authority_level,
                    'created_at': emitter.created_at.isoformat(),
                    'updated_at': emitter.updated_at.isoformat()
                },
                'statistics': stats,
                'export_timestamp': datetime.now(timezone.utc).isoformat(),
                'export_format': format
            }

            return export_data

        except Exception as e:
            logger.error(f"Failed to export emitter data: {e}")
            raise

# Service instance
emitter_service = EmitterService()
