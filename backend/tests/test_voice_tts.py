import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.voice.tts import prepare_speech

def test_concise_answer_is_speakable():
    result = prepare_speech("The answer is 42. This is a concise explanation.")
    assert result["should_speak"] is True
    assert "42" in result["speech_text"]

def test_json_is_not_spoken():
    result = prepare_speech('{"status": "ok", "count": 3}')
    assert result["should_speak"] is False

def test_code_block_is_not_read_literally():
    result = prepare_speech("Here is the example:\n```python\nprint('hello')\n```")
    assert result["should_speak"] is True
    assert "print" not in result["speech_text"]

def test_urls_are_removed():
    result = prepare_speech("Read the documentation at https://example.com for details.")
    assert "https://" not in result["speech_text"]
