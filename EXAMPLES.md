# SIGNALFRACTURE Examples & Use Cases

## 🎯 Quick Start Examples

### Example 1: Basic Communication Test

**File**: `examples/basic_communication.sfl`

```sfl
scenario BasicCommunication {
  emitters: {
    sender { expressiveness: 0.8, intent_clarity: 0.9 }
  }
  receivers: {
    receiver { openness: 0.7, interpretation_depth: 0.8 }
  }
  signals: {
    message { emitter: sender, intent: 0.85 }
  }
}
```

**Expected Results**:
- Clean communication with minimal distortion
- Misalignment Index: ~0.2-0.3
- Semantic Drift: Low (< 20%)

### Example 2: Social Media Dynamics

**File**: `examples/social_media.sfl`

```sfl
scenario SocialMediaSpread {
  emitters: {
    influencer { expressiveness: 0.95, bias: 0.1 }
    regular_user { expressiveness: 0.6, bias: 0.3 }
    troll { expressiveness: 0.4, bias: 0.8 }
  }
  receivers: {
    engaged { openness: 0.9, depth: 0.85 }
    skeptical { openness: 0.5, depth: 0.9 }
    indifferent { openness: 0.3, depth: 0.4 }
  }
  signals: {
    viral_post { emitter: influencer, intent: 0.9 }
    comment { emitter: regular_user, intent: 0.7 }
    rant { emitter: troll, intent: 0.3 }
  }
}
```

**Expected Results**:
- High variation in interpretation quality
- Troll signals show extreme misalignment
- Viral content maintains better fidelity

### Example 3: Corporate Communication Chain

**File**: `examples/corporate_memo.sfl`

```sfl
scenario CorporateCommunication {
  emitters: {
    ceo { expressiveness: 0.9, intent_clarity: 0.95 }
    manager { expressiveness: 0.6, intent_clarity: 0.7 }
  }
  receivers: {
    executive { openness: 0.8, interpretation_depth: 0.9 }
    employee { openness: 0.5, interpretation_depth: 0.5 }
  }
  signals: {
    strategy { emitter: ceo, intent: 0.95 }
    directive { emitter: manager, intent: 0.7 }
  }
}
```

**Expected Results**:
- CEO communication maintains high fidelity
- Manager communication shows moderate degradation
- Employee interpretation shows significant drift

## 🧪 Advanced Research Scenarios

### Scenario: Cultural Translation Effects

```sfl
scenario CulturalTranslation {
  emitters: {
    native_speaker { expressiveness: 0.9, contextual_awareness: 0.95 }
    translator { expressiveness: 0.7, contextual_awareness: 0.6 }
  }
  receivers: {
    same_culture { openness: 0.8, bias_sensitivity: 0.2 }
    different_culture { openness: 0.6, bias_sensitivity: 0.6 }
  }
  signals: {
    direct_message { emitter: native_speaker, intent: 0.9, ambiguity: 0.1 }
    translated_message { emitter: translator, intent: 0.7, ambiguity: 0.3 }
  }
}
```

**Research Question**: How does cultural context affect semantic preservation?

### Scenario: Emergency Communication Breakdown

```sfl
scenario EmergencyResponse {
  emitters: {
    first_responder { expressiveness: 0.8, bias: 0.1 }
    dispatcher { expressiveness: 0.9, bias: 0.05 }
    witness { expressiveness: 0.5, bias: 0.4 }
  }
  receivers: {
    emergency_team { openness: 0.95, trust_threshold: 0.8 }
    public { openness: 0.6, trust_threshold: 0.5 }
    media { openness: 0.7, trust_threshold: 0.6 }
  }
  signals: {
    urgent_call { emitter: first_responder, intent: 0.95, ambiguity: 0.05 }
    official_statement { emitter: dispatcher, intent: 0.9, ambiguity: 0.02 }
    eyewitness_account { emitter: witness, intent: 0.6, ambiguity: 0.4 }
  }
}
```

**Research Question**: How does stress and urgency affect communication reliability?

## 📊 Understanding the Results

### Key Metrics to Monitor

1. **Misalignment Index** (0.0 - 1.0)
   - < 0.2: Excellent communication
   - 0.2 - 0.4: Good communication
   - 0.4 - 0.6: Moderate misalignment
   - 0.6 - 0.8: Significant drift
   - > 0.8: Severe breakdown

2. **Semantic Entropy** (0.0 - 1.0)
   - Measures information disorder
   - Higher values = more unpredictable interpretations

3. **Fracture Depth** (0.0 - 1.0)
   - Measures how completely meaning collapses
   - Tracks progression from coherent to meaningless

4. **Alignment Half-Life** (steps)
   - How long meaning remains intact
   - Shorter = faster degradation

### Interpreting Visualizations

#### Signal Topology View
- **Node Colors**: Emitter (red), Signal (yellow), Receiver (blue)
- **Edge Thickness**: Signal strength/flow
- **Node Size**: Entity influence/complexity

