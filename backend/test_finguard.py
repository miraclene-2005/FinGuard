import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent
for path in (str(PROJECT_ROOT), str(BACKEND_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

from input_processor import InputProcessor
from agents.communication_agent import CommunicationAgent
from agents.manipulation_agent import ManipulationAgent
from agents.transaction_agent import TransactionAgent
from orchestrator import FinGuardOrchestrator


def test_input_processor():
    print("Testing InputProcessor...")
    processor = InputProcessor()
    
    # Test text cleaning
    raw = "<script>alert('xss')</script>   Urgent OTP: 123456   "
    cleaned = processor.clean_text(raw)
    assert "<script>" not in cleaned, "HTML tags should be stripped"
    assert "Urgent OTP: 123456" in cleaned, "Clean text retained"

    # Test modality identification
    payload = {
        "message": "Double your money today only",
        "call_text": "Digital arrest threat",
        "transaction": {"amount": 75000, "merchant": "P2P"}
    }
    result = processor.process(payload)
    assert set(result["identified_modalities"]) == {"message", "call_audio", "transaction"}, "All 3 modalities detected"
    print("[PASS] InputProcessor test passed.")


def test_agent_1_communication():
    print("Testing Agent 1: Communication Intelligence...")
    agent = CommunicationAgent()
    
    # High risk message with OTP and guaranteed returns
    text = "Exclusive SEBI VIP group! Guaranteed 300% profit in 24 hours. Act now, send OTP to verify."
    res = agent.detect_signals(text)
    assert res["score"] >= 60, f"Expected high score, got {res['score']}"
    assert res["risk_level"] in ["HIGH", "CRITICAL"]
    assert any("OTP" in f for f in res["findings"])
    assert any("returns" in f.lower() or "profit" in f.lower() for f in res["findings"])
    
    # Safe message
    safe_text = "Your electricity bill of Rs 450 is due on Monday."
    safe_res = agent.detect_signals(safe_text)
    assert safe_res["score"] < 25
    print("[PASS] Agent 1: Communication Intelligence test passed.")


def test_agent_2_manipulation():
    print("Testing Agent 2: Manipulation & Intent Agent...")
    agent = ManipulationAgent()
    
    text = "This is Cyber Crime police. An arrest warrant is issued. Account will be blocked in 15 minutes. Don't tell anyone or your family, pay Rs 50000 clearance fee."
    res = agent.detect_manipulation(text)
    assert res["score"] >= 60, f"Expected high manipulation score, got {res['score']}"
    assert "Fear & Intimidation" in res["manipulation_techniques"]
    assert "Urgency & Temporal Pressure" in res["manipulation_techniques"]
    assert "Isolation & Secrecy Demands" in res["manipulation_techniques"]
    print("[PASS] Agent 2: Manipulation & Intent Agent test passed.")


def test_agent_3_transaction():
    print("Testing Agent 3: Transaction Risk Agent...")
    agent = TransactionAgent()
    
    # Velocity burst & high value
    tx = {"amount": 75000, "merchant": "Crypto Exchange P2P", "category": "crypto"}
    history = [
        {"amount": 50000, "merchant": "Crypto Exchange P2P"},
        {"amount": 50000, "merchant": "Crypto Exchange P2P"},
        {"amount": 50000, "merchant": "Crypto Exchange P2P"}
    ]
    res = agent.evaluate_transaction(tx, history)
    assert res["score"] >= 70, f"Expected high risk score for velocity drain, got {res['score']}"
    assert res["risk_level"] in ["HIGH", "CRITICAL"]
    assert res["velocity_metrics"]["count"] >= 4
    print("[PASS] Agent 3: Transaction Risk Agent test passed.")


def test_orchestrator():
    print("Testing FinGuardOrchestrator...")
    orchestrator = FinGuardOrchestrator()
    
    # Compound attack test: Coercion call + High-value transfer
    compound_payload = {
        "call_text": "CBI Officer here. Arrest warrant active. Account blocked today unless you pay Rs 75000 clearance immediately. Keep confidential.",
        "transaction": {"amount": 75000, "merchant": "Govt Clearance Portal", "category": "investment"}
    }
    res = orchestrator.assess_risk(compound_payload)
    assert res["status"] == "success"
    assert res["final_risk_level"] in ["HIGH", "CRITICAL"]
    assert res["final_score"] >= 70
    assert len(res["recommendations"]) >= 3
    assert len(res["flow_trace"]) >= 4
    
    # Safe test
    safe_payload = {
        "message": "Meeting scheduled for 3 PM tomorrow at office.",
        "transaction": {"amount": 150, "merchant": "Coffee Shop", "category": "dining"}
    }
    safe_res = orchestrator.assess_risk(safe_payload)
    assert safe_res["final_risk_level"] in ["LOW", "SAFE"]
    print("[PASS] FinGuardOrchestrator test passed.")


def test_investment_agent():
    print("Testing InvestmentAgent...")
    from agents.investment_agent import InvestmentAgent
    agent = InvestmentAgent()
    res = agent.recommend_investment({"risk_tolerance": "high", "savings_rate": 30})
    assert res["bonds"] == 20
    assert res["stocks"] == 65
    assert "extra_contribution" in res
    print("[PASS] InvestmentAgent test passed.")


if __name__ == "__main__":
    test_input_processor()
    test_agent_1_communication()
    test_agent_2_manipulation()
    test_agent_3_transaction()
    test_orchestrator()
    test_investment_agent()
    print("\nALL TESTS PASSED SUCCESSFULLY!")
