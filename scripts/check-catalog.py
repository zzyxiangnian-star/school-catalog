#!/usr/bin/env python3
"""Consistency and hygiene checks for the school-catalog repository."""

from __future__ import annotations

import hashlib
import json
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REMOVED_PLUGINS = (
    "everything",
    "sequential-thinking",
    "time",
    "memory",
    "playwright-execute",
    "mcp-chrome",
)

EXPECTED_FOR_YOU_12 = [
    "pdf",
    "pptx",
    "xlsx",
    "data",
    "doc-coauthoring",
    "skill-creator",
    "evidence-brief",
    "meeting-actions",
    "voice-edit",
    "support-reply",
    "project-plan",
    "competitor-comparison",
]

EXPECTED_FEATURED_AGENTS = {
    "research-analyst",
    "project-partner",
    "copy-editor",
    "customer-support-partner",
    "office-doc-assistant",
    "cn-social-writer",
    "contract-reviewer",
    "skill-reviewer",
}

EXPECTED_FEATURED_PLUGINS = {
    "tencent-docs",
    "tencent-meeting",
    "dida365",
    "qcc",
    "yuque-mcp",
    "mail-qq",
    "next-ai-draw-io",
    "dbhub",
    "repomix",
    "mcp-for-blender",
}

FORBIDDEN_LOCAL_PATHS = (
    "f:" + "/",
    "f:" + "\\",
    "c:" + "\\users",
    "c:" + "/users",
)


def main() -> int:
    catalog_doc = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
    agents_doc = json.loads((ROOT / "agents.json").read_text(encoding="utf-8"))
    plugins_doc = json.loads((ROOT / "plugins.json").read_text(encoding="utf-8"))

    for label, doc in (("catalog.json", catalog_doc), ("agents.json", agents_doc), ("plugins.json", plugins_doc)):
        assert doc.get("schemaVersion") == 1, f"{label}: unexpected schemaVersion {doc.get('schemaVersion')}"
        assert doc.get("catalogVersion") == "v1", f"{label}: unexpected catalogVersion {doc.get('catalogVersion')}"

    skills = catalog_doc["skills"]
    agents = agents_doc["agents"]
    plugins = plugins_doc["plugins"]

    # Uniqueness
    assert len({s["slug"] for s in skills}) == len(skills), "Duplicate skill slugs"
    assert len({s["id"] for s in skills}) == len(skills), "Duplicate skill ids"
    assert len({s["versionId"] for s in skills}) == len(skills), "Duplicate skill versionIds"
    assert len({a["slug"] for a in agents}) == len(agents), "Duplicate agent slugs"
    assert len({a["id"] for a in agents}) == len(agents), "Duplicate agent ids"
    assert len({p["slug"] for p in plugins}) == len(plugins), "Duplicate plugin slugs"

    # Bundles, icons, and SHA-256
    skill_by_slug = {s["slug"]: s for s in skills}
    for s in skills:
        bundle_path = ROOT / s["bundle"]
        icon_path = ROOT / s["icon"]
        assert bundle_path.exists(), f"Missing bundle: {s['bundle']}"
        assert icon_path.exists(), f"Missing icon: {s['icon']}"
        actual_sha = hashlib.sha256(bundle_path.read_bytes()).hexdigest().lower()
        assert actual_sha == s["bundleSha256"].lower(), f"SHA mismatch for {s['slug']}: {actual_sha}"
        with zipfile.ZipFile(bundle_path) as zf:
            names = sorted(zf.namelist())
            assert names == sorted(s["files"]), f"File list mismatch for {s['slug']}"
        ET.fromstring(icon_path.read_text(encoding="utf-8"))

    # Agent -> Skill references & routine states
    for a in agents:
        for ref in a["skills"]:
            assert ref["slug"] in skill_by_slug, f"Agent {a['slug']} references unknown skill {ref['slug']}"
            target = skill_by_slug[ref["slug"]]
            assert ref["skillId"] == target["id"], f"skillId mismatch on {a['slug']} -> {ref['slug']}"
            assert ref["versionId"] == target["versionId"], f"versionId mismatch on {a['slug']} -> {ref['slug']}"
            assert ref["name"] == target["name"], f"skill name mismatch on {a['slug']} -> {ref['slug']}"
            assert ref["version"] == target["version"], f"skill version mismatch on {a['slug']} -> {ref['slug']}"
        if a["slug"] in ("qa-tester", "pr-shepherd"):
            assert int(a["version"]) >= 5, f"Expected bumped version >= 5 for {a['slug']}"
            assert f"-v{a['version']}-" in a["versionId"], f"Expected versionId updated for {a['slug']}"
            assert all(r.get("active") is False for r in a.get("routines", [])), (
                f"Expected routines disabled on {a['slug']}"
            )

    # Sections, featured invariants, and deduplicated repo-level stars
    hero = [s["slug"] for s in skills if s.get("section") == "hero"]
    for_you = [s["slug"] for s in skills if s.get("section") == "for-you"]
    featured_skills = [s["slug"] for s in skills if s.get("featured") is True]
    assert hero == ["docx"], f"Expected hero == ['docx'], got {hero}"
    assert for_you == EXPECTED_FOR_YOU_12, f"for-you mismatch: {for_you}"
    assert featured_skills == hero + for_you, f"featured skills mismatch: {featured_skills}"

    star_counts = Counter(s["stars"] for s in skills if "stars" in s and s["stars"] is not None)
    dup_stars = {k: v for k, v in star_counts.items() if v > 1}
    assert not dup_stars, f"Duplicate repo-level stars remain in catalog.json: {dup_stars}"

    featured_agents = {a["slug"] for a in agents if a.get("featured") is True}
    assert featured_agents == EXPECTED_FEATURED_AGENTS, f"featured agents mismatch: {featured_agents}"

    featured_plugins = {p["slug"] for p in plugins if p.get("featured") is True}
    assert featured_plugins == EXPECTED_FEATURED_PLUGINS, f"featured plugins mismatch: {featured_plugins}"

    # Removed plugins absent
    plugin_slugs = {p["slug"] for p in plugins}
    still_present = [slug for slug in REMOVED_PLUGINS if slug in plugin_slugs]
    assert not still_present, f"Removed plugins still present: {still_present}"

    # Repo-wide local path scan
    hits: list[str] = []
    skip_exts = {".zip", ".png", ".jpg", ".jpeg", ".webp", ".ico", ".pdf"}
    for path in sorted(ROOT.rglob("*")):
        if ".git" in path.parts or path.is_dir() or path.suffix.lower() in skip_exts:
            continue
        try:
            content = path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for lineno, line in enumerate(content.splitlines(), 1):
            low = line.lower()
            if any(pat in low for pat in FORBIDDEN_LOCAL_PATHS):
                hits.append(f"{path.relative_to(ROOT)}:{lineno}: {line.strip()[:120]}")
    assert not hits, "Local machine paths found:\n" + "\n".join(hits)

    print("check-catalog.py: ALL CHECKS PASSED")
    print(f"  catalog.json: {len(skills)} skills | hero={hero} | for-you={len(for_you)} | featured={len(featured_skills)} | with-stars={len(star_counts)}")
    print(f"  agents.json:  {len(agents)} agents | featured={sorted(featured_agents)}")
    print(f"  plugins.json: {len(plugins)} plugins | featured={sorted(featured_plugins)} | removed=6 verified absent")
    print("  bundles/icons: 100% SHA-256 & zip files verified")
    print("  local paths:   0 hits")
    return 0


if __name__ == "__main__":
    sys.exit(main())