#### Interpretation Drift View
- **Blue Line**: Confidence levels
- **Red Line**: Semantic drift
- **Trend Line**: Overall degradation pattern

#### Misalignment Heatmap
- **Color Intensity**: Degree of misalignment
- **Dark Red**: Critical breakdown zones
- **Light Green**: Well-aligned communication

#### Meaning Collapse Timeline
- **Event Types**: Semantic drift, interpretation failure, complete collapse
- **Severity Levels**: Minor, moderate, major, catastrophic
- **Recovery Time**: Steps needed to restore meaning

## 🔬 Research Applications

### Communication Theory Research
- Test Shannon-Weaver model extensions
- Study channel capacity vs. interpretation complexity
- Analyze feedback loop effects on meaning preservation

### Cognitive Science Studies
- Model cognitive bias effects on comprehension
- Study schema activation and application
- Research interpretation depth vs. accuracy trade-offs

### Social Network Analysis
- Model information diffusion with distortion
- Study echo chamber effects
- Analyze viral content mutation patterns

### Organizational Communication
- Study corporate hierarchy communication degradation
- Model knowledge transfer inefficiencies
- Analyze decision-making information loss

## 🛠️ Custom Scenario Creation

### SFL Grammar Reference

```ebnf
scenario ::= "scenario" IDENTIFIER "{" entities "}"

entities ::= emitters receivers signals

emitters ::= "emitters:" "{" emitter* "}"
emitter ::= IDENTIFIER "{" properties "}"

receivers ::= "receivers:" "{" receiver* "}"
receiver ::= IDENTIFIER "{" properties "}"

signals ::= "signals:" "{" signal* "}"
signal ::= IDENTIFIER "{" signal_properties "}"

properties ::= (IDENTIFIER ":" value ",")*
signal_properties ::= "emitter:" IDENTIFIER "," properties

value ::= NUMBER | STRING | "true" | "false"
```

### Property Reference

**Emitter Properties**:
- `expressiveness`: Communication clarity (0.0-1.0)
- `bias_sensitivity`: How biases affect output (0.0-1.0)
- `contextual_awareness`: Situation adaptation (0.0-1.0)
- `intent_clarity`: How clearly intent is conveyed (0.0-1.0)

**Receiver Properties**:
- `openness`: Willingness to accept signals (0.0-1.0)
- `bias_sensitivity`: How biases affect interpretation (0.0-1.0)
- `interpretation_depth`: Analysis thoroughness (0.0-1.0)
- `trust_threshold`: Minimum confidence required (0.0-1.0)

**Signal Properties**:
- `intent`: Original meaning clarity (0.0-1.0)
- `ambiguity`: Multi-interpretation potential (0.0-1.0)
- `compression`: Information condensation (0.0-1.0)
- `distortion`: Noise/introduction level (0.0-1.0)

## 📈 Performance Benchmarks

### Expected Results by Scenario Type

| Scenario Type | Misalignment | Entropy | Fracture Depth | Half-Life |
|---------------|-------------|---------|----------------|-----------|
| Simple Chat | 0.1-0.2 | 0.1-0.2 | 0.0-0.1 | 50+ steps |
| Social Media | 0.3-0.5 | 0.3-0.5 | 0.2-0.4 | 20-40 steps |
| Corporate | 0.4-0.6 | 0.4-0.6 | 0.3-0.5 | 15-30 steps |
| Emergency | 0.5-0.7 | 0.5-0.7 | 0.4-0.6 | 10-20 steps |
| Crisis | 0.7-0.9 | 0.7-0.9 | 0.6-0.8 | 5-15 steps |

## 🎯 Best Practices

1. **Start Simple**: Begin with basic scenarios to understand metrics
2. **Iterate Gradually**: Add complexity one parameter at a time
3. **Compare Scenarios**: Use consistent baselines for comparison
4. **Monitor Trends**: Watch for unexpected behavior patterns
5. **Document Findings**: Record observations and hypotheses

## 🔗 Integration Examples

### API Usage

```python
import requests

# Compile SFL scenario
response = requests.post("http://localhost:8000/sfl/compile", json={
    "script": open("scenario.sfl").read()
})

# Run simulation
scenario_id = response.json()["result"]["scenario_id"]
sim_response = requests.post("http://localhost:8000/scenario/run", json={
    "scenario_id": scenario_id
})

# Monitor progress
simulation_id = sim_response.json()["simulation_id"]
analytics = requests.get(f"http://localhost:8000/scenario/analytics/{simulation_id}")
```

### Automated Testing

```bash
# Test all examples
for scenario in examples/*.sfl; do
    echo "Testing $scenario"
    curl -X POST http://localhost:8000/sfl/compile \
         -d "{\"script\": \"$(cat $scenario)\"}" \
         -H "Content-Type: application/json"
done
```

---

*"In SIGNALFRACTURE, every communication is a translation, and every translation is a transformation."*
