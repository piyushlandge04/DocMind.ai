# Enterprise Information Security & Remote Work Policy

## 1. Data Encryption Standards
All customer financial data, embeddings, and conversation histories must be encrypted at rest using AES-256 and in transit using TLS 1.3.

## 2. Multi-Tenant Authorization
Tenant partitions are strictly enforced by verified JWT tokens signed with SHA-256 HMAC. Users cannot access cross-tenant Qdrant vector spaces or PostgreSQL conversation logs.

## 3. SLA and Response Times
AI Chatbot retrieval responses must complete within 2.5 seconds for 99th percentile queries under standard load.
