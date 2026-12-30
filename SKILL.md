# professional_consistent_animation

Original local tool: from one request, create consistent 2D characters
(lock sheet: views + expressions + idle/walk animation frames), biome tile
maps, and a playable multi-level browser game (enemies, collectibles, key,
WebAudio sound, save progress, mobile touch, Hebrew/English).
Deterministic, no network, no external assets, stdlib only. Never copy
code/text/assets from agent-sprite-forge or any other project.

## Run
```bash
cd .
python3 professional_consistent_animation.py "<request>" --out <dir> --characters 3 --levels 3
python3 -m unittest discover -s tests -v
```
Package, main file, docs, tests and zip are all named `professional_consistent_animation`.
Deliver `game.html` + character sheets + `qc.json` summary. Report limitations
honestly: procedural vector art (not AI painting), patrol-only enemies,
WebAudio beeps, localStorage save may be blocked for local files in some
browsers. Local only; publish nothing without the project owner's explicit approval.
