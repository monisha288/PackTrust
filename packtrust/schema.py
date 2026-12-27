"""Field definitions shared by the prompts, gate and evaluation."""

# Every field the app understands (same keys the Streamlit app already uses).
APP_FIELDS = [
    "product_name", "mrp", "mrp_inclusive_tax_statement", "unit_sale_price",
    "net_quantity", "manufacturer_marketer", "manufacturer", "marketed_by",
    "manufacturer_address", "marketed_by_address", "batch_number",
    "manufacturing_date", "expiry_date", "best_before", "consumer_care",
    "consumer_care_name", "consumer_care_address", "consumer_care_phone",
    "email", "barcode", "country_of_origin", "product_category",
]

# Fields whose wrong value would mislead a shopper or an inspector.
# These get the strongest verification and are the ones scored in evaluation.
CRITICAL_FIELDS = [
    "mrp", "net_quantity", "manufacturing_date", "expiry_date",
    "best_before", "batch_number", "barcode",
]

# Descriptive fields: verified, but compared with a fuzzy text match.
TEXT_FIELDS = ["product_name", "manufacturer", "manufacturer_address"]

EVAL_FIELDS = TEXT_FIELDS + CRITICAL_FIELDS

# The verdict needs ALL of these to be ACCEPTED (expiry OR best-before).
MANDATORY = [
    "product_name", "mrp", "net_quantity", "manufacturer",
    "manufacturing_date", "expiry_or_best_before", "consumer_care",
    "country_of_origin",
]

DATE_FIELDS = ["manufacturing_date", "expiry_date", "best_before"]

# Status values
ACCEPT = "ACCEPT"        # verified, safe to trust without a person
REVIEW = "REVIEW"        # value read, but a check failed: person decides
ABSTAIN = "ABSTAIN"      # model said the text is unreadable: person decides
ABSENT = "ABSENT"        # model says the field is not printed
