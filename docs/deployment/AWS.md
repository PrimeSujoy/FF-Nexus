# Deployment Guide: Amazon Web Services (AWS)

## Prerequisites
- AWS account and AWS CLI (`Note`: AWS App Runner is closed to new customers; AWS recommends **Amazon ECS** or **EC2**).

## Option A: Amazon ECS (Fargate) + Application Load Balancer
1. Push `Dockerfile` image to Amazon ECR.
2. Create an ECS Fargate Task Definition (0.5 vCPU, 1 GB RAM, container port `8501`), setting `JWT_SECRET`, `VAULT_ENCRYPTION_KEY`, `BOOTSTRAP_ADMIN_PASSWORD`, and RDS `DATABASE_URL` via AWS Secrets Manager.
3. Attach an **Application Load Balancer (ALB)** with target health check `/_stcore/health` and sticky sessions enabled (WebSockets work natively through ALB).
4. Run a second ECS Fargate task executing `python worker.py` for continuous workers.

## Option B: Amazon EC2 (12-Month Free Tier)
- Launch an Ubuntu `t2.micro` / `t3.micro`, install Docker, configure `.env`, and run `docker compose up -d --build` behind Nginx + Let's Encrypt.

## Official Documentation
- https://docs.aws.amazon.com/AmazonECS/latest/developerguide/Welcome.html
