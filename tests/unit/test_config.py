import shutil
from pathlib import Path

import pytest

from core.config import Config, ConfigError

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def root(tmp_path):
    shutil.copytree(ROOT / "config", tmp_path / "config")
    return tmp_path


def test_local_override_merges(root):
    (root / "config" / "voice.local.json").write_text('{"tts": {"speed": 1.4}}')
    config = Config.load(root)
    assert config.get("voice.tts.speed") == 1.4
    assert config.get("voice.tts.engine") == "piper"


def test_bad_json_is_reported(root):
    (root / "config" / "ai.json").write_text("{")
    with pytest.raises(ConfigError):
        Config.load(root)
