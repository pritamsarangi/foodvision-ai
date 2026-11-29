# FoodVision AI 🍕🍜

[![CI Pipeline](https://github.com/pritamsarangi/foodvision-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/pritamsarangi/foodvision-ai/actions/workflows/ci.yml)
[![Automated Tests](https://img.shields.io/badge/tests-65%20passed-success.svg)](https://github.com/pritamsarangi/foodvision-ai)
[![Python](https://img.shields.io/badge/python-3.9-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com/)
[![Flutter](https://img.shields.io/badge/Flutter-3.x%20Web-02569B.svg)](https://flutter.dev/)
[![Cloudflare](https://img.shields.io/badge/Cloudflare-Workers%20Static-F38020.svg)](https://lively-frog-75d6.pritamsarangi70.workers.dev/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**FoodVision AI** is a production-grade, end-to-end food image classification platform powered by a fine-tuned **EfficientNet-B0** model (270 classes), high-performance **FastAPI** backend, **Neon Serverless PostgreSQL** with Row-Level Security, **Valkey 8.0** traffic protection, **sub-5ms inference caching**, and a **Flutter Web** client designed with a Shonen Cyber anime aesthetic.

---

### 🌐 Live Production Deployments
- **Web App (Cloudflare Workers Static Assets):** [lively-frog-75d6.pritamsarangi70.workers.dev](https://lively-frog-75d6.pritamsarangi70.workers.dev/)
- **API Engine (Render Cloud):** [foodvision-ai-6n9x.onrender.com](https://foodvision-ai-6n9x.onrender.com)
- **Live Health Status:** [/api/v1/health](https://foodvision-ai-6n9x.onrender.com/api/v1/health)
- **Prometheus Metrics:** [/metrics](https://foodvision-ai-6n9x.onrender.com/metrics)

---

### 🛠️ Architecture Highlights
1. **Machine Learning:** Fine-tuned EfficientNet-B0 with custom augmentation, Out-of-Distribution (OOD) confidence guardrails, and top-5 probability rankings.
2. **Sub-5ms Inference Caching:** Dual-layer caching (Valkey primary + In-Memory LRU) keyed by SHA-256 image hashes, delivering $\approx 100\times$ faster responses on repeated queries.
3. **Traffic Protection & Rate Limiting:** Sliding-Window Log rate limiting using Valkey sorted sets (`ZSET`) to neutralize brute-force login and inference DoS attacks.
4. **Zero-Trust Identity & RBAC:** Argon2id password hashing, PyJWT access/refresh token pairs, automatic rotation, and cryptographic token reuse detection.
5. **Database Row-Level Security (RLS):** True multi-tenant isolation enforced directly at the PostgreSQL layer via `SET LOCAL app.current_user_id`.
6. **Full-Stack Observability:** Prometheus histograms (P50/P90/P99 latency), request correlation tracing (`X-Request-ID`), and performance headers (`X-Response-Time`, `X-Cache`).
7. **Automated CI/CD:** Parallelized GitHub Actions running 65 automated tests across Python and Flutter on every Pull Request.