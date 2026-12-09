"""Tests for HowlRelay CLI commands (status, handoff, brief)."""

from pathlib import Path
import json
import pytest
import yaml

from howlrelay.cli.main import main, parse_args


@pytest.mark.parametrize("command", ["status", "handoff", "brief"])
@pytest.mark.parametrize("flag", ["--json", "--yaml"])
def test_documented_format_shortcuts(command, flag, tmp_path, capsys):
    assert main([command, "--repo", str(tmp_path), flag]) == 0
    output = capsys.readouterr().out
    value = json.loads(output) if flag == "--json" else yaml.safe_load(output)
    assert isinstance(value, dict)
    state = value["work_state"] if command == "handoff" else value
    assert state["repo_name"] == tmp_path.name


@pytest.mark.parametrize("command", ["status", "handoff", "brief"])
@pytest.mark.parametrize("flags", [
    ["--json", "--yaml"],
    ["--json", "--format", "markdown"],
    ["--format", "json", "--yaml"],
])
def test_conflicting_format_options_are_rejected(command, flags, capsys):
    with pytest.raises(SystemExit) as exc_info:
        main([command, *flags])
    assert exc_info.value.code == 2
    assert "not allowed with argument" in capsys.readouterr().err


@pytest.mark.parametrize("command", ["status", "handoff", "brief"])
def test_default_output_format_remains_markdown(command):
    assert parse_args([command]).format == "markdown"


def test_cli_help(capsys):
    with pytest.raises(SystemExit) as exc_info:
        main(["--help"])
    assert exc_info.value.code == 0
    captured = capsys.readouterr()
    assert "howlrelay" in captured.out
    assert "status" in captured.out
    assert "handoff" in captured.out
    assert "brief" in captured.out


def test_cli_no_args(capsys):
    # When called with no subcommand, main prints help and returns 0
    with pytest.raises(SystemExit) as exc_info:
        main([])
    assert exc_info.value.code == 0


def _canonical_args_for(tmp_path: Path, project: str = "howlrelay") -> list[str]:
    workspace = tmp_path / "canonical_ws"
    workspace.mkdir(exist_ok=True)
    pin = "a" * 40
    exporter = tmp_path / "canonical_exporter.py"
    exporter.write_text(
        f"""import json, sys
print(json.dumps({{
    "schema": "howlproject.project_export/v1",
    "published": True,
    "revision": {pin!r},
    "project": {{"schema": "howlproject.project/v2", "id": {project!r}}},
    "plan": {{
        "schema": "howlproject.plan/v2", "id": {project!r},
        "revision": 2, "milestones": ["m0", "m1", "m2", "m3", "m4", "m5"],
    }},
    "historical_roadmap": None,
}}))
""",
        encoding="ascii",
    )
    return ["--canonical-roadmap", str(exporter), str(workspace), pin, project]


def test_cli_status(tmp_path: Path, capsys):
    repo_path = str(Path(__file__).resolve().parent.parent)
    ret = main(["status", "--repo", repo_path, *_canonical_args_for(tmp_path)])
    assert ret == 0
    captured = capsys.readouterr()
    assert "# Status: howlrelay" in captured.out
    assert "Synchronous Alignment" in captured.out


def test_cli_handoff(tmp_path: Path, capsys):
    repo_path = str(Path(__file__).resolve().parent.parent)
    ret = main(["handoff", "--repo", repo_path, *_canonical_args_for(tmp_path)])
    assert ret == 0
    captured = capsys.readouterr()
    assert "# Asynchronous Handoff: howlrelay" in captured.out
    assert "## Objective" in captured.out
    assert "## Synchronous Meeting Recommendation" in captured.out
    assert "## Epistemic Provenance" in captured.out


def test_cli_handoff_json_format(tmp_path: Path, capsys):
    repo_path = str(Path(__file__).resolve().parent.parent)
    ret = main(
        ["handoff", "--repo", repo_path, "--format", "json", *_canonical_args_for(tmp_path)]
    )
    assert ret == 0
    captured = capsys.readouterr()
    assert '"repo_name": "howlrelay"' in captured.out
    assert '"meeting": {' in captured.out


