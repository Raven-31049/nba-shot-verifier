# balance_classes.py (NBA Shot Verifier)
# player has ~5100 crops and ball only ~320, so a model could score well just by
# always guessing "player". This keeps a random 300 per class and deletes the rest.
# The random pick keeps the mix of clips, so group_by: prefix still works.

import random
from pathlib import Path

KEEP = 300
random.seed(42)   # same seed as stage 1, so the result is repeatable

for folder in Path("images_for_training").iterdir():
    if not folder.is_dir():
        continue
    files = sorted(folder.glob("*.jpg"))
    if len(files) > KEEP:
        for f in random.sample(files, len(files) - KEEP):
            f.unlink()
    print(folder.name, len(list(folder.glob("*.jpg"))))