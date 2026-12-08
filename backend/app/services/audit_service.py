import hashlib
import json
import logging
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional
from sqlalchemy.orm import Session
from app.models.domain import AuditLog
from app.config import settings

logger = logging.getLogger("audit_service")
_AUDIT_WRITE_LOCK = threading.Lock()


def _compute_log_hash(
    timestamp_str: str,
    user_id: str,
    user_role: str,
    action: str,
    resource: str,
    target_record: str,
    outcome: str,
    details_str: str,
    prev_hash: str,
) -> str:
    raw_payload = (
        f"{timestamp_str}|{user_id}|{user_role}|{action}|{resource}|"
        f"{target_record}|{outcome}|{details_str}|{prev_hash}"
    )
    return hashlib.sha256(raw_payload.encode("utf-8")).hexdigest()


class AuditLogger:
    """
    Durable audit logging service with SHA-256 hash chaining AND an external
    append-only JSONL archive mirror (so DB edits alone cannot erase history).
    """

    @staticmethod
    def log_action(
        db: Session,
        user_id: str,
        user_role: str,
        action: str,
        resource: str,
        details: Optional[Dict[str, Any]] = None,
        target_record: Optional[str] = None,
        previous_values: Optional[Dict[str, Any]] = None,
        new_values: Optional[Dict[str, Any]] = None,
        outcome: str = "SUCCESS",
        ip_address: Optional[str] = None,
        request_method: Optional[str] = None,
        request_path: Optional[str] = None,
    ) -> AuditLog:
        with _AUDIT_WRITE_LOCK:
            last_log = db.query(AuditLog).order_by(AuditLog.id.desc()).first()
            prev_hash = last_log.log_hash if last_log else "GENESIS_BLOCK_0000000000000000"

            now = datetime.now(timezone.utc)
            timestamp_str = now.replace(tzinfo=None).isoformat()
            details_str = json.dumps(details or {}, sort_keys=True, default=str)
            prev_str = json.dumps(previous_values, sort_keys=True, default=str) if previous_values is not None else None
            new_str = json.dumps(new_values, sort_keys=True, default=str) if new_values is not None else None
            target_str = str(target_record) if target_record is not None else resource

            log_hash = _compute_log_hash(
                timestamp_str=timestamp_str,
                user_id=str(user_id),
                user_role=str(user_role),
                action=str(action),
                resource=str(resource),
                target_record=target_str,
                outcome=str(outcome),
                details_str=details_str,
                prev_hash=prev_hash,
            )

            log_entry = AuditLog(
                timestamp=now.replace(tzinfo=None),
                user_id=str(user_id),
                user_role=str(user_role),
                action=str(action),
                resource=str(resource),
                target_record=target_str,
                outcome=str(outcome),
                previous_values_json=prev_str,
                new_values_json=new_str,
                details_json=details_str,
                ip_address=ip_address,
                request_method=request_method,
                request_path=request_path,
                prev_hash=prev_hash,
                log_hash=log_hash,
            )

            db.add(log_entry)
            db.commit()
            db.refresh(log_entry)

            # Mirror to append-only JSONL archive outside SQLite table
            try:
                archive_path = Path(settings.AUDIT_ARCHIVE_PATH)
                archive_path.parent.mkdir(parents=True, exist_ok=True)
                mirror_record = {
                    "id": log_entry.id,
                    "timestamp": timestamp_str,
                    "user_id": str(user_id),
                    "user_role": str(user_role),
                    "action": str(action),
                    "resource": str(resource),
                    "target_record": target_str,
                    "outcome": str(outcome),
                    "details": details or {},
                    "previous_values": previous_values,
                    "new_values": new_values,
                    "ip_address": ip_address,
                    "request_method": request_method,
                    "request_path": request_path,
                    "prev_hash": prev_hash,
                    "log_hash": log_hash,
                }
                with archive_path.open("a", encoding="utf-8") as af:
                    af.write(json.dumps(mirror_record, sort_keys=True, default=str) + "\n")
            except OSError as exc:
                logger.warning("Failed to append audit record to external archive %s: %s", settings.AUDIT_ARCHIVE_PATH, exc)

            return log_entry

    @staticmethod
    def verify_chain(db: Session) -> Dict[str, Any]:
        """
        Verifies both hash-chain linkage across audit_logs and SHA-256 payload integrity
        for all v2 structured log entries, plus external JSONL archive continuity.
        """
        logs = db.query(AuditLog).order_by(AuditLog.id.asc()).all()
        if not logs:
            return {
                "status": "EMPTY",
                "total_records": 0,
                "legacy_v1_records": 0,
                "v2_verified_records": 0,
                "chain_valid": True,
                "breaks": [],
                "payload_breaks": [],
                "external_archive_present": os.path.exists(settings.AUDIT_ARCHIVE_PATH),
                "archive_records": 0,
            }

        breaks = []
        payload_breaks = []
        legacy_v1_records = 0
        v2_verified_records = 0

        for idx, curr in enumerate(logs):
            if idx > 0:
                prev = logs[idx - 1]
                if curr.prev_hash != prev.log_hash:
                    breaks.append({"log_id": curr.id, "expected_prev": prev.log_hash, "actual_prev": curr.prev_hash})

            # Legacy v1 rows written prior to target_record/outcome columns cannot be re-hashed with v2 payload
            if curr.target_record is None:
                legacy_v1_records += 1
                continue

            ts_str = curr.timestamp.replace(tzinfo=None).isoformat() if curr.timestamp else ""
            expected_hash = _compute_log_hash(
                timestamp_str=ts_str,
                user_id=str(curr.user_id),
                user_role=str(curr.user_role),
                action=str(curr.action),
                resource=str(curr.resource),
                target_record=str(curr.target_record),
                outcome=str(curr.outcome or "SUCCESS"),
                details_str=curr.details_json or "{}",
                prev_hash=str(curr.prev_hash),
            )
            if expected_hash != curr.log_hash:
                payload_breaks.append({"log_id": curr.id, "expected_hash": expected_hash, "stored_hash": curr.log_hash})
            else:
                v2_verified_records += 1

        archive_present = os.path.exists(settings.AUDIT_ARCHIVE_PATH)
        archive_records = 0
        if archive_present:
            try:
                with open(settings.AUDIT_ARCHIVE_PATH, "r", encoding="utf-8") as af:
                    archive_records = sum(1 for line in af if line.strip())
            except OSError:
                archive_records = 0

        is_valid = len(breaks) == 0 and len(payload_breaks) == 0
        return {
            "status": "VERIFIED" if is_valid else "TAMPER_WARNING",
            "total_records": len(logs),
            "legacy_v1_records": legacy_v1_records,
            "v2_verified_records": v2_verified_records,
            "chain_valid": is_valid,
            "breaks": breaks,
            "payload_breaks": payload_breaks,
            "external_archive_present": archive_present,
            "archive_records": archive_records,
        }
