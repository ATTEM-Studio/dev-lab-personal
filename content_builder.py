"""Merge reviewed, course-specific teaching copy into the six 24-week paths.

Source rows use four pipe-separated fields per week:
background | hands-on sequence (arrows) | common failure | acceptance criterion.
Run after editing a content_source/*.txt file: python content_builder.py
"""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent
TRACKS = {'cafe': 'weeks.json', 'web': 'web.json', 'auto': 'auto.json',
          'ops': 'ops.json', 'professional': 'professional.json', 'ai': 'ai.json'}

for track, filename in TRACKS.items():
    raw = (ROOT / 'content_source' / f'{track}.txt').read_text(encoding='utf-8').strip().splitlines()
    if len(raw) != 24:
        raise ValueError(f'{track}: expected 24 weeks, got {len(raw)}')
    path = ROOT / filename
    material = json.loads(path.read_text(encoding='utf-8'))
    weeks = material if isinstance(material, list) else material['weeks']
    if len(weeks) != len(raw):
        raise ValueError(f'{track}: source and course week counts differ')
    for n, (week, line) in enumerate(zip(weeks, raw), 1):
        parts = [x.strip() for x in line.split('|')]
        if len(parts) != 4 or len(parts[0]) < 60 or len(parts[1]) < 40 or min(map(len, parts[2:])) < 18:
            raise ValueError(f'{track} week {n}: expected four substantial fields')
        background, sequence, pitfall, mastery = parts
        actions = [x.strip() for x in sequence.split('→')]
        if len(actions) < 3:
            raise ValueError(f'{track} week {n}: expected three concrete actions')
        lesson = week['lesson']
        lesson.update(
            body=background,
            walkthrough=actions,
            pitfall=pitfall,
            mastery=mastery,
            deliverable=week['outcome'],
        )
    path.write_text(json.dumps(material, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('Updated 144 unique 24-week teaching chapters across six tracks.')
