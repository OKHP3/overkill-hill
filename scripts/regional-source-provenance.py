"""Resolve the reviewed regional source baseline without rewriting its history."""
from __future__ import annotations

import json
import re
from pathlib import Path


BASE_RECORD = "i18n/pilot/source-hashes-murderbird-stills-2026-09-06.json"
HOMEPAGE_UPDATE = "i18n/pilot/regional-homepage-modal-removal.json"
NAVIGATION_UPDATE = "i18n/pilot/regional-header-navigation.json"
FOOTER_UPDATE = "i18n/pilot/regional-footer-reflow.json"
PROJECT_STATUS_UPDATE = "i18n/pilot/regional-project-status-2026-12-24.json"


def load_release_shell(root: Path) -> dict:
    base = json.loads((root / BASE_RECORD).read_text(encoding="utf-8"))
    shell = base["current_release_shell"].copy()
    routes = shell["normalized_routes"].copy()
    update = json.loads((root / HOMEPAGE_UPDATE).read_text(encoding="utf-8"))
    if (update.get("base_record") != BASE_RECORD
            or update.get("route") != "/"
            or update.get("previous_normalized_sha256") != routes.get("/")
            or not re.fullmatch(r"[0-9a-f]{64}", update.get("normalized_sha256", ""))):
        raise ValueError("invalid regional homepage source provenance")
    routes["/"] = update["normalized_sha256"]
    previous = HOMEPAGE_UPDATE
    for name, path in (("navigation", NAVIGATION_UPDATE), ("footer", FOOTER_UPDATE),
                       ("project status", PROJECT_STATUS_UPDATE)):
        record = json.loads((root / path).read_text(encoding="utf-8"))
        revised = record.get("normalized_routes")
        if (record.get("previous_record") != previous
                or record.get("previous_normalized_routes") != routes
                or not isinstance(revised, dict)
                or revised.keys() != routes.keys()
                or not all(isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest)
                           for digest in revised.values())):
            raise ValueError(f"invalid regional {name} source provenance")
        routes, previous = revised, path
    shell["normalized_routes"] = routes
    return shell
