# SIGNALFRACTURE Deployment Guide

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- 8GB+ RAM recommended
- 10GB+ disk space

### One-Command Deployment
```bash
cd signalfracture
docker-compose -f infra/docker-compose.yml up -d --build
```

### Access Points
- **Frontend**: http://localhost:3000
- **API Documentation**: http://localhost:8000/docs
- **API ReDoc**: http://localhost:8000/redoc
- **Monitoring Dashboard**: http://localhost:3002 (admin/signalfracture)
- **Prometheus Metrics**: http://localhost:9090
- **DSL Compiler**: http://localhost:3001

## 📊 System Architecture

### Services Overview
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   Backend API   │    │   PostgreSQL    │
│   (React)       │◄──►│   (FastAPI)     │◄──►│   Database      │
│   Port: 3000    │    │   Port: 8000    │    │   Port: 5432    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌─────────────────┐    ┌─────────────────┐
                    │   Redis Cache   │    │   Prometheus     │
                    │   Port: 6379    │    │   Port: 9090     │
                    └─────────────────┘    └─────────────────┘
                                 │
                    ┌─────────────────┐    ┌─────────────────┐
                    │   DSL Compiler │    │   Grafana        │
                    │   Port: 3001   │    │   Port: 3002     │
                    └─────────────────┘    └─────────────────┘
```

### Data Flow
1. **SFL Scripts** → DSL Compiler → Database Entities
2. **Frontend** → API → Simulation Engine → Analytics
3. **Monitoring** → Prometheus → Grafana Dashboards

## 🎯 Using SIGNALFRACTURE

### 1. Define a Scenario (SFL)

Create `example.sfl`:
```sfl
scenario CommunicationBreakdown {
  emitters: {
    alice { expressiveness: 0.9, bias: 0.2, intent: 0.95 }
    bob { expressiveness: 0.7, bias: 0.4, intent: 0.8 }
  }

  receivers: {
    charlie { openness: 0.8, depth: 0.9, bias: 0.15 }
    diana { openness: 0.6, depth: 0.7, bias: 0.35 }
  }

  signals: {
    message1 { emitter: alice, intent: 0.9, ambiguity: 0.1 }
    message2 { emitter: bob, intent: 0.75, ambiguity: 0.2 }
  }
}
```

### 2. Compile Scenario
```bash
curl -X POST http://localhost:8000/sfl/compile \
  -H "Content-Type: application/json" \
  -d '{"script": "'"$(cat example.sfl)"'"}'
```

Response:
```json
{
  "success": true,
  "result": {
    "scenario_id": "uuid-here",
    "entities": {
      "emitters": [...],
      "receivers": [...],
      "signals": [...]
    }
  }
}
```

### 3. Run Simulation
```bash
curl -X POST http://localhost:8000/scenario/run \
  -H "Content-Type: application/json" \
  -d '{"scenario_id": "uuid-here"}'
```

### 4. Monitor Progress
```bash
curl http://localhost:8000/scenario/state/{simulation_id}/{step}
```

### 5. View Analytics
```bash
curl http://localhost:8000/scenario/analytics/{simulation_id}
```

## 🔧 Advanced Configuration

### Environment Variables

Create `.env` file:
```bash
# Database
DATABASE_URL=postgresql://signalfracture:signalfracture_dev@postgres/signalfracture

# Redis
REDIS_URL=redis://redis:6379

# Application
DEBUG=false
ENVIRONMENT=production
SECRET_KEY=your-secret-key-here

# Monitoring
PROMETHEUS_ENABLED=true
GRAFANA_ADMIN_PASSWORD=your-password
```

### Scaling Services

```yaml
# docker-compose.override.yml
version: '3.8'
services:
  backend:
    deploy:
      replicas: 3
      resources:
        limits:
          cpus: '1.0'
          memory: 1G

  simulation-runner:
    deploy:
      replicas: 2
