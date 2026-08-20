"""FinGuard Orchestrator Agent.

Orchestrates input validation via InputProcessor, dispatches to specialist agents:
1. Communication Intelligence Agent
2. Manipulation & Intent Agent
3. Transaction Risk Agent

Aggregates findings and scores, computes composite risk level, provides explainability,
and generates actionable safety recommendations.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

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
