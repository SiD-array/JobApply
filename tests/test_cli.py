"""Unit tests for the unified JobApply CLI."""

from __future__ import annotations

from src.cli import main


def test_cli_doctor_runs(capsys):
    rc = main(["doctor"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "JobApply Doctor" in out
    assert "FreeLLMAPI" in out


def test_cli_apply_missing_file(capsys):
    rc = main(["apply", "nonexistent_jd.txt"])
    assert rc == 1
