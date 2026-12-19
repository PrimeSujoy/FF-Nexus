# Deployment Guide: Local Windows PC

## Prerequisites
- Windows 10/11 with **Python 3.11+** installed (`Add Python to PATH` checked).
- No external database or paid service required (uses local SQLite automatically).

## Step-by-Step Setup & Execution
1. Open Windows CMD inside `FF-Nexus/` (if starting from `C:\`, run `cd /d "D:\New folder\FF-Nexus"`).
2. Run the automated setup script:
   ```cmd
   .\setup.bat
   ```
   *(Or manually: `python -m venv venv`, `venv\Scripts\activate`, `pip install -r requirements.txt`.)*
3. Configure any settings in `config.py` (optional: set `BOOTSTRAP_ADMIN_PASSWORD` in `.env` or environment variables).
4. Run automated tests:
   ```cmd
   .\test.bat
   ```
5. Start the Streamlit dashboard:
   ```cmd
   .\start.bat
   ```
   *(Note: Use `.\start.bat` rather than `start.bat` so Windows CMD does not invoke its built-in `start` command. Or manually: `streamlit run app.py`.)*
6. Open `http://127.0.0.1:8501` and sign in (`admin` / `ChangeMeAdmin!2026` by default).

## Database & Worker Support
- **Database**: Local SQLite stored at `data/ff_nexus.db`.
- **Optional Continuous Worker**: Open a second terminal and run `venv\Scripts\python.exe worker.py`.

## Troubleshooting
- **`python` not recognized**: Reinstall Python 3.11+ with `Add to PATH`.
- **Port 8501 in use**: Run `streamlit run app.py --server.port=8502`.

## Official References
- https://docs.streamlit.io/get-started/installation/command-line
