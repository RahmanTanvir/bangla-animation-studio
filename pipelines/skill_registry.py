#!/usr/bin/env python3
"""Validate all modular studio skills and generate skills/INDEX.md."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"

REQUIRED_SECTIONS = [
    "## Instructions",
    "## Examples",
    "## Best Practices",
    "## Common Mistakes",
    "## Quality Benchmarks",
    "## Test Cases",
    "## Fallback Strategies",
]


def validate_all_skills(skills_dir: Path = SKILLS_DIR) -> tuple[list[dict], list[str]]:
    errors: list[str] = []
    registry: list[dict] = []

    for skill_md in sorted(skills_dir.glob("*/SKILL.md")):
        text = skill_md.read_text(encoding="utf-8")
        fm = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
        if not fm:
            errors.append(f"{skill_md.parent.name}: missing YAML frontmatter")
            continue
        name_m = re.search(r"^name:\s*(.+)$", fm.group(1), re.MULTILINE)
        desc_m = re.search(r"^description:\s*(.+)$", fm.group(1), re.MULTILINE)
        if not name_m or not desc_m:
            errors.append(f"{skill_md.parent.name}: missing name or description in frontmatter")
            continue
        for sec in REQUIRED_SECTIONS:
            if sec not in text:
                errors.append(f"{skill_md.parent.name}: missing section '{sec}'")
        registry.append({
            "slug": skill_md.parent.name,
            "name": name_m.group(1).strip(),
            "description": desc_m.group(1).strip(),
            "path": str(skill_md.relative_to(ROOT)),
        })

    return registry, errors


def write_index(registry: list[dict], index_path: Path = SKILLS_DIR / "INDEX.md") -> None:
    lines = [
        "# Studio Modular Skills Library Index",
        "",
        f"Total verified skills: **{len(registry)}**",
        "",
        "| # | Skill | Purpose | File |",
        "|---|---|---|---|",
    ]
    for idx, item in enumerate(registry, 1):
        lines.append(f"| {idx} | `{item['name']}` | {item['description']} | `{item['path']}` |")
    index_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    reg, errs = validate_all_skills()
    if errs:
        raise SystemExit("Skill validation errors:\n" + "\n".join(errs))
    write_index(reg)
    print(f"Validated {len(reg)} skills and updated skills/INDEX.md")
