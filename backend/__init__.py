"""
SIGNALFRACTURE Backend Package
Ultra-high complexity signal interpretation and misalignment simulation backend.
"""

__version__ = "1.0.0"
__author__ = "SIGNALFRACTURE Team"
__description__ = "Signal Interpretation & Misalignment Engine"

# Import key components for easy access
from .app import app
from .config import settings
from .db import db_manager, get_async_db

# Core engines
from .core.signal_engine import signal_engine, process_signal, batch_process_signals
from .core.emitter_engine import emitter_engine, emit_signal
from .core.receiver_engine import receiver_engine, interpret_signal
from .core.distortion_engine import distortion_engine, apply_distortion, batch_apply_distortion
from .core.fracture_engine import fracture_engine, apply_fracture, batch_apply_fracture

# Services
from .services.emitter_service import emitter_service
from .services.receiver_service import receiver_service
from .services.signal_service import signal_service
from .services.scenario_service import scenario_service
from .services.simulation_service import simulation_service
from .services.analytics_service import analytics_service
from .services.sfl_service import sfl_service

# Models and schemas
from . import models
from . import schemas

__all__ = [
    # Package metadata
    '__version__',
    '__author__',
    '__description__',

    # Main application
    'app',
    'settings',

    # Database
    'db_manager',
    'get_async_db',

    # Core engines
    'signal_engine',
    'emitter_engine',
    'receiver_engine',
    'distortion_engine',
    'fracture_engine',

    # Engine functions
    'process_signal',
    'batch_process_signals',
    'emit_signal',
    'interpret_signal',
    'apply_distortion',
    'batch_apply_distortion',
    'apply_fracture',
    'batch_apply_fracture',

    # Services
    'emitter_service',
    'receiver_service',
    'signal_service',
    'scenario_service',
    'simulation_service',
    'analytics_service',
    'sfl_service',

    # Modules
    'models',
    'schemas'
]
