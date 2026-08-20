"""Manipulation & Intent Agent (Agent 2) for FinGuard.

Analyzes psychological manipulation tactics (Fear, Pressure, Greed, Authority, Isolation, Secrecy)
and classifies adversary intentions (Steal money, Steal credentials, Harvest PII, Phishing, Coercion).
Particularly tailored for call transcripts, voice audio transcripts, and persuasive text messages.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple


def _find_matches(text: str, patterns: Tuple[str, ...]) -> List[str]:
    matches: List[str] = []
    for pattern in patterns:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            matches.append(match.group(0))
    return list(dict.fromkeys(matches))[:5]


class ManipulationAgent:
    """Agent 2: Evaluates psychological manipulation tactics and adversary intent."""

    TACTICS = (
        (
            "Fear & Intimidation",
            25,
            (
                r"account will be blocked",
                r"account will be suspended",
                r"account will be closed",
                r"legal action",
                r"\barrest warrant\b",
                r"cyber crime division",
                r"\bpolice\b",
                r"penalty",
                r"frozen by bank",
                r"court notice",
                r"non[- ]bailable",
                r"asset seizure",
                r"defaulter list",
                r"digital arrest",
            ),
            "Scammer weaponizes fear of legal, financial, or penal consequences to overwhelm critical thinking.",
        ),
        (
            "Urgency & Temporal Pressure",
            20,
            (
                r"act now",
                r"\burgent\b",
                r"immediately",
                r"(?:within|in)\s+\d+\s*(?:minutes?|hours?|mins?)",
                r"today only",
                r"last chance",
                r"countdown",
                r"before 12 pm",
                r"do it right now",
                r"don't delay",
                r"deadline",
            ),
            "Forcing hurried reactions removes the victim's opportunity to consult advisors or think calmly.",
        ),
        (
            "Greed & Exclusivity (False Rewards)",
            20,
            (
                r"guaranteed? profit",
                r"100% profit",
                r"risk[- ]free",
                r"double your money",
                r"exclusive vip",
                r"jackpot",
                r"secret loophole",
                r"special allocation",
                r"wealth multiplier",
                r"daily payout",
                r"multiply your investment",
            ),
            "Exploits desire for fast, effortless wealth with fabricated zero-risk investment pitches.",
        ),
        (
            "Authority & Bureaucratic Coercion",
            20,
            (
                r"senior branch manager",
                r"rbi vigilance",
                r"sebi compliance",
                r"customs officer",
                r"income tax officer",
                r"enforcement directorate",
                r"it department",
                r"chief verification officer",
                r"cyber police",
                r"cbi investigator",
            ),
            "Posing as high-ranking authority figures to demand unquestioning compliance and obedience.",
        ),
        (
            "Isolation & Secrecy Demands",
            15,
            (
                r"don't tell anyone",
                r"do not inform anyone",
                r"keep this confidential",
                r"don't tell your family",
                r"stay on the line",
                r"do not disconnect",
                r"maintain complete secrecy",
                r"strictly private",
                r"close your door",
            ),
            "Demanding silence isolates the victim from friends, family, or bank staff who could intervene.",
        ),
        (
            "Financial Demands (Advance Fee)",
            15,
            (
                r"processing fee",
                r"refundable security deposit",
                r"clearance charge",
                r"gst payment",
                r"conversion fee",
                r"pay ₹",
                r"pay rs",
                r"pay inr",
                r"send the amount now",
                r"deposit clearance",
            ),
            "Creating fabricated ancillary fees that must be paid before fictional funds or clearance can be issued.",
        ),
    )

    INTENT_RULES = (
        (
            "Coerce Immediate Money Transfer",
            25,
            (
                r"send money",
                r"transfer the funds?",
                r"deposit immediately",
                r"pay ₹\d+",
                r"pay rs\.?\s*\d+",
                r"send to upi",
                r"transfer to account",
                r"add money to wallet",
                r"remit the charge",
                r"clearance fee",
            ),
            "Direct victim into making irreversible funds transfers under false pretenses.",
        ),
        (
            "Harvest Financial Credentials & OTP",
            25,
            (
                r"\botp\b",
                r"one[- ]time password",
                r"verification code",
                r"netbanking password",
                r"debit card pin",
                r"cvv number",
                r"share screen",
                r"install anydesk",
                r"install rustdesk",
                r"install teamviewer",
            ),
            "Acquiring authorization codes or remote access to drain accounts directly.",
        ),
        (
            "Identity Theft & PII Harvesting",
            15,
            (
                r"aadhaar card",
                r"pan card",
                r"date of birth",
                r"mother's maiden name",
                r"full kyc details",
                r"upload your id",
                r"passport scan",
            ),
            "Collecting identity artifacts to execute synthetic identity fraud or unauthorized loans.",
        ),
        (
            "Direct to Phishing / Malicious Site",
            15,
            (
                r"click the link",
                r"click here",
                r"open this url",
                r"download the apk",
                r"login at http",
                r"visit our website",
            ),
            "Funneling victim to fake portal crafted to intercept logins and payment data.",
        ),
    )

    def detect_manipulation(self, text: str) -> Dict[str, Any]:
        """Detect psychological manipulation tactics and scammer intentions."""
        if not text or not isinstance(text, str):
            return {
                "agent": "Manipulation & Intent Agent",
                "agent_id": "agent_2_manipulation",
                "score": 0,
                "risk_level": "LOW",
                "manipulation_techniques": [],
                "scammer_intent": [],
                "evidence": [],
                "tactic_breakdown": [],
                "summary": "No communication or call transcript provided for psychological profiling.",
            }

        manipulation_evidence = []
        tactics_detected = []
        intents_detected = []
        score = 0

        # Evaluate Manipulation Tactics
        for tactic_name, points, patterns, explanation in self.TACTICS:
            matches = _find_matches(text, patterns)
            if matches:
                tactics_detected.append(tactic_name)
                manipulation_evidence.append({
                    "type": tactic_name,
                    "evidence": matches,
                    "points": points,
                    "explanation": explanation,
                })
                score += points

        # Evaluate Scammer Intent
        for intent_name, points, patterns, explanation in self.INTENT_RULES:
            matches = _find_matches(text, patterns)
            if matches:
                intents_detected.append({
                    "intent": intent_name,
                    "evidence": matches,
                    "explanation": explanation,
                })
                score += points

        score = min(score, 100)

        if score >= 70:
            risk_level = "CRITICAL"
            summary = "Extreme psychological manipulation detected. Aggressive fear/greed coercion and active intent to extract funds/credentials."
        elif score >= 45:
            risk_level = "HIGH"
            summary = "Significant manipulation patterns identified. High pressure, artificial authority, and clear fraudulent intent."
        elif score >= 20:
            risk_level = "MEDIUM"
            summary = "Moderate persuasive and manipulative tactics detected. Proceed with extreme scrutiny."
        elif score > 0:
            risk_level = "LOW"
            summary = "Low manipulation indicators present."
        else:
            risk_level = "SAFE"
            summary = "No psychological manipulation or malicious intent patterns detected."

        return {
            "agent": "Manipulation & Intent Agent",
            "agent_id": "agent_2_manipulation",
            "score": score,
            "risk_level": risk_level,
            "manipulation_techniques": tactics_detected,
            "scammer_intent": [item["intent"] for item in intents_detected],
            "intent_details": intents_detected,
            "evidence": manipulation_evidence,
            "summary": summary,
        }


def analyze_manipulation(text: str) -> Dict[str, Any]:
    """Convenience helper function for direct and Agent 2 server compatibility."""
    agent = ManipulationAgent()
    res = agent.detect_manipulation(text)
    return {
        "manipulation_score": res["score"],
        "risk_level": res["risk_level"],
        "manipulation_techniques": res["manipulation_techniques"],
        "scammer_intent": res["scammer_intent"],
        "explanation": res["summary"],
        "evidence": res["evidence"],
    }
