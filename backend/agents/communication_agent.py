"""Communication Intelligence Agent (Agent 1) for FinGuard.

Combines rule-based signal detection with Machine Learning (TF-IDF + Logistic Regression)
to analyze suspicious financial messages, investment pitches, phishing SMS, and emails.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib

BACKEND_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BACKEND_DIR / "models" / "investment_model.pkl"
VECTORIZER_PATH = BACKEND_DIR / "models" / "tfidf_vectorizer.pkl"


@dataclass(frozen=True)
class SignalRule:
    category: str
    finding: str
    explanation: str
    points: int
    patterns: Tuple[str, ...]


SIGNAL_RULES: Tuple[SignalRule, ...] = (
    SignalRule(
        "credential_request",
        "Request for OTP or sensitive credentials",
        "The sender is asking for authorization codes or private credentials that permit account access.",
        25,
        (r"\botp\b", r"one[- ]time password", r"verification code", r"\bpin\b", r"\bcvv\b", r"\bpassword\b", r"seed phrase", r"private key"),
    ),
    SignalRule(
        "urgency",
        "Urgent or time-pressure language",
        "Pressure to act quickly artificially restricts deliberation and prevents independent verification.",
        15,
        (r"act now", r"urgent", r"immediately", r"limited time", r"within \d+ minutes?", r"today only", r"last chance", r"expires? today", r"don't delay"),
    ),
    SignalRule(
        "unrealistic_returns",
        "Guaranteed or unrealistic investment returns",
        "Legitimate investments cannot promise guaranteed zero-risk or astronomical profits.",
        25,
        (r"guaranteed? return", r"guaranteed? profit", r"100% profit", r"risk[- ]free", r"double your money", r"guaranteed? income", r"\d{2,4}%\s*(?:profit|return)", r"secret system"),
    ),
    SignalRule(
        "payment_request",
        "Request for advance payment or fees",
        "Demanding processing, registration, or tax fees upfront before releasing promised money is a classic scam.",
        20,
        (r"send money", r"transfer", r"processing fee", r"registration fee", r"deposit", r"pay\s*(?:₹|rs\.?|inr)", r"withdrawal fee", r"unlock fee", r"tax fee"),
    ),
    SignalRule(
        "intimidation",
        "Fear, threat, or intimidation",
        "Threats of account suspension, arrest, or penalties are manufactured to coerce urgent compliance.",
        15,
        (r"account will be blocked", r"account will be closed", r"account will be suspended", r"legal action", r"\bpolice\b", r"\bpenalty\b", r"last warning", r"arrest warrant"),
    ),
    SignalRule(
        "impersonation",
        "Authority or institutional impersonation",
        "Claiming affiliation with SEBI, RBI, law enforcement, or banks to manufacture false credibility.",
        15,
        (r"\bsebi\b", r"\brbi\b", r"bank officer", r"government officer", r"cyber crime", r"investment manager", r"financial advisor", r"cbi"),
    ),
    SignalRule(
        "secrecy",
        "Request for secrecy or isolation",
        "Demands to stay on the line or hide communication prevent family or bank staff from intervening.",
        15,
        (r"don't tell anyone", r"do not tell anyone", r"keep this secret", r"\bconfidential\b", r"don't inform your family", r"stay on the line"),
    ),
    SignalRule(
        "external_link",
        "Suspicious external link or domain",
        "Hyperlinks may lead to phishing portals, credential harvesters, or malware APKs.",
        10,
        (r"https?://[^\s]+", r"www\.[^\s]+", r"bit\.ly/[^\s]+", r"t\.me/[^\s]+"),
    ),
)


class CommunicationAgent:
    """Agent 1: Evaluates text communications using rule heuristics and ML classification."""

    def __init__(self):
        self._ml_model = None
        self._vectorizer = None
        self._load_ml_model()

    def _load_ml_model(self) -> None:
        """Attempt to load trained NLP model artifacts."""
        try:
            if MODEL_PATH.exists() and VECTORIZER_PATH.exists():
                self._ml_model = joblib.load(MODEL_PATH)
                self._vectorizer = joblib.load(VECTORIZER_PATH)
        except Exception as e:
            print(f"[CommunicationAgent] ML model load warning: {e}")
            self._ml_model = None
            self._vectorizer = None

    def _predict_ml_probability(self, text: str) -> Optional[float]:
        """Run ML model to predict fraud probability."""
        if not self._ml_model or not self._vectorizer:
            return None
        try:
            vectorized = self._vectorizer.transform([text])
            probs = self._ml_model.predict_proba(vectorized)[0]
            # Index 1 is fraud class
            return float(probs[1]) if len(probs) > 1 else float(self._ml_model.predict(vectorized)[0])
        except Exception:
            return None

    def detect_signals(self, text: str) -> Dict[str, Any]:
        """Analyze text communication for fraud signals, matching regex rules and ML model."""
        if not text or not isinstance(text, str):
            return {
                "agent": "Communication Intelligence Agent",
                "agent_id": "agent_1_communication",
                "score": 0,
                "risk_level": "LOW",
                "confidence": 0.0,
                "findings": [],
                "matches": [],
                "ml_analysis": {"model_active": False, "fraud_probability": 0.0},
                "summary": "No text content provided for communication analysis.",
            }

        normalized_text = re.sub(r"\s+", " ", text).strip()
        matches: List[Dict[str, Any]] = []
        findings: List[str] = []
        heuristic_score = 0

        for rule in SIGNAL_RULES:
            rule_matches: List[str] = []
            for pat in rule.patterns:
                for match in re.finditer(pat, normalized_text, re.IGNORECASE):
                    rule_matches.append(match.group(0))

            if rule_matches:
                unique_matches = list(dict.fromkeys(rule_matches))
                findings.append(rule.finding)
                matches.append({
                    "category": rule.category,
                    "finding": rule.finding,
                    "explanation": rule.explanation,
                    "evidence": unique_matches[:5],
                    "points": rule.points,
                })
                heuristic_score += rule.points

        heuristic_score = min(heuristic_score, 100)

        # ML model prediction
        ml_prob = self._predict_ml_probability(normalized_text)
        ml_score = int(ml_prob * 100) if ml_prob is not None else None

        # Hybrid composite score
        if ml_score is not None:
            # Blend 60% rule heuristics + 40% ML model
            final_score = int((heuristic_score * 0.6) + (ml_score * 0.4))
            # If heuristics or ML detected extreme fraud, do not pull below 75
            if heuristic_score >= 60 or ml_score >= 80:
                final_score = max(final_score, max(heuristic_score, ml_score))
        else:
            final_score = heuristic_score

        final_score = max(0, min(100, final_score))

        if final_score >= 65:
            risk_level = "CRITICAL"
            summary = "Critical threat: Multiple aggressive fraud markers and high-confidence deception signals detected."
        elif final_score >= 45:
            risk_level = "HIGH"
            summary = "High risk: Suspicious investment, pressure tactics, or unverified credential demands identified."
        elif final_score >= 20:
            risk_level = "MEDIUM"
            summary = "Moderate risk: Unverified communication patterns detected. Secondary confirmation advised."
        elif final_score > 0:
            risk_level = "LOW"
            summary = "Low risk: Message conforms largely to normal informational parameters."
        else:
            risk_level = "SAFE"
            summary = "Safe: No deceptive communication markers identified."

        confidence = round(min(0.50 + (len(matches) * 0.10) + (0.15 if ml_prob is not None else 0), 0.98), 2)

        return {
            "agent": "Communication Intelligence Agent",
            "agent_id": "agent_1_communication",
            "score": final_score,
            "risk_level": risk_level,
            "confidence": confidence,
            "findings": findings,
            "matches": matches,
            "ml_analysis": {
                "model_active": self._ml_model is not None,
                "fraud_probability": round(ml_prob, 3) if ml_prob is not None else None,
                "ml_score": ml_score,
            },
            "summary": summary,
        }
