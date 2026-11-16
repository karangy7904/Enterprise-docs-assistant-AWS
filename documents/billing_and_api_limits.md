# Platform Billing Tiers, API Usage Limits and Troubleshooting Guide
**Document ID:** PLAT-GUIDE-2026-v3.0  
**Effective Date:** January 1, 2026  
**Category:** Developer Infrastructure & Operations  

---

### 1. Developer Tiers and Rate Limits
The enterprise AI API platform enforces per-tenant rate limits based on account tier:
- **Sandbox Tier:** 10 requests per second (RPS), maximum 5 concurrent worker requests, daily cap of 50,000 tokens. Dedicated for pre-production local testing.
- **Standard Production Tier:** 100 requests per second (RPS), maximum 25 concurrent connections, daily cap of 5,000,000 tokens. Designed for internal departmental tools.
- **Enterprise Dedicated Tier:** 1,000 requests per second (RPS), unlimited concurrency with dedicated throughput guarantees and custom SLA (99.95% uptime).

### 2. Compute & GPU Quota Governance
- **Default GPU Allocation:** Each engineering project team is allocated up to 4 NVIDIA A100 (80GB) instances by default.
- **Quota Increase Process:** To request expansion up to 16 A100 or H100 instances, submit an architectural capacity review via the FinOps portal with an executive cost-center sponsor.
- **Monthly Spend Alerting:** Automated CloudWatch budget alerts trigger at 75%, 90%, and 100% of the team's agreed monthly allocation. Workloads exceeding 110% without prior approval are automatically throttled to fallback CPU inference.

### 3. Common Error Codes and Troubleshooting Procedures
When interacting with platform APIs, client applications must handle standard operational error responses:
- **HTTP 429 (Too Many Requests):** The tenant has exceeded its assigned RPS limit. The response includes a `Retry-After: <seconds>` header. Client services MUST implement exponential backoff with jitter rather than immediate retries.
- **HTTP 401 (Unauthorized):** Bearer token is expired, missing, or revoked. Regenerate client credentials in the API Developer Console.
- **HTTP 503 (Service Unavailable):** Downstream foundation model inference cluster is experiencing transient capacity saturation. SDK clients automatically redirect requests to the regional secondary failover endpoint in `us-east-1` after 3 consecutive failures.
- **HTTP 413 (Payload Too Large):** Input prompt or document exceeds the model context window limit of 128,000 tokens. Segment or pre-chunk input payloads before dispatch.
