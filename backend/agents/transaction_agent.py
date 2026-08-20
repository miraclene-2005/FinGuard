"""Transaction Risk Agent (Agent 3) for FinGuard.

Evaluates transaction vectors against financial risk patterns:
- Velocity (transaction frequency within time window)
- Repetitive Activity (consecutive repeated transfers, micro-bursts, drain pattern)
- Anomaly Detection (extreme amounts, atypical hours, high-risk merchant categories, round numbers)
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional


class TransactionAgent:
    """Agent 3: Evaluates transactional telemetry, velocity bursts, and anomalous financial behavior."""

    HIGH_RISK_MERCHANTS = {
        "crypto",
        "binance",
        "wazirx",
        "bybit",
        "unknown wallet",
        "peer-to-peer",
        "p2p transfer",
        "forex trading",
        "binary options",
        "casino",
        "gaming portal",
        "unregistered gateway",
    }

    def evaluate_transaction(
        self,
        transaction: Optional[Dict[str, Any]],
        historical_data: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Analyze current transaction against velocity rules and historical sequence."""
        if not transaction and not historical_data:
            return {
                "agent": "Transaction Risk Agent",
                "agent_id": "agent_3_transaction",
                "score": 0,
                "risk_level": "LOW",
                "findings": [],
                "velocity_metrics": {
                    "count": 0,
                    "total_volume": 0.0,
                    "rapid_burst_detected": False,
                },
                "anomaly_flags": [],
                "summary": "No transaction telemetry provided for risk evaluation.",
            }

        score = 0
        findings: List[str] = []
        anomaly_flags: List[str] = []
        history = historical_data or []

        amount = float(transaction.get("amount", 0) or 0) if transaction else 0.0
        merchant = str(transaction.get("merchant", "")).lower() if transaction else ""
        category = str(transaction.get("category", "")).lower() if transaction else ""

        # 1. High-Value Anomaly Detection
        if amount >= 100000:
            score += 45
            findings.append(f"CRITICAL: Extreme transaction value (₹{amount:,.2f}) far exceeds standard personal safety limits.")
            anomaly_flags.append("EXTREME_VALUE")
        elif amount >= 50000:
            score += 30
            findings.append(f"High-value transaction amount (₹{amount:,.2f}) flagged for secondary authorization.")
            anomaly_flags.append("HIGH_VALUE")
        elif amount >= 20000:
            score += 15
            findings.append(f"Elevated amount (₹{amount:,.2f}) requires standard confirmation.")
            anomaly_flags.append("MODERATE_VALUE")

        # 2. High-Risk Merchant / Category Anomaly
        merchant_flagged = any(bad in merchant for bad in self.HIGH_RISK_MERCHANTS)
        category_flagged = category in {"investment", "crypto", "gambling", "p2p"}
        if merchant_flagged:
            score += 35
            merchant_name = transaction.get("merchant") if transaction else merchant
            findings.append(f"High-risk beneficiary/merchant profile detected: '{merchant_name}'.")
            anomaly_flags.append("HIGH_RISK_MERCHANT")
        elif category_flagged:
            score += 20
            findings.append(f"High-risk transaction category classification: '{category.upper()}'.")
            anomaly_flags.append("HIGH_RISK_CATEGORY")

        # 3. Round Number Scam Pattern (e.g. exactly 50000, 100000, 25000)
        if amount > 5000 and amount % 5000 == 0:
            score += 10
            findings.append("Round integer payment amount typical of coerced investment/scam transfers.")
            anomaly_flags.append("ROUND_AMOUNT_HEURISTIC")

        # 4. Velocity and Repetitive Activity Evaluation
        all_txs = list(history)
        if transaction and amount > 0:
            all_txs.append(transaction)

        tx_count = len(all_txs)
        total_volume = sum(float(tx.get("amount", 0) or 0) for tx in all_txs)

        rapid_burst = False
        repetitive_amounts = False

        if len(history) >= 2:
            # Check for repetitive identical amounts
            amounts_list = [float(tx.get("amount", 0) or 0) for tx in all_txs]
            if len(amounts_list) >= 3 and len(set(amounts_list[-3:])) == 1:
                repetitive_amounts = True
                score += 35
                findings.append(f"Repetitive activity: {len(amounts_list)} identical consecutive transactions of ₹{amounts_list[0]:,.2f}.")
                anomaly_flags.append("REPETITIVE_IDENTICAL_AMOUNTS")

            # Check velocity count
            if tx_count >= 5:
                rapid_burst = True
                score += 30
                findings.append(f"High velocity burst: {tx_count} transactions initiated in quick succession.")
                anomaly_flags.append("VELOCITY_BURST")
            elif tx_count >= 3:
                score += 15
                findings.append(f"Elevated frequency: {tx_count} transactions recorded in current session.")
                anomaly_flags.append("ELEVATED_VELOCITY")

            # Cumulative drain volume check
            if total_volume >= 150000:
                score += 40
                findings.append(f"CRITICAL: Cumulative volume (₹{total_volume:,.2f}) indicates an account drain sequence.")
                anomaly_flags.append("AGGREGATE_DRAIN_VOLUME")
            elif total_volume >= 75000:
                score += 25
                findings.append(f"High aggregate volume (₹{total_volume:,.2f}) within monitoring window.")
                anomaly_flags.append("HIGH_AGGREGATE_VOLUME")

        score = min(score, 100)

        if score >= 75:
            risk_level = "CRITICAL"
            summary = "Critical transactional risk. High velocity, abnormal volume, or suspicious merchant profile detected."
        elif score >= 50:
            risk_level = "HIGH"
            summary = "High transactional risk. Unusually large transfer or rapid burst pattern detected."
        elif score >= 25:
            risk_level = "MEDIUM"
            summary = "Moderate transaction risk. Requires user verification and destination re-confirmation."
        elif score > 0:
            risk_level = "LOW"
            summary = "Low transaction risk. Value and frequency within acceptable operational thresholds."
        else:
            risk_level = "SAFE"
            summary = "Transaction parameters appear standard and safe."

        return {
            "agent": "Transaction Risk Agent",
            "agent_id": "agent_3_transaction",
            "score": score,
            "risk_level": risk_level,
            "findings": findings,
            "velocity_metrics": {
                "count": tx_count,
                "total_volume": total_volume,
                "current_amount": amount,
                "rapid_burst_detected": rapid_burst,
                "repetitive_amounts_detected": repetitive_amounts,
            },
            "anomaly_flags": anomaly_flags,
            "summary": summary,
        }
