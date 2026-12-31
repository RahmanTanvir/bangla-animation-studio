---
name: original-bangla-storytelling
description: Craft emotionally resonant, 100% original Bangladeshi family and social-realism stories with gut-punch hooks, connected transition loops, 8-12 min runtime, and subscribe-forcing cliffhanger twists.
---

# Original Bangla Storytelling

## Instructions
Follow `docs/bangla-storytelling-bible.md` (v2):
1. **0-Second Cold Hook (10-15s):** Open immediately with a shocking contradiction, raw guilt confession, or painful spoken accusation—never small talk or greetings.
2. **8-12 Min Connected Arc (1,050-1,550 words):** Structure 8-10 tightly chained scenes where every scene (1 to N-1) ends on an explicit `transition_hook_bn` (open loop, interruption, or hidden clue) pulling the viewer into the next scene.
3. **Unexpected Ending Twist & Subscribe Cliffhanger:** At the 85% mark, offer a false emotional resolution; at the 93% mark, flip the audience's core assumption with an unexpected twist and cut at peak curiosity into a `পর্ব ২` subscribe hook.

## Examples
- Cold Hook: `"আব্বা মারা যাওয়ার আগের রাতেও মুদি দোকানে তিনশো টাকা বাকি ছিল—তাহলে উনার পুরনো ট্রাংকে বারো লাখ টাকার জমির দলিল আসলো কোত্থেকে?"`
- Scene Transition Hook: `"কিন্তু খামের পিছনে যে আরেকটা নাম লেখা ছিল, সেটা দেখেই রাফির হাত কাঁপতে লাগলো।"`
- Ending Twist: `"দলিলের নিচে সাক্ষী হিসেবে যার সই ছিল, সে কোনো বাইরের লোক না—সে ছিল রাফির আপন বড় চাচা, যিনি দশ বছর আগে বলেছিলেন আব্বার নাকি কোনো জমিই ছিল না।"`

## Best Practices
- Anchor every twist in a tangible Bangladeshi detail planted earlier in the episode (Chekhov's gun: a torn ledger page, a missing red ribbon, a 500-taka envelope).
- Run `pipelines/story_qa.py:lint_story_script()` before any voice generation or rendering.

## Common Mistakes
- Opening with polite small talk (`"চা-টা খা"`, `"বৃষ্টিতে ভিজা আসলি কেন?"`).
- Producing 1-minute summaries instead of 8-12 minute immersive narratives.
- Wrapping up serialized `পর্ব ১` neatly with zero cliffhanger reason to subscribe.

## Quality Benchmarks
- `lint_story_script()` passes 100% (`min_duration_sec=480`, `require_cliffhanger=True`).
- Every non-final scene has a verified `transition_hook_bn` (>=5 words).

## Test Cases
- Run `pytest tests/test_story_qa.py` verifying weak/short/disconnected scripts fail and full connected scripts pass.

## Fallback Strategies
- If a story draft fails `story_qa.py`, automatically trigger a targeted rewrite pass injecting a sharper contradiction hook, bridging transitions, and a final-act twist before proceeding.
