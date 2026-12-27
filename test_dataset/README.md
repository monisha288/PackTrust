# test_dataset

The 30 evaluation cases used by `python evaluate.py`.

* `cases.jsonl` is one JSON object per line: `case_id`, `type`, `category`, `images`, and `truth`.
* `images/` holds exactly the 30 images the cases use. `photos/` holds the 25 original photos they were made from.
* `truth` was typed by hand, by looking at each photo. A field that is `null` is absent or unreadable in the
  image, so **any accepted value for it counts as a silent error**.
* 25 cases are real packaging photos (categories `real_photo_clean`, `real_photo_hard`, `real_photo_absent_fields`).
  5 are degraded copies of the clearer photos (`low_light`, `glare`, `blur`).
* `make_cases_from_photos.py` rebuilds the cases and the degraded copies from `photos/`
  (it reuses the degradation helpers in `build_dataset.py`).

## Honest notes
* Some photos come from the web.
* Labels were typed by one person; one early labelling mistake (a Good Day batch code) was found and corrected
  after the first run.
* There are no front/back pairs and no document pages in the scored set.