```

### Custom Monitoring

Access Grafana at http://localhost:3002:
- **SIGNALFRACTURE Dashboard**: Real-time metrics
- **System Overview**: Resource usage
- **Simulation Analytics**: Performance trends

## 📈 Example Scenarios

### Scenario 1: Simple Communication
```sfl
scenario SimpleChat {
  emitters: { user1 { expressiveness: 0.8, intent: 0.9 } }
  receivers: { user2 { openness: 0.7, depth: 0.8 } }
  signals: { msg { emitter: user1, intent: 0.85 } }
}
```

### Scenario 2: Complex Network
```sfl
scenario SocialNetwork {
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
    viral_post { emitter: influencer, intent: 0.9, ambiguity: 0.05 }
    comment { emitter: regular_user, intent: 0.7, ambiguity: 0.2 }
    rant { emitter: troll, intent: 0.3, ambiguity: 0.6 }
  }
}
```

### Scenario 3: Corporate Communication
```sfl
scenario CorporateMemo {
  emitters: {
    ceo { expressiveness: 0.9, bias: 0.1, intent: 0.95 }
    manager { expressiveness: 0.7, bias: 0.2, intent: 0.8 }
    employee { expressiveness: 0.5, bias: 0.4, intent: 0.6 }
  }
  receivers: {
    executive { openness: 0.8, depth: 0.9, bias: 0.1 }
    middle_mgr { openness: 0.6, depth: 0.7, bias: 0.2 }
    worker { openness: 0.4, depth: 0.5, bias: 0.3 }
  }
  signals: {
    strategy { emitter: ceo, intent: 0.95, ambiguity: 0.05 }
    directive { emitter: manager, intent: 0.8, ambiguity: 0.15 }
    feedback { emitter: employee, intent: 0.6, ambiguity: 0.25 }
  }
}
```

## 🔍 Troubleshooting

### Common Issues

**Port conflicts:**
```bash
# Check what's using ports
netstat -tulpn | grep :3000

# Change ports in docker-compose.yml
ports:
  - "3001:3000"  # Change host port
```

**Database connection issues:**
```bash
# Check database logs
docker-compose logs postgres

# Reset database
make db-reset
```

**Out of memory:**
```bash
# Increase Docker memory limit
# Or reduce simulation complexity
```

### Logs and Debugging

```bash
# View all service logs
docker-compose logs -f

# View specific service
docker-compose logs -f backend

# Check service health
docker-compose ps

# Restart services
docker-compose restart
```

### Performance Tuning

**For high-load scenarios:**
```yaml
# docker-compose.yml additions
services:
  backend:
    environment:
      - WORKERS=4
      - MAX_SIMULATION_STEPS=50000
    deploy:
      resources:
        limits:
          memory: 2G
        reservations:
          memory: 1G
```

## 📚 API Reference

### Core Endpoints

**SFL Compilation:**
```http
POST /sfl/compile
Content-Type: application/json

{
  "script": "scenario Test { ... }",
  "options": { "validate_only": false }
}
```

**Scenario Management:**
```http
POST /scenarios      # Create scenario
GET /scenarios       # List scenarios
GET /scenarios/{id}  # Get scenario
PUT /scenarios/{id}  # Update scenario
DELETE /scenarios/{id} # Delete scenario
```

**Simulation Control:**
```http
POST /scenario/run                   # Start simulation
GET /scenario/state/{sim_id}/{step}  # Get state
GET /scenario/analytics/{sim_id}     # Get analytics
```

**Entity Management:**
```http
GET /emitters     # List emitters
GET /receivers    # List receivers
GET /signals      # List signals
```

## 🎯 Next Steps

1. **Explore the Frontend**: Visit http://localhost:3000
2. **Try the API**: Check http://localhost:8000/docs
3. **Monitor Performance**: Use Grafana dashboards
4. **Create Custom Scenarios**: Experiment with SFL
5. **Analyze Results**: Study misalignment patterns

## 🆘 Support

**Documentation**: See README.md for detailed information
**Logs**: Use `docker-compose logs` for troubleshooting
**Health Checks**: All services include health endpoints
**Metrics**: Prometheus collects comprehensive metrics

---

**SIGNALFRACTURE**: *Where meaning goes to die... and be reborn through interpretation.* 🎯
