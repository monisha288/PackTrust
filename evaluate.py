#!/usr/bin/env python3
"""Standalone, reproducible evaluation for PackTrust (Track 3: zero silent errors).

    python evaluate.py                      # replays cached Patram outputs, no GPU
    python evaluate.py --backend patram     # calls your Patram server, refreshes cache
    python evaluate.py --backend mock       # pipeline smoke test ONLY (results INVALID)

Definitions
  silent error   : a field the system ACCEPTED (no human needed) whose value is wrong,
                   or an accepted value for a field that is absent/destroyed in truth.
  catch rate     : of fields that were corrupted/absent in truth, the share NOT accepted.
  baseline       : the same Patram first read, trusted blindly (no verification).
"""
import argparse, csv, hashlib, json, math, os, sys
from collections import defaultdict

from packtrust import doc_qa, pipeline, normalize as N
from packtrust.backends import CacheBackend, CacheMiss, MockBackend, OpenAICompatBackend
from packtrust.schema import ACCEPT, EVAL_FIELDS
from packtrust import prompts as P

ROOT = os.path.dirname(os.path.abspath(__file__))


def wilson_upper(k, n, z=1.96):
    if n == 0:
        return 1.0
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c + r) / d


def load_cases(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def read_images(case, base):
    out = []
    for rel in case["images"]:
        with open(os.path.join(base, rel), "rb") as f:
            out.append(f.read())
    return out


def correct(field, got, truth):
    if truth is None:
        return False
    return N.same(field, got, truth)


def make_mock(cases, base):
    """Oracle with injected errors. Exists only to smoke-test this script."""
    table = {}
    for c in cases:
        for rel, img in zip(c["images"], read_images(c, base)):
            table[hashlib.sha256(img).hexdigest()] = c
    def responder(images, prompt):
        c = table[hashlib.sha256(images[0]).hexdigest()]
        vals = {k: "NOT_PRESENT" for k in P.FIELD_KEYS}
        for k, v in (c.get("truth") or {}).items():
            if v is not None:
                vals[k] = v
        if prompt == P.TRANSCRIBE:
            return " ".join(str(v) for v in vals.values())
        return json.dumps(vals)
    return MockBackend(responder)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default=os.path.join(ROOT, "test_dataset"))
    ap.add_argument("--backend", choices=["cache", "patram", "mock"], default="cache")
    ap.add_argument("--mode", choices=["standard", "strict"], default="strict")
    ap.add_argument("--cache", default=os.path.join(ROOT, "results", "patram_cache.json"))
    ap.add_argument("--out", default=os.path.join(ROOT, "results"))
    ap.add_argument("--limit", type=int, help="only the first N cases (quick smoke test)")
    a = ap.parse_args()

    cases = load_cases(os.path.join(a.dataset, "cases.jsonl"))
    if a.limit:
        cases = cases[:a.limit]
    if a.backend == "mock":
        backend = make_mock(cases, a.dataset)
    elif a.backend == "patram":
        backend = CacheBackend(a.cache, inner=OpenAICompatBackend())
    else:
        backend = CacheBackend(a.cache)

    rows, counts = [], defaultdict(int)
    raw_rows = []
    case_silent = case_total = 0
    doc = defaultdict(int)
    by_cat = defaultdict(lambda: [0, 0])

    for c in cases:
        try:
            imgs = read_images(c, a.dataset)
            if c["type"] == "doc_qa":
                r = doc_qa.answer(backend, imgs, c["question"])
                exp = c.get("expected_answer")
                ok = exp is not None and N.norm_text(exp) and \
                    N.norm_text(exp) in (N.norm_text(r["answer"]) or "") or \
                    (exp is not None and str(exp).lower() in r["answer"].lower())
                verified = r["status"] == "VERIFIED"
                silent = verified and (exp is None or not ok)
                doc["cases"] += 1
                doc["silent"] += silent
                doc["verified"] += verified
                doc["unanswerable"] += exp is None
                doc["unanswerable_caught"] += (exp is None and not verified)
                case_total += 1; case_silent += silent
                by_cat[c["category"]][0] += silent; by_cat[c["category"]][1] += 1
                rows.append([c["case_id"], c["type"], c["category"], r["status"], "", "", int(silent)])
                continue
            if c["type"] == "multi":
                rep = pipeline.read_multi(backend, imgs, a.mode)
            else:
                rep = pipeline.read_single(backend, imgs[0], a.mode)
            base = pipeline.baseline_read(backend, imgs[0])
        except CacheMiss as e:
            sys.exit(f"Cache is missing outputs for {c['case_id']}: run once with --backend patram. ({e})")
        if a.backend == "patram":
            backend.save()  # progress survives a crash
        case_bad = False
        raw_rows.append({"case_id": c["case_id"], "truth": c["truth"], "verdict": rep["verdict"],
                         "fields": {k: v for k, v in rep["fields"].items() if v["value"] or v["status"] != "ABSENT"},
                         "raw": rep.get("raw")})
        for f in EVAL_FIELDS:
            if f not in c["truth"]:
                continue
            truth = c["truth"][f]
            got = rep["fields"].get(f, {})
            accepted = got.get("status") == ACCEPT
            counts["fields"] += 1
            wrong_gate = accepted and not correct(f, got.get("value"), truth)
            b_val = base.get(f, "")
            b_accepts = bool(b_val)
            wrong_base = b_accepts and not correct(f, b_val, truth)
            counts["gate_accepted"] += accepted
            counts["gate_silent"] += wrong_gate
            counts["gate_correct_accepted"] += (accepted and not wrong_gate)
            counts["base_accepted"] += b_accepts
            counts["base_silent"] += wrong_base
            counts["base_correct"] += (b_accepts and not wrong_base)
            if truth is None:
                counts["corrupted"] += 1
                counts["corrupted_caught"] += (not accepted)
                counts["base_corrupted_caught"] += (not b_accepts)
            case_bad |= wrong_gate
        by_cat[c["category"]][0] += case_bad; by_cat[c["category"]][1] += 1
        case_silent += case_bad; case_total += 1
        rows.append([c["case_id"], c["type"], c["category"], rep["verdict"],
                     "; ".join(rep["reasons"])[:200], "", int(case_bad)])

    n = counts["fields"]
    m = {
        "backend": a.backend, "mode": a.mode, "cases": case_total, "fields_scored": n,
        "VALID_RESULT": a.backend != "mock",
        "silent_error_rate_gated": counts["gate_silent"] / max(counts["gate_accepted"], 1),
        "silent_error_wilson95_upper": wilson_upper(counts["gate_silent"], counts["gate_accepted"]),
        "silent_errors_gated": counts["gate_silent"],
        "fields_accepted_gated": counts["gate_accepted"],
        "coverage_gated": counts["gate_accepted"] / max(n, 1),
        "field_accuracy_gated_overall": counts["gate_correct_accepted"] / max(n, 1),
        "silent_error_rate_baseline": counts["base_silent"] / max(counts["base_accepted"], 1),
        "silent_errors_baseline": counts["base_silent"],
        "field_accuracy_baseline_overall": counts["base_correct"] / max(n, 1),
        "corrupted_fields": counts["corrupted"],
        "catch_rate_gated": counts["corrupted_caught"] / max(counts["corrupted"], 1),
        "catch_rate_baseline": counts["base_corrupted_caught"] / max(counts["corrupted"], 1),
        "case_level_silent_error_rate": case_silent / max(case_total, 1),
        "doc_qa": dict(doc),
        "by_category_silent_cases": {k: f"{v[0]}/{v[1]}" for k, v in by_cat.items()},
    }
    os.makedirs(a.out, exist_ok=True)
    if a.backend == "patram":
        backend.save()
    with open(os.path.join(a.out, "metrics.json"), "w") as f:
        json.dump(m, f, indent=2)
    with open(os.path.join(a.out, "raw_outputs.json"), "w") as f:
        json.dump(raw_rows, f, indent=1, default=str)
    with open(os.path.join(a.out, "per_case.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["case_id", "type", "category", "verdict", "reasons", "", "silent_error"]); w.writerows(rows)
    warn = "" if m["VALID_RESULT"] else "\n!!! MOCK BACKEND: PIPELINE TEST ONLY - THESE NUMBERS ARE NOT RESULTS !!!\n"
    md = f"""# PackTrust evaluation ({a.backend}, mode={a.mode}){warn}
| Metric | Unverified baseline | PackTrust gated |
|---|---|---|
| Silent errors (accepted & wrong) | {m['silent_errors_baseline']} | {m['silent_errors_gated']} |
| Silent error rate (of accepted fields) | {m['silent_error_rate_baseline']:.2%} | {m['silent_error_rate_gated']:.2%} (95% upper bound {m['silent_error_wilson95_upper']:.2%}) |
| Catch rate on corrupted/absent fields | {m['catch_rate_baseline']:.2%} | {m['catch_rate_gated']:.2%} |
| Fields auto-accepted (coverage) | 100% of non-empty | {m['coverage_gated']:.2%} |
| Correct & trusted / all fields | {m['field_accuracy_baseline_overall']:.2%} | {m['field_accuracy_gated_overall']:.2%} |

Cases: {case_total}. Case-level silent error rate: {m['case_level_silent_error_rate']:.2%}.
Document Q&A: {dict(doc)}.
By category (cases with a silent error / cases): {m['by_category_silent_cases']}
"""
    with open(os.path.join(a.out, "RESULTS.md"), "w") as f:
        f.write(md)
    print(md)


if __name__ == "__main__":
    main()
