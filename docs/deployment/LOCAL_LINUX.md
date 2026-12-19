# Deployment Guide: Local Linux Machine

## Prerequisites
- Python 3.11+, `python3-venv`, `pip`.

## Step-by-Step Instructions
1. Create and activate virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install --upgrade pip
   pip install -r requirements.txt
   ```
2. Run tests:
   ```bash
   pytest -v
   ```
3. Launch dashboard:
   ```bash
   streamlit run app.py --server.address=127.0.0.1 --server.port=8501
   ```
4. Optional background worker (second terminal):
   ```bash
   python worker.py
   ```

## Secret Management & Database
- Copy `.env.example` to `.env` or export `JWT_SECRET`, `VAULT_ENCRYPTION_KEY`, `BOOTSTRAP_ADMIN_PASSWORD`.
- Defaults to `data/ff_nexus.db` (SQLite). Set `DATABASE_URL` for PostgreSQL.

## Official References
- https://docs.streamlit.io/get-started/installation/command-line
