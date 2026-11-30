# FinLens AI — Deployment Architecture

# Overview

FinLens AI is a modular monolith FastAPI backend with a React Vite frontend,
backed by MongoDB. This document describes the production deployment
architecture, infrastructure requirements, and deployment procedures.

# Architecture Diagram

```
┌─────────────────┐      ┌──────────────────┐      ┌─────────────────┐
│   Load Balancer │─────▶│   Backend (FastAPI) │─────▶│   MongoDB       │
│   (Nginx/ALB)   │      │   (Python 3.13)     │      │   (Primary)     │
└─────────────────┘      └──────────────────┘      └─────────────────┘
       │                          │                   │
       │                          │                   └─────────────────┘
       │                          │                   └── (Optional Replica)
       │                          │
       ▼                          ▼
┌─────────────────┐      ┌──────────────────┐
│   Frontend      │      │   ChromaDB       │
│   (React/Vite)  │      │   (Vector DB)    │
│   (Static)      │      │   (Optional)     │
└─────────────────┘      └──────────────────┘
```

# Component Overview

## Backend (FastAPI)

- **Language**: Python 3.13+
- **Framework**: FastAPI
- **Database**: MongoDB 7.x
- **Vector DB**: ChromaDB (optional, for RAG)
- **LLM**: Ollama (local) or Cloud LLM provider
- **Process**: Gunicorn/Uvicorn with multiple workers

## Frontend (React)

- **Language**: JavaScript (React 18)
- **Build Tool**: Vite
- **Styling**: Tailwind CSS
- **Deployment**: Static files served by Nginx or CDN

## Infrastructure Requirements

### Minimum Production Specifications

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| CPU | 2 vCPU | 4+ vCPU |
| RAM | 4 GB | 8+ GB |
| Storage | 50 GB SSD | 100+ GB SSD |
| MongoDB | 7.x | 7.x+ Replica Set |
| ChromaDB | 0.5.x+ | 0.5.x+ (separate instance) |

### Network Requirements

- Port 80/443: HTTP/HTTPS (Load Balancer)
- Port 8000: Backend API (internal)
- Port 3000: Frontend (internal, behind load balancer)
- Port 27017: MongoDB (internal network only)
- Port 8000: ChromaDB (internal network only, optional)

# Deployment Options

## Option 1: Docker Compose (Single Server)

Suitable for small to medium deployments on a single server.

```yaml
# docker-compose.prod.yml
version: "3.8"

services:
  mongodb:
    image: mongo:7.0.11
    restart: unless-stopped
    volumes:
      - mongodb_data:/data/db
    command: ["mongod", "--bind_ip_all", "--wiredTigerCacheSizeGB", "2"]

  backend:
    build: ./backend
    restart: unless-stopped
    environment:
      - MONGODB_URL=mongodb://mongodb:27017
      - MONGODB_DB_NAME=finlens_ai
      - ENVIRONMENT=production
      - DEBUG=false
    depends_on:
      - mongodb

  frontend:
    build: ./frontend
    restart: unless-stopped
    depends_on:
      - backend

  nginx:
    image: nginx:alpine
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/conf.d/default.conf
    depends_on:
      - backend
      - frontend

volumes:
  mongodb_data:
```

## Option 2: Kubernetes (Multi-Node)

Suitable for large-scale deployments requiring high availability.

See `k8s/` directory for Kubernetes manifests.

## Option 3: Cloud Managed Services

- **Database**: MongoDB Atlas (managed)
- **Vector DB**: ChromaDB on Kubernetes or managed vector DB
- **Frontend**: Static hosting (S3 + CloudFront, Vercel, Netlify)
- **Backend**: Container service (ECS, EKS, GKE, AKS)
- **Load Balancer**: AWS ALB, GCP Load Balancer, Azure Load Balancer

# Security Configuration

## TLS/SSL

- Obtain SSL/TLS certificate from Let's Encrypt or commercial CA
- Configure HTTPS on load balancer
- Enforce HTTPS redirects
- Use strong cipher suites
- Enable HSTS

## Secrets Management

- Store secrets in environment variables or secret manager (AWS Secrets Manager, Azure Key Vault, GCP Secret Manager)
- Never commit secrets to version control
- Rotate secrets regularly
- Use least-privilege access principles

## Network Security

- Restrict MongoDB access to backend only
- Use VPC private subnets for database
- Enable security groups/firewall rules
- Implement WAF for DDoS protection

