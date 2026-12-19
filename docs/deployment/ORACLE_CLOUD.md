# Deployment Guide: Oracle Cloud Infrastructure (OCI)

## Prerequisites
- Oracle Cloud Free Tier account (`https://www.oracle.com/cloud/free/`).

## Step-by-Step Instructions
1. Provision an **Always Free Ampere ARM VM** (Ubuntu 22.04/24.04, e.g., 2 OCPUs / 12 GB RAM).
2. Open ingress ports `80`, `443` in OCI Virtual Cloud Network (VCN) Security List and VM firewall (`ufw`).
3. SSH into the VM, install Docker + Docker Compose (or Python 3.11 + Postgres).
4. Clone repo, configure `.env`, and start full stack (Streamlit + Worker + Postgres + Redis):
   ```bash
   docker compose up -d --build
   ```
5. Put Caddy or Nginx in front of port `8501` with TLS + WebSocket upgrade headers.

## Why OCI Always Free Excels Here (Verified)
- Provides up to **4 ARM OCPUs and 24 GB RAM Always Free** with persistent block storage, **no sleep timeouts**, **no 60-min WebSocket caps**, and full 24/7 `worker.py` support.

## Official Documentation
- https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier.htm
