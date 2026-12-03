from __future__ import annotations

import asyncio
import json
import sqlite3
import time
from pathlib import Path
from typing import Any


class ReadingRepository:
    def __init__(self, database_path: Path):
        self.database_path = Path(database_path)
        self.schema_path = Path(__file__).with_name("schema.sql")

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.database_path, timeout=30)
        conn.row_factory = sqlite3.Row
        return conn

    def initialize_sync(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(self.schema_path.read_text(encoding="utf-8"))

    async def initialize(self) -> None:
        await asyncio.to_thread(self.initialize_sync)

    def claim_reading_sync(self, record: dict[str, Any]) -> bool:
        now = int(time.time())
        try:
            with self._connect() as conn:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute(
                    """
                    INSERT INTO readings (
                        reading_id, source_key, status, platform, bot_id, message_id,
                        chat_type, group_id, user_id, user_name, question,
                        cast_timestamp, cast_time_text, created_at, updated_at
                    ) VALUES (?, ?, 'processing', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        record["reading_id"],
                        record["source_key"],
                        record["platform"],
                        record["bot_id"],
                        record["message_id"],
                        record["chat_type"],
                        record.get("group_id"),
                        record["user_id"],
                        record["user_name"],
                        record["question"],
                        record["cast_timestamp"],
                        record["cast_time_text"],
                        now,
                        now,
                    ),
                )
            return True
        except sqlite3.IntegrityError:
            return False

    async def claim_reading(self, record: dict[str, Any]) -> bool:
        return await asyncio.to_thread(self.claim_reading_sync, record)

    def complete_reading_sync(
        self,
        reading_id: str,
        faces: list,
        chart: dict,
        interpretation: dict,
        result_message_id: str | None,
        status: str = "completed",
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE readings SET status=?, faces_json=?, chart_json=?,
                    interpretation_json=?, result_message_id=?, updated_at=?
                WHERE reading_id=?
                """,
                (
                    status,
                    json.dumps(faces, ensure_ascii=False),
                    json.dumps(chart, ensure_ascii=False),
                    json.dumps(interpretation, ensure_ascii=False),
                    result_message_id,
                    int(time.time()),
                    reading_id,
                ),
            )

    async def complete_reading(self, *args, **kwargs) -> None:
        await asyncio.to_thread(self.complete_reading_sync, *args, **kwargs)

    def mark_failed_sync(self, reading_id: str, status: str = "failed") -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE readings SET status=?, updated_at=? WHERE reading_id=?",
                (status, int(time.time()), reading_id),
            )

    async def mark_failed(self, reading_id: str, status: str = "failed") -> None:
        await asyncio.to_thread(self.mark_failed_sync, reading_id, status)

    def get_by_result_message_id_sync(self, message_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM readings WHERE result_message_id=? AND status='completed'",
                (str(message_id),),
            ).fetchone()
        if not row:
            return None
        data = dict(row)
        for key in ("faces_json", "chart_json", "interpretation_json"):
            try:
                data[key] = json.loads(data[key] or "{}")
            except (TypeError, json.JSONDecodeError):
                data[key] = {}
        return data

    async def get_by_result_message_id(self, message_id: str):
        return await asyncio.to_thread(self.get_by_result_message_id_sync, message_id)

    def claim_event_sync(self, source_key: str, kind: str, reading_id: str) -> bool:
        now = int(time.time())
        try:
            with self._connect() as conn:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute(
                    "INSERT INTO processed_events VALUES (?, ?, ?, 'processing', ?, ?)",
                    (source_key, kind, reading_id, now, now),
                )
            return True
        except sqlite3.IntegrityError:
            return False

    async def claim_event(self, source_key: str, kind: str, reading_id: str) -> bool:
        return await asyncio.to_thread(
            self.claim_event_sync, source_key, kind, reading_id
        )

    def complete_followup_sync(self, source_key: str, reading_id: str) -> None:
        now = int(time.time())
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                "UPDATE processed_events SET status='completed', updated_at=? WHERE source_key=?",
                (now, source_key),
            )
            conn.execute(
                "UPDATE readings SET followup_count=followup_count+1, updated_at=? WHERE reading_id=?",
                (now, reading_id),
            )

    async def complete_followup(self, source_key: str, reading_id: str) -> None:
        await asyncio.to_thread(self.complete_followup_sync, source_key, reading_id)

    def finish_event_sync(self, source_key: str, status: str = "completed") -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE processed_events SET status=?, updated_at=? WHERE source_key=?",
                (status, int(time.time()), source_key),
            )

    async def finish_event(self, source_key: str, status: str = "completed") -> None:
        await asyncio.to_thread(self.finish_event_sync, source_key, status)
