# Lecturer character assets

Gesture poses of Thein's realistic lecturer (spiky black hair, navy suit,
white open-collar shirt, pocket square, watch), 960x640 on gray studio
background: welcome, explaining, tablet, pointing, pointing_left (toward
the board), warning, counting, summary, closing.

Original reference-sheet poses kept as fallbacks if a gesture pose is
missing: front, natural, speaking, thinking, confident (arms crossed),
confident_fist, plus style_reference (approved test lecture scene) and
channel_intro (Tenet Trading Academy with Kian intro card, 2048x1152).

Each .jpg has a .jpg.b64 text twin with identical content, so the assets can
travel through text-only sync/push tools. vs_app/lecturer.py reads the .jpg
when present and decodes the .b64 otherwise, so a fresh clone works from
the .b64 files alone. If you replace a pose, update both files.

Cinematic Studio scenes (default style): cinematic_opening, cinematic_concept,
cinematic_chart, cinematic_warning, cinematic_rule, cinematic_concept_tablet,
cinematic_summary, cinematic_closing (1920x1280) — Kian integrated in a dark
studio beside a blank glass board; teaching text is overlaid on the board.
