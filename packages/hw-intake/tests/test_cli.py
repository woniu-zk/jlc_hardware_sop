"""CLI contract: exit codes, JSON output, manifest and report placement."""

from __future__ import annotations

import json
from pathlib import Path

from conftest import make_pdf
from hw_intake.cli import main
from hw_intake.manifest import manifest_path


def test_doctor_reports_every_provider(capsys) -> None:
    assert main(["doctor"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert {provider["name"] for provider in payload["providers"]} == {"lcsc", "repo", "vendor", "search"}
    assert {provider["status"] for provider in payload["providers"]} <= {
        "available",
        "unavailable",
        "deferred",
    }


def test_schema_manifest(capsys) -> None:
    assert main(["schema", "manifest"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert "items" in payload["properties"]


def test_add_file_persists_manifest_and_report(tmp_path: Path, capsys) -> None:
    src_dir = tmp_path / "datasheet"
    supplied = make_pdf(tmp_path / "user.pdf")
    rc = main(
        [
            "add",
            str(src_dir),
            "--designator",
            "U9",
            "--model",
            "ES7210",
            "--package",
            "QFN-32",
            "--lcsc-id",
            "C365743",
            "--file",
            str(supplied),
        ]
    )
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["items"][0]["decision"] == "resolved"

    manifest_raw = manifest_path(src_dir).read_bytes()
    assert not manifest_raw.startswith(b"\xef\xbb\xbf")
    assert b"\r\n" not in manifest_raw
    stored = json.loads(manifest_raw.decode("utf-8"))["items"][0]
    assert stored["ok"] is True
    assert stored["source"]["provider"] == "user-file"

    report = src_dir / ".intake" / "acquisition_report.json"
    assert report.exists()

    capsys.readouterr()
    assert main(["fetch", str(src_dir), "--offline"]) == 0
    assert json.loads(capsys.readouterr().out)["items"][0]["decision"] == "cached"


def test_fetch_without_manifest_fails(tmp_path: Path, capsys) -> None:
    src_dir = tmp_path / "datasheet"
    src_dir.mkdir()
    assert main(["fetch", str(src_dir), "--offline"]) == 1
    assert "manifest" in capsys.readouterr().err


def test_fetch_offline_resolves_matching_local_file(tmp_path: Path, capsys) -> None:
    src_dir = tmp_path / "datasheet"
    src_dir.mkdir()
    make_pdf(src_dir / "ES7210_eval.pdf")
    manifest_path(src_dir).write_text(
        json.dumps(
            {
                "schema_version": "2",
                "items": [
                    {
                        "designator": "U9",
                        "model": "ES7210",
                        "package": "QFN-32",
                        "lcsc_id": "C365743",
                        "filename": "",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    assert main(["fetch", str(src_dir), "--offline"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["items"][0]["decision"] == "resolved"
    assert payload["report_path"].endswith("acquisition_report.json")


def test_fetch_unresolvable_returns_needs_human(tmp_path: Path, capsys) -> None:
    src_dir = tmp_path / "datasheet"
    src_dir.mkdir()
    manifest_path(src_dir).write_text(
        json.dumps(
            {
                "schema_version": "2",
                "items": [{"designator": "U9", "model": "ES7210", "filename": ""}],
            }
        ),
        encoding="utf-8",
    )
    assert main(["fetch", str(src_dir), "--offline"]) == 3
    payload = json.loads(capsys.readouterr().out)
    assert payload["items"][0]["decision"] == "needs_human"
    assert payload["items"][0]["error"]


def test_add_requires_exactly_one_source(tmp_path: Path, capsys) -> None:
    src_dir = tmp_path / "datasheet"
    supplied = make_pdf(tmp_path / "user.pdf")
    assert main(["add", str(src_dir), "--model", "ES7210"]) == 1
    capsys.readouterr()
    assert (
        main(
            [
                "add",
                str(src_dir),
                "--model",
                "ES7210",
                "--file",
                str(supplied),
                "--url",
                "https://example.test/a.pdf",
            ]
        )
        == 1
    )
    assert "exactly one" in capsys.readouterr().err


def test_add_requires_model(tmp_path: Path, capsys) -> None:
    src_dir = tmp_path / "datasheet"
    supplied = make_pdf(tmp_path / "user.pdf")
    assert main(["add", str(src_dir), "--file", str(supplied)]) == 1
    assert "--model" in capsys.readouterr().err


def test_doctor_schema_and_offline_fetch_never_build_a_transport(tmp_path: Path, capsys, monkeypatch) -> None:
    import hw_intake.cli as cli

    def explode(*args, **kwargs):  # noqa: ANN001, ANN002, ANN003
        raise AssertionError("doctor/schema/offline must not construct an HTTP transport")

    monkeypatch.setattr(cli, "Transport", explode)
    assert cli.main(["doctor"]) == 0
    capsys.readouterr()
    assert cli.main(["schema", "report"]) == 0
    capsys.readouterr()

    src_dir = tmp_path / "datasheet"
    src_dir.mkdir()
    make_pdf(src_dir / "ES7210_eval.pdf")
    manifest_path(src_dir).write_text(
        json.dumps(
            {
                "schema_version": "2",
                "items": [{"designator": "U9", "model": "ES7210", "package": "QFN-32", "filename": ""}],
            }
        ),
        encoding="utf-8",
    )
    assert cli.main(["fetch", str(src_dir), "--offline"]) == 0
    capsys.readouterr()


def test_dry_run_fetch_reports_planned(tmp_path: Path, capsys) -> None:
    src_dir = tmp_path / "datasheet"
    src_dir.mkdir()
    make_pdf(src_dir / "ES7210_eval.pdf")
    manifest_path(src_dir).write_text(
        json.dumps(
            {
                "schema_version": "2",
                "items": [{"designator": "U9", "model": "ES7210", "package": "QFN-32", "filename": ""}],
            }
        ),
        encoding="utf-8",
    )
    before = manifest_path(src_dir).read_bytes()
    assert main(["fetch", str(src_dir), "--offline", "--dry-run"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["items"][0]["decision"] == "planned"
    assert payload["report_path"] == ""
    assert manifest_path(src_dir).read_bytes() == before
