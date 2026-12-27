"""Prompts sent to Patram 1.5.

Abstention convention (defined by us, enforced in the prompt):
  ABSTAIN_UNREADABLE : text is there but cannot be read with certainty
  NOT_PRESENT        : the field is not printed anywhere in the image
"""

FIELD_KEYS = [
    "product_name", "mrp", "mrp_inclusive_tax_statement", "unit_sale_price",
    "net_quantity", "manufacturer_marketer", "manufacturer", "marketed_by",
    "manufacturer_address", "marketed_by_address", "batch_number",
    "manufacturing_date", "expiry_date", "best_before", "consumer_care",
    "consumer_care_name", "consumer_care_address", "consumer_care_phone",
    "email", "barcode", "country_of_origin", "product_category",
]

_JSON_TEMPLATE = "{\n" + ",\n".join(f'  "{k}": ""' for k in FIELD_KEYS) + "\n}"

SINGLE_SCAN = f"""You are reading the printed text on a packaged consumer product.
Read ONLY what is printed. Never guess, never calculate, never fill a field from memory.

Return ONLY valid JSON with exactly these keys:
{_JSON_TEMPLATE}

Rules (zero silent errors):
- If a field is not printed anywhere in the image, answer "NOT_PRESENT".
- If text for a field is printed but glare, blur, folds, shadows or low light
  stop you from reading every character with certainty, answer "ABSTAIN_UNREADABLE".
  A wrong digit is far worse than an abstention.
- Copy values exactly as printed (keep currency symbols, units, date format).
- Keep manufacturing date, expiry date and best-before separate.
- MRP is the maximum retail price; do not confuse it with a unit price.
- Never infer a country of origin from a barcode.
- Do not add keys. Return JSON only, no markdown."""

TRANSCRIBE_FULL = """Transcribe ALL text visible in this image exactly as printed,
line by line, in reading order. Do not summarise, do not correct spelling,
do not add text that is not visible. If a part is unreadable write [unreadable]."""

# Independent second read used as evidence. Key lines only, so the answer is short
# and is not cut off before it reaches the price and date block.
TRANSCRIBE = """Copy, exactly as printed and one per line, ONLY these items if they appear in the image:
product name; every price or MRP line; net quantity or weight; batch or lot number;
every date line (manufacturing, packed, expiry, use by) in the exact printed format; any best-before statement such as 'best before 24 months from the date of manufacture';
manufacturer / marketer name and address; customer care phone, email; country of origin;
barcode digits. Do not correct or normalise anything. If a part is unreadable write [unreadable].
Do not copy ingredients, nutrition tables or instructions."""

FIELD_QUESTIONS = {
    "mrp": "What is the Maximum Retail Price (MRP) printed on this pack?",
    "net_quantity": "What is the net quantity (weight or volume) printed on this pack?",
    "manufacturing_date": "What is the manufacturing / packed-on date printed on this pack?",
    "expiry_date": "What is the expiry or use-by date printed on this pack?",
    "best_before": "What is the best-before information printed on this pack?",
    "batch_number": "What is the batch number / batch code printed on this pack?",
}


def field_prompt(field):
    return (
        FIELD_QUESTIONS[field]
        + "\nAnswer with the printed value only, exactly as printed. If it is not "
          "printed anywhere answer NOT_PRESENT. Answer ABSTAIN_UNREADABLE only if the "
          "characters are truly illegible."
    )


def doc_qa_prompt(question):
    return f"""Answer the question using ONLY the document image(s).

Question: {question}

Return ONLY JSON: {{"answer": "", "quote": "", "abstain": false}}
- "quote" must be the exact sentence or line from the document that supports the answer.
- If the document does not contain the answer, or the text is unreadable, return
  {{"answer": "", "quote": "", "abstain": true}}.
- Never answer from general knowledge."""
