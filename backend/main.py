"""FastAPI Backend Server for FinGuard Multi-Agent Risk Assessment."""

from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
for path in (str(PROJECT_ROOT), str(BASE_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from agents.investment_agent import InvestmentAgent
from database import (
    check_db_health,
    get_all_audit_scans,
    get_all_fraud_alerts,
    get_all_transactions,
    save_audit_scan,
    save_fraud_alert,
    save_transaction,
)
from input_processor import InputProcessor
from orchestrator import FinGuardOrchestrator

FRONTEND_DIR = BASE_DIR.parent / "frontend"

app = FastAPI(
    title="FinGuard API",
    description="Multi-Agent Fraud Defense & Risk Assessment Platform",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

orchestrator = FinGuardOrchestrator()
input_processor = InputProcessor()
investment_agent = InvestmentAgent()


class PlanPayload(BaseModel):
    risk_tolerance: Optional[str] = Field(default="medium", description="Risk tolerance: low, medium, or high")
    savings_rate: Optional[float] = Field(default=0.0, description="Monthly savings percentage rate")
    monthly_income: Optional[float] = Field(default=0.0, description="Monthly income")
    monthly_expenses: Optional[float] = Field(default=0.0, description="Monthly expenses")


class TransactionModel(BaseModel):
    amount: float = Field(default=0.0, description="Transaction amount in INR")
    merchant: Optional[str] = Field(default="Unknown Merchant", description="Beneficiary or merchant name")
    category: Optional[str] = Field(default="general", description="Transaction category")
    account_id: Optional[str] = Field(default="ACC-USER-1", description="Source account identifier")
    timestamp: Optional[str] = Field(default=None, description="ISO timestamp")


class RiskAssessmentPayload(BaseModel):
    message: Optional[str] = Field(default="", description="Suspicious message, SMS, email, or chat text")
    call_text: Optional[str] = Field(default="", description="Call transcript or transcribed voice text")
    audio_transcript: Optional[str] = Field(default="", description="Alias for call audio transcript")
    audio_data: Optional[Dict[str, Any]] = Field(default=None, description="Simulated or real audio metadata")
    transaction: Optional[Dict[str, Any]] = Field(default=None, description="Current transaction object")
    recent_transactions: Optional[List[Dict[str, Any]]] = Field(default=[], description="List of recent transactions")


class ChatPayload(BaseModel):
    question: str = Field(description="User's fraud-related question or suspicious text to evaluate")
    context: Optional[str] = Field(default="", description="Additional context such as channel or recent events")


class ReportPayload(BaseModel):
    scan_result: Dict[str, Any] = Field(description="Full scan result from /api/assess")
    incident_channel: Optional[str] = Field(default="Message/Call", description="How the fraud attempt arrived")
    victim_name: Optional[str] = Field(default="[Your Name]", description="Name of the victim/reporter")
    incident_date: Optional[str] = Field(default="", description="Date of incident")


# Pre-configured demo scenarios for testing
PRESETS: Dict[str, Dict[str, Any]] = {
    "digital_arrest_call": {
        "title": "Digital Arrest / Fake Police Coercion Call",
        "description": "Scammer poses as CBI/Police officer over a simulated audio call, threatening arrest unless ₹75,000 security fee is paid immediately.",
        "category": "Call Text / Audio + Manipulation",
        "payload": {
            "message": "",
            "call_text": "This is Senior Officer Sharma from the Cyber Crime and CBI Department. An arrest warrant has been issued against your Aadhaar number for illegal financial money laundering. Your bank account will be blocked and frozen within 30 minutes. You must immediately stay on this line and do not tell anyone or inform your family. To avoid non-bailable arrest, remit a refundable clearance fee of ₹75,000 to the government verification account immediately.",
            "transaction": {
                "amount": 75000,
                "merchant": "Govt Clearance Portal Verification",
                "category": "investment",
                "account_id": "ACC-8921"
            },
            "recent_transactions": []
        }
    },
    "crypto_vip_pitch": {
        "title": "Crypto VIP Guaranteed Yield SMS Pitch",
        "description": "WhatsApp pitch offering guaranteed 400% profit with urgency, a fake Telegram link, and a withdrawal unlock fee.",
        "category": "Msg Investment + Communication Intelligence",
        "payload": {
            "message": "URGENT OFFER: Exclusive SEBI verified VIP Wealth Opportunity! Guaranteed 400% profit in 24 hours with zero risk. Double your money today only. Click here: https://vip-wealth-gain.xyz/invest to activate. Small withdrawal fee of ₹15,000 required. DM admin on Telegram now!",
            "call_text": "",
            "transaction": {
                "amount": 15000,
                "merchant": "VIP Crypto Mining Pool",
                "category": "crypto",
                "account_id": "ACC-3312"
            },
            "recent_transactions": []
        }
    },
    "rapid_drain_burst": {
        "title": "Rapid Account Drain Velocity Attack",
        "description": "Multiple high-frequency transactions executed in seconds, draining substantial funds from the victim's account.",
        "category": "Transaction Risk (Velocity & Anomaly)",
        "payload": {
            "message": "Your card was used online. If not you, approve the verification code.",
            "call_text": "",
            "transaction": {
                "amount": 50000,
                "merchant": "Offshore P2P Gateway",
                "category": "p2p",
                "account_id": "ACC-7741"
            },
            "recent_transactions": [
                {"amount": 50000, "merchant": "Offshore P2P Gateway", "category": "p2p", "timestamp": "2026-08-20T19:15:00"},
                {"amount": 50000, "merchant": "Offshore P2P Gateway", "category": "p2p", "timestamp": "2026-08-20T19:16:30"},
                {"amount": 45000, "merchant": "Crypto Exchange P2P", "category": "crypto", "timestamp": "2026-08-20T19:18:00"},
                {"amount": 50000, "merchant": "Offshore P2P Gateway", "category": "p2p", "timestamp": "2026-08-20T19:19:15"}
            ]
        }
    },
    "otp_phishing_sms": {
        "title": "Urgent Bank KYC & OTP Harvest SMS",
        "description": "Phishing message demanding immediate OTP verification under threat of account deactivation.",
        "category": "Communication Intelligence (OTP)",
        "payload": {
            "message": "Dear Customer, your State Bank account will be suspended today due to pending KYC. Click http://sbi-kyc-update-portal.top and share the 6-digit OTP code sent to your mobile within 10 minutes to verify your PAN card.",
            "call_text": "",
            "transaction": None,
            "recent_transactions": []
        }
    },
    "safe_legitimate_payment": {
        "title": "Legitimate Merchant Payment (Safe)",
        "description": "Standard utility or grocery transaction with no fraud indicators.",
        "category": "Normal Activity (Safe)",
        "payload": {
            "message": "Your monthly electricity bill of INR 1,450 for Consumer No 881290 is due on 28th Aug. Pay via official portal or electricity board app.",
            "call_text": "",
            "transaction": {
                "amount": 1450,
                "merchant": "City Power Distribution Ltd",
                "category": "utilities",
                "account_id": "ACC-0012"
            },
            "recent_transactions": [
                {"amount": 350, "merchant": "Local Supermarket", "category": "groceries"},
                {"amount": 120, "merchant": "Metro Rail Transit", "category": "travel"}
            ]
        }
    }
}


@app.get("/")
def serve_frontend():
    """Serve the FinGuard web dashboard."""
    index_file = FRONTEND_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="Frontend index.html not found.")
    return FileResponse(index_file)


@app.get("/api/health")
def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "FinGuard Multi-Agent Defense Engine",
        "version": "2.0.0",
        "agents": [
            "Input Processor",
            "Agent 1: Communication Intelligence",
            "Agent 2: Manipulation & Intent Agent",
            "Agent 3: Transaction Risk Agent",
            "Orchestrator Agent",
        ]
    }


@app.get("/api/presets")
def get_presets():
    """Return realistic test presets for frontend demo."""
    return PRESETS


@app.post("/api/input-process")
def process_input_endpoint(payload: RiskAssessmentPayload):
    """Directly test the Input Processor stage."""
    result = input_processor.process(payload.model_dump())
    return result


@app.post("/api/assess")
@app.post("/assess_risk")  # Backwards compatibility
def assess_risk_endpoint(payload: RiskAssessmentPayload):
    """Main FinGuard assessment endpoint executing the full flowchart pipeline."""
    try:
        result = orchestrator.assess_risk(payload.model_dump())
        scan_id = f"SCAN-{int(time.time()*1000)}"
        save_audit_scan(
            scan_id=scan_id,
            risk_level=result.get("final_risk_level", "SAFE"),
            score=result.get("final_score", 0),
            modalities=result.get("input_summary", {}).get("modalities", []),
            summary=result.get("explanation", ""),
            details=result,
        )
        tx_data = payload.transaction
        if tx_data and isinstance(tx_data, dict) and tx_data.get("amount"):
            tx_id = str(tx_data.get("transaction_id") or f"TX-{int(time.time()*1000)}")
            try:
                amt = float(tx_data.get("amount", 0) or 0)
            except (ValueError, TypeError):
                amt = 0.0
            if amt > 0:
                save_transaction(
                    transaction_id=tx_id,
                    account_id=str(tx_data.get("account_id", "ACC-USER-1")),
                    receiver_id=str(tx_data.get("merchant", "Unknown Merchant")),
                    amount=amt,
                    category=str(tx_data.get("category", "general")),
                    status=result.get("final_risk_level", "NORMAL"),
                )
                if result.get("final_score", 0) >= 50:
                    save_fraud_alert(
                        account_id=str(tx_data.get("account_id", "ACC-USER-1")),
                        transaction_id=tx_id,
                        velocity_score=float(result.get("agent_scores", {}).get("transaction_risk", 0)),
                        risk_score=float(result.get("final_score", 0)),
                        risk_level=result.get("final_risk_level", "HIGH"),
                        reason=str(result.get("explanation", "")),
                    )
        return JSONResponse(content=result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Assessment error: {str(e)}")


@app.post("/plan")
@app.post("/api/plan")
def generate_financial_plan(payload: PlanPayload):
    """Generate financial asset allocation and safety recommendations from a profile."""
    try:
        recommendation = investment_agent.recommend_investment(payload.model_dump())
        return JSONResponse(content={"status": "success", "recommendation": recommendation})
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Planning error: {str(e)}")


@app.post("/transaction")
@app.post("/api/transaction")
def check_transaction(payload: TransactionModel):
    """Review a single transaction against financial guardrails and velocity checks."""
    try:
        tx_dict = payload.model_dump()
        evaluation = orchestrator.transaction_agent.evaluate_transaction(tx_dict, [])
        tx_id = f"TX-{int(time.time()*1000)}"
        save_transaction(
            transaction_id=tx_id,
            account_id=tx_dict.get("account_id", "ACC-USER-1"),
            receiver_id=tx_dict.get("merchant", "Unknown Merchant"),
            amount=float(tx_dict.get("amount", 0)),
            category=tx_dict.get("category", "general"),
            status=evaluation.get("risk_level", "NORMAL"),
        )
        if evaluation.get("score", 0) >= 50:
            save_fraud_alert(
                account_id=tx_dict.get("account_id", "ACC-USER-1"),
                transaction_id=tx_id,
                velocity_score=evaluation.get("score", 0),
                risk_score=evaluation.get("score", 0),
                risk_level=evaluation.get("risk_level", "HIGH"),
                reason=evaluation.get("summary", ""),
            )
        return JSONResponse(content={"status": "success", "evaluation": evaluation})
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Transaction check error: {str(e)}")


@app.post("/api/chat")
def chat_endpoint(payload: ChatPayload):
    """AI fraud guidance chatbot endpoint."""
    try:
        reply = orchestrator.generate_chat_response(payload.question, payload.context or "")
        return JSONResponse(content={"reply": reply, "status": "success"})
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat error: {str(e)}")


@app.post("/api/report")
def generate_report_endpoint(payload: ReportPayload):
    """Generate a structured cybercrime incident report from a scan result."""
    try:
        result = payload.scan_result
        risk_level = result.get("final_risk_level", "UNKNOWN")
        score = result.get("final_score", 0)
        findings = result.get("all_findings", [])
        recommendations = result.get("recommendations", [])
        explanation = result.get("explanation", "")
        import datetime
        date_str = payload.incident_date or datetime.datetime.now().strftime("%d %B %Y, %H:%M IST")

        report_text = f"""CYBERCRIME INCIDENT REPORT
============================================================
Generated by: FinGuard Multi-Agent Fraud Defense Platform
Date of Report: {datetime.datetime.now().strftime('%d %B %Y, %H:%M IST')}
============================================================

REPORTER DETAILS
----------------
Name: {payload.victim_name}
Incident Date: {date_str}
Channel of Fraud Attempt: {payload.incident_channel}

FRAUD RISK ASSESSMENT SUMMARY
------------------------------
Risk Level:  {risk_level}
Risk Score:  {score} / 100
AI Analysis: {explanation}

DETECTED THREAT SIGNALS
-----------------------
{chr(10).join(f'  • {f}' for f in findings) if findings else '  • No specific signals flagged.'}

RECOMMENDED ACTIONS
--------------------
{chr(10).join(f'  {r}' for r in recommendations) if recommendations else '  • Follow standard fraud reporting procedure.'}

REPORTING CHANNELS
-------------------
  • National Cyber Crime Helpline: 1930
  • Online Portal: https://cybercrime.gov.in
  • RBI Ombudsman: https://rbi.org.in
  • SEBI Complaint: https://scores.sebi.gov.in

DISCLAIMER
-----------
This report was generated automatically by FinGuard AI. It is intended to
assist with cybercrime reporting and does not constitute legal advice.
Please consult a legal professional for formal proceedings.
============================================================"""

        return JSONResponse(content={"report": report_text, "status": "success"})
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Report generation error: {str(e)}")


@app.get("/api/stats")
def get_stats():
    """Return aggregate threat statistics from the database."""
    try:
        from database import get_all_audit_scans, check_db_health
        scans = get_all_audit_scans(limit=200)
        total = len(scans)
        risk_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "SAFE": 0}
        total_score = 0
        for scan in scans:
            level = (scan.get("risk_level") or "LOW").upper()
            risk_counts[level] = risk_counts.get(level, 0) + 1
            total_score += scan.get("score", 0)
        avg_score = round(total_score / total, 1) if total > 0 else 0
        return {
            "total_scans": total,
            "risk_distribution": risk_counts,
            "average_risk_score": avg_score,
            "recent_scans": scans[:10]
        }
    except Exception as e:
        return {"total_scans": 0, "risk_distribution": {}, "average_risk_score": 0, "error": str(e)}


@app.get("/api/db/health")
def db_health():
    """Database health check endpoint."""
    try:
        from database import check_db_health
        return check_db_health()
    except Exception as e:
        return {"status": "degraded", "error": str(e)}


# Serve static assets from frontend at /static AND directly at root level
# so href="styles.css" and src="app.js" resolve whether served via FastAPI or opened directly.
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
