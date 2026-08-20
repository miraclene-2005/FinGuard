"""FinGuard Orchestrator Agent.

Orchestrates input validation via InputProcessor, dispatches to specialist agents:
1. Communication Intelligence Agent
2. Manipulation & Intent Agent
3. Transaction Risk Agent

Aggregates findings and scores, computes composite risk level, provides explainability,
and generates actionable safety recommendations.
"""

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

from agents.communication_agent import CommunicationAgent
from agents.manipulation_agent import ManipulationAgent
from agents.transaction_agent import TransactionAgent
from input_processor import InputProcessor


class FinGuardOrchestrator:
    """Central decision and risk orchestration engine for FinGuard."""

    def __init__(self):
        self.input_processor = InputProcessor()
        self.communication_agent = CommunicationAgent()
        self.manipulation_agent = ManipulationAgent()
        self.transaction_agent = TransactionAgent()

    def assess_risk(self, raw_payload: Dict[str, Any]) -> Dict[str, Any]:
        """Execute full FinGuard risk pipeline following the development flowchart."""
        start_time = time.time()
        flow_trace: List[Dict[str, Any]] = []

        # -------------------------------------------------------------
        # STEP 1 & 2: USER INPUT & INPUT PROCESSOR (Identify, Validate, Clean)
        # -------------------------------------------------------------
        flow_trace.append({
            "stage": "input_processor",
            "title": "Input Processor",
            "status": "processing",
            "timestamp": time.time(),
            "details": "Identifying input types, validating payload structure, and sanitizing text/data.",
        })

        processed_input = self.input_processor.process(raw_payload)
        modalities = processed_input["identified_modalities"]
        cleaned_data = processed_input["cleaned_data"]
        extracted_entities = processed_input["extracted_entities"]

        flow_trace.append({
            "stage": "input_processor",
            "title": "Input Processor Complete",
            "status": "completed",
            "modalities": modalities,
            "extracted_entities": extracted_entities,
            "timestamp": time.time(),
        })

        # -------------------------------------------------------------
        # STEP 3: SPECIALIST AGENTS EXECUTION
        # -------------------------------------------------------------
        agent_results: Dict[str, Any] = {}
        all_findings: List[str] = []
        active_agent_count = 0

        # Agent 1: Communication Intelligence
        # Analyzes messages, SMS, pitches, or call transcripts
        combined_text_for_comm = (
            (cleaned_data.get("message", "") + "\n" + cleaned_data.get("call_text", "")).strip()
        )
        if combined_text_for_comm:
            flow_trace.append({
                "stage": "agent_1_comm",
                "title": "Agent 1: Communication Intelligence",
                "status": "running",
                "focus": ["OTP Requests", "Urgency", "Impersonation", "Fake Yields"],
            })
            comm_res = self.communication_agent.detect_signals(combined_text_for_comm)
            agent_results["communication_intelligence"] = comm_res
            all_findings.extend(comm_res.get("findings", []))
            active_agent_count += 1

        # Agent 2: Manipulation & Intent Agent
        # Analyzes psychological tactics (Fear, Pressure, Greed) and scammer goals
        combined_text_for_manip = (
            (cleaned_data.get("call_text", "") + "\n" + cleaned_data.get("message", "")).strip()
        )
        if combined_text_for_manip:
            flow_trace.append({
                "stage": "agent_2_manipulation",
                "title": "Agent 2: Manipulation & Intent Agent",
                "status": "running",
                "focus": ["Fear", "Pressure", "Greed", "Scammer Intent"],
            })
            manip_res = self.manipulation_agent.detect_manipulation(combined_text_for_manip)
            agent_results["manipulation_and_intent"] = manip_res
            all_findings.extend([f"Manipulation tactic: {t}" for t in manip_res.get("manipulation_techniques", [])])
            all_findings.extend([f"Adversary intent: {i}" for i in manip_res.get("scammer_intent", [])])
            active_agent_count += 1

        # Agent 3: Transaction Risk Agent
        # Analyzes velocity, repetitive bursts, and anomaly telemetry
        tx_data = cleaned_data.get("transaction")
        history_data = cleaned_data.get("recent_transactions", [])
        if tx_data or history_data:
            flow_trace.append({
                "stage": "agent_3_transaction",
                "title": "Agent 3: Transaction Risk Agent",
                "status": "running",
                "focus": ["Velocity", "Repetitive Activity", "Amount Anomaly"],
            })
            tx_res = self.transaction_agent.evaluate_transaction(tx_data, history_data)
            agent_results["transaction_risk"] = tx_res
            all_findings.extend(tx_res.get("findings", []))
            active_agent_count += 1

        # -------------------------------------------------------------
        # STEP 4: SCORE + FINDINGS AGGREGATION & CROSS-CORRELATION
        # -------------------------------------------------------------
        comm_score = agent_results.get("communication_intelligence", {}).get("score", 0)
        manip_score = agent_results.get("manipulation_and_intent", {}).get("score", 0)
        tx_score = agent_results.get("transaction_risk", {}).get("score", 0)

        # Cross-vector compound threat analysis:
        # If Fear/Urgency is paired with a High-Value Transaction or Burst, amplify risk
        compound_multiplier = 1.0
        threat_synergies: List[str] = []

        if manip_score >= 40 and tx_score >= 40:
            compound_multiplier = 1.25
            threat_synergies.append("Synergistic threat: Psychological coercion paired with anomalous transactional activity.")

        if comm_score >= 50 and tx_score >= 30:
            compound_multiplier = max(compound_multiplier, 1.2)
            threat_synergies.append("Synergistic threat: Impersonation/OTP communication correlated with direct payment execution.")

        # Aggregate composite score
        max_single_score = max([comm_score, manip_score, tx_score] or [0])
        avg_score = (comm_score + manip_score + tx_score) / max(1, active_agent_count)
        
        # Weighted blend: High weight on max severity vector + blend of active agents
        raw_composite = (max_single_score * 0.7) + (avg_score * 0.3)
        final_score = min(100, int(raw_composite * compound_multiplier))

        if active_agent_count == 0:
            final_score = 0
            final_risk = "SAFE"
            explanation = "No verifiable communication or transactional data was submitted for analysis."
            recommendations = [
                "Submit a message, audio transcript, or transaction record to begin scanning.",
            ]
        elif final_score >= 75:
            final_risk = "CRITICAL"
            explanation = (
                f"CRITICAL RISK (Score: {final_score}/100). High-confidence indicators of aggressive financial fraud "
                f"detected across {active_agent_count} vectors. The interaction displays clear traits of social engineering, "
                f"unauthorized credential collection, or account draining."
            )
            recommendations = [
                "⛔ DO NOT send money, approve OTPs, or click any provided links.",
                "📞 Immediately call the National Cyber Crime Helpline: 1930 (or report at cybercrime.gov.in).",
                "💳 Freeze your debit/credit card and block netbanking access via your official banking app.",
                "🚫 Block and report the sender / caller number on WhatsApp/Telegram/Carrier.",
                "🔒 If you entered any credentials, immediately reset all banking and email passwords.",
            ]
        elif final_score >= 50:
            final_risk = "HIGH"
            explanation = (
                f"HIGH RISK (Score: {final_score}/100). Multiple suspicious markers identified. "
                f"The communication or transaction exhibits deceptive urgency, authority claims, or abnormal limits."
            )
            recommendations = [
                "⚠️ Pause all actions. Do not transfer funds or share verification codes.",
                "🔍 Contact the institution directly using verified phone numbers from their official website (not numbers provided in the message).",
                "👥 Discuss the request with a trusted family member or bank branch executive.",
                "🛡️ Request an independent physical or in-branch verification of any alleged legal or tax notice.",
            ]
        elif final_score >= 25:
            final_risk = "MEDIUM"
            explanation = (
                f"MEDIUM RISK (Score: {final_score}/100). Unverified patterns or moderate pressure detected. "
                f"Requires secondary confirmation before taking any financial action."
            )
            recommendations = [
                "🔍 Cross-check the sender identity and website domain carefully.",
                "❌ Never share OTPs or one-time verification tokens with anyone over call or chat.",
                "🏦 Verify current transaction limits before completing transfers.",
            ]
        else:
            final_risk = "LOW"
            explanation = (
                f"LOW RISK (Score: {final_score}/100). No significant fraud markers or psychological manipulation detected. "
                f"Input parameters conform to normal behavioral baselines."
            )
            recommendations = [
                "✅ Proceed with standard operational caution.",
                "🔐 Ensure Two-Factor Authentication (2FA) is active on your accounts.",
            ]

        # -------------------------------------------------------------
        # STEP 5 & 6: ORCHESTRATOR SYNTHESIS & FINAL OUTPUT
        # -------------------------------------------------------------
        execution_time_ms = round((time.time() - start_time) * 1000, 2)
        
        flow_trace.append({
            "stage": "orchestrator",
            "title": "Orchestrator Agent Synthesis",
            "status": "completed",
            "final_score": final_score,
            "final_risk_level": final_risk,
            "timestamp": time.time(),
        })

        return {
            "status": "success",
            "final_risk_level": final_risk,
            "final_score": final_score,
            "explanation": explanation,
            "recommendations": recommendations,
            "threat_synergies": threat_synergies,
            "all_findings": list(dict.fromkeys(all_findings)),
            "agent_scores": {
                "communication_intelligence": comm_score,
                "manipulation_and_intent": manip_score,
                "transaction_risk": tx_score,
            },
            "agent_results": agent_results,
            "input_summary": {
                "modalities": modalities,
                "cleaned_data": cleaned_data,
                "extracted_entities": extracted_entities,
            },
            "flow_trace": flow_trace,
            "telemetry": {
                "active_agents": active_agent_count,
                "execution_time_ms": execution_time_ms,
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            },
        }

    def generate_chat_response(self, question: str, context: str = "") -> str:
        """Convert a user's fraud question into a friendly chat reply using the agent pipeline."""
        question_lower = question.lower()

        # Run the question through the full pipeline as a message
        payload = {
            "message": question,
            "call_text": context,
            "transaction": None,
            "recent_transactions": [],
        }
        result = self.assess_risk(payload)
        score = result["final_score"]
        risk = result["final_risk_level"]
        findings = result["all_findings"]
        recs = result["recommendations"]

        # Build a friendly conversational reply
        icons = {"CRITICAL": "🚨", "HIGH": "⚠️", "MEDIUM": "🟡", "LOW": "✅", "SAFE": "✅"}
        icon = icons.get(risk, "🛡️")

        if score == 0:
            # Generic fraud guidance question
            if any(w in question_lower for w in ["what is", "how do", "explain", "tell me", "define"]):
                return self._answer_general_question(question_lower)
            return (
                "Hi! I'm FinGuard AI 🛡️. I can help you check if a message, call, or transaction is suspicious. "
                "Please describe what happened — for example: paste the message you received, "
                "or describe a call you got, and I'll analyze it for fraud signals."
            )

        reply_parts = [
            f"{icon} **{risk} RISK DETECTED** (Score: {score}/100)\n",
        ]

        if findings:
            reply_parts.append("**What I found:**")
            for f in findings[:4]:
                reply_parts.append(f"• {f}")
            reply_parts.append("")

        if recs:
            reply_parts.append("**What you should do:**")
            for r in recs[:3]:
                reply_parts.append(r)
            reply_parts.append("")

        if risk in ("CRITICAL", "HIGH"):
            reply_parts.append(
                "📞 **Call 1930** (National Cyber Crime Helpline) immediately if you've already shared any information or money."
            )

        return "\n".join(reply_parts)

    def _answer_general_question(self, q: str) -> str:
        """Return canned educational answers for common fraud questions."""
        if "otp" in q or "one time" in q:
            return (
                "🔒 **Never share your OTP!**\n\n"
                "An OTP (One-Time Password) is a secret code sent only to you by your bank. "
                "No legitimate bank, police officer, or government official will ever ask you for your OTP over a call, SMS, or chat. "
                "If someone asks for it, it's a scam — hang up and call your bank's official number immediately."
            )
        if "digital arrest" in q:
            return (
                "🚨 **Digital Arrest is a SCAM!**\n\n"
                "There is no such thing as a 'digital arrest' in India. Scammers pretend to be CBI/Police officers "
                "and threaten victims with fake arrest warrants to extort money. "
                "Real law enforcement never asks for money or OTPs over the phone. Hang up immediately and call 1930."
            )
        if "investment" in q or "profit" in q or "return" in q:
            return (
                "💰 **No investment can guarantee profits.**\n\n"
                "If someone promises 100%+ returns, guaranteed profit, or risk-free wealth — it is a scam. "
                "Always verify the firm's SEBI or RBI registration before investing. "
                "Never pay 'withdrawal fees' or 'tax clearance fees' to release your money."
            )
        if "url" in q or "link" in q or "website" in q:
            return (
                "🔗 **Suspicious URLs — How to spot them:**\n\n"
                "• Fake sites often use domains like .xyz, .top, .vip, .club\n"
                "• Look for misspellings: 'sbi-update.top' is NOT the real SBI\n"
                "• Always access your bank by typing the URL yourself, never via a link in an SMS or email\n"
                "• When in doubt, call your bank's official helpline to verify."
            )
        return (
            "🛡️ I'm FinGuard AI, your personal fraud protection assistant.\n\n"
            "You can ask me things like:\n"
            "• 'I got a call saying my account is blocked — is it a scam?'\n"
            "• 'Is this message asking for OTP suspicious?'\n"
            "• 'Someone offered me 400% returns on crypto — what should I do?'\n\n"
            "Or paste the suspicious message/call transcript directly and I'll analyze it!"
        )

    def run_agent_graph(self, raw_payload: Dict[str, Any]) -> Dict[str, Any]:
        """Orchestrates 4-agent state graph hops (intent -> planner -> executor -> verifier)."""
        hops = []

        # Hop 1: Intent Stage
        intent_res = self.input_processor.process(raw_payload)
        hops.append({
            "step": "intent",
            "agent": "Intent & Modality Parser",
            "status": "completed",
            "modalities": intent_res["identified_modalities"],
            "entities": intent_res["extracted_entities"]
        })

        # Hop 2: Planner Stage
        comm_res = self.communication_agent.detect_signals(
            (intent_res["cleaned_data"].get("message", "") + " " + intent_res["cleaned_data"].get("call_text", "")).strip()
        )
        manip_res = self.manipulation_agent.detect_manipulation(
            (intent_res["cleaned_data"].get("call_text", "") + " " + intent_res["cleaned_data"].get("message", "")).strip()
        )
        hops.append({
            "step": "planner",
            "agent": "Threat & Intent Planner",
            "status": "completed",
            "comm_score": comm_res.get("score", 0),
            "manip_score": manip_res.get("score", 0),
            "tactics": manip_res.get("manipulation_techniques", [])
        })

        # Hop 3: Executor Stage
        tx_res = self.transaction_agent.evaluate_transaction(
            intent_res["cleaned_data"].get("transaction"),
            intent_res["cleaned_data"].get("recent_transactions", [])
        )
        hops.append({
            "step": "executor",
            "agent": "Financial Telemetry Executor",
            "status": "completed",
            "tx_score": tx_res.get("score", 0),
            "velocity": tx_res.get("velocity_metrics", {})
        })

        # Hop 4: Verifier Stage
        final_assessment = self.assess_risk(raw_payload)
        hops.append({
            "step": "verifier",
            "agent": "Orchestrator Risk Verifier",
            "status": "completed",
            "final_score": final_assessment["final_score"],
            "risk_level": final_assessment["final_risk_level"],
            "verdict": final_assessment["explanation"]
        })

        return {
            "status": "success",
            "graph_execution": "LangGraph StateGraph Pipeline",
            "hops": hops,
            "final_assessment": final_assessment
        }

    def verify_task(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Dedicated verifier agent evaluation."""
        assessment = self.assess_risk(payload)
        return {
            "verified": assessment["final_risk_level"] not in ["HIGH", "CRITICAL"],
            "risk_level": assessment["final_risk_level"],
            "score": assessment["final_score"],
            "recommendations": assessment["recommendations"]
        }
