#!/usr/bin/env python3
"""Automated narrative retention & story-structure QA linter (enforces hooks, runtime, transitions, and twists)."""
from dataclasses import dataclass
import re

BANNED_SMALL_TALK_PATTERNS = [
    r"কেমন আছ",
    r"চা[- ]?টা খা",
    r"বৃষ্টিতে ভিজা আসলি",
    r"স্বাগতম আমাদের চ্যানেলে",
    r"আজকে আমরা জানব",
]


@dataclass
class StoryQAResult:
    passed: bool
    word_count: int
    estimated_duration_sec: float
    checks: dict[str, bool]
    errors: list[str]


def lint_story_script(
    script: dict,
    min_duration_sec: int = 480,
    require_cliffhanger: bool = True,
    words_per_min: float = 125.0,
) -> StoryQAResult:
    errors: list[str] = []
    checks: dict[str, bool] = {}

    hook = (script.get("cold_hook_bn") or "").strip()
    hook_ok = len(hook.split()) >= 8 and not any(re.search(p, hook) for p in BANNED_SMALL_TALK_PATTERNS)
    checks["strong_cold_hook"] = hook_ok
    if not hook_ok:
        errors.append("Cold hook is missing, too short (<8 words), or uses banned generic small talk.")

    scenes = script.get("scenes", [])
    scenes_ok = len(scenes) >= 6
    checks["sufficient_scene_count"] = scenes_ok
    if not scenes_ok:
        errors.append(f"Expected >=6 connected scenes for a full episode, found {len(scenes)}.")

    # Every non-final scene must carry an explicit transition hook into the next scene
    missing_transitions = [
        s.get("scene_id", f"idx_{i}")
        for i, s in enumerate(scenes[:-1])
        if len((s.get("transition_hook_bn") or "").strip().split()) < 5
    ]
    transitions_ok = len(missing_transitions) == 0 and len(scenes) > 1
    checks["connected_transition_hooks"] = transitions_ok
    if not transitions_ok:
        errors.append(f"Scenes missing strong transition_hook_bn: {missing_transitions}")

    # Ending unexpected twist & subscribe tease for serialized episodes
    twist = (script.get("ending_twist_bn") or "").strip()
    tease = (script.get("next_episode_tease_bn") or "").strip()
    if require_cliffhanger:
        twist_ok = len(twist.split()) >= 10 and len(tease.split()) >= 6
        checks["unexpected_ending_twist"] = twist_ok
        if not twist_ok:
            errors.append("Serialized episode must include a substantive ending_twist_bn (>=10 words) and next_episode_tease_bn (>=6 words).")
    else:
        checks["unexpected_ending_twist"] = True

    # Total word count & estimated runtime check (including ~15% dramatic pause buffer)
    all_text_parts = [hook, twist, tease]
    for s in scenes:
        all_text_parts.append(s.get("transition_hook_bn", ""))
        for line in s.get("dialogue", []):
            all_text_parts.append(line.get("text_bn", ""))
    total_words = sum(len(part.split()) for part in all_text_parts if part)
    est_sec = round((total_words / words_per_min) * 60.0 * 1.15, 1)
    length_ok = est_sec >= min_duration_sec
    checks["target_episode_length"] = length_ok
    if not length_ok:
        errors.append(
            f"Estimated episode length {est_sec}s ({total_words} words) is below minimum {min_duration_sec}s."
        )

    return StoryQAResult(
        passed=all(checks.values()),
        word_count=total_words,
        estimated_duration_sec=est_sec,
        checks=checks,
        errors=errors,
    )
