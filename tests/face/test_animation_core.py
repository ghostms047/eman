"""Builds the C++ animation core and runs its tests."""
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.skipif(not (shutil.which("cmake") and shutil.which("g++")), reason="C++ toolchain missing")
def test_face_animation_core(tmp_path):
    def run(*command):
        result = subprocess.run(command, capture_output=True, text=True, timeout=600)
        assert result.returncode == 0, result.stdout[-3000:] + result.stderr[-3000:]

    run("cmake", "-S", str(ROOT / "face_engine"), "-B", str(tmp_path))
    run("cmake", "--build", str(tmp_path), "--parallel")
    run(str(tmp_path / "eman_face_tests"), str(ROOT))
