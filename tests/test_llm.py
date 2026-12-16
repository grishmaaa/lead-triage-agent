from triage.llm import parse_json


def test_plain_json():
    assert parse_json('{"a": 1}') == {"a": 1}


def test_fenced_json():
    assert parse_json('```json\n{"a": 1}\n```') == {"a": 1}


def test_prose_around_json():
    assert parse_json('Sure! {"a": 1} hope that helps') == {"a": 1}