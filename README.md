# professional_consistent_animation

## Overview
`professional_consistent_animation` is an original, deterministic tool and skill for creating consistent 2D characters, biome tile maps, and a playable multi-level browser game from one request. It generates character-lock sheets with multiple views, expressions, idle and walk animation frames, plus enemies, collectibles, a key and gate, sound, saved progress, touch controls, and English/Hebrew interface support in the generated game.

It uses only the Python standard library, no network, and no external assets. The same request and seed produce the same output, which makes results reproducible and testable.

## Features
- 1-8 deterministic characters with lock sheets: front, three-quarter, profile, and back views.
- Five expressions per character and idle/walk animation frames.
- Machine-readable `lock.json` character-lock data for consistency checks.
- Larger tile maps across multiple biomes.
- A 1-5 level browser game with patrolling enemies, collectibles, key/gate progression, lives and score, pause/restart, WebAudio sound with mute, localStorage progress, and mobile touch controls.
- Quality-control output (`qc.json`) and an included `magic_forest` example.
- File naming follows the skill name so packages are self-describing.

## Workflow and Gates
1. **Request and scope.** Confirm characters, levels, style constraints, output directory, and acceptance criteria.
2. **Character lock first.** Generate and inspect lock sheets before building maps or gameplay around a character.
3. **Deterministic generation.** Use fixed seeds and standard-library-only generation; no network calls and no copied assets.
4. **QC before delivery.** Run unit tests and example QC; check sheets, animation frames, map reachability, game syntax, and output completeness.
5. **Honest limits.** Report procedural-art and gameplay limits plainly instead of claiming painted quality or advanced AI behavior.
6. **Acceptance.** Deliver `game.html`, character sheets, and `qc.json`; final acceptance is opening and playing the game on the target browser/device.

## Installation and Use
Requires Python 3. No third-party packages are needed.

```bash
python3 professional_consistent_animation.py "<request>" --out <output-directory> --characters 3 --levels 3
python3 -m unittest discover -s tests -v
```

Open the generated `game.html` in a browser to play. The included example is under `examples/magic_forest/game.html`.

## Repository Structure
- `SKILL.md` - skill instructions for agent use.
- `professional_consistent_animation.py` - the generator.
- `professional_consistent_animation.md` - tool documentation.
- `professional_consistent_animation-tools.md` - external-tool and environment notes.
- `tests/test_professional_consistent_animation.py` - unit tests.
- `examples/magic_forest/` - generated example characters, enemies, maps, game, spec, and QC data.
- `LICENSE` and `NOTICE.md` - rights and authorship.

## Verification
Local verification reported 17 unit tests passing, example QC 103/103, and JavaScript syntax checked. Output is deterministic and self-contained; generated example assets are included so reviewers can inspect character consistency without running the generator first.

## Limitations
- Procedural vector graphics, not rich AI painting.
- Enemies patrol in straight lines; there is no advanced pathfinding or behavior AI.
- Sound is simple WebAudio beeps, not composed music.
- `localStorage` progress may be blocked for local files in some browsers.
- Not manually tested in every browser or device; target-device acceptance is still required.

## Authorship and Rights
Copyright (c) 2026 Yo and Judy Garland. All rights reserved. See `LICENSE` and `NOTICE.md`. This is an original implementation; no code, text, or assets were copied from other projects. Publication does not grant an open-source license.
