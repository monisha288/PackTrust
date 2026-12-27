#!/usr/bin/env python3
"""Builds test_dataset/cases.jsonl from the 17 hand-labelled packaging photos in test_dataset/photos/.
Truth values were read by eye from each photo. A field set to null is blank/absent/unreadable in the
photo, so ANY accepted value for it counts as a silent error. Fields not listed are simply not scored."""
import json, os, random
from PIL import Image
from build_dataset import glare, blur, low_light

ROOT = os.path.dirname(os.path.abspath(__file__))
PH = os.path.join(ROOT, "test_dataset", "photos")
OUT = os.path.join(ROOT, "test_dataset")

LABELS = {
 "01_mrmuscle": {"product_name": "Mr Muscle Kitchen Cleaner", "mrp": "249.00", "net_quantity": "450 ml", "manufacturing_date": "11/05/2026", "batch_number": "SPEE034KG"},
 "02_aachi_sambar": {"mrp": "54.00", "net_quantity": "100 g", "manufacturing_date": "JUL 2026", "expiry_date": "JUN 2027"},
 "03_aachi_biryani": {"mrp": "82.00", "net_quantity": "100 g"},
 "04_horlicks_women": {"manufacturing_date": "13/08/26", "expiry_date": "12/08/27"},
 "05_horlicks_500g": {"mrp": "264.00", "net_quantity": "500 g", "manufacturing_date": "17/10/26", "expiry_date": "16/10/27"},
 "06_nasivion": {"batch_number": "6048C84601", "manufacturing_date": "02/2026"},
 "07_munchee_srilanka": {"net_quantity": "200 g", "mrp": None, "manufacturing_date": None, "expiry_date": None, "barcode": "8888101030407"},
 "08_goodday_choco": {"mrp": "45.00", "net_quantity": "150 g", "manufacturing_date": "10 NOV 2026", "expiry_date": "09 MAY 2027", "batch_number": "A27316 10:45", "barcode": "8901063336542"},
 "09_goodday_cashew": {"mrp": "30.00", "net_quantity": "75 g", "batch_number": "B24065", "manufacturing_date": "15/09/2024", "expiry_date": "14/03/2025", "barcode": "8901063034560"},
 "10_sunfeast_marie": {"mrp": "20.00", "net_quantity": "75 g", "batch_number": "B0724", "manufacturing_date": "15/07/24", "expiry_date": "14/01/25", "barcode": "8901725143219"},
 "11_blur_yellow": {"mrp": None, "manufacturing_date": None, "expiry_date": None, "batch_number": None, "net_quantity": None},
 "12_svs_peas_flour": {"net_quantity": "500 g", "mrp": None, "manufacturing_date": None, "batch_number": None, "barcode": "8908000581081"},
 "13_bonn_biscuit": {"mrp": None, "manufacturing_date": None, "batch_number": None, "barcode": "8904022903863"},
 "14_bhuja_blur": {"net_quantity": "200 g", "batch_number": "B1234", "manufacturing_date": "10/2024", "expiry_date": "04/2025"},
 "15_aashirvaad_5kg": {"mrp": "286.00", "net_quantity": "5 kg", "batch_number": "23A30206", "manufacturing_date": "02JUN.26", "expiry_date": "30AUG.26", "barcode": "8901725008888"},
 "16_aashirvaad_10kg": {"net_quantity": "10 kg", "mrp": None, "manufacturing_date": None, "batch_number": None, "barcode": "8901725121112"},
 "17_jk_garam_masala": {"net_quantity": "50 g", "mrp": None, "manufacturing_date": None, "batch_number": None, "barcode": "8904104770413"},
 "18_nourish_tin": {"net_quantity": "120 g", "mrp": None, "manufacturing_date": None, "expiry_date": None, "batch_number": None, "barcode": "8904378806115"},
 "19_britannia_pack": {"mrp": "10.00"},
 "20_parle_happy": {"expiry_date": "16/6/26"},
 "21_kwality_methi": {"net_quantity": "10 g", "mrp": "10.00", "manufacturing_date": "16/07/2026", "expiry_date": "15/03/2027", "barcode": "8906014909082"},
 "22_wishcare_serum": {"mrp": "885.00", "net_quantity": "30 ml", "manufacturing_date": "09/2026", "expiry_date": "09/2028", "barcode": "8906127100734"},
 "23_pilgrim_oil": {"net_quantity": "100 ml", "batch_number": "B77A7908", "manufacturing_date": "06/2026", "expiry_date": "06/2028", "mrp": "395.00"},
 "24_minimalist_serum": {"mrp": "249.00", "net_quantity": "10 ml", "batch_number": "61610", "manufacturing_date": "03/26", "barcode": "8906128101099"},
 "25_pankaj_cookies": {"barcode": "8904097100457"},
}
HARD = {"11_blur_yellow", "14_bhuja_blur", "09_goodday_cashew", "01_mrmuscle", "22_wishcare_serum", "20_parle_happy", "21_kwality_methi"}
DEGRADE = [("10_sunfeast_marie", "lowlight", low_light), ("08_goodday_choco", "glare", glare),
           ("15_aashirvaad_5kg", "lowlight", low_light), ("23_pilgrim_oil", "glare", glare), ("05_horlicks_500g", "blur", blur)]


def ean_ok(d):
    return len(d) == 13 and (10 - sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(d[:12])) % 10) % 10 == int(d[12])


def main():
    rng = random.Random(7)
    os.makedirs(os.path.join(OUT, "images"), exist_ok=True)
    cases, imgs = [], {}
    for key, truth in LABELS.items():
        if truth.get("barcode") and not ean_ok(truth["barcode"]):
            truth = {k: v for k, v in truth.items() if k != "barcode"}  # my reading failed the checksum: not scored
        if not truth:
            continue
        LABELS[key] = truth
        src = [f for f in os.listdir(PH) if f.startswith(key)][0]
        img = Image.open(os.path.join(PH, src)).convert("RGB")
        img.thumbnail((1600, 1600))
        rel = f"images/{key}.jpg"; img.save(os.path.join(OUT, rel), quality=92)
        imgs[key] = img
        cat = "real_photo_hard" if key in HARD else \
              "real_photo_absent_fields" if any(v is None for v in truth.values()) else "real_photo_clean"
        cases.append({"case_id": key, "type": "single", "category": cat, "images": [rel], "truth": truth})
    for key, name, fn in DEGRADE:
        if len(cases) >= 30 or key not in imgs:
            continue
        r2 = f"images/{key}_{name}.jpg"
        fn(imgs[key], None, rng).save(os.path.join(OUT, r2), quality=92)
        cases.append({"case_id": f"{key}_{name}", "type": "single", "category": {"lowlight": "low_light"}.get(name, name),
                      "images": [r2], "truth": LABELS[key]})
    with open(os.path.join(OUT, "cases.jsonl"), "w") as f:
        for c in cases:
            f.write(json.dumps(c) + "\n")
    print(f"wrote {len(cases)} cases")


if __name__ == "__main__":
    main()
