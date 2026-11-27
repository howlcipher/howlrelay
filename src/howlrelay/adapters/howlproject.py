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
    command = [
        sys.executable, "-I", str(Path(cli).resolve()), "export",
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
        history = document["historical_roadmap"]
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
        milestones = []
        for row in preview["milestones"]:
            if not PROJECT_ID.fullmatch(row["id"]) or row["source_status"] not in (
                None, "CURRENT", "COMPLETED"
            ):
                raise ValueError
            milestones.append({"id": row["id"], "source_status": row["source_status"]})
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        raise ValueError("HowlProject export has missing or incompatible roadmap evidence") from exc
    return Evidence(
        type=EvidenceType.CONTINUITY_DOC,
        ref=f"howlproject:{project}@{revision}",
        source="howlproject",
        description=f"Canonical roadmap for {project} ({source['line_count']} lines).",
        fingerprint=digest,
        metadata={
            "filename": "ROADMAP.md",
            "source_revision": source["revision"],
            "workspace_revision": revision,
            "line_count": source["line_count"],
            "sha256": digest,
            "milestones": milestones,
        },
    )
