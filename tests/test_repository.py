from concurrent.futures import ThreadPoolExecutor

from astrbot_plugin_jia_liuyao.storage.repository import ReadingRepository


def record():
    return {
        "reading_id": "LY-TEST-0001",
        "source_key": "aiocqhttp:10000:20000",
        "platform": "aiocqhttp",
        "bot_id": "10000",
        "message_id": "20000",
        "chat_type": "private",
        "group_id": None,
        "user_id": "30000",
        "user_name": "测试者",
        "question": "今日运势",
        "cast_timestamp": 1,
        "cast_time_text": "测试时间",
    }


def test_atomic_deduplication_allows_only_one_of_twenty(tmp_path):
    repo = ReadingRepository(tmp_path / "readings.sqlite3")
    repo.initialize_sync()
    with ThreadPoolExecutor(max_workers=20) as pool:
        results = list(pool.map(lambda _: repo.claim_reading_sync(record()), range(20)))
    assert results.count(True) == 1
    assert results.count(False) == 19


def test_different_source_message_ids_are_independent(tmp_path):
    repo = ReadingRepository(tmp_path / "readings.sqlite3")
    repo.initialize_sync()
    first = record()
    second = {
        **record(),
        "reading_id": "LY-TEST-0002",
        "source_key": "aiocqhttp:10000:20001",
        "message_id": "20001",
    }
    assert repo.claim_reading_sync(first)
    assert repo.claim_reading_sync(second)


def test_result_message_lookup_and_followup_event_are_idempotent(tmp_path):
    repo = ReadingRepository(tmp_path / "readings.sqlite3")
    repo.initialize_sync()
    assert repo.claim_reading_sync(record())
    repo.complete_reading_sync(
        "LY-TEST-0001",
        [[2, 3, 2]],
        {"original_name": "测试卦"},
        {"overall": "测试解读"},
        "result-42",
    )
    stored = repo.get_by_result_message_id_sync("result-42")
    assert stored is not None
    assert stored["reading_id"] == "LY-TEST-0001"
    assert stored["chart_json"]["original_name"] == "测试卦"

    assert repo.claim_event_sync("followup-event-1", "followup", "LY-TEST-0001")
    assert not repo.claim_event_sync("followup-event-1", "followup", "LY-TEST-0001")
    repo.complete_followup_sync("followup-event-1", "LY-TEST-0001")
    stored = repo.get_by_result_message_id_sync("result-42")
    assert stored is not None
    assert stored["followup_count"] == 1
