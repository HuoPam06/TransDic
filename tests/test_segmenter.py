import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from transdic.segmenter import split_segments, join_segments

CASES = [
    'Dr. Smith left. He returned at 5 p.m. tomorrow.',
    'One sentence.Another follows here.This is third.',
    'See Fig. 3 for details. The result is 3.14 exactly.',
    'First item.\n2. Second item\n3. Third item',
    'He said \u201cStop.\u201d Then he left.',
    'Cost is $5.50 per unit. Total: 100 units.',
    'Khong co dau cham nao ca',
    'Cau mot. cau hai viet thuong.',
    'Hello.World',
    'A very long line without punctuation at all',
    '',
    '\n\n',
]

fail = 0
for case in CASES:
    segs = split_segments(case)
    ok = join_segments(segs) == case
    if not ok:
        fail += 1
    texts = [s for k, s in segs if k == "text"]
    print(("OK  " if ok else "FAIL"), repr(case))
    print("      ->", texts)

print("\nfailures:", fail)
sys.exit(1 if fail else 0)