def test_cli_brief(tmp_path: Path, capsys):
    repo_path = str(Path(__file__).resolve().parent.parent)
    ret = main(["brief", "--repo", repo_path, *_canonical_args_for(tmp_path)])
    assert ret == 0
    captured = capsys.readouterr()
    assert "# Team Brief: howlrelay" in captured.out
    assert "## Executive Summary" in captured.out
    assert "## Meaningful Progress" in captured.out


def test_cli_update_handoff(tmp_path: Path):
    # Initialize a mock git repo with a HANDOFF.md
    (tmp_path / "HANDOFF.md").write_text("# Initial Handoff\n## Objective\nInitial objective\n")
    ret = main(["handoff", "--repo", str(tmp_path), "--update-handoff"])
    assert ret == 0
    content = (tmp_path / "HANDOFF.md").read_text()
    assert "# Asynchronous Handoff:" in content


def test_unattended_canonical_cutover_contract(tmp_path):
    """Exercise the real Relay CLI and isolated exporter subprocess without private data."""
    import os
    import site
    import subprocess
    import sys

    repo = tmp_path / "project"
    repo.mkdir()
    (repo / ".howlproject").write_text("relay\n", encoding="ascii")
    (repo / "ROADMAP.md").write_text("# Stale local roadmap\n", encoding="ascii")
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    pin = "a" * 40
    fixture = tmp_path / "export.py"
    fixture.write_text(
        """import argparse
import json
import sys

parser = argparse.ArgumentParser()
parser.add_argument("operation", choices=["export"])
parser.add_argument("--workspace", required=True)
parser.add_argument("--revision", required=True)
parser.add_argument("--project", required=True)
parser.add_argument("--include-history", required=True, action="store_true")
args = parser.parse_args()
if args.revision != "a" * 40:
    sys.exit(2)
print(json.dumps({
    "schema": "howlproject.project_export/v1", "published": True,
    "revision": args.revision,
    "project": {"schema": "howlproject.project/v1", "id": args.project},
    "plan": {"schema": "howlproject.plan/v2", "id": args.project,
             "revision": 1, "milestones": ["m0", "m2"]},
    "historical_roadmap": None,
}))
""",
        encoding="ascii",
    )

    python_paths = [str(Path(__file__).resolve().parents[1] / "src")]
    if site.ENABLE_USER_SITE:
        # Preserve installed dependencies when the child uses a disposable home.
        python_paths.append(site.getusersitepackages())
    env = {
        "PATH": os.environ.get("PATH", os.defpath),
        "PYTHONPATH": os.pathsep.join(python_paths),
        "HOME": str(tmp_path),
        "XDG_CONFIG_HOME": str(tmp_path / "config"),
        "XDG_STATE_HOME": str(tmp_path / "state"),
        "GIT_CONFIG_NOSYSTEM": "1",
    }

    def run(command, config=()):
        return subprocess.run(
            [sys.executable, "-c",
             "from howlrelay.cli.main import main; raise SystemExit(main())",
             command, "--repo", str(repo), "--json", *config],
            cwd=tmp_path, env=env, stdin=subprocess.DEVNULL,
            capture_output=True, timeout=20, check=False,
        )

    config = ["--canonical-roadmap", str(fixture), str(workspace), pin, "relay"]
    for command in ("status", "handoff", "brief"):
        result = run(command, config)
        assert result.returncode == 0, result.stderr
        document = json.loads(result.stdout)
        state = document["work_state"] if command == "handoff" else document
        evidence = state["evidence"]
        assert any(item["ref"] == f"howlproject:relay@{pin}" for item in evidence)
        assert not any(item["ref"] == "ROADMAP.md" for item in evidence)
        for invalid, message in (
            ([], b"requires --canonical-roadmap"),
            ([*config[:-1], "other"], b"project ID does not match"),
            ([*config[:-2], "b" * 40, "relay"], b"published pin"),
        ):
            rejected = run(command, invalid)
            assert rejected.returncode == 1
            assert not rejected.stdout
            assert message in rejected.stderr
