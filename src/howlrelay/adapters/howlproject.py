"""Read roadmap evidence from the operator-selected HowlProject CLI."""

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

from howlrelay.model import Evidence, EvidenceType

OBJECT_ID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
PROJECT_ID = re.compile(r"[a-z][a-z0-9_]{0,63}")


def load_roadmap(cli: str, workspace: str, revision: str, project: str) -> Evidence:
    if not OBJECT_ID.fullmatch(revision) or not PROJECT_ID.fullmatch(project):
        raise ValueError("Canonical roadmap requires a full commit ID and stable project ID")
    script = Path(cli).resolve()
    if not script.is_file():
        raise ValueError("HowlProject CLI script is unavailable; check --canonical-roadmap")
    command = [
        sys.executable, "-I", str(script), "export",
        "--workspace", str(Path(workspace).resolve()), "--revision", revision,
        "--project", project, "--include-history",
    ]
    try:
        result = subprocess.run(
            command, capture_output=True, check=False, timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError(
            "HowlProject export unavailable; check the configured CLI and workspace"
        ) from exc
    if result.returncode:
        raise ValueError(
            "HowlProject export failed; check the current published pin and project ID"
        )
    try:
        document = json.loads(result.stdout)
        if (
            document["schema"] != "howlproject.project_export/v1"
            or document["published"] is not True
            or document["revision"] != revision
            or document["project"]["id"] != project
            or document["project"]["schema"] not in (
                "howlproject.project/v1", "howlproject.project/v2"
            )
        ):
            raise ValueError
        plan = document["plan"]
        order = plan["milestones"]
        if (
            plan["id"] != project
            or plan["schema"] not in ("howlproject.plan/v1", "howlproject.plan/v2")
            or type(plan.get("revision")) is not int or plan["revision"] < 1
            or not isinstance(order, list)
            or not all(isinstance(item, str) and PROJECT_ID.fullmatch(item) for item in order)
            or len(set(order)) != len(order)
        ):
            raise ValueError
        provenance, historical_status = historical_context(document["historical_roadmap"], project)
        milestones = [
            {"id": item, "source_status": historical_status.get(item)}
            for item in order
        ]
        digest = hashlib.sha256(
            json.dumps(plan, sort_keys=True, ensure_ascii=True).encode("ascii")
        ).hexdigest()
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        raise ValueError("HowlProject export has missing or incompatible roadmap evidence") from exc
    return Evidence(
        type=EvidenceType.CONTINUITY_DOC,
        ref=f"howlproject:{project}@{revision}",
        source="howlproject",
        description=f"Canonical roadmap for {project} ({len(milestones)} milestones).",
        fingerprint=digest,
        metadata={
            "filename": "ROADMAP.md",
            "workspace_revision": revision,
            "plan_revision": plan["revision"],
            "sha256": digest,
            "milestones": milestones,
            **provenance,
        },
    )


def historical_context(history, project):
    if history is None:
        return {}, {}
    if history["schema"] != "howlproject.migration/v1" or history["id"] != project:
        raise ValueError
    preview = history["preview"]
    source = preview["source"]
    roadmap = history["roadmap"].encode("utf-8")
    digest = hashlib.sha256(roadmap).hexdigest()
    if (
        preview["schema"] != "howlproject.migration_preview/v1"
        or preview["project"] != project
        or source["path"] != "ROADMAP.md"
        or source["sha256"] != digest
        or not OBJECT_ID.fullmatch(source["revision"])
        or type(source["line_count"]) is not int
        or source["line_count"] != len(roadmap.splitlines())
    ):
        raise ValueError
    statuses = {}
    for row in preview["milestones"]:
        if not PROJECT_ID.fullmatch(row["id"]) or row["source_status"] not in (
            None, "CURRENT", "COMPLETED"
        ):
            raise ValueError
        statuses[row["id"]] = row["source_status"]
    return {
        "source_revision": source["revision"],
        "line_count": source["line_count"],
        "source_sha256": digest,
    }, statuses
