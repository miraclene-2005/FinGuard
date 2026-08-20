"""Input Processor Module for FinGuard.

Identifies input types (Message, Call Audio/Transcript, Transaction Data),
validates, cleans, and structures inputs for specialist agents.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple


class InputProcessor:
    """Processes, cleans, validates, and routes raw inputs to FinGuard specialist agents."""

    @staticmethod
    def clean_text(text: Optional[str]) -> str:
        """Sanitize and normalize raw text inputs."""
        if not text or not isinstance(text, str):
            return ""
        # Remove null bytes, HTML tags, and excessive spaces
        cleaned = re.sub(r"<[^>]*>", "", text)
        cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        return cleaned

    @staticmethod
    def identify_modality(payload: Dict[str, Any]) -> List[str]:
        """Detect which input channels are active in the payload."""
        modalities = []
        message = payload.get("message")
        call_text = payload.get("call_text") or payload.get("audio_transcript")
        has_audio = bool(payload.get("audio_data") or payload.get("has_audio"))
        transaction = payload.get("transaction")
        recent_txs = payload.get("recent_transactions")

        if message and str(message).strip():
            modalities.append("message")
        if (call_text and str(call_text).strip()) or has_audio:
            modalities.append("call_audio")
        if transaction and isinstance(transaction, dict) and transaction.get("amount") is not None:
            modalities.append("transaction")
        elif recent_txs and isinstance(recent_txs, list) and len(recent_txs) > 0:
            modalities.append("transaction")

        return modalities or ["unspecified"]

    @staticmethod
    def parse_audio_data(audio_payload: Dict[str, Any]) -> Dict[str, Any]:
        """Process simulated or raw audio input into structured transcript and acoustic features."""
        transcript = InputProcessor.clean_text(
            audio_payload.get("transcript") or audio_payload.get("call_text") or ""
        )
        duration_seconds = float(audio_payload.get("duration_seconds") or 0.0)
        speaker_count = int(audio_payload.get("speaker_count") or 2)
        caller_tone = audio_payload.get("caller_tone", "urgent_aggressive")

        return {
            "transcript": transcript,
            "duration_seconds": duration_seconds,
            "speaker_count": speaker_count,
            "caller_tone": caller_tone,
            "is_voice_data": True,
        }

    @staticmethod
    def validate_and_clean_transaction(tx: Dict[str, Any]) -> Dict[str, Any]:
        """Validate transaction object and cast types safely."""
        if not isinstance(tx, dict):
            return {}

        amount_raw = tx.get("amount", 0)
        try:
            amount = float(amount_raw)
        except (ValueError, TypeError):
            amount = 0.0

        merchant = InputProcessor.clean_text(str(tx.get("merchant", "Unknown Merchant")))
        category = InputProcessor.clean_text(str(tx.get("category", "general"))).lower()
        account_id = InputProcessor.clean_text(str(tx.get("account_id", "ACC-DEFAULT")))
        
        timestamp_raw = tx.get("timestamp")
        timestamp_str = str(timestamp_raw) if timestamp_raw else datetime.now().isoformat()

        return {
            "amount": max(0.0, amount),
            "merchant": merchant or "Unknown Merchant",
            "category": category or "general",
            "account_id": account_id or "ACC-DEFAULT",
            "timestamp": timestamp_str,
            "currency": tx.get("currency", "INR"),
            "channel": tx.get("channel", "UPI"),
        }

    def process(self, raw_payload: Dict[str, Any]) -> Dict[str, Any]:
        """Main entry point: validate, clean, and structure the full payload."""
        if not isinstance(raw_payload, dict):
            raw_payload = {}

        modalities = self.identify_modality(raw_payload)

        # 1. Process Message Channel
        raw_msg = raw_payload.get("message", "")
        cleaned_message = self.clean_text(str(raw_msg) if raw_msg else "")

        # 2. Process Call Text / Audio Channel
        raw_call = raw_payload.get("call_text") or raw_payload.get("audio_transcript") or ""
        cleaned_call_text = self.clean_text(str(raw_call) if raw_call else "")
        audio_meta = {}
        if raw_payload.get("audio_data") or raw_payload.get("has_audio"):
            audio_meta = self.parse_audio_data(raw_payload)

        # 3. Process Transaction Channel
        transaction = None
        if raw_payload.get("transaction"):
            transaction = self.validate_and_clean_transaction(raw_payload["transaction"])

        recent_transactions = []
        if isinstance(raw_payload.get("recent_transactions"), list):
            for item in raw_payload["recent_transactions"]:
                if isinstance(item, dict):
                    cleaned_tx = self.validate_and_clean_transaction(item)
                    if cleaned_tx.get("amount", 0) > 0:
                        recent_transactions.append(cleaned_tx)

        # Metadata extraction
        extracted_urls = re.findall(r"https?://[^\s]+|www\.[^\s]+", cleaned_message + " " + cleaned_call_text)
        phone_matches = re.findall(r"(?:\+91|0)?[6-9]\d{9}", cleaned_message + " " + cleaned_call_text)

        return {
            "identified_modalities": modalities,
            "is_valid": len(modalities) > 0 and modalities != ["unspecified"],
            "cleaned_data": {
                "message": cleaned_message,
                "call_text": cleaned_call_text,
                "audio_metadata": audio_meta,
                "transaction": transaction,
                "recent_transactions": recent_transactions,
            },
            "extracted_entities": {
                "urls": list(dict.fromkeys(extracted_urls)),
                "phone_numbers": list(dict.fromkeys(phone_matches)),
                "character_count": len(cleaned_message) + len(cleaned_call_text),
                "transaction_count": (1 if transaction else 0) + len(recent_transactions),
            },
            "timestamp": datetime.now().isoformat(),
        }
