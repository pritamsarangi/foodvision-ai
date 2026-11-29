# FoodVision AI 🍕🍜

[![CI Pipeline](https://github.com/pritamsarangi/foodvision-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/pritamsarangi/foodvision-ai/actions/workflows/ci.yml)
[![Automated Tests](https://img.shields.io/badge/automated%20tests-65%20passed-success.svg)](https://github.com/pritamsarangi/foodvision-ai)
[![Python](https://img.shields.io/badge/python-3.10%20%7C%203.9-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com/)
[![Flutter](https://img.shields.io/badge/Flutter-3.41.4%20Web-02569B.svg)](https://flutter.dev/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15%20%28Neon%20RLS%29-336791.svg)](https://neon.tech/)
[![Cache](https://img.shields.io/badge/Cache-Valkey%208.0%20%7C%20LRU-DC382D.svg)](https://valkey.io/)
[![Cloudflare](https://img.shields.io/badge/Edge-Cloudflare%20Workers-F38020.svg)](https://lively-frog-75d6.pritamsarangi70.workers.dev/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**FoodVision AI** is an enterprise-grade, end-to-end Computer Vision platform that classifies food imagery across **270 categories** using a fine-tuned **EfficientNet-B0** convolutional neural network. Built with a production-first mindset on a **strict $0 / ₹0 cloud budget**, it features sub-5ms cryptographic inference caching, dual-layer sliding-window traffic throttling, zero-trust PostgreSQL Row-Level Security, and full-spectrum Prometheus telemetry.

---

## 🌐 Live Deployments

| Component | Platform | URL |
| :--- | :--- | :--- |
| **Flutter Web Client** | Cloudflare Workers Global Edge | [lively-frog-75d6.pritamsarangi70.workers.dev](https://lively-frog-75d6.pritamsarangi70.workers.dev/) |
| **API Engine** | Render Cloud Container | [foodvision-ai-6n9x.onrender.com](https://foodvision-ai-6n9x.onrender.com) |
| **Liveness Probe** | FastAPI Health Check | [/api/v1/health/live](https://foodvision-ai-6n9x.onrender.com/api/v1/health/live) |
| **Readiness Probe** | DB & Model Verification | [/api/v1/health/ready](https://foodvision-ai-6n9x.onrender.com/api/v1/health/ready) |
| **Prometheus Telemetry** | OpenMetrics Scrape Target | [/metrics](https://foodvision-ai-6n9x.onrender.com/metrics) |

---

## 🏛️ System Architecture

```mermaid
flowchart TD
    subgraph Client ["Client Layer"]
        A["Flutter Web App (HTML5 Canvas / WebAssembly)"]
    end

    subgraph Edge ["Edge & CDN Layer ($0 Budget)"]
        B["Cloudflare Workers (Edge Static Hosting)"]
        C["Cloudflare Reverse Proxy & SSL Termination"]
    end

    subgraph Backend ["FastAPI Application Server (Render CPU)"]
        D["Telemetry Middleware (X-Request-ID, Latency)"]
        E["Traffic Controller (Sliding-Window Rate Limiting)"]
        F["Authentication & RBAC (Argon2id + Dual JWT)"]
        G["Inference Cache Service (SHA-256 Fingerprint)"]
        H["EfficientNet-B0 ML Inference Engine (270 Classes)"]
    end

    subgraph Persistence ["Persistence & Cache Layer"]
        I[("Valkey 8.0 Cluster / In-Memory LRU Cache")]
        J[("Neon Serverless PostgreSQL (Row-Level Security)")]
    end

    subgraph Observability ["Observability & Metrics"]
        K["Prometheus Metrics Engine (/metrics)"]
    end

    A -->|"1. HTTPS / Assets"| B
    A -->|"2. API Requests"| C
    C -->|"3. Proxy with CF-Connecting-IP"| D
    D --> E
    E -->|"Check IP / User Quota"| I
    E --> F
    F -->|"Validate Token"| J
    F --> G
    G -->|"4a. Check SHA-256 Cache"| I
    G -->|"4b. Cache MISS: Run Model"| H
    H -->|"5. Store Result (24h TTL)"| I
    G -->|"6. Save Prediction with RLS"| J
    D -->|"Telemetry & Histograms"| K
```

---

## ⚡ Inference Performance & Benchmark

By integrating cryptographic image fingerprinting (SHA-256) with a dual-layer cache (Valkey 8.0 distributed primary + in-memory LRU fallback), FoodVision AI bypasses TensorFlow matrix multiplication for previously seen images:

| Metric | Cold Inference (Cache MISS) | Cached Inference (Cache HIT) | Improvement |
| :--- | :--- | :--- | :--- |
| **End-to-End Latency** | **~350 ms** | **~2.8 ms** | **~125× Speedup** |
| **TensorFlow Computation** | Full Forward Pass | **Completely Bypassed** | 100% CPU Saved |
| **Server CPU Utilization** | ~85% Single-Core Spike | **< 0.5% Idle** | Near Zero Load |
| **Database History Write** | Created with Context | Created with Context | Identical User Context |
| **Response Headers** | `X-Cache: MISS` | `X-Cache: HIT` | Verified via Header |

---

## 🔁 Request Lifecycle Flow

```mermaid
sequenceDiagram
    autonumber
    actor User as User (Flutter Web)
    participant Edge as Cloudflare Edge
    participant API as FastAPI Gateway
    participant Limiter as Valkey Rate Limiter
    participant Cache as Inference Cache
    participant Model as EfficientNet-B0
    participant DB as Neon PostgreSQL (RLS)

    User->>Edge: Upload Food Image (POST /api/v1/predict)
    Edge->>API: Forward with X-Request-ID & Client IP
    API->>Limiter: Sliding-Window Check (Guest: 10/min, User: 30/min)
    alt Rate Limit Exceeded
        Limiter-->>User: 429 Too Many Requests (Retry-After: Ns)
    else Quota Allowed
        API->>Cache: Compute SHA-256 & Query Key (cache:predict:v1:hash)
        alt Cache HIT (Sub-5ms)
            Cache-->>API: Return Cached Top-5 (2.5ms)
        else Cache MISS
            Cache->>Model: Execute Forward Pass on Threadpool (320ms)
            Model-->>Cache: Top-5 Probabilities + Confidence
            Cache->>Limiter: Store in Valkey & In-Memory LRU (TTL 86400s)
        end
        API->>DB: SET LOCAL app.current_user_id; INSERT into predictions;
        DB-->>API: Saved Record ID
        API-->>User: 200 OK + Prediction JSON + X-Cache (HIT/MISS)
    end
```

---

## 🧱 Core Engineering Pillars

### 1. Machine Learning & Out-of-Distribution Guardrails
- **Backbone**: EfficientNet-B0 fine-tuned on 270 classes (Food-101 combined taxonomy).
- **Out-of-Distribution (OOD) Protection**: Heuristic confidence thresholding ($< 0.35$) tags ambiguous imagery, prompting the user with an "Unrecognized / Non-Food Item" alert rather than serving misleading classifications.
- **Top-5 Ranking**: Generates calibrated confidence distributions with nutrition estimations.

### 2. Dual-Layer Traffic Control & Rate Limiting
- **Algorithm**: Distributed Sliding-Window Log implemented with Valkey sorted sets (`ZSET`), eliminating the boundary-reset vulnerabilities inherent to fixed-window limiters.
- **Tiered Quotas**:
  - **Guests**: 10 requests / 60 seconds (keyed by client IP resolved via `CF-Connecting-IP`).
  - **Authenticated Users**: 30 requests / 60 seconds (keyed by UUID).
- **Fail-Open Resilience**: Gracefully falls back to an in-memory sliding-window log if Valkey connectivity drops, guaranteeing zero user-facing outages.

### 3. Cryptographic Sub-5ms Inference Caching
- **Hashing**: Computes deterministic SHA-256 digests over raw byte streams.
- **Layer 1 (Valkey Primary)**: Distributed cache with 24-hour TTL (`86,400s`).
- **Layer 2 (In-Memory LRU Fallback)**: Local OrderedDict with thread-safe locks and a 1,000-entry memory ceiling.

### 4. Zero-Trust Identity & PostgreSQL Row-Level Security (RLS)
- **Credential Storage**: Argon2id password hashing complying with RFC 9106.
- **Token Lifecycle**: Short-lived JWT access tokens (15 minutes) paired with long-lived refresh tokens (7 days). Includes automatic token rotation and cryptographically invalidates token families upon reuse detection.
- **Database Row-Level Security (RLS)**: PostgreSQL enforces isolation at the engine level:
  ```sql
  ALTER TABLE predictions ENABLE ROW LEVEL SECURITY;
  CREATE POLICY user_isolation_policy ON predictions
    USING (user_id = NULLIF(current_setting('app.current_user_id', true), ''));
  ```
  Even if application-level queries omit a `WHERE user_id = ...` clause, cross-tenant data leaks are physically impossible at the database engine level.

### 5. Production Observability & Prometheus Telemetry
- **OpenMetrics Endpoint**: Standardized `/metrics` scrape target exposing real-time system vitals:
  - `foodvision_http_requests_total` (partitioned by method, normalized endpoint, and HTTP status code)
  - `foodvision_http_request_duration_seconds` (P50/P90/P99 request latency histogram)
  - `foodvision_ml_inference_duration_seconds` (pure CPU matrix computation time)
  - `foodvision_cache_hits_total` & `foodvision_cache_misses_total`
  - `foodvision_rate_limit_hits_total`
- **Distributed Tracing**: Automatically injects or propagates `X-Request-ID` correlation identifiers through reverse proxies for full-chain debugging.

### 6. Parallel CI/CD Quality Pipeline
GitHub Actions pipeline executing **65 automated tests** across parallel runners under 2 minutes:
- **Backend & ML Suite**: Provisions an ephemeral PostgreSQL 15 service container, runs Alembic migrations from scratch, and executes 40 backend API tests and 14 ML pipeline tests.
- **Flutter Web Suite**: Pins Flutter 3.41.4, verifies 0 lint/analyzer warnings, and executes 11 Cubit and widget tests.
- **Security Scanner**: Runs automated Gitleaks scans on every commit to block credential leakage.

---

## 💰 The ₹0 / $0 Production Cloud Stack

| Layer | Provider | Free Tier Allocation | Production Purpose |
| :--- | :--- | :--- | :--- |
| **Client Hosting** | **Cloudflare Workers** | 100,000 requests/day | Global CDN distribution for Flutter Web SPA |
| **API Runtime** | **Render Cloud** | 750 free instance hours/month | Containerized FastAPI backend with CPU inference |
| **Database** | **Neon PostgreSQL** | 0.5 GB storage, autoscaling | Serverless PostgreSQL with native Row-Level Security |
| **Cache & Limits** | **Valkey / Local LRU** | In-Memory / Free Valkey | Dual-layer inference caching and sliding-window limits |
| **CI / CD** | **GitHub Actions** | 2,000 build minutes/month | Parallelized testing and linting matrix |

---

## 🚀 Local Development Setup

### 1. Prerequisites
- Python 3.9 or 3.10
- Flutter 3.41+
- PostgreSQL (or use a free [Neon](https://neon.tech) database)

### 2. Backend Setup
```bash
# Clone the repository
git clone https://github.com/pritamsarangi/foodvision-ai.git
cd foodvision-ai/backend

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Start API server
uvicorn app.main:app --reload --port 8000
```

### 3. Run Automated Tests
```bash
# Run 40 backend tests
PYTHONPATH=backend pytest backend/tests -v

# Run 14 ML pipeline tests
PYTHONPATH=. pytest ml/tests -v

# Run Flutter tests
cd frontend/foodvision_web
flutter test
```

---

## 📜 License
This project is open-source and available under the [MIT License](LICENSE).