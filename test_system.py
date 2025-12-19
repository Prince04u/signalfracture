#!/usr/bin/env python3
"""
SIGNALFRACTURE System Validation Script
Tests all components to ensure the system is ready for deployment.
"""

import sys
import os
import subprocess
import time
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / 'backend'))

def print_header(text):
    """Print a formatted header."""
    print(f"\n{'='*60}")
    print(f" {text}")
    print(f"{'='*60}")

def print_success(text):
    """Print a success message."""
    print(f"✅ {text}")

def print_error(text):
    """Print an error message."""
    print(f"❌ {text}")

def print_warning(text):
    """Print a warning message."""
    print(f"⚠️  {text}")

def test_backend_imports():
    """Test backend module imports."""
    print_header("Testing Backend Imports")

    try:
        from backend.app import app
        print_success("Main FastAPI app imports successfully")

        # Test core engines
        from backend.core.signal_engine import SignalEngine
        print_success("SignalEngine imports successfully")

        from backend.core.emitter_engine import EmitterEngine
        print_success("EmitterEngine imports successfully")

        from backend.core.receiver_engine import ReceiverEngine
        print_success("ReceiverEngine imports successfully")

        from backend.core.distortion_engine import DistortionEngine
        print_success("DistortionEngine imports successfully")

        from backend.core.fracture_engine import FractureEngine
        print_success("FractureEngine imports successfully")

        # Test services
        from backend.services.simulation_service import SimulationService
        print_success("SimulationService imports successfully")

        from backend.services.sfl_service import SFLService
        print_success("SFLService imports successfully")

        # Test analytics
        from backend.analytics.misalignment_index_engine import MisalignmentIndexEngine
        print_success("MisalignmentIndexEngine imports successfully")

        from backend.analytics.semantic_entropy_engine import SemanticEntropyEngine
        print_success("SemanticEntropyEngine imports successfully")

        return True

    except ImportError as e:
        print_error(f"Import error: {e}")
        return False

def test_database_models():
    """Test database model definitions."""
    print_header("Testing Database Models")

    try:
        from backend.models import Emitter, Receiver, Signal, Scenario, Simulation
        from backend.db import Base, engine

        print_success("All SQLAlchemy models import successfully")

        # Test table creation (without actually creating)
        from sqlalchemy import create_engine
        test_engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(test_engine)
        print_success("Database schema validates successfully")

        return True

    except Exception as e:
        print_error(f"Database model error: {e}")
        return False

def test_pydantic_schemas():
    """Test Pydantic schema validation."""
    print_header("Testing Pydantic Schemas")

    try:
        from backend.schemas import (
            EmitterCreate, ReceiverCreate, SignalCreate,
            ScenarioCreate, SimulationCreate
        )

        # Test schema validation
        emitter_data = {
            "name": "TestEmitter",
            "type": "human",
            "expressiveness": 0.8,
            "bias_sensitivity": 0.3,
            "contextual_awareness": 0.7,
            "intent_clarity": 0.9
        }

        emitter = EmitterCreate(**emitter_data)
        print_success("EmitterCreate schema validates successfully")

        receiver_data = {
            "name": "TestReceiver",
            "type": "human",
            "openness": 0.6,
            "bias_sensitivity": 0.4,
            "interpretation_depth": 0.7,
            "trust_threshold": 0.5
        }

        receiver = ReceiverCreate(**receiver_data)
        print_success("ReceiverCreate schema validates successfully")

        return True

    except Exception as e:
        print_error(f"Schema validation error: {e}")
        return False

def test_dsl_components():
    """Test DSL components."""
    print_header("Testing DSL Components")

    try:
        from backend.dsl.sfl_tokenizer import SFLTokenizer
        print_success("SFLTokenizer imports successfully")

        from backend.dsl.sfl_parser import SFLParser
        print_success("SFLParser imports successfully")

        from backend.dsl.sfl_compiler import SFLCompiler
        print_success("SFLCompiler imports successfully")

        from backend.dsl.sfl_validator import SFLValidator
        print_success("SFLValidator imports successfully")

        # Test basic tokenization
        tokenizer = SFLTokenizer()
        tokens = tokenizer.tokenize("scenario Test { emitters: { } }")
        print_success(f"SFL tokenization works: {len(tokens)} tokens generated")

        return True

    except Exception as e:
        print_error(f"DSL component error: {e}")
        return False

