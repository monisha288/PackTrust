# Demo video script (target 2:40, hard limit 3:00)

**0:00-0:20 Problem.** Show a blurry MRP. "An AI that is wrong and confident is worse than no AI. In packaging
and compliance, one wrong digit is a legal or safety problem. Track 3 asks: can we trust Patram without
checking every answer? We built PackTrust."

**0:20-0:50 Architecture (one slide).** Four boxes: Read, Abstain, Cross-check, Escalate. "Patram 1.5 reads the
image directly, no OCR. Every value must be confirmed by a second independent read and by plain-Python rules."

**0:50-1:30 Live: clean pack.** Upload a clean back panel. Show "Verified: No Human Inspection Required" and
the field list. "Every mandatory field passed every check."

**1:30-2:05 Live: damaged pack.** Upload the glare or hidden-expiry pack. Show "Human Review Required" and the
reason ("expiry date: unreadable"). "It did not guess. It handed over to a person."

**2:05-2:20 Live: 360 degrees + document.** Front and back with different MRP: flagged. Ask a document question
whose answer is not on the page: it abstains.

**2:20-2:50 Results.** Show `python evaluate.py` and RESULTS.md: silent errors baseline vs PackTrust, catch rate,
Wilson bound. Say your real numbers, including a failure.

**2:50-3:00 Close.** "Reproducible with one command. Patram plus verification, not blind trust."
