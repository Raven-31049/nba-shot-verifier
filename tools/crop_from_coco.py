# crop_from_coco.py (NBA Shot Verifier)
# My Roboflow dataset has full game frames with boxes drawn on them (player,
# referee, basketball, hoop, made basket). The template wants small cropped images,
# one folder per class, in images_for_training/. This script cuts the boxes out.
#
# Run: python tools/crop_from_coco.py "<unzipped Roboflow folder>"

import json, re, sys
from pathlib import Path
import cv2

src = Path(sys.argv[1])
out = Path("images_for_training")
counter = {}   # crops written so far per (class, video), used for numbering

# Roboflow already split the data into train/valid/test, but I read all three
# because stage 1 makes its own split (and keeps clips together, see below).
for split in ["train", "valid", "test"]:
    f = src / split / "_annotations.coco.json"
    if not f.exists():
        continue
    data = json.loads(f.read_text())

    # Class names become folder names, so "Made Basket" turns into "made_basket"
    cats = {c["id"]: re.sub(r"\W+", "_", c["name"].lower()).strip("_") for c in data["categories"]}
    imgs = {i["id"]: i for i in data["images"]}

    for a in data["annotations"]:
        info = imgs[a["image_id"]]
        img = cv2.imread(str(src / split / info["file_name"]))
        if img is None:
            continue

        # COCO stores a box as x, y, width, height
        x, y, w, h = (int(v) for v in a["bbox"])
        crop = img[max(y, 0):y + h, max(x, 0):x + w]
        if crop.shape[0] < 8 or crop.shape[1] < 8:
            continue   # the ball is tiny in some frames; under 8 px is just noise

        # Roboflow names each file after the clip it came from, plus a frame number
        # and a hash. I cut that down to the clip name so every crop from the same
        # game clip shares a prefix. That matters because group_by: prefix in
        # stage 1 keeps one clip entirely in train or entirely in test, so the
        # test accuracy isn't inflated by near-identical neighbouring frames.
        stem = info["file_name"].split("_jpg.rf.")[0]
        video = re.sub(r"[-_ ]?\d+$", "", stem)
        video = re.sub(r"[^A-Za-z0-9]+", "-", video).strip("-")

        label = cats[a["category_id"]]
        n = counter.get((label, video), 0)
        counter[(label, video)] = n + 1

        (out / label).mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(out / label / f"{video}_{n:04d}.jpg"), crop)

# Check: every class needs 30+ crops and 2+ clips or the stage 1 gates fail
for (label, video), n in sorted(counter.items()):
    print(label, video, n)