def test_simulation_engines():
    """Test simulation engines."""
    print_header("Testing Simulation Engines")

    try:
        from backend.core.simulation_engine import SimulationEngine
        print_success("SimulationEngine imports successfully")

        from backend.core.topology_engine import TopologyEngine
        print_success("TopologyEngine imports successfully")

        from backend.core.dynamics_engine import DynamicsEngine
        print_success("DynamicsEngine imports successfully")

        # Test basic engine instantiation
        sim_engine = SimulationEngine()
        print_success("SimulationEngine instantiates successfully")

        return True

    except Exception as e:
        print_error(f"Simulation engine error: {e}")
        return False

def test_analytics_engines():
    """Test analytics engines."""
    print_header("Testing Analytics Engines")

    try:
        from backend.analytics.misalignment_index_engine import MisalignmentIndexEngine
        from backend.analytics.semantic_entropy_engine import SemanticEntropyEngine
        from backend.analytics.fracture_depth_engine import FractureDepthEngine
        from backend.analytics.alignment_half_life_engine import AlignmentHalfLifeEngine

        print_success("All analytics engines import successfully")

        # Test basic instantiation
        misalignment_engine = MisalignmentIndexEngine()
        print_success("MisalignmentIndexEngine instantiates successfully")

        return True

    except Exception as e:
        print_error(f"Analytics engine error: {e}")
        return False

def test_frontend_structure():
    """Test frontend structure."""
    print_header("Testing Frontend Structure")

    frontend_path = Path(__file__).parent / 'frontend'

    # Check if package.json exists
    if (frontend_path / 'package.json').exists():
        print_success("Frontend package.json exists")
    else:
        print_error("Frontend package.json missing")
        return False

    # Check if src directory exists
    if (frontend_path / 'src').exists():
        print_success("Frontend src directory exists")
    else:
        print_error("Frontend src directory missing")
        return False

    # Check main App component
    if (frontend_path / 'src' / 'App.tsx').exists():
        print_success("Main App.tsx exists")
    else:
        print_error("Main App.tsx missing")
        return False

    # Check key components
    components_to_check = [
        'engine/SignalTopologyView.tsx',
        'panels/EmitterPanel.tsx',
        'services/apiClient.ts'
    ]

    for component in components_to_check:
        if (frontend_path / 'src' / component).exists():
            print_success(f"Component {component} exists")
        else:
            print_error(f"Component {component} missing")
            return False

    return True

def test_infrastructure():
    """Test infrastructure files."""
    print_header("Testing Infrastructure")

    infra_path = Path(__file__).parent / 'infra'

    required_files = [
        'docker-compose.yml',
        'Dockerfile.backend',
        'Dockerfile.frontend',
        'Makefile',
        'init.sql'
    ]

    for file in required_files:
        if (infra_path / file).exists():
            print_success(f"Infrastructure file {file} exists")
        else:
            print_error(f"Infrastructure file {file} missing")
            return False

    return True

def run_tests():
    """Run all tests."""
    print_header("SIGNALFRACTURE System Validation")
    print("Testing all components for deployment readiness...")

    tests = [
        ("Backend Imports", test_backend_imports),
        ("Database Models", test_database_models),
        ("Pydantic Schemas", test_pydantic_schemas),
        ("DSL Components", test_dsl_components),
        ("Simulation Engines", test_simulation_engines),
        ("Analytics Engines", test_analytics_engines),
        ("Frontend Structure", test_frontend_structure),
        ("Infrastructure", test_infrastructure),
    ]

    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print_error(f"Test {test_name} failed with exception: {e}")
            results.append((test_name, False))

    # Summary
    print_header("Test Results Summary")

    passed = 0
    total = len(results)

    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
        if result:
            passed += 1

    print(f"\nOverall: {passed}/{total} tests passed")

    if passed == total:
        print_success("🎉 SIGNALFRACTURE system is ready for deployment!")
        print("\nNext steps:")
        print("1. Run 'make build' to build all components")
        print("2. Run 'make up' to start the system")
        print("3. Run 'make monitor' to access monitoring dashboards")
        return True
    else:
        print_error("❌ Some tests failed. Please fix the issues before deployment.")
        return False

if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
