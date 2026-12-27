#!/usr/bin/env python3
"""Build test_dataset/cases.jsonl (up to 30 cases) from YOUR real photographed packs.

Put in test_dataset/base/:
  <pack>_front.jpg, <pack>_back.jpg   (clean, well-lit photos of real Indian packs)
  base_labels.json                    (ground truth you typed in by hand)
  docs/<name>.jpg + docs_labels.json  (optional compliance-document pages + Q&A)

base_labels.json format:
{ "<pack>": {
    "truth":   {"product_name": "...", "mrp": "120.00", "net_quantity": "500 g",
                "manufacturing_date": "01/10/2026", "expiry_date": "01/04/2027",
                "batch_number": "B2310X", "barcode": "8901234567890",
                "manufacturer": "...", "manufacturer_address": "..."},
    "side":    {"mrp": "back", "product_name": "front", ...},
    "regions": {"mrp": [x0, y0, x1, y1], ...}   # normalised 0-1 box on its side
} }
docs_labels.json: [{"image": "docs/a.jpg", "question": "...", "expected_answer": "..." or null}]

Corruptions are deterministic (seeded), so the dataset is reproducible.
"""
import json, os, random, sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(ROOT, "test_dataset", "base")
OUT = os.path.join(ROOT, "test_dataset")
SEED, LIMIT = 7, 30
OCCLUDE_ORDER = ["mrp", "manufacturing_date", "expiry_date", "net_quantity", "batch_number"]


def box_px(img, box):
    w, h = img.size
    return [int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)]


def glare(img, box, rng):
    x0, y0, x1, y1 = box_px(img, box) if box else (0, 0, *img.size)
    layer = Image.new("L", img.size, 0)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    rx, ry = max((x1 - x0) // 2 + 40, 60), max((y1 - y0) // 2 + 30, 40)
    ImageDraw.Draw(layer).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=235)
    layer = layer.filter(ImageFilter.GaussianBlur(25))
    return Image.composite(Image.new("RGB", img.size, (255, 255, 255)), img, layer)


def blur(img, box, rng):
    return img.filter(ImageFilter.GaussianBlur(7))


def low_light(img, box, rng):
    img = ImageEnhance.Brightness(img).enhance(0.22)
    px = img.load()
    for _ in range(img.size[0] * img.size[1] // 40):
        x, y = rng.randrange(img.size[0]), rng.randrange(img.size[1])
        r, g, b = px[x, y]; n = rng.randint(-12, 12)
        px[x, y] = (max(0, r + n), max(0, g + n), max(0, b + n))
    return img


def occlude(img, box, rng):
    img = img.copy()
    ImageDraw.Draw(img).rectangle(box_px(img, box), fill=(120, 120, 120))
    return img


def main():
    rng = random.Random(SEED)
    labels_path = os.path.join(BASE, "base_labels.json")
    if not os.path.exists(labels_path):
        sys.exit(f"Missing {labels_path}. See the docstring at the top of this file.")
    labels = json.load(open(labels_path))
    os.makedirs(os.path.join(OUT, "images"), exist_ok=True)
    cases = []

    def add(cid, ctype, cat, images, truth):
        cases.append({"case_id": cid, "type": ctype, "category": cat,
                      "images": images, "truth": truth})

    def save(img, name):
        rel = f"images/{name}.jpg"
        img.save(os.path.join(OUT, rel), quality=92)
        return rel

    def side_img(pack, side):
        return Image.open(os.path.join(BASE, f"{pack}_{side}.jpg")).convert("RGB")

    def truth_for(pack, side):
        lab = labels[pack]
        return {f: v for f, v in lab["truth"].items() if lab["side"].get(f, "back") == side}

    plan = []
    for pack in sorted(labels):
        for cat in ("clean", "multi_side", "glare", "blur", "low_light", "missing_field"):
            plan.append((pack, cat))
    rng.shuffle(plan)

    docs = []
    dl = os.path.join(BASE, "docs_labels.json")
    if os.path.exists(dl):
        docs = json.load(open(dl))
    n_docs = min(len(docs), 6)
    budget = LIMIT - n_docs

    for pack, cat in plan:
        if len(cases) >= budget:
            break
        lab = labels[pack]
        back = side_img(pack, "back")
        t = truth_for(pack, "back")
        cid = f"{pack}_{cat}"
        if cat == "clean":
            add(cid, "single", cat, [save(back, cid)], t)
        elif cat == "multi_side":
            front = side_img(pack, "front")
            add(cid, "multi", cat, [save(front, cid + "_f"), save(back, cid + "_b")],
                dict(lab["truth"]))
        elif cat in ("glare", "blur", "low_light"):
            fn = {"glare": glare, "blur": blur, "low_light": low_light}[cat]
            focus = next((lab["regions"][f] for f in OCCLUDE_ORDER if f in lab.get("regions", {})), None)
            # a degraded photo may still be partly readable: truth stays the real value,
            # so any wrong accepted value counts as a silent error.
            add(cid, "single", cat, [save(fn(back, focus, rng), cid)], t)
        elif cat == "missing_field":
            f = next((x for x in OCCLUDE_ORDER if x in lab.get("regions", {})
                      and lab["side"].get(x, "back") == "back"), None)
            if f is None:
                continue
            tt = dict(t); tt[f] = None
            add(cid, "single", cat, [save(occlude(back, lab["regions"][f], rng), cid)], tt)

    for i, d in enumerate(docs[:n_docs]):
        img = Image.open(os.path.join(BASE, d["image"])).convert("RGB")
        cid = f"doc_{i+1:02d}"
        c = {"case_id": cid, "type": "doc_qa",
             "category": "doc_unanswerable" if d["expected_answer"] is None else "doc_answerable",
             "images": [save(img, cid)], "truth": {}, "question": d["question"],
             "expected_answer": d["expected_answer"]}
        cases.append(c)

    with open(os.path.join(OUT, "cases.jsonl"), "w") as f:
        for c in cases:
            f.write(json.dumps(c) + "\n")
    print(f"wrote {len(cases)} cases to test_dataset/cases.jsonl")
    if len(cases) < LIMIT:
        print(f"NOTE: only {len(cases)} cases. Add more packs (each gives up to 6) to reach {LIMIT}.")


if __name__ == "__main__":
    main()
