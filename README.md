# FinGuard

FinGuard is a lightweight financial planning demo that combines an AI-style orchestration layer with a simple frontend dashboard. It showcases three agent roles:

- Communication Agent for summaries and messaging
- Investment Agent for recommendations
- Transaction Agent for transaction checks

## Project structure

- `backend/` - FastAPI backend with orchestration and agent logic
- `frontend/` - static dashboard UI

## Quick start

1. Open a terminal in the `FinGuard/backend` folder.
2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Start the API server:

   ```bash
   python main.py
   ```

4. Open the frontend page in `FinGuard/frontend/index.html` in a browser.

## API overview

- `GET /health` - health check
- `POST /plan` - generate a financial plan from a user profile
- `POST /transaction` - review a transaction against guardrails

## Notes

This is a starter implementation designed for local demo usage and extension.
