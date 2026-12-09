"""Resolve the reviewed regional source baseline without rewriting its history."""
from __future__ import annotations

import json
import re
from pathlib import Path


BASE_RECORD = "i18n/pilot/source-hashes-murderbird-stills-2026-09-06.json"
HOMEPAGE_UPDATE = "i18n/pilot/regional-homepage-modal-removal.json"
NAVIGATION_UPDATE = "i18n/pilot/regional-header-navigation.json"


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
    navigation = json.loads((root / NAVIGATION_UPDATE).read_text(encoding="utf-8"))
    revised_routes = navigation.get("normalized_routes")
    if (navigation.get("previous_record") != HOMEPAGE_UPDATE
            or navigation.get("previous_normalized_routes") != routes
            or not isinstance(revised_routes, dict)
            or revised_routes.keys() != routes.keys()
            or not all(isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest)
                       for digest in revised_routes.values())):
        raise ValueError("invalid regional navigation source provenance")
    shell["normalized_routes"] = revised_routes
    return shell