# Backup Strategy

## MongoDB Backups

### Daily Full Backup

```bash
# Using mongodump
mongodump --uri="mongodb://mongodb:27017" --db=finlens_ai --out=/backup/$(date +%Y%m%d)

# Using MongoDB Cloud Backup (MongoDB Atlas)
# Configure automated daily snapshots
```

### Point-in-Time Recovery

Enable MongoDB oplog for point-in-time recovery:
```yaml
replication:
  replSetName: "finlens_repl"
```

### Backup Schedule

| Backup Type | Frequency | Retention |
|-------------|-----------|-----------|
| Full Backup | Daily | 7 days |
| Weekly Full | Weekly | 4 weeks |
| Monthly Full | Monthly | 12 months |

### Restore Procedure

```bash
mongorestore --uri="mongodb://mongodb:27017" --db=finlens_ai /backup/20240115/finlens_ai
```

# Configuration Management

## Environment Variables

| Variable | Default | Required | Description |
|----------|---------|----------|-------------|
| MONGODB_URL | mongodb://localhost:27017 | Yes | MongoDB connection URI |
| MONGODB_DB_NAME | finlens_ai | No | Database name |
| ENVIRONMENT | development | Yes | development/production |
| DEBUG | false | Yes | Disable in production |
| SECRET_KEY | - | Yes | Application secret key |
| LLM_PROVIDER | ollama | No | ollama or cloud |
| LLM_MODEL | llama3.2 | No | LLM model name |
| OLLAMA_BASE_URL | http://localhost:11434 | No | Ollama endpoint |
| CLOUD_LLM_API_KEY | - | No* | Cloud LLM API key |
| CLOUD_LLM_BASE_URL | - | No | Cloud LLM endpoint |
| EMBEDDING_MODEL | nomic-embed-text | No | Embedding model |
| SECRET_KEY | - | Yes | Session/token secret |

*Required when LLM_PROVIDER=cloud

## Configuration Best Practices

- Never commit `.env` to version control
- Use different `.env` files for each environment
- Use secrets manager for production secrets
- Rotate secrets regularly
- Validate configuration on startup

# Health Monitoring

## Health Endpoints

- `GET /api/v1/health` - Basic health check
- `GET /api/v1/llm/health` - LLM provider health
- `GET /api/v1/llm/usage` - LLM usage statistics

## Monitoring Checklist

- [ ] MongoDB connection status
- **** API response times
- **** Error rates
- **** Disk space
- **** Memory usage
- **** CPU usage
- **** LLM provider availability
- **** ChromaDB availability (if used)

# Logging

## Log Levels

- **ERROR**: Application errors, exceptions
- **WARN**: Warnings, non-critical issues
- **INFO**: General application events
- **DEBUG**: Debug information (development only)

## Log Destinations

- **Development**: Console output
- **Production**: Centralized logging (ELK stack, CloudWatch, etc.)
- **Errors**: Separate error log file

# Scaling Considerations

## Horizontal Scaling

- Scale backend horizontally behind load balancer
- Use MongoDB replica sets for read scaling
- Use ChromaDB cluster for vector search scaling
- Use CDN for frontend static assets

## Vertical Scaling

- Increase MongoDB RAM for better caching
- Increase backend CPU for LLM inference
- Increase frontend CDN edge locations

# Disaster Recovery

## RTO (Recovery Time Objective): < 4 hours

## RPO (Recovery Point Objective): < 1 hour

## Disaster Recovery Steps

1. Restore MongoDB from latest backup
2. Restore application configuration from version control
3. Reconfigure environment variables
4. Restart application services
5. Verify health endpoints
6. Update DNS if failing over to secondary region

# Checklist

## Pre-Deployment Checklist

- [ ] All environment variables configured
- **** SSL/TLS certificates installed
- **** MongoDB backup configured
- **** CORS origins configured for production
- **** Secret keys generated and secured
- **** LLM provider configured and tested
- **** Health endpoints responding
- **** Error monitoring configured

## Post-Deployment Checklist

- [ ] Health endpoints responding
- **** Authentication working
- **** API endpoints responding
- **** Database connectivity verified
- **** Error monitoring active
- **** Backup verified
- **** SSL certificate valid
- **** Performance acceptable

# Support

For deployment issues, check:
1. Application logs
2. MongoDB logs
3. Load balancer logs
4. Health endpoints
5. Error monitoring dashboard
