#!/usr/bin/env python3
"""
SIGNALFRACTURE Deployment Test Script
Quick health checks and basic functionality tests for deployed system.
"""

import requests
import time
import json
import sys
from pathlib import Path

# Configuration
BASE_URL = "http://localhost:8000"
TIMEOUT = 10

def test_service_health():
    """Test basic service health."""
    print("🔍 Testing service health...")

    try:
        response = requests.get(f"{BASE_URL}/docs", timeout=TIMEOUT)
        if response.status_code == 200:
            print("✅ Backend API is accessible")
            return True
        else:
            print(f"❌ Backend API returned status {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Cannot connect to backend: {e}")
        return False

def test_openapi_schema():
    """Test OpenAPI schema availability."""
    print("🔍 Testing OpenAPI schema...")

    try:
        response = requests.get(f"{BASE_URL}/openapi.json", timeout=TIMEOUT)
        if response.status_code == 200:
            schema = response.json()
            endpoints = len(schema.get('paths', {}))
            print(f"✅ OpenAPI schema loaded with {endpoints} endpoints")
            return True
        else:
            print(f"❌ OpenAPI schema returned status {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Cannot load OpenAPI schema: {e}")
        return False

def test_database_connection():
    """Test database connectivity via API."""
    print("🔍 Testing database connection...")

    try:
        response = requests.get(f"{BASE_URL}/emitters", timeout=TIMEOUT)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Database connection working (found {len(data)} emitters)")
            return True
        else:
            print(f"❌ Database query failed with status {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        return False

def test_sfl_compilation():
    """Test SFL compilation with basic scenario."""
    print("🔍 Testing SFL compilation...")

    basic_sfl = """
scenario TestScenario {
  emitters: {
    test_emitter { expressiveness: 0.8, intent_clarity: 0.9 }
  }
  receivers: {
    test_receiver { openness: 0.7, interpretation_depth: 0.8 }
  }
  signals: {
    test_signal { emitter: test_emitter, intent: 0.85 }
  }
}
"""

    try:
        response = requests.post(
            f"{BASE_URL}/sfl/compile",
            json={"script": basic_sfl},
            timeout=TIMEOUT
        )

        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                print("✅ SFL compilation successful")
                return True
            else:
                print(f"❌ SFL compilation failed: {result.get('errors', [])}")
                return False
        else:
            print(f"❌ SFL compilation request failed with status {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ SFL compilation test failed: {e}")
        return False

def test_simulation_execution():
    """Test basic simulation execution."""
    print("🔍 Testing simulation execution...")

    # First create a scenario
    scenario_data = {
        "name": "DeploymentTest",
        "description": "Test scenario for deployment validation",
        "emitter_ids": [],  # Will be populated from created entities
        "receiver_ids": [],
        "signal_ids": []
    }

    try:
        # Create test entities first
        emitter_response = requests.post(f"{BASE_URL}/emitters", json={
            "name": "TestEmitter",
            "type": "human",
            "expressiveness": 0.8,
            "intent_clarity": 0.9
        })
        if emitter_response.status_code == 200:
            emitter = emitter_response.json()
            scenario_data["emitter_ids"] = [emitter["id"]]

        receiver_response = requests.post(f"{BASE_URL}/receivers", json={
            "name": "TestReceiver",
            "type": "human",
            "openness": 0.7,
            "interpretation_depth": 0.8
        })
        if receiver_response.status_code == 200:
            receiver = receiver_response.json()
            scenario_data["receiver_ids"] = [receiver["id"]]

        signal_response = requests.post(f"{BASE_URL}/signals", json={
            "name": "TestSignal",
            "emitter_id": emitter["id"] if "emitter" in locals() else 1,
            "intent": 0.85
        })
        if signal_response.status_code == 200:
            signal = signal_response.json()
            scenario_data["signal_ids"] = [signal["id"]]

        # Create scenario
        scenario_response = requests.post(f"{BASE_URL}/scenarios", json=scenario_data)
        if scenario_response.status_code == 200:
            scenario = scenario_response.json()
            print("✅ Test scenario created successfully")

            # Run simulation
            sim_response = requests.post(f"{BASE_URL}/scenario/run", json={
                "scenario_id": scenario["id"]
            })

            if sim_response.status_code == 200:
                simulation = sim_response.json()
                print(f"✅ Simulation started: {simulation.get('message', 'Unknown status')}")
                return True
            else:
                print(f"❌ Simulation start failed with status {sim_response.status_code}")
                return False
        else:
            print(f"❌ Scenario creation failed with status {scenario_response.status_code}")
            return False

    except Exception as e:
        print(f"❌ Simulation test failed: {e}")
        return False

def test_frontend_access():
    """Test frontend accessibility."""
    print("🔍 Testing frontend access...")

    try:
        response = requests.get("http://localhost:3000", timeout=TIMEOUT)
        if response.status_code == 200:
            print("✅ Frontend is accessible")
            return True
        else:
            print(f"❌ Frontend returned status {response.status_code}")
            return False
    except Exception as e:
        print(f"⚠️  Frontend not accessible (may still be starting): {e}")
        return False

def test_monitoring():
    """Test monitoring systems."""
    print("🔍 Testing monitoring systems...")

    prometheus_ok = False
    grafana_ok = False

    try:
        prom_response = requests.get("http://localhost:9090", timeout=TIMEOUT)
        if prom_response.status_code == 200:
            prometheus_ok = True
            print("✅ Prometheus is accessible")
    except:
        print("⚠️  Prometheus not accessible")

    try:
        grafana_response = requests.get("http://localhost:3002", timeout=TIMEOUT)
        if grafana_response.status_code == 200:
            grafana_ok = True
            print("✅ Grafana is accessible")
    except:
        print("⚠️  Grafana not accessible")

    return prometheus_ok or grafana_ok

def run_all_tests():
    """Run all deployment tests."""
    print("🚀 SIGNALFRACTURE Deployment Test Suite")
    print("=" * 50)

    tests = [
        ("Service Health", test_service_health),
        ("OpenAPI Schema", test_openapi_schema),
        ("Database Connection", test_database_connection),
        ("SFL Compilation", test_sfl_compilation),
        ("Simulation Execution", test_simulation_execution),
        ("Frontend Access", test_frontend_access),
        ("Monitoring Systems", test_monitoring),
    ]

    results = []
    for test_name, test_func in tests:
        print(f"\n📋 Running: {test_name}")
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ Test {test_name} crashed: {e}")
            results.append((test_name, False))

    # Summary
    print("\n" + "=" * 50)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 50)

    passed = 0
    total = len(results)

    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
        if result:
            passed += 1

    success_rate = (passed / total) * 100
    print(".1f")

    if passed == total:
        print("\n🎉 ALL TESTS PASSED! SIGNALFRACTURE is fully operational!")
        print("\n🚀 Ready to explore meaning collapse!")
        print("   • Frontend: http://localhost:3000")
        print("   • API Docs: http://localhost:8000/docs")
        print("   • Monitoring: http://localhost:3002")

        return True
    elif passed >= total * 0.7:  # 70% success rate
        print(f"\n⚠️  MOST TESTS PASSED ({passed}/{total})")
        print("System is operational but some features may need attention.")
        return True
    else:
        print(f"\n❌ MOST TESTS FAILED ({passed}/{total})")
        print("Please check system deployment and logs.")
        print("Run 'docker-compose logs' for detailed information.")
        return False

if __name__ == "__main__":
    print("⏳ Waiting for services to be ready...")
    time.sleep(10)  # Give services time to start

    success = run_all_tests()
    sys.exit(0 if success else 1)
