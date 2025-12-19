"""
SIGNALFRACTURE Signal Service
Comprehensive service layer for signal management with full CRUD operations,
validation, caching, and performance monitoring.
"""

import logging
from typing import List, Optional, Dict, Any, Tuple
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
import json
from datetime import datetime, timezone

from ..models import Signal, SignalType
from ..schemas import (
    SignalCreate, SignalUpdate, Signal as SignalSchema,
    PaginationInfo, ValidationErrorResponse
)
from ..db import cache_manager
from ..core.signal_engine import signal_engine
from ..config import settings

logger = logging.getLogger(__name__)

class SignalService:
    """Comprehensive signal service with all business logic."""

    def __init__(self):
        self.cache_ttl = settings.CACHE_TTL
        self.max_page_size = 100
        self.default_page_size = 50

    async def create_signal(self, db: Session, signal_data: SignalCreate) -> Signal:
        """Create a new signal with validation and caching."""
        try:
            # Validate signal data
            await self._validate_signal_data(signal_data)

            # Create signal instance
            signal = Signal(
                name=signal_data.name,
                signal_type=signal_data.signal_type,
                content=signal_data.content,
                intent=signal_data.intent,
                ambiguity_level=signal_data.ambiguity_level,
                compression_ratio=signal_data.compression_ratio,
                noise_profile=signal_data.noise_profile or {},
                emotional_load=signal_data.emotional_load,
                contextual_markers=signal_data.contextual_markers or {},
                cultural_context=signal_data.cultural_context or {},
                emitter_id=signal_data.emitter_id
            )

            # Add to database
            db.add(signal)
            db.commit()
            db.refresh(signal)

            # Cache the signal
            await self._cache_signal(signal)

            logger.info(f"Created signal: {signal.name} (ID: {signal.id})")
            return signal

        except Exception as e:
            db.rollback()
            logger.error(f"Failed to create signal: {e}")
            raise

    async def get_signal(self, db: Session, signal_id: str) -> Signal:
        """Get signal by ID with caching."""
        # Try cache first
        cache_key = f"signal:{signal_id}"
        cached_signal = await cache_manager.get(cache_key)

        if cached_signal:
            # Return cached data as Signal object
            signal_data = json.loads(cached_signal)
            signal = Signal(**signal_data)
            return signal

        # Query database
        signal = db.query(Signal).filter(
            and_(Signal.id == signal_id, Signal.is_active == True)
        ).first()

        if not signal:
            raise ValueError(f"Signal not found: {signal_id}")

        # Cache the result
        await self._cache_signal(signal)

        return signal

    async def update_signal(
        self,
        db: Session,
        signal_id: str,
        signal_update: SignalUpdate
    ) -> Signal:
        """Update signal with validation and cache invalidation."""
        try:
            # Get existing signal
            signal = await self.get_signal(db, signal_id)

            # Validate update data
            await self._validate_signal_update(signal, signal_update)

            # Apply updates
            update_data = signal_update.dict(exclude_unset=True)

            for field, value in update_data.items():
                if hasattr(signal, field):
                    setattr(signal, field, value)

            # Update timestamp
            signal.updated_at = datetime.now(timezone.utc)

            # Commit changes
            db.commit()
            db.refresh(signal)

            # Invalidate cache
            await self._invalidate_signal_cache(signal_id)

            # Re-cache updated signal
            await self._cache_signal(signal)

            logger.info(f"Updated signal: {signal.name} (ID: {signal.id})")
            return signal

        except Exception as e:
            db.rollback()
            logger.error(f"Failed to update signal {signal_id}: {e}")
            raise

    async def delete_signal(self, db: Session, signal_id: str) -> None:
        """Soft delete signal."""
        try:
            signal = await self.get_signal(db, signal_id)

            # Soft delete
            signal.is_active = False
            signal.updated_at = datetime.now(timezone.utc)

            db.commit()

            # Invalidate cache
            await self._invalidate_signal_cache(signal_id)

            logger.info(f"Deleted signal: {signal.name} (ID: {signal.id})")

        except Exception as e:
            db.rollback()
            logger.error(f"Failed to delete signal {signal_id}: {e}")
            raise

    async def list_signals(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 50,
        emitter_id: Optional[str] = None,
        signal_type: Optional[str] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc"
    ) -> Tuple[List[Signal], int]:
        """List signals with filtering, sorting, and pagination."""
        try:
            # Build query
            query = db.query(Signal).filter(Signal.is_active == True)

            # Apply filters
            if emitter_id:
                query = query.filter(Signal.emitter_id == emitter_id)

            if signal_type:
                query = query.filter(Signal.signal_type == SignalType(signal_type))

            # Get total count
            total_count = query.count()

            # Apply sorting
            if sort_order == "desc":
                query = query.order_by(desc(getattr(Signal, sort_by)))
            else:
                query = query.order_by(getattr(Signal, sort_by))

            # Apply pagination
            signals = query.offset(skip).limit(limit).all()

            # Cache individual signals
            for signal in signals:
                await self._cache_signal(signal)

            return signals, total_count

        except Exception as e:
            logger.error(f"Failed to list signals: {e}")
            raise

    async def get_signal_stats(self, db: Session, signal_id: str) -> Dict[str, Any]:
        """Get comprehensive signal statistics."""
        # Get signal
        signal = await self.get_signal(db, signal_id)

        # Get signal processing stats from engine
        engine_stats = await signal_engine.get_engine_stats()

        # Combine with database stats
        db_stats = await self._get_signal_db_stats(db, signal_id)

        return {
            'signal_info': {
                'id': str(signal.id),
                'name': signal.name,
                'type': signal.signal_type.value,
                'created_at': signal.created_at.isoformat(),
                'emitter_id': str(signal.emitter_id),
                'reception_count': len(signal.receptions) if signal.receptions else 0
            },
            'processing_stats': engine_stats,
            'database_stats': db_stats
        }

    async def _validate_signal_data(self, signal_data: SignalCreate) -> None:
        """Validate signal creation data."""
        # Validate distortion parameters
        if signal_data.ambiguity_level < 0 or signal_data.ambiguity_level > 1:
            raise ValueError("Ambiguity level must be between 0 and 1")

        if signal_data.compression_ratio < 0.1 or signal_data.compression_ratio > 10.0:
            raise ValueError("Compression ratio must be between 0.1 and 10.0")

        if signal_data.emotional_load < 0 or signal_data.emotional_load > 1:
            raise ValueError("Emotional load must be between 0 and 1")

        # Validate content structure
        if not signal_data.content:
            raise ValueError("Signal content cannot be empty")

        # Validate emitter exists (would check database in real implementation)
        if not signal_data.emitter_id:
            raise ValueError("Signal must have an emitter")

        # Validate intent structure
        if signal_data.intent and not isinstance(signal_data.intent, dict):
            raise ValueError("Signal intent must be a dictionary")

    async def _validate_signal_update(self, signal: Signal, update_data: SignalUpdate) -> None:
        """Validate signal update data."""
        # Validate numeric fields
        numeric_fields = ['ambiguity_level', 'compression_ratio', 'emotional_load']
        for field in numeric_fields:
            value = getattr(update_data, field, None)
            if value is not None:
                if field == 'ambiguity_level' and not (0.0 <= value <= 1.0):
                    raise ValueError("Ambiguity level must be between 0 and 1")
                elif field == 'compression_ratio' and not (0.1 <= value <= 10.0):
                    raise ValueError("Compression ratio must be between 0.1 and 10.0")
                elif field == 'emotional_load' and not (0.0 <= value <= 1.0):
                    raise ValueError("Emotional load must be between 0 and 1")

    async def _cache_signal(self, signal: Signal) -> None:
        """Cache signal data."""
        cache_key = f"signal:{signal.id}"
        signal_data = {
            'id': str(signal.id),
            'name': signal.name,
            'signal_type': signal.signal_type.value,
            'content': signal.content,
            'intent': signal.intent,
            'ambiguity_level': signal.ambiguity_level,
            'compression_ratio': signal.compression_ratio,
            'noise_profile': signal.noise_profile,
            'distortion_history': signal.distortion_history,
            'emotional_load': signal.emotional_load,
            'contextual_markers': signal.contextual_markers,
            'cultural_context': signal.cultural_context,
            'emitter_id': str(signal.emitter_id),
            'propagation_path': signal.propagation_path,
            'reception_history': signal.reception_history,
            'created_at': signal.created_at.isoformat() if signal.created_at else None,
            'updated_at': signal.updated_at.isoformat() if signal.updated_at else None,
            'is_active': signal.is_active
        }

        await cache_manager.set(cache_key, json.dumps(signal_data), ttl=self.cache_ttl)

    async def _invalidate_signal_cache(self, signal_id: str) -> None:
        """Invalidate signal cache."""
        cache_key = f"signal:{signal_id}"
        await cache_manager.delete(cache_key)

        # Also invalidate related caches
        await cache_manager.delete(f"signal_stats:{signal_id}")
        await cache_manager.delete(f"signal_list:*")  # Invalidate list caches

    async def _get_signal_db_stats(self, db: Session, signal_id: str) -> Dict[str, Any]:
        """Get database statistics for signal."""
        try:
            # Count interpretations of this signal
            from ..models import Interpretation
            interpretation_count = db.query(func.count(Interpretation.id)).filter(
                Interpretation.signal_id == signal_id
            ).scalar()

            # Get recent interpretations
            recent_interpretations = db.query(Interpretation).filter(
                Interpretation.signal_id == signal_id
            ).order_by(desc(Interpretation.created_at)).limit(10).all()

            # Calculate interpretation metrics
            if recent_interpretations:
                avg_confidence = sum(i.confidence_score for i in recent_interpretations) / len(recent_interpretations)
                avg_misalignment = sum(i.misalignment_vector.get('overall', 0) for i in recent_interpretations) / len(recent_interpretations)
                state_distribution = {}
                for interp in recent_interpretations:
                    state = interp.state.value if hasattr(interp.state, 'value') else str(interp.state)
                    state_distribution[state] = state_distribution.get(state, 0) + 1
            else:
                avg_confidence = avg_misalignment = 0.0
                state_distribution = {}

            return {
                'total_interpretations': interpretation_count,
                'recent_activity': {
                    'interpretation_count': len(recent_interpretations),
                    'avg_confidence_score': avg_confidence,
                    'avg_misalignment': avg_misalignment,
                    'interpretation_state_distribution': state_distribution
                },
                'last_interpretation': recent_interpretations[0].created_at.isoformat() if recent_interpretations else None
            }

        except Exception as e:
            logger.warning(f"Failed to get signal DB stats: {e}")
            return {'error': 'Failed to retrieve database statistics'}

    async def bulk_create_signals(self, db: Session, signals_data: List[SignalCreate]) -> List[Signal]:
        """Bulk create signals."""
        try:
            signals = []

            for signal_data in signals_data:
                signal = await self.create_signal(db, signal_data)
                signals.append(signal)

            logger.info(f"Bulk created {len(signals)} signals")
            return signals

        except Exception as e:
            db.rollback()
            logger.error(f"Failed to bulk create signals: {e}")
            raise

    async def get_signal_recommendations(self, db: Session, scenario_context: Dict[str, Any]) -> List[Signal]:
        """Get signal recommendations based on scenario context."""
        try:
            # Analyze scenario context
            required_characteristics = scenario_context.get('required_characteristics', {})
            communication_goal = scenario_context.get('communication_goal', 'balanced')

            # Build query based on requirements
            query = db.query(Signal).filter(Signal.is_active == True)

            # Filter by signal type if specified
            if 'signal_type' in required_characteristics:
                signal_type = required_characteristics['signal_type']
                query = query.filter(Signal.signal_type == SignalType(signal_type))

            # Filter by ambiguity level
            if 'max_ambiguity' in required_characteristics:
                query = query.filter(Signal.ambiguity_level <= required_characteristics['max_ambiguity'])

            if 'min_ambiguity' in required_characteristics:
                query = query.filter(Signal.ambiguity_level >= required_characteristics['min_ambiguity'])

            # Filter by compression
            if 'max_compression' in required_characteristics:
                query = query.filter(Signal.compression_ratio <= required_characteristics['max_compression'])

            # Order by suitability score
            signals = query.all()

            # Calculate and sort by suitability
            scored_signals = []
            for signal in signals:
                suitability_score = self._calculate_signal_suitability(signal, scenario_context)
                scored_signals.append((signal, suitability_score))

            scored_signals.sort(key=lambda x: x[1], reverse=True)

            recommended_signals = [signal for signal, score in scored_signals[:10]]  # Top 10

            return recommended_signals

        except Exception as e:
            logger.error(f"Failed to get signal recommendations: {e}")
            return []

    def _calculate_signal_suitability(self, signal: Signal, scenario_context: Dict[str, Any]) -> float:
        """Calculate how suitable a signal is for a scenario."""
        score = 0.0
        total_weight = 0.0

        required_characteristics = scenario_context.get('required_characteristics', {})

        # Ambiguity match
        required_ambiguity = required_characteristics.get('target_ambiguity', 0.5)
        ambiguity_match = 1.0 - abs(signal.ambiguity_level - required_ambiguity)
        score += ambiguity_match * 0.25
        total_weight += 0.25

        # Compression match
        required_compression = required_characteristics.get('target_compression', 1.0)
        compression_match = 1.0 - abs(signal.compression_ratio - required_compression) / 5.0  # Normalize
        score += compression_match * 0.2
        total_weight += 0.2

        # Emotional load match
        communication_goal = scenario_context.get('communication_goal', 'balanced')
        if communication_goal == 'emotional':
            emotional_target = 0.8
        elif communication_goal == 'factual':
            emotional_target = 0.2
        else:  # balanced
            emotional_target = 0.5

        emotional_match = 1.0 - abs(signal.emotional_load - emotional_target)
        score += emotional_match * 0.2
        total_weight += 0.2

        # Signal type appropriateness
        type_score = self._evaluate_signal_type_fit(signal.signal_type, scenario_context)
        score += type_score * 0.2
        total_weight += 0.2

        # Content richness (generally positive)
        content_richness = min(len(str(signal.content)) / 10000.0, 1.0)  # Normalize
        score += content_richness * 0.15
        total_weight += 0.15

        return score / total_weight if total_weight > 0 else 0.0

    def _evaluate_signal_type_fit(self, signal_type: SignalType, scenario_context: Dict[str, Any]) -> float:
        """Evaluate how well signal type fits scenario context."""
        communication_goal = scenario_context.get('communication_goal', 'balanced')

        type_fits = {
            SignalType.DIRECT: {
                'factual': 0.9,
                'clear': 0.9,
                'balanced': 0.7,
                'emotional': 0.3
            },
            SignalType.AMBIGUOUS: {
                'creative': 0.8,
                'balanced': 0.8,
                'persuasive': 0.7,
                'emotional': 0.6
            },
            SignalType.COMPRESSED: {
                'efficient': 0.9,
                'urgent': 0.8,
                'factual': 0.6,
                'balanced': 0.5
            },
            SignalType.DISTORTED: {
                'experimental': 0.8,
                'creative': 0.7,
                'challenging': 0.7,
                'balanced': 0.4
            },
            SignalType.FRACTURED: {
                'experimental': 0.6,
                'challenging': 0.9,
                'disruptive': 0.8,
                'balanced': 0.2
            }
        }

        return type_fits.get(signal_type, {}).get(communication_goal, 0.5)

    async def analyze_signal_performance(self, db: Session, signal_id: str, time_range: str = "7d") -> Dict[str, Any]:
        """Analyze signal performance over time."""
        try:
            signal = await self.get_signal(db, signal_id)

            # Get signal processing stats from engine
            engine_stats = await signal_engine.get_engine_stats()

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
                    Interpretation.signal_id == signal_id,
                    Interpretation.created_at >= cutoff_date
                )
            ).order_by(Interpretation.created_at).all()

            # Analyze interpretation patterns over time
            interpretation_analysis = self._analyze_signal_interpretations(interpretations)

            # Combine analyses
            analysis = {
                'signal_info': {
                    'id': str(signal.id),
                    'name': signal.name,
                    'type': signal.signal_type.value,
                    'ambiguity_level': signal.ambiguity_level,
                    'compression_ratio': signal.compression_ratio,
                    'emotional_load': signal.emotional_load
                },
                'time_range': time_range,
                'processing_stats': engine_stats,
                'interpretation_analysis': interpretation_analysis,
                'trends': self._calculate_signal_trends(interpretation_analysis),
                'recommendations': self._generate_signal_recommendations(signal, interpretation_analysis)
            }

            return analysis

        except Exception as e:
            logger.error(f"Failed to analyze signal performance: {e}")
            return {'error': 'Analysis failed'}

    def _analyze_signal_interpretations(self, interpretations: List['Interpretation']) -> Dict[str, Any]:
        """Analyze how a signal has been interpreted over time."""
        if not interpretations:
            return {'no_interpretations': True}

        # Calculate interpretation metrics
        confidence_scores = [i.confidence_score for i in interpretations]
        misalignment_scores = [i.misalignment_vector.get('overall', 0) for i in interpretations]
        semantic_drift_scores = [i.semantic_drift for i in interpretations]

        avg_confidence = sum(confidence_scores) / len(confidence_scores)
        avg_misalignment = sum(misalignment_scores) / len(misalignment_scores)
        avg_drift = sum(semantic_drift_scores) / len(semantic_drift_scores)

        # State distribution
        state_distribution = {}
        for interp in interpretations:
            state = interp.state.value if hasattr(interp.state, 'value') else str(interp.state)
            state_distribution[state] = state_distribution.get(state, 0) + 1

        # Fracture analysis
        fracture_risks = [i.fracture_indicators.get('fracture_risk', 0) for i in interpretations]
        avg_fracture_risk = sum(fracture_risks) / len(fracture_risks) if fracture_risks else 0

        # Success rate (based on confidence and non-collapsed state)
        successful_interpretations = sum(1 for i in interpretations if
                                       i.confidence_score > 0.6 and
                                       (i.state.value not in ['collapsed'] if hasattr(i.state, 'value') else True))
        success_rate = successful_interpretations / len(interpretations)

        # Trends over time
        if len(interpretations) > 1:
            early_interps = interpretations[:len(interpretations)//2]
            late_interps = interpretations[len(interpretations)//2:]

            early_confidence = sum(i.confidence_score for i in early_interps) / len(early_interps)
            late_confidence = sum(i.confidence_score for i in late_interps) / len(late_interps)
            confidence_trend = late_confidence - early_confidence

            early_misalignment = sum(i.misalignment_vector.get('overall', 0) for i in early_interps) / len(early_interps)
            late_misalignment = sum(i.misalignment_vector.get('overall', 0) for i in late_interps) / len(late_interps)
            misalignment_trend = late_misalignment - early_misalignment
        else:
            confidence_trend = misalignment_trend = 0.0

        return {
            'total_interpretations': len(interpretations),
            'average_metrics': {
                'confidence_score': avg_confidence,
                'misalignment': avg_misalignment,
                'semantic_drift': avg_drift,
                'fracture_risk': avg_fracture_risk
            },
            'state_distribution': state_distribution,
            'success_rate': success_rate,
            'trends': {
                'confidence_trend': confidence_trend,
                'misalignment_trend': misalignment_trend
            },
            'time_span': {
                'start': interpretations[0].created_at.isoformat() if interpretations else None,
                'end': interpretations[-1].created_at.isoformat() if interpretations else None
            }
        }

    def _calculate_signal_trends(self, interpretation_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate signal performance trends."""
        trends = {}

        # Extract trends from interpretation analysis
        if 'trends' in interpretation_analysis:
            trends.update(interpretation_analysis['trends'])

        # Add derived trends
        avg_metrics = interpretation_analysis.get('average_metrics', {})

        # Predict future performance based on current trends
        confidence_trend = interpretation_analysis['trends'].get('confidence_trend', 0)
        misalignment_trend = interpretation_analysis['trends'].get('misalignment_trend', 0)

        # Simple trend extrapolation
        predicted_confidence = avg_metrics.get('confidence_score', 0.5) + confidence_trend * 0.5
        predicted_misalignment = avg_metrics.get('misalignment', 0.5) + misalignment_trend * 0.5

        trends['predictions'] = {
            'predicted_confidence': max(0.0, min(1.0, predicted_confidence)),
            'predicted_misalignment': max(0.0, min(1.0, predicted_misalignment)),
            'trend_direction': 'improving' if confidence_trend > 0.1 else 'declining' if confidence_trend < -0.1 else 'stable'
        }

        return trends

    def _generate_signal_recommendations(self, signal: Signal, interpretation_analysis: Dict[str, Any]) -> List[str]:
        """Generate recommendations for signal improvement."""
        recommendations = []

        avg_metrics = interpretation_analysis.get('average_metrics', {})
        trends = interpretation_analysis.get('trends', {})

        # Analyze confidence levels
        avg_confidence = avg_metrics.get('confidence_score', 0.5)
        if avg_confidence < 0.4:
            recommendations.append("Low interpretation confidence. Consider reducing ambiguity or improving clarity.")
        elif avg_confidence > 0.8:
            recommendations.append("High interpretation confidence. Signal structure is effective.")

        # Analyze misalignment
        avg_misalignment = avg_metrics.get('misalignment', 0.5)
        if avg_misalignment > 0.7:
            recommendations.append("High misalignment detected. Consider adjusting signal intent or content structure.")
        elif avg_misalignment < 0.3:
            recommendations.append("Low misalignment. Signal is well-aligned with interpretations.")

        # Analyze trends
        confidence_trend = trends.get('confidence_trend', 0)
        if confidence_trend < -0.1:
            recommendations.append("Confidence levels are declining over time. Consider signal refresh or modification.")
        elif confidence_trend > 0.1:
            recommendations.append("Confidence levels are improving. Current signal evolution is positive.")

        # Analyze success rate
        success_rate = interpretation_analysis.get('success_rate', 0.5)
        if success_rate < 0.5:
            recommendations.append("Low interpretation success rate. Consider fundamental signal redesign.")
        elif success_rate > 0.8:
            recommendations.append("High interpretation success rate. Signal design is effective.")

        # Signal-specific recommendations
        if signal.ambiguity_level > 0.8:
            recommendations.append("Very high ambiguity may be causing interpretation difficulties.")

        if signal.compression_ratio < 0.5:
            recommendations.append("High compression may be losing important information.")

        if not recommendations:
            recommendations.append("Signal performance is stable. No immediate changes recommended.")

        return recommendations

    async def export_signal_data(self, db: Session, signal_id: str, format: str = "json") -> Dict[str, Any]:
        """Export signal data for backup or analysis."""
        try:
            signal = await self.get_signal(db, signal_id)
            stats = await self.get_signal_stats(db, signal_id)

            export_data = {
                'signal': {
                    'id': str(signal.id),
                    'name': signal.name,
                    'signal_type': signal.signal_type.value,
                    'content': signal.content,
                    'intent': signal.intent,
                    'ambiguity_level': signal.ambiguity_level,
                    'compression_ratio': signal.compression_ratio,
                    'noise_profile': signal.noise_profile,
                    'distortion_history': signal.distortion_history,
                    'emotional_load': signal.emotional_load,
                    'contextual_markers': signal.contextual_markers,
                    'cultural_context': signal.cultural_context,
                    'emitter_id': str(signal.emitter_id),
                    'propagation_path': signal.propagation_path,
                    'reception_history': signal.reception_history,
                    'created_at': signal.created_at.isoformat(),
                    'updated_at': signal.updated_at.isoformat()
                },
                'statistics': stats,
                'export_timestamp': datetime.now(timezone.utc).isoformat(),
                'export_format': format
            }

            return export_data

        except Exception as e:
            logger.error(f"Failed to export signal data: {e}")
            raise

# Service instance
signal_service = SignalService()
