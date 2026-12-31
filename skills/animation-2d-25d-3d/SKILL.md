---
name: animation-2d-25d-3d
description: Compose layered 2.5D animated scenes in Remotion (React/TypeScript) with optional hybrid Veo/Flow establishing clips.
---

# Animation 2D 25D 3D

## Instructions
Build deterministic frame-accurate React compositions in `renderer/src/` driven by `manifest.json`: parallax depth layers, character rig components, rain/dust particle overlays, and camera transforms at 24fps.

## Examples
- Remotion `<SceneRenderer>` animates `parallaxOffset = interpolate(frame, [0, duration], [0, -35])` while driving character head/mouth state from viseme JSON.

## Best Practices
- Use `interpolate` and `spring` cleanly; keep heavy blur/SVG filters minimal for fast CPU Chromium rendering.

## Common Mistakes
- Using CSS transitions or `setTimeout` instead of Remotion's deterministic `useCurrentFrame()`.

## Quality Benchmarks
- Zero dropped frames; smooth 24fps motion; render speed >=0.3x realtime on 4-vCPU GitHub Actions.

## Test Cases
- 1. Render 5-second test scene to MP4 via `npx remotion render` and verify frame count via `ffprobe`.

## Fallback Strategies
- For complex camera flythroughs, pre-render static parallax plates or insert a single 5s Google Flow/Veo establishing clip.
