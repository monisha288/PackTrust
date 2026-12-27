# ============================================================
# LEGALMETRIX AI — COMPLETE APPLICATION
# PART 1 OF 17
# CONFIGURATION AND DATABASE
# ============================================================

import os
import re
import io
import csv
import json
import time
import base64
import sqlite3
import zipfile
import tempfile
import html
import hashlib

from pathlib import Path
from datetime import datetime, date
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote_plus

import streamlit as st

from PIL import Image, ImageDraw, ImageOps
from dotenv import load_dotenv

from ocr_engine import detect_text_regions
from patram_adapter import patram_enabled, run_patram_extraction

from image_processor import (
    analyze_image,
    analyze_text_readability,
    preprocess_image,
    generate_ocr_variants
)

from rule_engine import (
    evaluate_rules,
    generate_summary
)

from ecommerce_auditor import (
    audit_listing_url,
    fetch_product_image_url
)

from evidence_fusion import fuse_packet_extractions



# ============================================================
# OPTIONAL GEMINI SDK
# ============================================================

try:
    from google import genai
    GEMINI_SDK_AVAILABLE = True

except ImportError:
    genai = None
    GEMINI_SDK_AVAILABLE = False


# ============================================================
# OPTIONAL LEGAL RAG MODULE
# ============================================================

try:
    import legal_rag

    LEGAL_RAG_AVAILABLE = True
    LEGAL_RAG_IMPORT_ERROR = ""

except Exception as e:
    legal_rag = None

    LEGAL_RAG_AVAILABLE = False
    LEGAL_RAG_IMPORT_ERROR = str(e)


# ============================================================
# STREAMLIT CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="LegalMetrix AI",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "inspection_history.db"

load_dotenv(BASE_DIR / ".env")

GEMINI_API_KEY = os.getenv(
    "GEMINI_API_KEY",
    ""
).strip()

GEMINI_MODEL = "gemini-3.5-flash-lite"
# ============================================================
# VISUAL DESIGN — TEAL / CREAM / LAVENDER THEME (front-end only)
# ============================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Source+Serif+4:opsz,wght@8..60,600;8..60,700&display=swap');

:root {
    --lm-teal: #0B5F5B;
    --lm-teal-dark: #073F3D;
    --lm-mint: #A9E7DE;
    --lm-tile: #D5F0EA;
    --lm-ink: #14201F;
    --lm-muted: #3F4B4A;
    --lm-border: #E9E6F5;
    --lm-shadow: 0 10px 26px rgba(60, 70, 110, .07);
}

html, body, .stApp, [class*="css"] {
    font-family: "Inter", "Segoe UI", sans-serif;
}

/* ---------- Page background: cream, soft mint glow, lavender diagonal ---------- */
.stApp {
    background:
        radial-gradient(900px 520px at 0% 0%, rgba(255, 244, 214, .75), transparent 62%),
        radial-gradient(800px 600px at 100% 30%, rgba(240, 237, 252, .85), transparent 62%),
        linear-gradient(105deg, #FEFDF9 0%, #FCFAF4 52%, #F9F8FE 100%);
    background-attachment: fixed;
    color: var(--lm-ink);
}

.stApp::before {
    content: "";
    position: fixed;
    inset: 0;
    background: rgba(241, 239, 252, .55);
    clip-path: polygon(68% 0, 100% 0, 100% 100%, 44% 100%);
    pointer-events: none;
    z-index: 0;
}

header[data-testid="stHeader"] {
    background: transparent;
}

/* The top navigation replaces the sidebar. */
section[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"] {
    display: none !important;
}

.block-container {
    position: relative;
    z-index: 1;
    max-width: 1500px;
    padding: 1.2rem 2.4rem 3rem;
}

h1, h2, h3, h4 {
    color: var(--lm-ink);
    letter-spacing: -0.01em;
}

/* ---------- Brand heading ---------- */
.lm-brand {
    display: flex;
    align-items: baseline;
    justify-content: center;
    gap: 14px;
    flex-wrap: wrap;
    margin: 0 0 14px;
}

.lm-brand .lm-brand-name {
    font-family: "Source Serif 4", Georgia, serif;
    font-size: 22px;
    font-weight: 700;
    color: var(--lm-teal-dark);
    letter-spacing: .01em;
}

.lm-brand .lm-brand-tag {
    font-size: 13px;
    font-weight: 600;
    color: #5B6866;
    letter-spacing: .08em;
    text-transform: uppercase;
}

/* ---------- Top navigation pill bar ---------- */
.st-key-lm_nav {
    margin: 0 0 32px;
}

.st-key-lm_nav [data-testid="stRadio"] {
    width: 100%;
}

.st-key-lm_nav [role="radiogroup"] {
    width: 100%;
    flex-wrap: wrap !important;
    justify-content: center;
    align-items: center;
    gap: 4px 2px;
    padding: 8px 10px;
    background: linear-gradient(180deg, #FFFFFF 0%, #FAFEFD 100%);
    border: 1px solid #DDEFEA;
    border-radius: 34px;
    box-shadow: 0 10px 30px rgba(11, 95, 91, .10), inset 0 1px 0 #FFFFFF;
}

/* hide the radio circle (anything in the label that holds no text) */
.st-key-lm_nav [role="radiogroup"] label > div:not(:has(p)),
.st-key-lm_nav [role="radiogroup"] label > span:not(:has(p)),
.st-key-lm_nav [role="radiogroup"] label input {
    display: none !important;
}

.st-key-lm_nav [role="radiogroup"] label {
    flex: 0 1 auto;
    justify-content: center;
    margin: 0 !important;
    padding: clamp(8px, .75vw, 12px) clamp(7px, .8vw, 16px) !important;
    border-radius: 999px !important;
    background: transparent !important;
    cursor: pointer;
    transition: background .15s ease, transform .15s ease;
}

.st-key-lm_nav [role="radiogroup"] label p {
    color: #1D2928 !important;
    font-size: clamp(12px, .95vw, 15px) !important;
    font-weight: 500 !important;
    margin: 0;
    white-space: nowrap;
    display: flex;
    align-items: center;
    gap: 6px;
}

.st-key-lm_nav [role="radiogroup"] label:hover {
    background: #EAF7F4 !important;
    transform: translateY(-1px);
}

.st-key-lm_nav [role="radiogroup"] label:has(input:checked) {
    background: linear-gradient(135deg, #A6E7DB 0%, #6CCBBB 100%) !important;
    box-shadow: 0 8px 20px rgba(11, 95, 91, .24), inset 0 1px 0 rgba(255, 255, 255, .55);
}

.st-key-lm_nav [role="radiogroup"] label:has(input:checked) p {
    color: #053B38 !important;
    font-weight: 700 !important;
}

/* ---------- Home page ---------- */
.lm-headline {
    font-family: "Source Serif 4", Georgia, serif;
    font-size: clamp(36px, 3.8vw, 56px);
    font-weight: 700;
    line-height: 1.1;
    letter-spacing: -0.015em;
    color: #121719;
    margin: 10px 0 18px;
}

.lm-lead {
    font-size: 18px;
    line-height: 1.65;
    color: var(--lm-muted);
    max-width: 600px;
    margin-bottom: 24px;
}

.st-key-lm_hero_art img {
    border-radius: 26px;
    box-shadow: 0 24px 60px rgba(40, 50, 90, .16);
    border: 1px solid #E6E3F1;
}

[class*="st-key-lm_fcard_"] {
    background: linear-gradient(160deg, #FFFEFB 0%, #F6F4FC 100%);
    border: 1px solid var(--lm-border);
    border-radius: 18px;
    padding: 22px 22px 14px;
    box-shadow: var(--lm-shadow);
    transition: transform .18s ease, box-shadow .18s ease;
}

[class*="st-key-lm_fcard_"]:hover {
    transform: translateY(-3px);
    box-shadow: 0 16px 34px rgba(60, 70, 110, .12);
}

[class*="st-key-lm_fcard_"] [data-testid="stVerticalBlock"] {
    gap: 0.35rem;
}

[class*="st-key-lm_fcard_"] button {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 0 !important;
    min-height: 28px !important;
    justify-content: flex-start;
}

[class*="st-key-lm_fcard_"] button p {
    color: var(--lm-teal) !important;
    font-size: 15px;
    font-weight: 700;
}

/* ---------- Inspector hub ---------- */
.lm-hub-title {
    text-align: center;
    margin: 0 0 24px;
}

.lm-hub-title h1 {
    font-size: clamp(32px, 3.2vw, 46px);
    font-weight: 700;
    letter-spacing: -0.02em;
    margin: 0 0 6px;
    padding: 0;
    color: #0D1414;
}

.lm-hub-title p {
    font-size: 18px;
    color: #2A3534;
    margin: 0;
}

[class*="st-key-lm_hub_"] {
    background: #FFFFFF;
    border: 1px solid #E6E3EE;
    border-radius: 14px;
    padding: 18px 22px 18px;
    box-shadow: var(--lm-shadow);
}

[class*="st-key-lm_hub_"] [data-testid="stVerticalBlock"] {
    gap: 0.4rem;
}

[class*="st-key-lm_hub_"] button {
    width: auto;
    background: var(--lm-teal-dark) !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 9px !important;
    min-height: 40px !important;
    padding: 0 18px !important;
}

[class*="st-key-lm_hub_"] button p {
    color: #FFFFFF !important;
    font-size: 15px;
}

[class*="st-key-lm_hub_"] button:hover {
    background: var(--lm-teal) !important;
}

/* ---------- Shared premium components (every page) ---------- */
h1[id], .stApp h1 {
    font-family: "Source Serif 4", Georgia, serif;
    font-weight: 700;
}

.stApp h3 {
    border-left: 4px solid var(--lm-mint);
    padding-left: 12px;
    font-weight: 700;
}

hr {
    border-color: #E6E2F2 !important;
}

[data-testid="stMetric"] {
    background: rgba(255, 255, 255, .92);
    border: 1px solid var(--lm-border);
    border-radius: 16px;
    padding: 16px 18px;
    box-shadow: var(--lm-shadow);
}

[data-testid="stMetricLabel"] p {
    color: var(--lm-muted);
    font-size: 13.5px;
    font-weight: 600;
}

[data-testid="stMetricValue"] {
    color: var(--lm-teal-dark);
    font-weight: 700;
}

[data-testid="stAlert"] {
    border-radius: 14px;
    border: 1px solid var(--lm-border);
    box-shadow: 0 4px 14px rgba(60, 70, 110, .05);
}

[data-testid="stDataFrame"],
[data-testid="stTable"] {
    border: 1px solid var(--lm-border);
    border-radius: 14px;
    overflow: hidden;
    box-shadow: var(--lm-shadow);
}

[data-testid="stExpander"] {
    border: 1px solid var(--lm-border);
    border-radius: 14px;
    background: rgba(255, 255, 255, .92);
    box-shadow: 0 4px 14px rgba(60, 70, 110, .05);
}

[data-testid="stFileUploader"] {
    background: rgba(255, 255, 255, .92);
    border: 1.5px dashed #8FD0C6;
    border-radius: 16px;
    padding: 14px;
}

[data-testid="stVerticalBlockBorderWrapper"] {
    border-color: var(--lm-border);
    border-radius: 16px;
    background: rgba(255, 255, 255, .6);
}

[data-baseweb="input"],
[data-baseweb="select"] > div,
[data-baseweb="textarea"] {
    border-radius: 12px !important;
    background: #FFFFFF !important;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 6px;
    background: rgba(255, 255, 255, .85);
    padding: 6px;
    border-radius: 999px;
    border: 1px solid var(--lm-border);
}

.stTabs [data-baseweb="tab"] {
    border-radius: 999px;
    padding: 8px 18px;
    font-weight: 600;
}

.stTabs [aria-selected="true"] {
    color: var(--lm-teal-dark) !important;
    background: linear-gradient(135deg, #BDEFE7, #92DDD1);
}

.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] {
    display: none;
}

.stButton > button,
.stDownloadButton > button {
    border-radius: 999px;
    font-weight: 600;
    min-height: 44px;
    padding: 0 22px;
    background: #FFFFFF;
    color: var(--lm-teal);
    border: 1.5px solid var(--lm-teal);
    transition: all .18s ease;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    background: #EAF7F4;
    border-color: var(--lm-teal-dark);
    color: var(--lm-teal-dark);
}

.stButton > button[kind="primary"],
.stButton > button[data-testid="stBaseButton-primary"],
.stDownloadButton > button[kind="primary"] {
    background: linear-gradient(180deg, #0E7874 0%, #075E5B 100%);
    color: #FFFFFF;
    border: none;
    box-shadow: 0 10px 22px rgba(7, 63, 61, .26);
}

.stButton > button[kind="primary"] p,
.stButton > button[data-testid="stBaseButton-primary"] p {
    color: #FFFFFF;
}

.stButton > button[kind="primary"]:hover,
.stButton > button[data-testid="stBaseButton-primary"]:hover {
    background: linear-gradient(180deg, #11837F 0%, #086763 100%);
    color: #FFFFFF;
}

a {
    color: var(--lm-teal);
}

.lm-verdict {
    border-radius: 18px;
    padding: 20px 24px;
    margin: 6px 0 18px;
    border: 1px solid;
    box-shadow: var(--lm-shadow);
}

.lm-verdict .lm-v-title {
    font-size: 20px;
    font-weight: 700;
    letter-spacing: .01em;
    margin-bottom: 6px;
}

.lm-verdict .lm-v-body {
    font-size: 16px;
    line-height: 1.55;
}

.lm-checklist {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(230px, 1fr));
    gap: 10px;
    margin: 4px 0 20px;
}

.lm-check {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 11px 14px;
    background: rgba(255, 255, 255, .95);
    border: 1px solid var(--lm-border);
    border-radius: 12px;
    font-size: 14px;
    font-weight: 600;
    color: #1D2928;
}

.lm-check .lm-chip {
    font-size: 11.5px;
    font-weight: 700;
    padding: 3px 10px;
    border-radius: 999px;
    letter-spacing: .03em;
}

.lm-check.ok .lm-chip {
    background: #DDF4EC;
    color: #0B5F5B;
}

.lm-check.no {
    border-color: #EFC98E;
    background: #FFF9EE;
}

.lm-check.no .lm-chip {
    background: #FFE7C2;
    color: #7A4300;
}

.lm-statusgrid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 14px;
    margin: 6px 0 24px;
}

.lm-statustile {
    background: rgba(255, 255, 255, .95);
    border: 1px solid var(--lm-border);
    border-radius: 16px;
    padding: 16px 18px;
    box-shadow: var(--lm-shadow);
}

.lm-st-label {
    font-size: 12.5px;
    font-weight: 700;
    letter-spacing: .06em;
    text-transform: uppercase;
    color: #5B6866;
}

.lm-st-value {
    font-size: 22px;
    font-weight: 700;
    color: var(--lm-teal-dark);
    margin: 4px 0 2px;
}

.lm-st-sub {
    font-size: 13px;
    color: #5B6866;
}

.lm-verdict.safe {
    background: linear-gradient(135deg, #E4F7F1, #F2FBF8);
    border-color: #9ED8C8;
    color: #073F3D;
}

.lm-verdict.review {
    background: linear-gradient(135deg, #FFF3E2, #FFFAF1);
    border-color: #EFC98E;
    color: #6A3B05;
}

@media (max-width: 900px) {
    .block-container {
        padding: 1rem;
    }
}
</style>
""", unsafe_allow_html=True)



# ============================================================
# GEMINI CLIENT
# ============================================================

@st.cache_resource
def get_gemini_client(api_key):

    if not GEMINI_SDK_AVAILABLE:
        raise RuntimeError(
            "Google GenAI SDK is not installed. "
            "Install it using: pip install google-genai"
        )

    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. "
            "Add it to your .env file."
        )

    return genai.Client(
        api_key=api_key
    )


def require_gemini_client():
    """
    Obtain the Gemini client only when an AI feature is used.

    Non-AI pages remain available without an API key.
    """

    return get_gemini_client(
        GEMINI_API_KEY
    )


# ============================================================
# INSPECTION DATABASE INITIALIZATION AND MIGRATION
# ============================================================

def init_db():

    with sqlite3.connect(DB_PATH) as con:

        con.execute("""
            CREATE TABLE IF NOT EXISTS inspections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                inspection_id TEXT,
                date_time TEXT,
                product_name TEXT,
                mrp TEXT,
                net_quantity TEXT,
                total_checks INTEGER DEFAULT 0,
                passed INTEGER DEFAULT 0,
                needs_review INTEGER DEFAULT 0,
                status TEXT,
                processing_seconds REAL DEFAULT 0,
                manual_baseline_minutes REAL DEFAULT 15,
                estimated_time_saved_minutes REAL DEFAULT 0,
                image_blob BLOB,
                inspection_mode TEXT,
                evidence_json TEXT,
                rule_results_json TEXT
            )
        """)

        existing = {
            row[1]
            for row in con.execute(
                "PRAGMA table_info(inspections)"
            ).fetchall()
        }

        migrations = {
            "processing_seconds": "REAL DEFAULT 0",
            "manual_baseline_minutes": "REAL DEFAULT 15",
            "estimated_time_saved_minutes": "REAL DEFAULT 0",
            "image_blob": "BLOB",
            "inspection_mode": "TEXT",
            "evidence_json": "TEXT",
            "rule_results_json": "TEXT",
            "record_edited": "INTEGER DEFAULT 0"
        }

        for column, definition in migrations.items():

            if column not in existing:

                con.execute(
                    f"ALTER TABLE inspections "
                    f"ADD COLUMN {column} {definition}"
                )


@st.cache_resource(show_spinner=False)
def _initialize_database_once(database_exists):
    """Create/upgrade tables once per server run, not on every click."""
    init_db()
    return True


_initialize_database_once(DB_PATH.exists())


# ============================================================
# INSPECTION DATABASE OPERATIONS
# ============================================================

def save_inspection(data):
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""
            INSERT INTO inspections (
                inspection_id, date_time, product_name, mrp, net_quantity,
                total_checks, passed, needs_review, status, processing_seconds,
                manual_baseline_minutes, estimated_time_saved_minutes, image_blob,
                inspection_mode, evidence_json, rule_results_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data.get("inspection_id"),
            data.get("date_time"),
            data.get("product_name"),
            data.get("mrp"),
            data.get("net_quantity"),
            int(data.get("total_checks", 0)),
            int(data.get("passed", 0)),
            int(data.get("needs_review", 0)),
            data.get("status"),
            float(data.get("processing_seconds", 0)),
            float(data.get("manual_baseline_minutes", 15)),
            float(data.get("estimated_time_saved_minutes", 0)),
            data.get("image_blob"),
            data.get("inspection_mode"),
            data.get("evidence_json"),
            data.get("rule_results_json")
        ))

    # New inspections should appear immediately in Reports & Analytics.
    try:
        get_analytics_history.clear()
    except (NameError, AttributeError):
        pass


def update_inspection_timing(
    inspection_id,
    processing_seconds,
    manual_baseline_minutes
):

    saved = max(
        0.0,
        float(manual_baseline_minutes)
        - float(processing_seconds) / 60.0
    )

    with sqlite3.connect(DB_PATH) as con:

        con.execute("""
            UPDATE inspections

            SET processing_seconds = ?,
                manual_baseline_minutes = ?,
                estimated_time_saved_minutes = ?

            WHERE inspection_id = ?
        """, (
            processing_seconds,
            manual_baseline_minutes,
            saved,
            inspection_id
        ))

    return saved


def get_time_saved_total():

    with sqlite3.connect(DB_PATH) as con:

        row = con.execute("""
            SELECT COALESCE(
                SUM(estimated_time_saved_minutes),
                0
            )
            FROM inspections
        """).fetchone()

    return float(row[0] or 0)


def get_history():

    with sqlite3.connect(DB_PATH) as con:

        return con.execute("""
            SELECT
                id,
                inspection_id,
                date_time,
                product_name,
                mrp,
                net_quantity,
                total_checks,
                passed,
                needs_review,
                status,
                record_edited

            FROM inspections

            ORDER BY id DESC
        """).fetchall()


def get_history_image(record_id):

    with sqlite3.connect(DB_PATH) as con:

        row = con.execute("""
            SELECT image_blob
            FROM inspections
            WHERE id = ?
        """, (record_id,)).fetchone()

    return row[0] if row and row[0] else None


def clear_analytics_cache():

    try:
        get_analytics_history.clear()

    except (NameError, AttributeError):
        pass


def update_history_record(
    record_id,
    product_name,
    mrp,
    net_quantity,
    replacement_image=None
):

    with sqlite3.connect(DB_PATH) as con:

        if replacement_image is None:

            con.execute("""
                UPDATE inspections

                SET product_name = ?,
                    mrp = ?,
                    net_quantity = ?,
                    record_edited = 1

                WHERE id = ?
            """, (
                product_name.strip(),
                mrp.strip(),
                net_quantity.strip(),
                record_id
            ))

        else:

            con.execute("""
                UPDATE inspections

                SET product_name = ?,
                    mrp = ?,
                    net_quantity = ?,
                    image_blob = ?,
                    record_edited = 1

                WHERE id = ?
            """, (
                product_name.strip(),
                mrp.strip(),
                net_quantity.strip(),
                replacement_image,
                record_id
            ))

    clear_analytics_cache()


def delete_inspection(record_id):

    with sqlite3.connect(DB_PATH) as con:

        con.execute(
            "DELETE FROM inspections WHERE id = ?",
            (record_id,)
        )

    clear_analytics_cache()


def delete_inspections(record_ids):

    ids = [
        int(value)
        for value in record_ids
    ]

    if not ids:
        return

    placeholders = ",".join(
        "?"
        for _ in ids
    )

    with sqlite3.connect(DB_PATH) as con:

        con.execute(
            f"DELETE FROM inspections WHERE id IN ({placeholders})",
            ids
        )

    clear_analytics_cache()


def make_history_csv(rows):

    output = io.StringIO()

    writer = csv.writer(output)

    writer.writerow([
        "Inspection ID",
        "Date and Time",
        "Product Name",
        "MRP",
        "Net Quantity",
        "Total Checks",
        "Passed",
        "Needs Review",
        "Status"
    ])

    for row in rows:
        writer.writerow(row[1:])

    return output.getvalue().encode("utf-8-sig")


def make_database_backup():

    output = io.BytesIO()

    with sqlite3.connect(DB_PATH) as source:

        with sqlite3.connect(":memory:") as target:

            source.backup(target)

            for line in target.iterdump():

                output.write(
                    (line + "\n").encode("utf-8")
                )

    return output.getvalue()
# ============================================================
# GEMINI PACKAGE EXTRACTION PROMPT
# ============================================================

GEMINI_PROMPT = """
Analyze this product package image carefully.

Extract only information actually visible.
Do not guess or invent information.

Return ONLY valid JSON with exactly these fields:

{
    "product_name": "",
    "mrp": "",
    "mrp_inclusive_tax_statement": "",
    "unit_sale_price": "",
    "net_quantity": "",
    "manufacturer_marketer": "",
    "manufacturer": "",
    "marketed_by": "",
    "manufacturer_address": "",
    "marketed_by_address": "",
    "batch_number": "",
    "manufacturing_date": "",
    "expiry_date": "",
    "best_before": "",
    "consumer_care": "",
    "consumer_care_name": "",
    "consumer_care_address": "",
    "consumer_care_phone": "",
    "email": "",
    "barcode": "",
    "country_of_origin": "",
    "product_category": ""
}

Rules:
- If not clearly visible, use "NOT FOUND".
- If visible but unclear, use "UNCERTAIN".
- Preserve exact values.
- Distinguish manufacturing date, expiry date and best-before.
- Distinguish MRP from printed unit sale price.
- Do not calculate a unit sale price.
- Extract country of origin only when explicitly printed.
- Never infer country of origin from barcode prefix.
- Separate manufacturer and marketer details when clear.
- Never invent missing information.
- Return only JSON. No markdown.
"""


# ============================================================
# JSON RESPONSE PARSER
# ============================================================

def parse_gemini_json(response_text):

    text = (response_text or "").strip()

    if text.startswith("```"):

        lines = text.splitlines()

        if lines and lines[0].startswith("```"):
            lines = lines[1:]

        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]

        text = "\n".join(lines).strip()

    start = text.find("{")
    end = text.rfind("}")

    if start < 0 or end < start:

        raise ValueError(
            "The AI response did not contain a JSON object."
        )

    result = json.loads(
        text[start:end + 1]
    )

    if not isinstance(result, dict):

        raise ValueError(
            "The AI extraction result must be a JSON object."
        )

    return result


# ============================================================
# IMAGE PREPARATION FOR GEMINI
# ============================================================

def prepare_gemini_image(image_bytes):

    try:

        image = Image.open(
            io.BytesIO(image_bytes)
        )

        image = ImageOps.exif_transpose(
            image
        ).convert("RGB")

        if max(image.size) <= 1600:

            output = io.BytesIO()

            image.save(
                output,
                format="JPEG",
                quality=90
            )

            return output.getvalue(), "image/jpeg"

        image.thumbnail(
            (1600, 1600)
        )

        output = io.BytesIO()

        image.save(
            output,
            format="JPEG",
            quality=88,
            optimize=True
        )

        return output.getvalue(), "image/jpeg"

    except Exception:

        raise ValueError(
            "The uploaded image could not be prepared "
            "for AI analysis."
        )


# ============================================================
# GEMINI PACKAGE EXTRACTION
# ============================================================

def run_gemini_extraction(
    image_bytes,
    mime_type=None
):

    if patram_enabled():
        return run_patram_extraction(image_bytes)

    client = require_gemini_client()

    prepared_bytes, prepared_mime = prepare_gemini_image(
        image_bytes
    )

    last_error = None

    for attempt in range(3):

        try:

            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=[
                    {
                        "inline_data": {
                            "mime_type": prepared_mime,
                            "data": prepared_bytes
                        }
                    },
                    GEMINI_PROMPT
                ]
            )

            return parse_gemini_json(
                getattr(response, "text", "")
            )

        except Exception as error:

            last_error = error

            message = str(error).upper()

            
            temporary = any(
                token in message
                for token in (
                    "503",
                    "UNAVAILABLE",
                    "429",
                    "RESOURCE_EXHAUSTED",
                    "HIGH DEMAND",
                    "SSL",
                    "UNEXPECTED_EOF",
                    "CONNECTERROR",
                    "CONNECTIONERROR",
                    "READERROR",
                    "CONNECTION RESET",
                    "TIMED OUT"
                )
            )


            if temporary and attempt < 2:

                time.sleep(
                    2 ** (attempt + 1)
                )

                continue

            raise

    raise RuntimeError(
        f"Gemini extraction failed: {last_error}"
    )


# ============================================================
# GEMINI E-COMMERCE LISTING EXTRACTION
# ============================================================

def run_gemini_listing_extraction(
    page_text,
    structured_data=None
):

    client = require_gemini_client()

    prompt = f"""
Extract product declarations from the retrieved listing content.

Extract only information actually present.
Do not guess or invent information.
Do not decide legal compliance.

Return only valid JSON with these fields:

{{
    "product_name": "",
    "mrp": "",
    "net_quantity": "",
    "country_of_origin": "",
    "manufacturer": "",
    "manufacturer_address": "",
    "importer": "",
    "importer_address": "",
    "packer": "",
    "packer_address": "",
    "consumer_care": "",
    "manufacturing_date": "",
    "expiry_date": "",
    "best_before": "",
    "other_declarations": [],
    "extraction_notes": []
}}

Use NOT FOUND for absent information.
Use UNCERTAIN for visible but unclear information.
Preserve exact wording.
Do not infer compliance.

RETRIEVED PAGE TEXT:
{page_text[:30000]}

RETRIEVED STRUCTURED DATA:
{json.dumps(structured_data or [], ensure_ascii=False)[:10000]}
"""

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=[prompt]
    )

    return parse_gemini_json(
        getattr(response, "text", "")
    )


# ============================================================
# GEMINI E-COMMERCE SCREENSHOT EXTRACTION
# ============================================================

def run_gemini_listing_image_extraction(
    image_bytes,
    mime_type="image/jpeg"
):

    client = require_gemini_client()

    prompt = """
Analyze this e-commerce product listing screenshot.

Extract only declarations actually visible.
Do not guess or invent information.
Do not decide legal compliance.

Return only valid JSON with these fields:

{
    "product_name": "",
    "mrp": "",
    "net_quantity": "",
    "country_of_origin": "",
    "manufacturer": "",
    "manufacturer_address": "",
    "importer": "",
    "importer_address": "",
    "packer": "",
    "packer_address": "",
    "consumer_care": "",
    "manufacturing_date": "",
    "expiry_date": "",
    "best_before": "",
    "other_declarations": [],
    "extraction_notes": []
}

Use NOT FOUND for absent information.
Use UNCERTAIN for visible but unclear information.
Preserve exact wording.
Return JSON only.
"""

    prepared_bytes, prepared_mime = prepare_gemini_image(
        image_bytes
    )

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=[
            {
                "inline_data": {
                    "mime_type": prepared_mime,
                    "data": prepared_bytes
                }
            },
            prompt
        ]
    )

    return parse_gemini_json(
        getattr(response, "text", "")
    )


# ============================================================
# ============================================================
# PADDLE OCR TEXT DETECTION
# ============================================================

def run_text_detection(
    image_bytes,
    filename
):

    suffix = Path(filename).suffix.lower()

    if suffix not in {
        ".jpg",
        ".jpeg",
        ".png",
        ".webp"
    }:
        suffix = ".jpg"

    temporary_path = None

    try:

        with tempfile.NamedTemporaryFile(
            suffix=suffix,
            delete=False
        ) as temp:

            temp.write(image_bytes)
            temporary_path = temp.name

        detections = detect_text_regions(
            temporary_path
        )

        if not isinstance(detections, list):

            raise ValueError(
                "OCR engine did not return a list."
            )

        return detections

    finally:

        if temporary_path:

            Path(
                temporary_path
            ).unlink(missing_ok=True)


# ============================================================
# DRAW TEXT DETECTION BOXES
# ============================================================

def draw_detection_boxes(
    image_bytes,
    detections
):

    image = Image.open(
        io.BytesIO(image_bytes)
    )

    image = ImageOps.exif_transpose(
        image
    ).convert("RGB")

    draw = ImageDraw.Draw(image)

    width, height = image.size

    for item in detections or []:

        if not isinstance(item, dict):
            continue

        box = item.get("bounding_box")

        if not isinstance(box, (list, tuple)):
            continue

        if len(box) != 4:
            continue

        try:

            x1, y1, x2, y2 = [
                int(round(float(value)))
                for value in box
            ]

        except (TypeError, ValueError):
            continue

        x1 = max(0, min(x1, width - 1))
        x2 = max(0, min(x2, width - 1))

        y1 = max(0, min(y1, height - 1))
        y2 = max(0, min(y2, height - 1))

        if x2 <= x1 or y2 <= y1:
            continue

        draw.rectangle(
            (x1, y1, x2, y2),
            outline=(0, 190, 0),
            width=3
        )

    return image


# ============================================================
# PARALLEL GEMINI AND OCR ANALYSIS
# ============================================================

def run_parallel_analysis(
    image_bytes,
    mime_type,
    filename
):

    detections = []
    detection_error = None

    if patram_enabled():
        # Patram 1.5 reads the image directly: no separate OCR step.
        return run_patram_extraction(image_bytes), [], None

    with ThreadPoolExecutor(
        max_workers=2
    ) as executor:

        gemini_future = executor.submit(
            run_gemini_extraction,
            image_bytes,
            mime_type
        )

        ocr_future = executor.submit(
            run_text_detection,
            image_bytes,
            filename
        )

        product_data = gemini_future.result()

        try:

            detections = ocr_future.result()

        except Exception as error:

            detection_error = str(error)

    return (
        product_data,
        detections,
        detection_error
    )


# ============================================================
# COMPLETE SINGLE-IMAGE ANALYSIS
# ============================================================

def analyze_package_image(
    image_bytes,
    filename,
    mime_type="image/jpeg"
):

    quality = analyze_image(
        image_bytes
    )

    if not quality.get("can_process", False):

        return {
            "success": False,
            "quality": quality,
            "error": quality.get(
                "recommendation",
                "Image rejected. Please upload a clearer photograph."
            )
        }

    (
        product_data,
        detections,
        detection_error
    ) = run_parallel_analysis(
        image_bytes,
        mime_type,
        filename
    )

    return {
        "success": True,
        "quality": quality,
        "product_data": product_data,
        "detections": detections,
        "detection_error": detection_error,
        "image_bytes": image_bytes,
        "filename": filename,
        "mime_type": mime_type
    }


# ============================================================
# RULE EVALUATION AND PRIORITY CLASSIFICATION
# ============================================================

def evaluate_package(
    product_data,
    inspection_mode="Single Image Inspection"
):
    """Evaluate package evidence separately from legal-source verification."""

    results = evaluate_rules(
        product_data,
        as_of_date=date.today().isoformat(),
        inspection_context={
            "product_category": product_data.get("product_category", ""),
            "package_type": product_data.get("package_type", ""),
            "inspection_mode": inspection_mode
        }
    )

    groups = get_rule_groups(results)
    critical = groups["critical"]
    date_advisories = groups["date_advisory"]
    applicability_items = groups["applicability"]

    # These are package/evidence findings, not unverified legal citations.
    product_review_items = (
        groups["minor"] + critical
    )

    if critical:
        priority = "PRIORITY 1 — CRITICAL DATE REVIEW"
    elif groups["minor"]:
        priority = "PRIORITY 2 — PACKAGE EVIDENCE REVIEW"
    else:
        priority = "PRIORITY 3 — AUTOMATED SCREENING PASSED"

    summary = generate_summary(results)
    summary["human_review_required"] = bool(product_review_items)
    summary["total_rules"] = len([
        item for item in results
        if not str(item.get("rule_id", "")).startswith("X-")
    ])
    summary["passed"] = len(groups["passed"])
    summary["needs_review"] = len(product_review_items)
    summary["date_advisory_count"] = len(date_advisories)
    summary["applicability_review_count"] = len(applicability_items)
    summary["legal_verification_pending_count"] = len(groups["unverified"])
    summary["tier"] = (
        "CRITICAL DATE REVIEW" if priority.startswith("PRIORITY 1")
        else "PACKAGE EVIDENCE REVIEW" if priority.startswith("PRIORITY 2")
        else "AUTOMATED SCREENING PASSED"
    )

    if priority.startswith("PRIORITY 3"):
        message = (
            "Automated field screening passed. No package-level issue "
            "requiring another inspection was identified."
        )
        if groups["unverified"]:
            message += (
                " The associated legal references remain draft or "
                "unverified and require authorized legal verification."
            )
        if date_advisories:
            message += (
                " A Best Before date advisory is present; it is not "
                "being treated as an expiry or automatic safety finding."
            )
    else:
        message = (
            "The inspection identified package evidence that should be "
            "checked before an enforcement decision."
        )

    summary["message"] = message

    # Patram verification gate: a scan the gate did not verify is never shown as "passed".
    if patram_enabled():
        _trust = st.session_state.get("lm_last_trust_report") or {}
        if _trust.get("verdict") != "VERIFIED" and priority.startswith("PRIORITY 3"):
            priority = "PRIORITY 2 — HUMAN REVIEW REQUIRED (VERIFICATION GATE)"
            summary["human_review_required"] = True
            summary["tier"] = "HUMAN REVIEW REQUIRED"
            summary["message"] = (
                "The verification gate did not clear this scan: "
                + "; ".join(_trust.get("reasons", [])[:4]) + "."
            )
        elif _trust.get("verdict") == "VERIFIED" and priority.startswith("PRIORITY 2"):
            # Gate cleared: legacy minor advisories (e.g. relative best-before) are reference only.
            priority = "PRIORITY 3 — VERIFICATION GATE CLEARED"
            summary["human_review_required"] = False
            summary["tier"] = "AUTOMATED SCREENING PASSED"
            summary["message"] = (
                "Verification gate cleared: all mandatory declarations were read, "
                "independently confirmed and passed the checks."
            )

    return {
        "results": results,
        "summary": summary,
        "critical_results": critical,
        "human_review_results": product_review_items,
        "date_advisory_results": date_advisories,
        "applicability_review_results": applicability_items,
        "priority": priority,
        "rule_groups": groups,
        "legal_reference_verification_count": len(groups["unverified"])
    }


# ============================================================
# INSPECTION RECORD CREATION
# ============================================================

def create_inspection_record(
    product_data,
    evaluation,
    image_bytes,
    inspection_id=None,
    processing_seconds=0,
    inspection_mode="Single Image Inspection"
):

    now = datetime.now()

    if not inspection_id:
        inspection_id = (
            "INS-" + now.strftime("%Y%m%d-%H%M%S-%f")
        )

    summary = evaluation["summary"]

    record = {
        "inspection_id": inspection_id,
        "date_time": now.strftime("%d-%m-%Y %H:%M:%S"),

        "product_name": product_data.get(
            "product_name",
            "NOT FOUND"
        ),

        "mrp": product_data.get(
            "mrp",
            "NOT FOUND"
        ),

        "net_quantity": product_data.get(
            "net_quantity",
            "NOT FOUND"
        ),

        "total_checks": summary.get(
            "total_rules",
            0
        ),

        "passed": summary.get(
            "passed",
            0
        ),

        "needs_review": summary.get(
            "needs_review",
            0
        ),

        "status": evaluation["priority"],

        "processing_seconds": processing_seconds,

        "image_blob": image_bytes,
        "inspection_mode": inspection_mode,
        "evidence_json": json.dumps(
            product_data,
            ensure_ascii=False,
            default=str
        ),
        "rule_results_json": json.dumps(
            evaluation.get("results", []),
            ensure_ascii=False,
            default=str
        )
    }

    return record
# ============================================================
# PRELIMINARY NOTICE GENERATOR
# ============================================================

def make_notice_html(
    record,
    product_data,
    results,
    annotated_image,
    inspection_timestamp
):

    flagged = [
        item for item in results
        if (
            item.get("human_review_required")
            or item.get("field_check_status") in {
                "EXPIRED",
                "DATE_INCONSISTENCY",
                "NOT_FOUND",
                "INCOMPLETE",
                "UNCLEAR"
            }
        )
        and not str(
            item.get("rule_id", "")
        ).startswith("X-")
    ]

    image_buffer = io.BytesIO()

    annotated_image.save(
        image_buffer,
        format="PNG"
    )

    image_b64 = base64.b64encode(
        image_buffer.getvalue()
    ).decode("ascii")

    def safe(value):

        return html.escape(
            str(
                value if value not in (None, "")
                else "Not extracted"
            )
        )

    rows = "".join(
        "<tr>"
        f"<td>{safe(item.get('rule_id'))}</td>"
        f"<td>{safe(item.get('rule_name'))}</td>"
        f"<td>{safe(item.get('legal_source'))}</td>"
        f"<td>{safe(item.get('field_check_status'))}</td>"
        f"<td>{safe(item.get('explanation'))}</td>"
        "</tr>"
        for item in flagged
    )

    if not rows:

        rows = (
            "<tr><td colspan='5'>"
            "No rule findings were flagged by the configured screening."
            "</td></tr>"
        )

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>LegalMetrix AI — Preliminary Draft</title>
<style>
body {
    font-family: Arial, sans-serif;
    margin: 32px;
    color: #17202a;
}
table {
    border-collapse: collapse;
    width: 100%;
    margin: 16px 0;
}
th, td {
    border: 1px solid #999;
    padding: 8px;
    text-align: left;
    vertical-align: top;
}
.draft {
    padding: 14px;
    background: #fff4d6;
    border: 1px solid #d9a400;
    font-weight: bold;
}
img {
    max-width: 100%;
    border: 1px solid #aaa;
}
</style>
</head>
<body>
<div class="draft">
DRAFT FOR AUTHORIZED OFFICER REVIEW ONLY.
NOT AN ISSUED NOTICE, FINAL FINDING, SEIZURE ORDER OR PROSECUTION.
</div>
<h1>Preliminary Legal Metrology Inspection Draft</h1>
<p>
<b>Inspection ID:</b> {safe(record.get("inspection_id"))}<br>
<b>Inspection time:</b> {safe(inspection_timestamp)}
</p>
<h2>Package information</h2>
<table>
<tr><th>Product</th><td>{safe(product_data.get("product_name"))}</td></tr>
<tr><th>Manufacturer / Marketer</th>
<td>{safe(product_data.get("manufacturer_marketer") or product_data.get("manufacturer"))}</td></tr>
<tr><th>Manufacturer address</th><td>{safe(product_data.get("manufacturer_address"))}</td></tr>
<tr><th>Batch number</th><td>{safe(product_data.get("batch_number"))}</td></tr>
<tr><th>MRP</th><td>{safe(product_data.get("mrp"))}</td></tr>
<tr><th>Net quantity</th><td>{safe(product_data.get("net_quantity"))}</td></tr>
</table>
<h2>Preliminary observations requiring verification</h2>
<table>
<tr>
<th>Rule</th><th>Check</th><th>Reference</th>
<th>Screen result</th><th>Explanation</th>
</tr>
{rows}
</table>
<h2>Annotated package image</h2>
<img src="data:image/png;base64,{image_b64}" alt="Annotated package">
<h2>Officer verification</h2>
<p>
Verify the original package, applicable legal provisions,
amendments, product category, exemptions, responsible person,
and available evidence before taking any enforcement action.
</p>
<p>Officer: __________________________</p>
<p>Designation: _______________________</p>
<p>Signature: _________________________</p>
<p>Date: _____________________________</p>
<p>
This is an editable AI-generated preliminary draft.
It must be reviewed and approved by an authorized officer.
</p>
</body>
</html>
"""


# ============================================================
# E-COMMERCE LISTING DECLARATION CHECKLIST
# ============================================================

def build_listing_evidence_checklist(extracted):

    fields = {
        "Product name": "product_name",
        "MRP": "mrp",
        "Net quantity": "net_quantity",
        "Country of origin": "country_of_origin",
        "Manufacturer": "manufacturer",
        "Manufacturer address": "manufacturer_address",
        "Importer": "importer",
        "Importer address": "importer_address",
        "Packer": "packer",
        "Packer address": "packer_address",
        "Consumer care": "consumer_care",
        "Manufacturing date": "manufacturing_date",
        "Expiry date": "expiry_date",
        "Best before": "best_before"
    }

    rows = []

    for label, key in fields.items():

        value = extracted.get(key, "NOT FOUND")

        normalized = str(value or "").strip().upper()

        if normalized in {
            "", "NOT FOUND", "NOT AVAILABLE", "N/A"
        }:
            status = "NOT FOUND"

        elif normalized in {
            "UNCERTAIN", "UNKNOWN", "UNREADABLE",
            "ILLEGIBLE", "NOT CLEAR"
        }:
            status = "UNCLEAR"

        else:
            status = "FOUND"

        rows.append({
            "Declaration": label,
            "Status": status,
            "Extracted value": value
        })

    return rows


# ============================================================
# MULTI-ANGLE INSPECTION
# ============================================================

def run_multi_angle_inspection(uploaded_views):

    if len(uploaded_views) < 2:
        raise ValueError(
            "Multi-angle inspection requires at least two package views."
        )

    view_extractions = []
    view_results = []

    for item in uploaded_views:

        result = analyze_package_image(
            item["bytes"],
            item["filename"],
            item.get("mime_type", "image/jpeg")
        )

        if not result.get("success"):

            return {
                "success": False,
                "failed_view": item.get("view", "unspecified"),
                "quality": result.get("quality"),
                "error": result.get("error")
            }

        view_extractions.append({
            "view": item.get("view", "unspecified"),
            "filename": item["filename"],
            "product_data": result["product_data"],
            "quality": result["quality"]
        })

        view_results.append({
            **result,
            "view": item.get("view", "unspecified")
        })

    fusion = fuse_packet_extractions(
        view_extractions
    )

    if not fusion.get("automatic_fusion_allowed", False):

        return {
            "success": False,
            "blocked": True,
            "fusion": fusion,
            "view_results": view_results,
            "error": (
                "Package identity mismatch. Automatic evidence "
                "fusion and combined rule evaluation were blocked."
            )
        }

    product_data = fusion["product_data"]

    evaluation = evaluate_package(
        product_data,
        inspection_mode="Multi-Angle Inspection"
    )

    if fusion.get("human_review_required"):

        evaluation["summary"]["human_review_required"] = True

        if not str(
            evaluation["summary"].get("tier", "")
        ).startswith("CRITICAL"):

            evaluation["summary"]["tier"] = (
                "HUMAN REVIEW REQUIRED — MULTI-ANGLE CONFLICT"
            )

        evaluation["priority"] = (
            "PRIORITY 2 — HUMAN REVIEW REQUIRED"
        )

    primary = view_results[0]

    return {
        "success": True,
        "product_data": product_data,
        "fusion": fusion,
        "view_results": view_results,
        "quality": primary["quality"],
        "detections": primary["detections"],
        "detection_error": primary.get("detection_error"),
        "image_bytes": primary["image_bytes"],
        "source_image_hashes": [
            hashlib.sha256(item["bytes"]).hexdigest()
            for item in uploaded_views
        ],
        "evaluation": evaluation
    }


# ============================================================
# SINGLE-IMAGE INSPECTION
# ============================================================

def run_single_inspection(
    image_bytes,
    filename,
    mime_type="image/jpeg"
):

    result = analyze_package_image(
        image_bytes,
        filename,
        mime_type
    )

    if not result.get("success"):
        return result

    evaluation = evaluate_package(
        result["product_data"],
        inspection_mode="Single Image Inspection"
    )

    return {
        **result,
        "evaluation": evaluation,
        "fusion": None,
        "view_results": [result],
        "source_image_hashes": [
            hashlib.sha256(image_bytes).hexdigest()
        ]
    }


# ============================================================
# SAVE COMPLETED INSPECTION
# ============================================================

def save_completed_inspection(
    inspection_result,
    inspection_mode,
    processing_seconds
):

    record = create_inspection_record(
        product_data=inspection_result["product_data"],
        evaluation=inspection_result["evaluation"],
        image_bytes=inspection_result["image_bytes"],
        processing_seconds=processing_seconds,
        inspection_mode=inspection_mode
    )

    record["status"] = inspection_result["evaluation"]["priority"]

    save_inspection(record)

    return record
# ============================================================
# BULK IMAGE VALIDATION
# ============================================================

MAX_BULK_IMAGES = 50
MAX_SINGLE_IMAGE_BYTES = 8 * 1024 * 1024
MAX_TOTAL_IMAGE_BYTES = 200 * 1024 * 1024
MAX_IMAGE_PIXELS = 25_000_000

SUPPORTED_IMAGE_EXTENSIONS = (
    ".jpg",
    ".jpeg",
    ".png",
    ".webp"
)


def validate_bulk_zip(zip_bytes):

    """Safely validate and extract supported images from a ZIP."""

    image_items = []
    total_uncompressed = 0

    try:

        archive_buffer = io.BytesIO(zip_bytes)

        with zipfile.ZipFile(archive_buffer, "r") as archive:

            entries = []

            for info in archive.infolist():

                if info.is_dir():
                    continue

                name = info.filename.replace("\\", "/")
                path = Path(name)

                if ".." in path.parts or path.is_absolute():
                    continue

                if name.startswith("__MACOSX/"):
                    continue

                if path.name.startswith("."):
                    continue

                if name.lower().endswith(SUPPORTED_IMAGE_EXTENSIONS):
                    entries.append(info)

            if not entries:
                raise ValueError(
                    "No supported images were found in the ZIP file."
                )

            if len(entries) > MAX_BULK_IMAGES:
                raise ValueError(
                    f"The ZIP contains {len(entries)} images. "
                    f"The maximum is {MAX_BULK_IMAGES}."
                )

            for info in entries:

                if info.file_size > MAX_SINGLE_IMAGE_BYTES:
                    raise ValueError(
                        f"{info.filename} exceeds the 8 MB image limit."
                    )

                total_uncompressed += info.file_size

                if total_uncompressed > MAX_TOTAL_IMAGE_BYTES:
                    raise ValueError(
                        "The combined uncompressed image size "
                        "exceeds 200 MB."
                    )

                image_bytes = archive.read(info)

                if not image_bytes:
                    continue

                try:

                    with Image.open(io.BytesIO(image_bytes)) as image:
                        image.verify()

                    with Image.open(io.BytesIO(image_bytes)) as image:

                        width, height = image.size

                        if width * height > MAX_IMAGE_PIXELS:
                            raise ValueError(
                                f"{info.filename} exceeds the "
                                "25-megapixel image limit."
                            )

                except Exception as error:
                    raise ValueError(
                        f"Invalid image {info.filename}: {error}"
                    )

                extension = Path(info.filename).suffix.lower()

                mime_type = {
                    ".jpg": "image/jpeg",
                    ".jpeg": "image/jpeg",
                    ".png": "image/png",
                    ".webp": "image/webp"
                }.get(extension, "image/jpeg")

                image_items.append({
                    "filename": Path(info.filename).name,
                    "bytes": image_bytes,
                    "mime_type": mime_type
                })

    except zipfile.BadZipFile:
        raise ValueError(
            "The uploaded file is not a valid ZIP archive."
        )

    return image_items


# ============================================================
# PROCESS ONE WAREHOUSE IMAGE
# ============================================================

def process_warehouse_image(item, index):

    started = time.perf_counter()

    try:

        result = run_single_inspection(
            item["bytes"],
            item["filename"],
            item["mime_type"]
        )

        if not result.get("success"):
            return {
                "filename": item["filename"],
                "status": "IMAGE QUALITY REJECTED",
                "error": result.get("error"),
                "quality": result.get("quality"),
                "image_bytes": item["bytes"],
                "product_name": "Not extracted"
            }

        elapsed = round(
            time.perf_counter() - started,
            2
        )

        inspection_id = (
            "BULK-"
            + datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            + f"-{index + 1:02d}"
        )

        record = create_inspection_record(
            product_data=result["product_data"],
            evaluation=result["evaluation"],
            image_bytes=item["bytes"],
            inspection_id=inspection_id,
            processing_seconds=elapsed,
            inspection_mode="Bulk Warehouse Inspection"
        )

        save_inspection(record)

        return {
            "filename": item["filename"],
            "status": result["evaluation"]["priority"],
            "product_name": result["product_data"].get(
                "product_name",
                "NOT FOUND"
            ),
            "inspection_id": inspection_id,
            "product_data": result["product_data"],
            "detections": result["detections"],
            "quality": result["quality"],
            "evaluation": result["evaluation"],
            "image_bytes": item["bytes"],
            "record": record
        }

    except Exception as error:

        return {
            "filename": item["filename"],
            "status": "PROCESSING FAILED",
            "error": str(error),
            "image_bytes": item["bytes"],
            "product_name": "Not extracted"
        }


# ============================================================
# E-COMMERCE SCREENSHOT / URL AUDIT
# ============================================================

def run_ecommerce_url_audit(url):

    """Keep retrieval success separate from legal evaluation."""

    retrieval = audit_listing_url(url)

    if not retrieval.get("audited"):
        return {
            "success": False,
            "retrieval": retrieval,
            "error": retrieval.get("message")
        }

    extracted = run_gemini_listing_extraction(
        retrieval.get("page_text", ""),
        retrieval.get("structured_data", [])
    )

    return {
        "success": True,
        "retrieval": retrieval,
        "extracted": extracted,
        "checklist": build_listing_evidence_checklist(extracted)
    }


def run_ecommerce_screenshot_audit(
    image_bytes,
    mime_type="image/jpeg"
):

    quality = analyze_image(image_bytes)

    if not quality.get("can_process", False):
        return {
            "success": False,
            "quality": quality,
            "error": quality.get("recommendation")
        }

    extracted = run_gemini_listing_image_extraction(
        image_bytes,
        mime_type
    )

    return {
        "success": True,
        "quality": quality,
        "extracted": extracted,
        "checklist": build_listing_evidence_checklist(extracted)
    }


# ============================================================
# CONSUMER PRICE-COMPARISON SEARCH LINKS
# ============================================================

def marketplace_search_links(product_name):

    """
    These are marketplace search links, not verified live prices.
    """

    query = quote_plus(
        str(product_name or "").strip()
    )

    if not query:
        return []

    return [
        {
            "Marketplace": "Amazon India",
            "Search URL": f"https://www.amazon.in/s?k={query}"
        },
        {
            "Marketplace": "Flipkart",
            "Search URL": f"https://www.flipkart.com/search?q={query}"
        },
        {
            "Marketplace": "Blinkit",
            "Search URL": f"https://blinkit.com/s/?q={query}"
        }
    ]


# ============================================================
# RULE VERSION MANAGEMENT
# ============================================================

def get_version_manager():

    """Import the version manager when its screen is opened."""

    import version_manager

    return version_manager


def load_rule_version_history():

    manager = get_version_manager()

    return manager.get_all_version_history()


# ============================================================
# INSPECTION STATUS HELPERS
# ============================================================

def get_rule_groups(results):

    """Group package-check outcomes and legal verification independently."""

    groups = {
        "passed": [],
        "minor": [],
        "critical": [],
        "unverified": [],
        "date_advisory": [],
        "applicability": []
    }

    for item in results:

        if str(item.get("rule_id", "")).startswith("X-"):
            continue

        triage = str(item.get("triage", "")).upper()

        field_status = str(
            item.get("field_check_status", "")
        ).upper()

        # Legal verification is independent of field-check results.
        # A passing declaration may also have an unverified reference.
        if (
            item.get("verification_required")
            or item.get("legal_verification_pending")
        ):
            groups["unverified"].append(item)

        if (
            triage == "CRITICAL_DATE_REVIEW"
            or field_status in {"EXPIRED", "DATE_INCONSISTENCY"}
        ):
            groups["critical"].append(item)

        elif (
            field_status == "BEST_BEFORE_DATE_PASSED"
            or item.get("best_before_status") == "BEST_BEFORE_DATE_PASSED"
            or triage == "DATE_QUALITY_ADVISORY"
        ):
            groups["date_advisory"].append(item)

        elif (
            field_status == "APPLICABILITY_REVIEW"
            or triage == "LEGAL_APPLICABILITY_REVIEW"
        ):
            groups["applicability"].append(item)

        elif (
            field_status in {
                "PASS", "PASSED", "COMPLIANT", "FOUND", "OK"
            }
            or triage == "AUTOMATED_CHECK_PASSED"
        ):
            groups["passed"].append(item)

        elif (
            triage == "MINOR_TECHNICAL_DEFICIENCY"
            or field_status not in {
                "PASS", "PASSED", "COMPLIANT", "FOUND", "OK"
            }
        ):
            groups["minor"].append(item)

    return groups
# ============================================================
# END OF PART 2 OF 8
# PART 3: SESSION STATE, NAVIGATION AND HOME PAGE
# ============================================================
# ============================================================
# PART 3 OF 8
# SESSION STATE, NAVIGATION, HOME AND INSPECTOR SCREEN
# ============================================================


# ------------------------------------------------------------
# SESSION STATE
# ------------------------------------------------------------

SESSION_DEFAULTS = {
    "inspector_analysis_result": None,
    "consumer_analysis_result": None,
    "bulk_results": [],
    "bulk_image_items": [],
    "consumer_zoom": 1.0,
    "consumer_speech_enabled": False,
    "upload_key": 0,
    "consumer_upload_key": 0,
    "ecommerce_upload_key": 0,
    "bulk_upload_key": 0,
    "manual_baseline": 15.0,
    "inspector_url_image": None
}

for key, value in SESSION_DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value
# ------------------------------------------------------------
# FRONT END — TOP NAVIGATION, HOME PAGE AND INSPECTOR HUB
# Design only: every backend feature below this block is unchanged.
# ------------------------------------------------------------

def render_html(markup):
    """Render HTML safely (flattened so Markdown never shows it as code)."""
    flattened = " ".join(
        line.strip()
        for line in str(markup).splitlines()
        if line.strip()
    )

    st.markdown(flattened, unsafe_allow_html=True)


def lm_svg(inner, size=26):
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="1.7" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true">{inner}</svg>'
    )


LM_ICON_PATHS = {
    "inspector": (
        '<path d="M7 5.5c0-1.7 1.4-3 3-3s3 1.3 3 3"/><circle cx="10" cy="8.5" r="2.6"/>'
        '<path d="M4 20c0-3.4 2.7-6 6-6"/><circle cx="16.5" cy="15.5" r="3"/>'
        '<path d="M18.8 17.8L21 20"/>'
    ),
    "consumer": (
        '<circle cx="9" cy="8" r="3.2"/><path d="M3 20c0-3.5 2.7-6 6-6s6 2.5 6 6"/>'
        '<path d="M17 8.5a3 3 0 0 1 0 5M19.5 6.5a6 6 0 0 1 0 9"/>'
    ),
    "analytics": (
        '<path d="M4 20V13M10 20V8M16 20v-6M3 20h18"/><path d="M4 9l5-4 4 3 7-5"/>'
    ),
    "legal": (
        '<path d="M14 4l6 6-3 3-6-6 3-3z"/><path d="M11 7l-7 7 3 3 7-7"/><path d="M3 21h10"/>'
    ),
    "scan": (
        '<path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3"/>'
        '<rect x="8" y="9" width="8" height="6" rx="1.2"/><circle cx="12" cy="12" r="1.4"/>'
    ),
    "cubes": (
        '<path d="M12 3l4 2.3v4.4L12 12 8 9.7V5.3L12 3z"/>'
        '<path d="M6 12l4 2.3v4.4L6 21l-4-2.3v-4.4L6 12zM18 12l4 2.3v4.4L18 21l-4-2.3v-4.4L18 12z"/>'
    ),
    "folder": (
        '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7z"/>'
        '<path d="M3 11h18"/>'
    ),
    "globe": (
        '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>'
    ),
}


def lm_icon_tile(name, size=54):
    return (
        f'<div style="width:{size}px;height:{size}px;flex:0 0 {size}px;border-radius:14px;'
        f'background:#D5F0EA;color:#0B5F5B;display:flex;align-items:center;'
        f'justify-content:center;">{lm_svg(LM_ICON_PATHS[name])}</div>'
    )


LM_HERO_IMAGE_B64 = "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"


# ------------------------------------------------------------
# NAVIGATION CALLBACKS
# ------------------------------------------------------------

LM_HUB = {
    "single": {
        "tool": "Single / Multi-Angle Inspection",
        "mode": "Single Image Inspection",
        "title": "Single Image Scan",
        "desc": "Verify a single product label photo for mandatory declarations.",
        "button": "Launch Scanner",
        "icon": "scan",
    },
    "multi": {
        "tool": "Single / Multi-Angle Inspection",
        "mode": "Multi-Angle Inspection",
        "title": "Multi-Side 360° Packet",
        "desc": "Combine Front, Back, and Side photos into one unified package audit.",
        "button": "Launch Multi-Scan",
        "icon": "cubes",
    },
    "bulk": {
        "tool": "Bulk Warehouse Inspection",
        "mode": None,
        "title": "Bulk Warehouse Batch",
        "desc": "Upload multiple warehouse photos at once with automated priority triage.",
        "button": "Launch Batch Audit",
        "icon": "folder",
    },
    "url": {
        "tool": "E-commerce Listing Audit",
        "mode": None,
        "title": "E-Commerce URL Audit",
        "desc": "Check online marketplace listings for mandatory declaration compliance.",
        "button": "Launch URL Audit",
        "icon": "globe",
    },
}


def lm_goto(page):
    """Button callback: open another page."""
    st.session_state["pending_main_navigation"] = page


def lm_launch(choice):
    """Button callback: open one inspector workflow."""
    st.session_state["inspector_hub_choice"] = choice

    mode = LM_HUB[choice]["mode"]

    if mode:
        st.session_state["inspector_image_mode"] = mode


def lm_back_to_hub():
    st.session_state["inspector_hub_choice"] = None


# ------------------------------------------------------------
# MAIN NAVIGATION (TOP PILL BAR)
# ------------------------------------------------------------

PAGES = [
    "Home",
    "Inspector Mode",
    "Consumer Mode",
    "Inspection History",
    "Reports & Analytics",
    "AI Legal Assistant",
    "User Manual",
    "Settings"
]

NAV_LABELS = {
    "Home": ":material/home: Home",
    "Inspector Mode": ":material/search: Inspector Mode",
    "Consumer Mode": ":material/group: Everyday Consumer Mode",
    "Inspection History": ":material/history: Inspection History",
    "Reports & Analytics": ":material/pie_chart: Compliance Analytics",
    "AI Legal Assistant": ":material/gavel: AI Legal Assistant",
    "User Manual": ":material/menu_book: User Manual",
    "Settings": ":material/settings: Settings",
}

# Apply pending navigation before creating the radio widget.
if "pending_main_navigation" in st.session_state:
    st.session_state["legalmetrix_main_navigation"] = (
        st.session_state.pop("pending_main_navigation")
    )

# ------------------------------------------------------------
# ACCESS CODE (protects a public link and your Gemini quota)
# Set APP_ACCESS_CODE as a secret/environment variable to switch it on.
# ------------------------------------------------------------

import hmac

_ACCESS_CODE = os.getenv("APP_ACCESS_CODE", "").strip()

if _ACCESS_CODE and not st.session_state.get("lm_access_granted"):

    render_html("""
    <div class="lm-brand">
        <span class="lm-brand-name">LegalMetrix AI</span>
        <span class="lm-brand-tag">Legal Metrology &middot; Packaged Commodity Compliance</span>
    </div>
    """)

    _gate_left, _gate_middle, _gate_right = st.columns([1, 1.2, 1])

    with _gate_middle:

        st.subheader("Enter access code")

        st.caption(
            "This demo is protected. Enter the access code shared with you."
        )

        _failed = st.session_state.get("lm_failed_attempts", 0)

        if _failed >= 5:

            st.error(
                "Too many incorrect attempts. Please refresh the page "
                "and try again later."
            )

            st.stop()

        _entered = st.text_input(
            "Access code",
            type="password",
            key="lm_access_input"
        )

        if st.button("Open LegalMetrix AI", type="primary", key="lm_access_button"):

            if hmac.compare_digest(_entered.strip(), _ACCESS_CODE):

                st.session_state["lm_access_granted"] = True

                st.rerun()

            else:

                st.session_state["lm_failed_attempts"] = _failed + 1

                time.sleep(1)

                st.error("Incorrect access code.")

    st.stop()


render_html("""
<div class="lm-brand">
    <span class="lm-brand-name">LegalMetrix AI</span>
    <span class="lm-brand-tag">Legal Metrology &middot; Packaged Commodity Compliance</span>
</div>
""")

with st.container(key="lm_nav"):

    selected_page = st.radio(
        "Main navigation",
        PAGES,
        key="legalmetrix_main_navigation",
        horizontal=True,
        label_visibility="collapsed",
        format_func=lambda page: NAV_LABELS.get(page, page)
    )

consumer_mode = selected_page == "Consumer Mode"

inspector_tool = None

# Arriving at Inspector Mode from another page always starts at the hub.
if st.session_state.get("lm_previous_page") != selected_page:

    if selected_page == "Inspector Mode":
        st.session_state["inspector_hub_choice"] = None

    st.session_state["lm_previous_page"] = selected_page

st.session_state.app_view_mode = (
    "Everyday Consumer Mode"
    if consumer_mode
    else "Inspector Enforcement Mode"
)


# ------------------------------------------------------------
# HOME PAGE
# ------------------------------------------------------------

if selected_page == "Home":

    hero_text, hero_art = st.columns(
        [1.12, 1],
        gap="large",
        vertical_alignment="center"
    )

    with hero_text:

        render_html("""
        <div class="lm-headline">
            Verify Every Product Label<br>with Evidence &amp; Clarity
        </div>
        <div class="lm-lead">
            AI reads the declarations on packaged food, screens them against
            Legal Metrology rules and flags what needs a human decision, so
            inspectors and everyday shoppers can act with confidence.
        </div>
        """)

        button_a, button_b, _spare = st.columns([1.05, 1.15, 0.5])

        with button_a:

            st.button(
                "Launch Inspector Mode",
                type="primary",
                use_container_width=True,
                key="home_open_inspector",
                on_click=lm_goto,
                args=("Inspector Mode",)
            )

        with button_b:

            st.button(
                "Everyday Consumer Scan",
                use_container_width=True,
                key="home_open_consumer",
                on_click=lm_goto,
                args=("Consumer Mode",)
            )

    with hero_art:

        with st.container(key="lm_hero_art"):

            render_html(
                f'''
                <img src="data:image/jpeg;base64,{LM_HERO_IMAGE_B64}"
                     style="width:100%;display:block;"
                     alt="Product label verification">
                '''
            )

    st.markdown("")
    st.markdown("")

    home_cards = [
        (
            "lm_fcard_inspector", "inspector",
            "Inspector Hub",
            "(Single, Multi-Side, Bulk, URL)",
            "Inspector Mode"
        ),
        (
            "lm_fcard_consumer", "consumer",
            "Everyday Consumer Mode",
            "(Quick Scan &amp; AI Voice)",
            "Consumer Mode"
        ),
        (
            "lm_fcard_history", "analytics",
            "Inspection History &amp; Analytics",
            "(Audit Records &amp; Compliance Data)",
            "Inspection History"
        ),
        (
            "lm_fcard_legal", "legal",
            "AI Legal Assistant &amp; Manual",
            "(Expert Rules Guidance &amp; User Guide)",
            "AI Legal Assistant"
        ),
    ]

    card_columns = st.columns(4, gap="medium")

    for column, (card_key, icon, title, subtitle, target) in zip(
        card_columns,
        home_cards
    ):

        with column:

            with st.container(key=card_key):

                render_html(
                    f"""
                    <div style="margin-bottom:18px;">{lm_icon_tile(icon)}</div>
                    <div style="font-size:17px;font-weight:700;color:#121719;line-height:1.3;">{title}</div>
                    <div style="font-size:13.5px;color:#3F4B4A;margin-top:6px;line-height:1.5;">{subtitle}</div>
                    """
                )

                st.button(
                    "Open →",
                    key=f"lmgo_{card_key}",
                    on_click=lm_goto,
                    args=(target,)
                )

    st.markdown("")

    st.caption(
        "LegalMetrix AI is an inspection-support application. Automated "
        "screening does not establish final legal compliance or replace an "
        "authorized officer's decision."
    )

    st.stop()


# ------------------------------------------------------------
# INSPECTOR ENFORCEMENT HUB
# ------------------------------------------------------------

if selected_page == "Inspector Mode":

    hub_choice = st.session_state.get("inspector_hub_choice")

    if hub_choice not in LM_HUB:

        render_html("""
        <div class="lm-hub-title">
            <h1>Inspector Enforcement Hub</h1>
            <p>Select an inspection workflow to verify packaged commodity compliance.</p>
        </div>
        """)

        _left, hub_middle, _right = st.columns([1, 2.5, 1])

        with hub_middle:

            hub_rows = [("single", "multi"), ("bulk", "url")]

            for row_keys in hub_rows:

                row_columns = st.columns(2, gap="small")

                for column, choice in zip(row_columns, row_keys):

                    info = LM_HUB[choice]

                    with column:

                        with st.container(key=f"lm_hub_{choice}"):

                            render_html(
                                f"""
                                <div style="display:flex;align-items:center;gap:14px;">
                                    {lm_icon_tile(info["icon"], 46)}
                                    <div style="font-size:21px;font-weight:600;color:#0D1414;">{info["title"]}</div>
                                </div>
                                <div style="margin:14px 0 16px;font-size:16px;line-height:1.5;color:#1D2726;">
                                    {info["desc"]}
                                </div>
                                """
                            )

                            st.button(
                                f"{info['button']} →",
                                key=f"lmlaunch_{choice}",
                                on_click=lm_launch,
                                args=(choice,)
                            )

                st.markdown("")

        st.stop()

    # A workflow is open: keep the backend screen below unchanged.

    inspector_tool = LM_HUB[hub_choice]["tool"]

    crumb_back, crumb_label = st.columns(
        [1, 5],
        vertical_alignment="center"
    )

    with crumb_back:

        st.button(
            "← Inspector Hub",
            key="lm_back_to_hub",
            on_click=lm_back_to_hub
        )

    with crumb_label:

        render_html(
            f"""
            <span style="display:inline-block;padding:7px 14px;border-radius:999px;
                         background:#D5F0EA;color:#073F3D;font-size:13px;font-weight:700;">
                {LM_HUB[hub_choice]["title"]}
            </span>
            """
        )




# ------------------------------------------------------------
# CLEAR FINAL VERDICT (presentation of existing extracted data)
# ------------------------------------------------------------

LM_MANDATORY_DECLARATIONS = [
    ("Product name", ["product_name"]),
    ("Maximum Retail Price (MRP)", ["mrp"]),
    ("Net quantity", ["net_quantity"]),
    ("Manufacturer / marketer name",
     ["manufacturer_marketer", "manufacturer", "marketed_by"]),
    ("Manufacturer / marketer address",
     ["manufacturer_address", "marketed_by_address"]),
    ("Manufacturing date", ["manufacturing_date"]),
    ("Expiry date / Best before", ["expiry_date", "best_before"]),
    ("Consumer care details",
     ["consumer_care", "consumer_care_phone", "email"]),
    ("Country of origin", ["country_of_origin"]),
]


def lm_value_present(value):
    text = str(value or "").strip().upper()

    return bool(text) and text not in {
        "NOT FOUND", "NOT AVAILABLE", "N/A", "NONE", "NULL", "UNCERTAIN"
    }


def lm_declaration_present(product_data, label, keys):
    """A declaration counts as present if any of its fields has a value.

    Country of origin is also satisfied when the manufacturer or marketer
    address on the package names India (a domestic product).
    """

    if any(lm_value_present(product_data.get(key)) for key in keys):
        return True

    if label == "Country of origin":

        address_text = " ".join(
            str(product_data.get(key) or "")
            for key in (
                "manufacturer_address",
                "marketed_by_address",
                "manufacturer",
                "manufacturer_marketer",
                "marketed_by",
            )
        ).lower()

        return bool(re.search(r"\bindia\b", address_text))

    return False


def lm_missing_declarations(product_data):
    missing = []

    for label, keys in LM_MANDATORY_DECLARATIONS:

        if not lm_declaration_present(product_data, label, keys):
            missing.append(label)

    return missing


def lm_render_verdict(product_data, evaluation, audience="inspector"):
    """One clear verdict: all mandatory details present = safe."""

    missing = lm_missing_declarations(product_data)

    trust = st.session_state.get("lm_last_trust_report") if patram_enabled() else None
    if trust and trust.get("verdict") != "VERIFIED":
        missing = list(dict.fromkeys(list(missing) + list(trust.get("reasons", []))))

    priority = str((evaluation or {}).get("priority", ""))

    critical_date = priority.startswith("PRIORITY 1")

    minor_notes = (
        (evaluation or {}).get("summary", {}).get("needs_review", 0)
        if priority.startswith("PRIORITY 2") else 0
    )

    if not missing and not critical_date:

        style = "safe"

        if audience == "inspector":
            title = (
                "VERIFIED — NO HUMAN INSPECTION REQUIRED"
                if patram_enabled() else "SAFE — NO INSPECTOR REVIEW REQUIRED"
            )
            body = (
                "All mandatory declarations are present on the package."
            )
            if minor_notes:
                body += (
                    f" {minor_notes} minor advisory note(s) are listed in "
                    "the detailed analysis below for reference only."
                )
        else:
            title = "THIS PRODUCT LOOKS FINE"
            body = (
                "All the important details are printed on the package. "
                "No problem was found."
            )

    else:

        style = "review"

        if audience == "inspector":

            title = "HUMAN REVIEW REQUIRED"

            if missing:
                body = (
                    "Missing or unreadable declarations: "
                    + ", ".join(missing) + "."
                )
            else:
                body = (
                    "A critical date issue was detected. An officer should "
                    "verify the package."
                )

        else:

            title = "PLEASE AVOID THIS PRODUCT FOR NOW"

            if missing:
                body = (
                    "These details are not available on the package: "
                    + ", ".join(missing)
                    + ". Please avoid buying or using it until they are "
                      "verified."
                )
            else:
                body = (
                    "The date information looks wrong. Please check the "
                    "product before using it."
                )

    render_html(
        f"""
        <div class="lm-verdict {style}">
            <div class="lm-v-title">{title}</div>
            <div class="lm-v-body">{html.escape(body)}</div>
        </div>
        """
    )

    cells = []

    for label, keys in LM_MANDATORY_DECLARATIONS:

        present = lm_declaration_present(product_data, label, keys)

        cells.append(
            f'<div class="lm-check {"ok" if present else "no"}">'
            f'<span>{html.escape(label)}</span>'
            f'<span class="lm-chip">{"Present" if present else "Missing"}</span>'
            f'</div>'
        )

    render_html(
        '<div class="lm-checklist">' + "".join(cells) + "</div>"
    )

    if audience == "inspector":
        st.caption(
            "Detailed technical findings follow for reference. "
            "Either an expiry date or a best-before date satisfies the "
            "date requirement."
        )


def lm_camera(label, key):
    """Camera scanner that only starts when the user switches it on."""

    scanner_on = st.toggle(
        "Open live camera scanner",
        key=f"{key}_switch",
        help="The camera starts only when you switch this on."
    )

    if not scanner_on:

        st.caption(
            "Camera is off. Switch it on to scan with your webcam or phone camera."
        )

        return None

    return st.camera_input(label, key=key)


# ------------------------------------------------------------
# ONE-TIME MESSAGES THAT SURVIVE A PAGE REFRESH
# ------------------------------------------------------------

def lm_flash(kind, message):
    st.session_state["lm_flash"] = (kind, message)


def lm_show_flash():
    flash = st.session_state.pop("lm_flash", None)

    if not flash:
        return

    kind, message = flash

    st.toast(message)

    if kind == "success":
        st.success(message)
    elif kind == "warning":
        st.warning(message)
    else:
        st.info(message)



# ------------------------------------------------------------
# COMMON AI AVAILABILITY NOTICE
# ------------------------------------------------------------

def show_ai_configuration_warning():

    if not GEMINI_API_KEY:

        st.warning(
            "Gemini API key is not configured. This page can be "
            "viewed, but AI extraction and AI-generated answers "
            "require GEMINI_API_KEY in the .env file."
        )


# ------------------------------------------------------------
# COMMON INSPECTION RESULT STORAGE
# ------------------------------------------------------------

def store_inspection_result(
    result,
    inspection_mode,
    processing_seconds
):
    """Persist the record and store results in a mode-specific session slot."""

    record = save_completed_inspection(
        result,
        inspection_mode,
        processing_seconds
    )

    image_hashes = result.get("source_image_hashes") or [
        hashlib.sha256(result["image_bytes"]).hexdigest()
    ]

    stored_result = {
        "inspection_id": record["inspection_id"],
        "inspection_date": date.today().isoformat(),
        "inspection_mode": inspection_mode,
        "product_data": result["product_data"],
        "detections": result.get("detections", []),
        "detection_error": result.get("detection_error"),
        "image_bytes": result["image_bytes"],
        "source_image_hashes": image_hashes,
        "upload_sha256": image_hashes[0] if len(image_hashes) == 1 else None,
        "quality": result["quality"],
        "evaluation": result["evaluation"],
        "fusion": result.get("fusion"),
        "view_results": result.get("view_results", []),
        "record": record,
        "processing_seconds": processing_seconds,
        "inspection_timestamp": record["date_time"]
    }

    if inspection_mode == "Consumer Mode":
        st.session_state.consumer_analysis_result = stored_result
    else:
        st.session_state.inspector_analysis_result = stored_result


# ------------------------------------------------------------
# SINGLE / MULTI-ANGLE INSPECTION SCREEN
# ------------------------------------------------------------

if (
    selected_page == "Inspector Mode"
    and inspector_tool == "Single / Multi-Angle Inspection"
):

    st.title("Inspector Package Inspection")

    show_ai_configuration_warning()

    mode = st.radio(
        "Inspection type",
        [
            "Single Image Inspection",
            "Multi-Angle Inspection"
        ],
        horizontal=True,
        key="inspector_image_mode"
    )

    if st.button(
        "Clear Current Image & Start Next Inspection",
        key="reset_single_inspection"
    ):

        st.session_state.inspector_analysis_result = None
        st.session_state.inspector_url_image = None
        st.session_state.upload_key += 1

        st.rerun()

    upload_key = st.session_state.upload_key

    uploaded_views = []

    if mode == "Single Image Inspection":

        upload_col, camera_col = st.columns(2)

        with upload_col:

            uploaded = st.file_uploader(
                "Upload package photograph",
                type=["jpg", "jpeg", "png", "webp"],
                key=f"inspector_single_{upload_key}"
            )

        with camera_col:

            camera = lm_camera(
                "Capture package photograph",
                f"inspector_camera_{upload_key}"
            )

        chosen = camera if camera is not None else uploaded

        st.markdown("**Or import a direct product image URL**")

        image_url = st.text_input(
            "Product image URL",
            placeholder="https://example.com/product.jpg",
            key=f"inspector_direct_image_url_{upload_key}"
        )

        if st.button(
            "Import product image URL",
            key=f"inspector_import_image_url_{upload_key}"
        ):

            if not image_url.strip():

                st.warning("Enter an image URL.")

            else:

                try:

                    image_bytes, mime_type, extension = (
                        fetch_product_image_url(
                            image_url.strip()
                        )
                    )

                    st.session_state["inspector_url_image"] = {
                        "bytes": image_bytes,
                        "mime_type": mime_type,
                        "filename": "imported_product" + extension
                    }

                    st.success("Product image imported.")

                except Exception as error:

                    st.session_state["inspector_url_image"] = None

                    st.error(
                        f"Image import failed: {error}"
                    )

        if chosen is not None:

            uploaded_views.append({
                "view": "front",
                "filename": chosen.name,
                "bytes": chosen.getvalue(),
                "mime_type": chosen.type or "image/jpeg"
            })

        else:

            url_image = st.session_state.get(
                "inspector_url_image"
            )

            if url_image:

                uploaded_views.append({
                    "view": "front",
                    "filename": url_image["filename"],
                    "bytes": url_image["bytes"],
                    "mime_type": url_image["mime_type"]
                })

    else:

        st.info(
            "Upload at least two photographs of the SAME physical "
            "package. Different views should capture different "
            "declarations."
        )

        front = st.file_uploader(
            "1. Front view",
            type=["jpg", "jpeg", "png", "webp"],
            key=f"multi_front_{upload_key}"
        )

        back = st.file_uploader(
            "2. Back view",
            type=["jpg", "jpeg", "png", "webp"],
            key=f"multi_back_{upload_key}"
        )

        side = st.file_uploader(
            "3. Side, seal or bottom view",
            type=["jpg", "jpeg", "png", "webp"],
            key=f"multi_side_{upload_key}"
        )

        for view_name, uploaded in [
            ("front", front),
            ("back", back),
            ("side", side)
        ]:

            if uploaded is not None:

                uploaded_views.append({
                    "view": view_name,
                    "filename": uploaded.name,
                    "bytes": uploaded.getvalue(),
                    "mime_type": uploaded.type or "image/jpeg"
                })

    # Display previews.

    if uploaded_views:

        preview_cols = st.columns(
            len(uploaded_views)
        )

        for index, item in enumerate(uploaded_views):

            with preview_cols[index]:

                st.image(
                    item["bytes"],
                    caption=item["view"].upper(),
                    use_container_width=True
                )

    enough_images = (
        len(uploaded_views) == 1
        if mode == "Single Image Inspection"
        else len(uploaded_views) >= 2
    )

    if (
        mode == "Multi-Angle Inspection"
        and len(uploaded_views) == 1
    ):

        st.warning(
            "Upload at least two views before starting "
            "multi-angle inspection."
        )

    if enough_images:

        if st.button(
            "Analyze Product",
            type="primary",
            key="run_inspector_analysis"
        ):

            if not GEMINI_API_KEY:

                st.error(
                    "Add GEMINI_API_KEY to your .env file "
                    "before starting AI inspection."
                )

                st.stop()

            started = time.perf_counter()

            try:

                with st.spinner(
                    "Please wait — analysing the package. This usually takes 10 to 25 seconds..."
                ):

                    if mode == "Single Image Inspection":

                        item = uploaded_views[0]

                        result = run_single_inspection(
                            item["bytes"],
                            item["filename"],
                            item["mime_type"]
                        )

                        if not result.get("success"):

                            st.error(
                                result.get("error")
                            )

                            st.json(
                                result.get("quality", {})
                            )

                            st.stop()

                    else:

                        result = run_multi_angle_inspection(
                            uploaded_views
                        )

                        if not result.get("success"):

                            st.error(
                                result.get("error")
                            )

                            if result.get("fusion"):

                                st.subheader(
                                    "Package identity and evidence conflicts"
                                )

                                st.json(
                                    result["fusion"]
                                )

                            if result.get("quality"):

                                st.json(
                                    result["quality"]
                                )

                            st.stop()

                elapsed = round(
                    time.perf_counter() - started,
                    2
                )

                store_inspection_result(
                    result,
                    mode,
                    elapsed
                )

                st.success(
                    "Inspection completed and saved to history."
                )

                st.rerun()

            except Exception as error:

                st.error(
                    "Inspection could not be completed."
                )

                st.exception(error)


# ============================================================
# END OF PART 3 OF 8
# ============================================================
# CONSUMER MODE — COMPLETE UPLOAD AND RESULTS
# ============================================================

def normalize_display_value(value):

    if value is None:
        return "Not available"

    value = str(value).strip()

    if not value or value.upper() in {
        "NOT FOUND", "NOT AVAILABLE", "N/A", "NONE", "NULL"
    }:
        return "Not available"

    return value


def parse_consumer_quantity(value):

    text = str(value or "").strip().lower()

    match = re.search(
        r"(\d+(?:\.\d+)?)\s*"
        r"(kg|g|mg|l|ml|litre|liter|litres|liters|pcs|pieces)?",
        text
    )

    if not match:
        return None, None

    amount = float(match.group(1))
    unit = match.group(2) or ""

    if unit == "kg":
        return amount * 1000, "g"

    if unit == "mg":
        return amount / 1000, "g"

    if unit == "g":
        return amount, "g"

    if unit in {"l", "litre", "liter", "litres", "liters"}:
        return amount * 1000, "ml"

    if unit == "ml":
        return amount, "ml"

    if unit in {"pcs", "pieces"}:
        return amount, "pieces"

    return amount, None


def calculate_consumer_unit_price(mrp, quantity):

    price_match = re.search(
        r"(\d+(?:,\d{3})*(?:\.\d{1,2})?)",
        str(mrp or "")
    )

    if not price_match:
        return None

    price = float(
        price_match.group(1).replace(",", "")
    )

    amount, unit = parse_consumer_quantity(quantity)

    if not amount or amount <= 0:
        return None

    if unit in {"g", "ml"}:

        return {
            "price": round(price / (amount / 1000), 2),
            "unit": "kg" if unit == "g" else "litre"
        }

    if unit == "pieces":

        return {
            "price": round(price / amount, 2),
            "unit": "piece"
        }

    return None


def get_product_information_rows(product_data):

    fields = [
        ("Product Name", "product_name"),
        ("MRP", "mrp"),
        ("Unit Sale Price", "unit_sale_price"),
        ("Net Quantity", "net_quantity"),
        ("Manufacturer", "manufacturer"),
        ("Marketed By", "marketed_by"),
        ("Manufacturer Address", "manufacturer_address"),
        ("Marketed By Address", "marketed_by_address"),
        ("Batch Number", "batch_number"),
        ("Manufacturing Date", "manufacturing_date"),
        ("Expiry Date", "expiry_date"),
        ("Best Before", "best_before"),
        ("Consumer Care", "consumer_care"),
        ("Country of Origin", "country_of_origin"),
        ("Barcode", "barcode")
    ]

    rows = []

    expiry_value = normalize_display_value(
        product_data.get("expiry_date")
    )

    best_before_value = normalize_display_value(
        product_data.get("best_before")
    )

    for label, key in fields:

        value = normalize_display_value(
            product_data.get(key)
        )

        if (
            key == "expiry_date"
            and value == "Not available"
            and best_before_value != "Not available"
        ):

            value = (
                "Separate expiry date not shown; "
                "Best Before date is provided below"
            )

        rows.append({
            "Information": label,
            "Extracted Value": value
        })

    return rows


def is_missing(value):
    """Return True when an extracted field has no usable value."""

    if value is None:
        return True

    text = str(value).strip().lower()

    return text in {
        "",
        "none",
        "null",
        "nan",
        "n/a",
        "na",
        "not available",
        "not found",
        "unknown",
        "uncertain"
    }


def parse_package_date(value):
    """
    Parse common dates printed on product packages.

    Supports:
    DD/MM/YYYY, DD-MM-YYYY, YYYY-MM-DD,
    MM/YYYY, MM-YYYY, YYYY-MM,
    and month-name formats.
    """

    import calendar
    import re
    from datetime import datetime

    if is_missing(value):
        return None

    text = str(value).strip()

    text = re.sub(
        r"^(MFG|MFD|EXP|EXPIRES|EXPIRY|BEST BEFORE|BBE)\s*[:.-]?\s*",
        "",
        text,
        flags=re.IGNORECASE
    ).strip()

    date_formats = [
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%d.%m.%Y",
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%d/%m/%y",
        "%d-%m-%y",
        "%d %b %Y",
        "%d %B %Y",
        "%b %Y",
        "%B %Y",
        "%Y"
    ]

    for fmt in date_formats:
        try:
            return datetime.strptime(text, fmt)

        except ValueError:
            continue

    # Handle MM/YYYY and MM-YYYY.
    month_match = re.fullmatch(
        r"(\d{1,2})[/-](\d{4})",
        text
    )

    if month_match:
        month = int(month_match.group(1))
        year = int(month_match.group(2))

        if 1 <= month <= 12:
            last_day = calendar.monthrange(year, month)[1]

            return datetime(
                year,
                month,
                last_day,
                23,
                59,
                59
            )

    # Handle YYYY-MM.
    year_month_match = re.fullmatch(
        r"(\d{4})-(\d{1,2})",
        text
    )

    if year_month_match:
        year = int(year_month_match.group(1))
        month = int(year_month_match.group(2))

        if 1 <= month <= 12:
            last_day = calendar.monthrange(year, month)[1]

            return datetime(
                year,
                month,
                last_day,
                23,
                59,
                59
            )

    return None


def get_consumer_date_messages(product_data):
    """
    Generate consumer-friendly expiry and Best Before messages.

    Expiry/use-by is treated separately from Best Before.
    A passed Best Before date is only a quality-period advisory.
    """

    from datetime import date, datetime

    today = date.today()
    messages = []

    expiry_text = product_data.get("expiry_date")
    best_before_text = product_data.get("best_before")

    expiry = parse_package_date(expiry_text)
    best_before = parse_package_date(best_before_text)

    # --------------------------------------------------------
    # EXPIRY / USE-BY DATE
    # --------------------------------------------------------

    if expiry is not None:

        expiry_date = (
            expiry.date()
            if isinstance(expiry, datetime)
            else expiry
        )

        remaining = (expiry_date - today).days

        if remaining < 0:
            messages.append((
                "error",
                "The printed expiry/use-by date has passed. "
                "Verify the original package and do not rely "
                "on automated extraction alone."
            ))

        elif remaining == 0:
            messages.append((
                "warning",
                "The printed expiry/use-by date is today."
            ))

        else:
            messages.append((
                "success",
                f"Expiry/use-by date: {expiry_date.strftime('%d-%m-%Y')}"
            ))

    elif not is_missing(expiry_text):
        messages.append((
            "warning",
            "An expiry date was extracted but could not be interpreted. "
            "Please verify the printed package."
        ))

    # --------------------------------------------------------
    # BEST BEFORE DATE
    # --------------------------------------------------------

    if best_before is not None:

        best_before_date = (
            best_before.date()
            if isinstance(best_before, datetime)
            else best_before
        )

        remaining = (best_before_date - today).days

        if remaining < 0:
            messages.append((
                "warning",
                "The printed Best Before date has passed. "
                "This is a quality-period advisory, not an automatic "
                "expiry or food-safety determination."
            ))

        else:
            messages.append((
                "info",
                f"Best Before: {best_before_date.strftime('%d-%m-%Y')}"
            ))

    elif not is_missing(best_before_text):
        messages.append((
            "warning",
            "The Best Before date could not be interpreted. "
            "Please verify the printed package."
        ))

    # --------------------------------------------------------
    # NO DATE INFORMATION
    # --------------------------------------------------------

    if expiry is None and best_before is None:

        if is_missing(expiry_text) and is_missing(best_before_text):
            messages.append((
                "info",
                "No readable expiry/use-by or Best Before date "
                "was extracted from the package."
            ))

    return messages


# ============================================================
# CONSUMER MODE UPLOAD
# ============================================================

if selected_page == "Consumer Mode":

    st.title("Consumer Product Assistant")

    st.write(
        "Upload a product package photograph to understand "
        "its printed declarations, price, quantity and date information."
    )

    show_ai_configuration_warning()

    if st.button(
        "Clear Image & Start Next Product",
        key="consumer_clear_product"
    ):

        st.session_state.consumer_analysis_result = None
        st.session_state.consumer_upload_key += 1

        st.rerun()

    consumer_upload = st.file_uploader(
        "Upload product package image",
        type=["jpg", "jpeg", "png", "webp"],
        key=f"consumer_product_upload_{st.session_state.consumer_upload_key}"
    )

    st.markdown("**Or scan with your camera**")

    consumer_camera = lm_camera(
        "Scan the product package",
        f"consumer_camera_{st.session_state.consumer_upload_key}"
    )

    consumer_file = (
        consumer_camera
        if consumer_camera is not None
        else consumer_upload
    )

    if consumer_file is not None:

        consumer_bytes = consumer_file.getvalue()

        consumer_hash = hashlib.sha256(
            consumer_bytes
        ).hexdigest()

        existing_result = st.session_state.get(
            "consumer_analysis_result"
        )

        if (
            existing_result
            and existing_result.get("upload_sha256") != consumer_hash
        ):

            st.session_state.consumer_analysis_result = None
            existing_result = None

        st.image(
            consumer_bytes,
            caption="Selected product package",
            use_container_width=True
        )

        if st.button(
            "Analyze My Product",
            type="primary",
            key="consumer_analyze_product"
        ):

            if not GEMINI_API_KEY:

                st.error(
                    "Gemini API key is required. "
                    "Configure GEMINI_API_KEY in your .env file."
                )

            else:

                started = time.perf_counter()

                try:

                    with st.spinner(
                        "Please wait — reading the product details. This usually takes 10 to 25 seconds..."
                    ):

                        result = run_single_inspection(
                            consumer_bytes,
                            consumer_file.name,
                            consumer_file.type or "image/jpeg"
                        )

                    if not result.get("success"):

                        st.error(
                            result.get(
                                "error",
                                "The image could not be processed."
                            )
                        )

                    else:

                        elapsed = round(
                            time.perf_counter() - started,
                            2
                        )

                        store_inspection_result(
                            result,
                            "Consumer Mode",
                            elapsed
                        )

                        st.success(
                            "Product analysis completed."
                        )

                        st.rerun()

                except Exception as error:

                    st.error(
                        "Product analysis failed."
                    )

                    st.exception(error)

    # ========================================================
    # CONSUMER RESULT DISPLAY
    # ========================================================

    consumer_result = st.session_state.get(
        "consumer_analysis_result"
    )

    if consumer_result:

        product_data = consumer_result["product_data"]

        evaluation = consumer_result["evaluation"]

        st.divider()

        st.header("Your Product Information")

        st.subheader(
            normalize_display_value(
                product_data.get("product_name")
            )
        )

        lm_render_verdict(product_data, evaluation, "consumer")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Maximum Retail Price",
            normalize_display_value(
                product_data.get("mrp")
            )
        )

        col2.metric(
            "Net Quantity",
            normalize_display_value(
                product_data.get("net_quantity")
            )
        )

        col3.metric(
            "Inspection ID",
            consumer_result.get("inspection_id", "N/A")
        )

        # ----------------------------------------------------
        # DATE INFORMATION
        # ----------------------------------------------------

        st.subheader("Expiry and Best Before Information")

        for level, message in get_consumer_date_messages(product_data):

            if level == "error":
                st.error(message)

            elif level == "warning":
                st.warning(message)

            elif level == "success":
                st.success(message)

            else:
                st.info(message)

        # ----------------------------------------------------
        # UNIT PRICE
        # ----------------------------------------------------

        st.subheader("Unit Price Information")

        unit_price = calculate_consumer_unit_price(
            product_data.get("mrp"),
            product_data.get("net_quantity")
        )

        if unit_price:

            st.metric(
                f"Calculated price per {unit_price['unit']}",
                f"₹{unit_price['price']:.2f}"
            )

            st.caption(
                "This is a mathematical calculation using the extracted "
                "MRP and quantity. It is not necessarily the separately "
                "printed unit sale price."
            )

        else:

            st.info(
                "Unit price cannot be calculated from the available "
                "MRP and quantity information."
            )

        # ----------------------------------------------------
        # DECLARATION TABLE
        # ----------------------------------------------------

        st.subheader("Extracted Package Declarations")

        declaration_fields = [
            ("Product Name", "product_name"),
            ("MRP", "mrp"),
            ("MRP Tax Statement", "mrp_inclusive_tax_statement"),
            ("Unit Sale Price", "unit_sale_price"),
            ("Net Quantity", "net_quantity"),
            ("Manufacturer", "manufacturer"),
            ("Marketed By", "marketed_by"),
            ("Manufacturer Address", "manufacturer_address"),
            ("Marketed By Address", "marketed_by_address"),
            ("Batch Number", "batch_number"),
            ("Manufacturing Date", "manufacturing_date"),
            ("Expiry Date", "expiry_date"),
            ("Best Before", "best_before"),
            ("Consumer Care Name", "consumer_care_name"),
            ("Consumer Care Address", "consumer_care_address"),
            ("Consumer Care Phone", "consumer_care_phone"),
            ("Email", "email"),
            ("Country of Origin", "country_of_origin"),
            ("Barcode", "barcode")
        ]

        declaration_rows = []

        for label, key in declaration_fields:

            declaration_rows.append({
                "Declaration": label,
                "Extracted Value": normalize_display_value(
                    product_data.get(key)
                )
            })

        st.dataframe(
            declaration_rows,
            use_container_width=True,
            hide_index=True
        )

        # ----------------------------------------------------
        # SCREENING SUMMARY
        # ----------------------------------------------------

        st.subheader("Package Declaration Screening")

        groups = get_rule_groups(
            evaluation["results"]
        )

        metrics = [
            ("Field Checks Passed", len(groups["passed"])),
            ("Technical Findings", len(groups["minor"])),
            ("Critical Date Review", len(groups["critical"])),
            ("Best Before Advisories", len(groups["date_advisory"])),
            ("Applicability Review", len(groups["applicability"])),
            ("Legal References Unverified", len(groups["unverified"]))
        ]

        metric_columns = st.columns(3)

        for index, (label, value) in enumerate(metrics):

            metric_columns[index % 3].metric(
                label,
                value
            )

        st.caption(
            "Field-check results and legal-source verification are "
            "separate dimensions. A field check may pass even when "
            "the associated legal reference is still draft."
        )

        st.info(
            "This is AI-assisted screening, not a final legal "
            "compliance certificate."
        )

        # ----------------------------------------------------
        # IMAGE VIEWER
        # ----------------------------------------------------

        st.subheader("Package Image Viewer")

        zoom = st.slider(
            "Image zoom",
            min_value=0.5,
            max_value=2.0,
            value=1.0,
            step=0.1,
            key="consumer_zoom_slider"
        )

        try:

            original = Image.open(
                io.BytesIO(
                    consumer_result["image_bytes"]
                )
            ).convert("RGB")

            width, height = original.size

            resized = original.resize((
                int(width * zoom),
                int(height * zoom)
            ))

            st.image(
                resized,
                caption="Original package image",
                use_container_width=True
            )

        except Exception:

            st.warning(
                "Unable to display the stored package image."
            )

        # ----------------------------------------------------
        # MARKETPLACE SEARCH
        # ----------------------------------------------------

        st.subheader("Find This Product Online")

        product_name = product_data.get(
            "product_name",
            ""
        )

        links = marketplace_search_links(
            product_name
        )

        if links:

            for item in links:

                st.markdown(
                    f"- [{item['Marketplace']}]"
                    f"({item['Search URL']})"
                )

            st.caption(
                "These are marketplace search links, not verified "
                "live prices or product availability."
            )

        # ----------------------------------------------------
        # VOICE ASSISTANT
        # ----------------------------------------------------

        st.subheader("Listen to Product Information")

        spoken_text = (
            "Product name: "
            + normalize_display_value(product_data.get("product_name"))
            + ". Maximum retail price: "
            + normalize_display_value(product_data.get("mrp"))
            + ". Net quantity: "
            + normalize_display_value(product_data.get("net_quantity"))
            + ". Expiry date: "
            + normalize_display_value(product_data.get("expiry_date"))
            + ". Best Before: "
            + normalize_display_value(product_data.get("best_before"))
        )

        speech_json = json.dumps(spoken_text)

        st.components.v1.html(
            f"""
            <button onclick="speakProduct()"
                style="padding:12px 20px;
                background:#15803d;color:white;
                border:0;border-radius:8px;">
                ▶ Read Product Information
            </button>

            <button onclick="window.speechSynthesis.cancel()"
                style="padding:12px 20px;
                background:#64748b;color:white;
                border:0;border-radius:8px;">
                Stop
            </button>

            <script>
            const speechText = {speech_json};

            function speakProduct() {{
                if (!window.speechSynthesis) {{
                    alert("Speech is not supported by this browser.");
                    return;
                }}

                window.speechSynthesis.cancel();

                const utterance = new SpeechSynthesisUtterance(speechText);
                utterance.lang = "en-IN";
                utterance.rate = 0.9;

                window.speechSynthesis.speak(utterance);
            }}
            </script>
            """,
            height=75
        )

        # ----------------------------------------------------
        # NATIONAL CONSUMER HELPLINE
        # ----------------------------------------------------

        st.divider()

        st.subheader("National Consumer Helpline")

        st.info(
            "For consumer grievances and assistance, contact "
            "the National Consumer Helpline."
        )

        st.markdown("**Helpline: 1915**")

        st.markdown(
            "[Official National Consumer Helpline](https://consumerhelpline.gov.in/)"
        )

        st.caption(
            "Always verify extracted information against the "
            "original package. OCR and AI extraction may contain errors."
        )

# ============================================================
# END CONSUMER MODE
# ============================================================
# ------------------------------------------------------------
# INSPECTOR MODE — DISPLAY COMPLETED INSPECTION
# ------------------------------------------------------------

if (
    selected_page == "Inspector Mode"
    and inspector_tool == "Single / Multi-Angle Inspection"
):

    inspector_result = st.session_state.get(
        "inspector_analysis_result"
    )

    expected_inspection_mode = (
        "Single Image Inspection"
        if mode == "Single Image Inspection"
        else "Multi-Angle Inspection"
    )

    if (
        inspector_result
        and inspector_result.get("inspection_mode") != expected_inspection_mode
    ):
        st.session_state.inspector_analysis_result = None
        inspector_result = None

    current_inspector_hashes = [
        hashlib.sha256(item["bytes"]).hexdigest()
        for item in uploaded_views
    ]

    if (
        inspector_result
        and current_inspector_hashes
        and inspector_result.get("source_image_hashes") != current_inspector_hashes
    ):
        st.session_state.inspector_analysis_result = None
        inspector_result = None

    if (
        inspector_result
        and inspector_result.get("inspection_mode")
        in {
            "Single Image Inspection",
            "Multi-Angle Inspection"
        }
    ):

        st.divider()

        st.header(
            "Inspection Results Dashboard"
        )

        product_data = inspector_result["product_data"]

        evaluation = inspector_result["evaluation"]

        summary = evaluation["summary"]

        record = inspector_result["record"]

        # ----------------------------------------------------
        # INSPECTION IDENTIFICATION
        # ----------------------------------------------------

        lm_render_verdict(product_data, evaluation, "inspector")

        st.subheader(
            "Inspection Information"
        )

        info_col1, info_col2, info_col3 = st.columns(3)

        info_col1.metric(
            "Inspection ID",
            inspector_result["inspection_id"]
        )

        info_col2.metric(
            "Inspection Type",
            inspector_result["inspection_mode"]
        )

        info_col3.metric(
            "Processing Time",
            f"{inspector_result['processing_seconds']:.2f} sec"
        )

        st.write(
            "**Inspection Date and Time:**",
            inspector_result["inspection_timestamp"]
        )

        # ----------------------------------------------------
        # PRIORITY CLASSIFICATION
        # ----------------------------------------------------

        st.divider()

        st.subheader(
            "Inspection Priority"
        )

        priority = evaluation["priority"]

        if "PRIORITY 1" in priority:

            st.error(priority)

        elif "PRIORITY 2" in priority:

            st.warning(priority)

        else:

            st.success(priority)

        st.write(
            normalize_display_value(
                summary.get("message")
            )
        )

        # ----------------------------------------------------
        # INSPECTION METRICS
        # ----------------------------------------------------

        st.subheader(
            "Rule Evaluation Summary"
        )

        groups = get_rule_groups(
            evaluation["results"]
        )

        m1, m2, m3, m4 = st.columns(4)

        m1.metric(
            "Total Rules",
            summary.get("total_rules", 0)
        )

        m2.metric(
            "Passed",
            summary.get("passed", 0)
        )

        m3.metric(
            "Package Flags",
            summary.get("needs_review", 0)
        )

        m4.metric(
            "Human Review",
            "Required"
            if summary.get("human_review_required")
            else "Not flagged"
        )

        # ----------------------------------------------------
        # COMPLETE EXTRACTED PRODUCT INFORMATION
        # ----------------------------------------------------

        st.divider()

        st.subheader(
            "Extracted Product Information"
        )

        st.dataframe(
            get_product_information_rows(product_data),
            use_container_width=True,
            hide_index=True
        )

        # ----------------------------------------------------
        # VISUAL EVIDENCE
        # ----------------------------------------------------

        st.divider()
        st.subheader("Visual Evidence")
        st.caption(
            "Original package image and annotated text-region "
            "evidence used by the automated screening."
        )

        detections = inspector_result.get("detections", []) or []

        try:

            annotated_image = draw_detection_boxes(
                inspector_result["image_bytes"],
                detections
            )

        except Exception:

            annotated_image = Image.open(
                io.BytesIO(inspector_result["image_bytes"])
            ).convert("RGB")

        image_col, evidence_col = st.columns([1.15, 1])

        with image_col:

            st.markdown("**Uploaded package image**")

            st.image(
                inspector_result["image_bytes"],
                use_container_width=True
            )

        with evidence_col:

            st.markdown("**Detected evidence regions**")

            st.image(
                annotated_image,
                use_container_width=True
            )

            st.metric(
                "Text regions detected",
                len(detections)
            )

            if inspector_result.get("detection_error"):

                st.caption(
                    "Text-region overlay was unavailable; "
                    "the original image remains available."
                )

        # Evidence completeness summary.

        evidence_rows = get_product_information_rows(product_data)

        evidence_found = sum(
            1 for row in evidence_rows
            if row["Extracted Value"] not in {
                "Not available",
                "NOT FOUND",
                "UNCERTAIN"
            }
        )

        evidence_missing = len(evidence_rows) - evidence_found

        ev1, ev2, ev3 = st.columns(3)

        ev1.metric(
            "Declaration fields",
            len(evidence_rows)
        )

        ev2.metric(
            "Fields extracted",
            evidence_found
        )

        ev3.metric(
            "Fields unavailable",
            evidence_missing
        )

        st.progress(
            evidence_found / max(1, len(evidence_rows))
        )

        # ----------------------------------------------------
        # IMAGE QUALITY ASSESSMENT
        # ----------------------------------------------------

        st.divider()

        st.subheader(
            "Image Quality Assessment"
        )

        quality = inspector_result.get(
            "quality",
            {}
        )

        quality_col1, quality_col2 = st.columns(2)

        quality_col1.metric(
            "Image Accepted",
            "Yes" if quality.get("can_process") else "No"
        )

        quality_col2.metric(
            "Image Quality",
            normalize_display_value(
                quality.get("quality")
                or quality.get("score")
                or quality.get("status")
            )
        )

        with st.expander(
            "View complete image quality analysis"
        ):

            st.json(quality)

        # ----------------------------------------------------
        # RULE RESULTS BY PRIORITY
        # ----------------------------------------------------

        st.divider()

        st.subheader(
            "Detailed Legal Rule Evaluation"
        )

        rule_categories = [
            ("Automated Field Checks Passed", groups["passed"], "success"),
            ("Minor Technical Deficiencies", groups["minor"], "warning"),
            ("Critical Expiry / Date Inconsistencies", groups["critical"], "error"),
            ("Best Before Quality Advisories", groups["date_advisory"], "info"),
            ("Legal Applicability Review", groups["applicability"], "info"),
            ("Unverified Legal References", groups["unverified"], "info")
        ]

        st.caption(
            "Legal verification is shown independently: the same rule "
            "may appear under a passed field check and under unverified "
            "legal references."
        )

        for title, items, level in rule_categories:

            with st.expander(
                f"{title} ({len(items)})",
                expanded=(level == "error" and bool(items))
            ):

                if not items:

                    st.caption(
                        "No items in this category."
                    )

                else:

                    for item in items:

                        st.markdown(
                            f"**{item.get('rule_id', 'Rule')} — "
                            f"{item.get('rule_name', 'Unnamed rule')}**"
                        )

                        st.write(
                            "**Legal Source:**",
                            item.get("legal_source", "Not recorded")
                        )

                        st.write(
                            "**Screening Status:**",
                            item.get("field_check_status", "Not recorded")
                        )

                        st.write(
                            "**Explanation:**",
                            item.get("explanation", "Not recorded")
                        )

                        if item.get("human_review_required"):

                            st.warning(
                                "Human verification is required."
                            )

                        st.divider()

        # ----------------------------------------------------
        # FINAL AUTOMATED SCREENING DECISION
        # ----------------------------------------------------

        st.divider()

        st.subheader(
            "Final Automated Screening Decision"
        )

        if str(evaluation.get("priority", "")).startswith("PRIORITY 3"):

            st.success(
                "Automated screening passed — no package-level issue "
                "requiring another inspection was flagged."
            )

            st.write(
                "The configured checks completed without a critical "
                "date issue or an unresolved package-evidence flag."
            )

        elif str(evaluation.get("priority", "")).startswith("PRIORITY 1"):

            st.error(
                "Critical date issue detected. Officer review is "
                "required before any decision."
            )

        elif patram_enabled() and (
            st.session_state.get("lm_last_trust_report") or {}
        ).get("verdict") == "VERIFIED":

            st.success(
                "Verification gate cleared: every mandatory declaration was "
                "read, confirmed by an independent read and passed the "
                "sanity checks."
            )

            st.write(
                "The legacy rule checks above list minor advisory notes "
                "(for example a relative best-before statement that cannot "
                "be turned into a calendar date). They are for reference "
                "and do not change this result."
            )

        else:

            st.warning(
                "Package evidence needs a closer check before the "
                "inspection can be treated as passed."
            )

        if groups["date_advisory"]:

            st.info(
                "A Best Before date has passed for this product. "
                "This is a quality-period advisory, not an automatic "
                "expiry or safety finding."
            )

        if groups["applicability"]:

            st.info(
                "One or more checks need product-category or "
                "legal-applicability confirmation. This is not "
                "automatically a package defect."
            )

        if groups["unverified"]:

            st.info(
                f"Legal references pending source verification: "
                f"{len(groups['unverified'])}. This is separate "
                "from package defects and does not by itself "
                "require another package inspection."
            )

        st.caption(
            "Screening passed means the configured automated checks "
            "did not flag a package-level issue. It is not a legal "
            "certificate, guarantee, or final enforcement decision."
        )

        # ----------------------------------------------------
        # MULTI-ANGLE EVIDENCE FUSION
        # ----------------------------------------------------

        fusion = inspector_result.get("fusion")

        if fusion:

            st.divider()

            st.subheader(
                "Multi-Angle Evidence Fusion"
            )

            st.write(
                "Evidence extracted from different views of the "
                "same physical package."
            )

            st.write(
                "**Automatic Fusion Allowed:**",
                "Yes"
                if fusion.get("automatic_fusion_allowed")
                else "No"
            )

            st.write(
                "**Human Review Required:**",
                "Yes"
                if fusion.get("human_review_required")
                else "No"
            )

            if fusion.get("conflicts"):

                st.warning(
                    "Conflicting evidence was identified between "
                    "package views. Verify the original package."
                )

                st.json(
                    fusion["conflicts"]
                )

            if fusion.get("view_comparisons"):

                st.markdown(
                    "**View comparison details**"
                )

                st.json(
                    fusion["view_comparisons"]
                )

            with st.expander(
                "View complete evidence fusion report"
            ):

                st.json(fusion)

            for index, view_result in enumerate(
                inspector_result.get("view_results", []),
                start=1
            ):

                with st.expander(
                    f"Package View {index}: "
                    f"{view_result.get('view', 'Unknown').upper()}"
                ):

                    st.write(
                        "**Filename:**",
                        view_result.get("filename", "Not recorded")
                    )

                    st.image(
                        view_result["image_bytes"],
                        use_container_width=True
                    )

                    st.dataframe(
                        get_product_information_rows(
                            view_result.get("product_data", {})
                        ),
                        use_container_width=True,
                        hide_index=True
                    )

        # ----------------------------------------------------
        # PRELIMINARY LEGAL NOTICE
        # ----------------------------------------------------

        st.divider()

        st.subheader(
            "Preliminary Legal Notice Draft"
        )

        st.warning(
            "This is an editable preliminary draft for authorized "
            "officer review only. It is not an issued legal notice "
            "or final enforcement decision."
        )

        if st.button(
            "Generate Preliminary Legal Notice",
            type="primary",
            key="generate_preliminary_legal_notice"
        ):

            try:

                notice_html = make_notice_html(
                    record=record,
                    product_data=product_data,
                    results=evaluation["results"],
                    annotated_image=annotated_image,
                    inspection_timestamp=inspector_result[
                        "inspection_timestamp"
                    ]
                )

                st.session_state[
                    "generated_legal_notice"
                ] = notice_html

                st.success(
                    "Preliminary legal notice draft generated."
                )

            except Exception as error:

                st.error(
                    "Notice generation failed."
                )

                st.exception(error)

        notice_html = st.session_state.get(
            "generated_legal_notice"
        )

        if notice_html:

            st.download_button(
                "Download Preliminary Legal Notice",
                data=notice_html.encode("utf-8"),
                file_name=(
                    inspector_result["inspection_id"]
                    + "_preliminary_notice.html"
                ),
                mime="text/html",
                key="download_preliminary_notice"
            )

            with st.expander(
                "View generated legal notice HTML"
            ):

                st.code(
                    notice_html,
                    language="html"
                )

        # ----------------------------------------------------
        # MANUAL REVIEW REMINDER
        # ----------------------------------------------------

        st.divider()

        st.subheader(
            "Officer Verification"
        )

        st.info(
            "Before taking enforcement action, the authorized officer "
            "must verify the original package, applicable Act and Rules, "
            "Gazette amendments, effective dates, exemptions, "
            "product category and evidence."
        )

        # ----------------------------------------------------
        # INSPECTION RESULT DISCLAIMER
        # ----------------------------------------------------

        st.divider()

        st.caption(
            "LegalMetrix AI supports preliminary inspection and "
            "evidence analysis. AI extraction and configured rule "
            "screening do not establish a final violation. "
            "All legal findings and notices require authorized "
            "human verification."
        )
# ============================================================
# BULK WAREHOUSE INSPECTION
# ============================================================

if (
    selected_page == "Inspector Mode"
    and inspector_tool == "Bulk Warehouse Inspection"
):

    st.title("Bulk Warehouse Inspection")

    show_ai_configuration_warning()

    st.write(
        "Upload a ZIP archive containing package images. "
        "Each image is assessed separately."
    )

    bulk_file = st.file_uploader(
        "Warehouse ZIP file",
        type=["zip"],
        key=f"legalmetrix_bulk_zip_{st.session_state.bulk_upload_key}"
    )

    if st.button(
        "Clear ZIP & Start Next Batch",
        key="clear_bulk_zip_upload"
    ):

        st.session_state.bulk_upload_key += 1
        st.session_state.bulk_image_items = []
        st.session_state.bulk_results = []

        st.rerun()

    if bulk_file is not None:

        if st.button(
            "Validate ZIP Contents",
            key="validate_bulk_zip"
        ):

            try:

                items = validate_bulk_zip(
                    bulk_file.getvalue()
                )

                st.session_state.bulk_image_items = items

                st.success(
                    f"{len(items)} image(s) passed ZIP validation."
                )

            except Exception as error:

                st.session_state.bulk_image_items = []

                st.error(str(error))

    bulk_items = st.session_state.bulk_image_items

    if bulk_items:

        st.subheader("Validated image files")

        st.dataframe(
            [
                {
                    "Filename": item["filename"],
                    "Size (MB)": round(
                        len(item["bytes"]) / (1024 * 1024),
                        2
                    ),
                    "Format": item["mime_type"]
                }
                for item in bulk_items
            ],
            use_container_width=True,
            hide_index=True
        )

        if st.button(
            "Start Bulk Inspection",
            type="primary",
            key="run_bulk_inspection"
        ):

            if not GEMINI_API_KEY:

                st.error(
                    "Gemini API key is required for bulk AI extraction."
                )

                st.stop()

            results = []

            progress = st.progress(0)

            status_text = st.empty()

            for index, item in enumerate(bulk_items):

                status_text.write(
                    f"Processing {index + 1} of "
                    f"{len(bulk_items)}: {item['filename']}"
                )

                result = process_warehouse_image(
                    item,
                    index
                )

                results.append(result)

                progress.progress(
                    (index + 1) / len(bulk_items)
                )

            st.session_state.bulk_results = results

            status_text.success(
                "Warehouse processing completed."
            )

            st.rerun()

    bulk_results = st.session_state.bulk_results

    if bulk_results:

        st.divider()

        st.subheader("Warehouse triage dashboard")

        critical_items = [
            item for item in bulk_results
            if (
                item.get("evaluation", {})
                .get("critical_results")
            )
        ]

        review_items = [
            item for item in bulk_results
            if (
                item.get("evaluation", {})
                .get("summary", {})
                .get("human_review_required")
            )
            and item not in critical_items
        ]

        rejected_items = [
            item for item in bulk_results
            if item.get("status") == "IMAGE QUALITY REJECTED"
        ]

        failed_items = [
            item for item in bulk_results
            if item.get("status") == "PROCESSING FAILED"
        ]

        passed_items = [
            item for item in bulk_results
            if (
                item not in critical_items
                and item not in review_items
                and item not in rejected_items
                and item not in failed_items
            )
        ]

        m1, m2, m3, m4 = st.columns(4)

        m1.metric(
            "Critical review",
            len(critical_items)
        )

        m2.metric(
            "Human review",
            len(review_items)
        )

        m3.metric(
            "Image rejected / failed",
            len(rejected_items) + len(failed_items)
        )

        m4.metric(
            "Screening passed",
            len(passed_items)
        )

        st.dataframe(
            [
                {
                    "Filename": item.get("filename"),
                    "Product": item.get("product_name"),
                    "Inspection ID": item.get(
                        "inspection_id",
                        "Not saved"
                    ),
                    "Status": item.get("status"),
                    "Issue": item.get("error", "")
                }
                for item in bulk_results
            ],
            use_container_width=True,
            hide_index=True
        )

        def render_bulk_item(item):

            st.write(
                "**Product:**",
                item.get("product_name")
            )

            st.write(
                "**Inspection ID:**",
                item.get("inspection_id")
            )

            st.write(
                "**Status:**",
                item.get("status")
            )

            if item.get("image_bytes"):

                st.image(
                    item["image_bytes"],
                    caption=item.get("filename"),
                    use_container_width=True
                )

            if item.get("error"):
                st.warning(item["error"])

            if item.get("evaluation"):

                st.dataframe(
                    item["evaluation"]["results"],
                    use_container_width=True,
                    hide_index=True
                )

        with st.expander(
            "Critical review queue",
            expanded=True
        ):

            if critical_items:

                for item in critical_items:

                    with st.expander(
                        item.get("filename", "Package")
                    ):

                        render_bulk_item(item)

            else:

                st.success(
                    "No critical date-related flags."
                )

        with st.expander(
            "Human review queue",
            expanded=True
        ):

            if review_items:

                for item in review_items:

                    with st.expander(
                        item.get("filename", "Package")
                    ):

                        render_bulk_item(item)

            else:

                st.success(
                    "No additional human-review items."
                )

        with st.expander(
            "Rejected or failed images",
            expanded=True
        ):

            if rejected_items or failed_items:

                for item in rejected_items + failed_items:

                    with st.expander(
                        item.get("filename", "Image")
                    ):

                        render_bulk_item(item)

                        replacement = st.file_uploader(
                            "Upload a clearer replacement",
                            type=["jpg", "jpeg", "png", "webp"],
                            key=f"bulk_replace_{item.get('filename')}"
                        )

                        if replacement is not None:

                            if st.button(
                                "Reprocess replacement",
                                key=f"bulk_reprocess_{item.get('filename')}"
                            ):

                                replacement_result = process_warehouse_image(
                                    {
                                        "filename": replacement.name,
                                        "bytes": replacement.getvalue(),
                                        "mime_type": (
                                            replacement.type or "image/jpeg"
                                        )
                                    },
                                    bulk_results.index(item)
                                )

                                bulk_results[
                                    bulk_results.index(item)
                                ] = replacement_result

                                st.session_state.bulk_results = bulk_results

                                st.rerun()

            else:

                st.success(
                    "No rejected or failed images."
                )

        with st.expander(
            f"Screening-passed packages ({len(passed_items)})",
            expanded=False
        ):

            for item in passed_items:

                with st.expander(
                    item.get("filename", "Package")
                ):

                    render_bulk_item(item)

        st.caption(
            "Screening passed means only that configured automated "
            "checks did not flag the extracted evidence. It is not "
            "a legal certification or safety guarantee."
        )

        if st.button(
            "Clear warehouse results",
            key="clear_bulk_results"
        ):

            st.session_state.bulk_results = []
            st.session_state.bulk_image_items = []
            st.session_state.bulk_upload_key += 1

            st.rerun()

# ============================================================
# E-COMMERCE LISTING AUDIT INTERFACE
# ============================================================

if (
    selected_page == "Inspector Mode"
    and inspector_tool == "E-commerce Listing Audit"
):

    st.title("E-Commerce Listing Auditor")

    show_ai_configuration_warning()

    st.write(
        "Retrieve publicly accessible listing content or upload "
        "a screenshot when the website blocks automated access."
    )

    listing_url = st.text_input(
        "Product listing URL",
        placeholder="https://example.com/product",
        key="ecommerce_listing_url"
    )

    screenshot = st.file_uploader(
        "Optional listing screenshot",
        type=["jpg", "jpeg", "png", "webp"],
        key=f"ecommerce_listing_screenshot_{st.session_state.ecommerce_upload_key}"
    )

    if st.button(
        "Clear Listing Image & Start Next Audit",
        key="clear_ecommerce_upload"
    ):

        st.session_state.ecommerce_upload_key += 1
        st.rerun()

    url_col, screenshot_col = st.columns(2)

    with url_col:

        run_url_audit = st.button(
            "Audit Listing URL",
            type="primary",
            key="run_listing_url_audit"
        )

    with screenshot_col:

        run_screenshot_audit = st.button(
            "Audit Screenshot",
            key="run_listing_screenshot_audit"
        )

    # --------------------------------------------------------
    # URL-BASED AUDIT
    # --------------------------------------------------------

    if run_url_audit:

        if not listing_url.strip():

            st.warning("Enter a product listing URL.")

        elif not GEMINI_API_KEY:

            st.error(
                "Gemini API key is required for listing extraction."
            )

        else:

            try:

                with st.spinner(
                    "Retrieving public listing content..."
                ):

                    result = run_ecommerce_url_audit(
                        listing_url.strip()
                    )

                if not result.get("success"):

                    st.error(
                        result.get("error")
                        or "Listing content was not retrieved."
                    )

                    st.info(
                        "A failed retrieval is not a successful audit. "
                        "Try the screenshot-audit option."
                    )

                else:

                    st.success(
                        "Public listing content was retrieved."
                    )

                    st.info(
                        "Only retrieved text and structured data were "
                        "assessed. Hidden, dynamic or unavailable content "
                        "may not be included."
                    )

                    st.subheader(
                        "Declaration Evidence Checklist"
                    )

                    st.dataframe(
                        result["checklist"],
                        use_container_width=True,
                        hide_index=True
                    )

                    with st.expander(
                        "View extracted listing data"
                    ):

                        st.json(
                            result["extracted"]
                        )

            except Exception as error:

                st.error("Listing audit failed.")

                st.exception(error)

    # --------------------------------------------------------
    # SCREENSHOT-BASED AUDIT
    # --------------------------------------------------------

    if run_screenshot_audit:

        if screenshot is None:

            st.warning(
                "Upload a listing screenshot first."
            )

        elif not GEMINI_API_KEY:

            st.error(
                "Gemini API key is required for screenshot extraction."
            )

        else:

            try:

                result = run_ecommerce_screenshot_audit(
                    screenshot.getvalue(),
                    screenshot.type or "image/jpeg"
                )

                if not result.get("success"):

                    st.error(
                        result.get("error")
                    )

                else:

                    st.success(
                        "Screenshot extraction completed."
                    )

                    st.subheader(
                        "Declaration Evidence Checklist"
                    )

                    st.dataframe(
                        result["checklist"],
                        use_container_width=True,
                        hide_index=True
                    )

                    with st.expander(
                        "View extracted screenshot data"
                    ):

                        st.json(
                            result["extracted"]
                        )

            except Exception as error:

                st.error("Screenshot audit failed.")

                st.exception(error)

# ============================================================
# END E-COMMERCE LISTING AUDIT
# ============================================================
# ============================================================
# PART 11A — INSPECTION HISTORY: SEARCH, FILTERS AND EXPORT
# ============================================================

if selected_page == "Inspection History":

    st.title("Inspection History")

    lm_show_flash()

    _hn = st.session_state.get("history_nonce", 0)

    st.caption(
        "View, search, filter, manage and export previously "
        "saved LegalMetrix AI inspection records."
    )

    # --------------------------------------------------------
    # LOAD HISTORY
    # --------------------------------------------------------

    history_rows = get_history()

    if not history_rows:

        st.info(
            "No inspection records are available yet. "
            "Complete an inspection to populate this dashboard."
        )

        st.stop()

    # --------------------------------------------------------
    # CONVERT DATABASE RECORDS INTO DISPLAY DATA
    # --------------------------------------------------------

    history_data = []

    for row in history_rows:

        history_data.append({
            "Database ID": row[0],
            "Inspection ID": row[1],
            "Date and Time": row[2],
            "Product Name": row[3],
            "MRP": row[4],
            "Net Quantity": row[5],
            "Total Checks": row[6],
            "Passed": row[7],
            "Needs Review": row[8],
            "Status": row[9]
        })

    # --------------------------------------------------------
    # DASHBOARD METRICS
    # --------------------------------------------------------

    st.divider()

    st.subheader("History Overview")

    total_records = len(history_rows)

    total_passed = sum(
        int(row[7] or 0)
        for row in history_rows
    )

    total_review = sum(
        int(row[8] or 0)
        for row in history_rows
    )

    critical_count = sum(
        "PRIORITY 1" in str(row[9] or "")
        for row in history_rows
    )

    review_count = sum(
        "PRIORITY 2" in str(row[9] or "")
        for row in history_rows
    )

    metric1, metric2, metric3, metric4 = st.columns(4)

    metric1.metric("Total Inspections", total_records)
    metric2.metric("Passed Checks", total_passed)
    metric3.metric("Needs Review", total_review)
    metric4.metric("Critical Inspections", critical_count)

    st.divider()

    # --------------------------------------------------------
    # SEARCH AND FILTER
    # --------------------------------------------------------

    st.subheader("Search and Filter Records")

    search_col1, search_col2 = st.columns(2)

    with search_col1:

        search_text = st.text_input(
            "Search by inspection ID or product name",
            placeholder="Enter product name or inspection ID",
            key="history_search"
        )

    with search_col2:

        status_options = sorted({
            str(row[9] or "UNKNOWN")
            for row in history_rows
        })

        selected_statuses = st.multiselect(
            "Filter by inspection status",
            options=status_options,
            default=status_options,
            key="history_status_filter"
        )

    date_col1, date_col2 = st.columns(2)

    with date_col1:

        start_date = st.date_input(
            "From date",
            value=date(2000, 1, 1),
            key="history_start_date"
        )

    with date_col2:

        end_date = st.date_input(
            "To date",
            value=date.today(),
            key="history_end_date"
        )

    if start_date > end_date:

        st.error(
            "The starting date cannot be later than the ending date."
        )

        st.stop()

    # --------------------------------------------------------
    # APPLY FILTERS
    # --------------------------------------------------------

    filtered_history = []

    for row in history_rows:

        inspection_id = str(row[1] or "")
        product_name = str(row[3] or "")
        status = str(row[9] or "UNKNOWN")

        if search_text.strip():

            search_value = search_text.strip().lower()

            if (
                search_value not in inspection_id.lower()
                and search_value not in product_name.lower()
            ):

                continue

        if status not in selected_statuses:

            continue

        try:

            record_datetime = datetime.strptime(
                str(row[2]),
                "%d-%m-%Y %H:%M:%S"
            )

            record_date = record_datetime.date()

            if not (
                start_date <= record_date <= end_date
            ):

                continue

        except (ValueError, TypeError):

            continue

        filtered_history.append(row)

    # --------------------------------------------------------
    # DISPLAY FILTERED RECORDS
    # --------------------------------------------------------

    st.divider()

    st.subheader("Inspection Records")

    st.metric(
        "Matching Records",
        len(filtered_history)
    )

    if filtered_history:

        display_records = []

        for row in filtered_history:

            display_records.append({
                "Inspection ID": row[1],
                "Date and Time": row[2],
                "Product Name": row[3],
                "MRP": row[4],
                "Net Quantity": row[5],
                "Total Checks": row[6],
                "Passed": row[7],
                "Needs Review": row[8],
                "Status": row[9],
                "Screening Verdict": (
                    "Safe — no review required"
                    if "PRIORITY 3" in str(row[9] or "")
                    else "Human review required"
                )
            })

        st.dataframe(
            display_records,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.warning(
            "No records match the selected search and filters."
        )

    # --------------------------------------------------------
    # EXPORT FILTERED HISTORY
    # --------------------------------------------------------

    st.divider()

    st.subheader("Export Inspection History")

    if filtered_history:

        csv_data = make_history_csv(
            filtered_history
        )

        st.download_button(
            label="Download Filtered History as CSV",
            data=csv_data,
            file_name=(
                "LegalMetrix_Inspection_History_"
                + date.today().isoformat()
                + ".csv"
            ),
            mime="text/csv",
            key="history_filtered_csv"
        )

    else:

        st.info(
            "There are no matching records to export."
        )

    # --------------------------------------------------------
    # VIEW INDIVIDUAL INSPECTION
    # --------------------------------------------------------

    st.divider()

    st.subheader("View Individual Inspection")

    record_options = {
        f"{row[1]} | {row[3]} | {row[2]}": row[0]
        for row in history_rows
    }

    selected_record_label = st.selectbox(
        "Select an inspection record",
        options=list(record_options.keys()),
        index=None,
        placeholder="Choose a record to view its details",
        key=f"history_selected_record_{_hn}"
    )

    selected_record_id = record_options.get(
        selected_record_label
    )

    if selected_record_id is None:

        st.caption(
            "Details appear here only after you choose a record."
        )

    selected_record = next(
        (
            row for row in history_rows
            if row[0] == selected_record_id
        ),
        None
    )

    if selected_record:

        st.markdown("### Inspection Details")
        if len(selected_record) > 10 and selected_record[10] == 1:

            st.warning(
                "EDITED HISTORICAL RECORD: Product information or image "
                "was modified after the original inspection. "
                "The original AI extraction and inspection results "
                "have NOT been recalculated. Do not treat them as "
                "verification of the edited information."
            )
        detail_col1, detail_col2, detail_col3 = st.columns(3)

        detail_col1.metric(
            "Inspection ID",
            str(selected_record[1])
        )

        detail_col2.metric(
            "Product",
            str(selected_record[3] or "Unknown")
        )

        detail_col3.metric(
            "Total Checks",
            selected_record[6]
        )

        detail_left, detail_right = st.columns(2)

        with detail_left:

            st.write("**Date and Time:**", selected_record[2])
            st.write("**MRP:**", selected_record[4])
            st.write("**Net Quantity:**", selected_record[5])

        with detail_right:

            st.write("**Passed:**", selected_record[7])
            st.write("**Needs Review:**", selected_record[8])
            st.write("**Status:**", selected_record[9])

        saved_image = get_history_image(
            selected_record_id
        )

        if saved_image:

            st.subheader("Original Inspection Image")

            try:

                st.image(
                    saved_image,
                    caption=selected_record[3],
                    use_container_width=True
                )

            except Exception:

                st.warning(
                    "The saved inspection image could not be displayed."
                )

        else:

            st.info(
                "No original image is available for this record."
            )

    # ========================================================
    # PART 11B CONTINUES BELOW — EDIT, DELETE AND BACKUP
    # ========================================================
    # --------------------------------------------------------
    # EDIT INSPECTION RECORD
    # --------------------------------------------------------

    st.divider()

    st.subheader("Edit Inspection Record")

    st.caption(
        "Update saved product information or replace its original image. "
        "The inspection ID, original date and rule results remain unchanged."
    )

    edit_record_options = {
        f"{row[1]} | {row[3]} | Record ID: {row[0]}": row[0]
        for row in history_rows
    }

    edit_label = st.selectbox(
        "Choose record to edit",
        options=list(edit_record_options.keys()),
        index=None,
        placeholder="Choose a record to edit",
        key=f"history_edit_selection_{_hn}"
    )

    edit_record_id = edit_record_options.get(edit_label)

    edit_record = next(
        (
            row for row in history_rows
            if row[0] == edit_record_id
        ),
        None
    )

    if edit_record:

        with st.form(
            f"history_edit_form_{_hn}",
            clear_on_submit=False
        ):

            edit_product_name = st.text_input(
                "Product Name",
                value=str(edit_record[3] or "")
            )

            edit_mrp = st.text_input(
                "MRP",
                value=str(edit_record[4] or "")
            )

            edit_quantity = st.text_input(
                "Net Quantity",
                value=str(edit_record[5] or "")
            )

            replacement_image = st.file_uploader(
                "Optional replacement inspection image",
                type=["jpg", "jpeg", "png", "webp"],
                key=f"history_replacement_image_{_hn}"
            )

            save_edit = st.form_submit_button(
                "Save Record Changes",
                type="primary"
            )

        if save_edit:

            if not edit_product_name.strip():

                st.error("Product name cannot be empty.")

            elif not edit_mrp.strip():

                st.error("MRP cannot be empty.")

            elif not edit_quantity.strip():

                st.error("Net quantity cannot be empty.")

            else:

                replacement_bytes = None

                if replacement_image is not None:

                    try:

                        image_bytes = replacement_image.getvalue()

                        with Image.open(
                            io.BytesIO(image_bytes)
                        ) as image:

                            image.verify()

                        replacement_bytes = image_bytes

                    except Exception:

                        st.error(
                            "The replacement file is not a valid image."
                        )

                        st.stop()

                try:

                    update_history_record(
                        record_id=edit_record_id,
                        product_name=edit_product_name,
                        mrp=edit_mrp,
                        net_quantity=edit_quantity,
                        replacement_image=replacement_bytes
                    )

                    lm_flash(
                        "success",
                        "Inspection record updated successfully."
                    )

                    st.session_state["history_nonce"] = _hn + 1

                    st.rerun()

                except Exception as error:

                    st.error(
                        "Could not update the inspection record."
                    )

                    st.exception(error)

    # --------------------------------------------------------
    # DELETE INDIVIDUAL RECORD
    # --------------------------------------------------------

    st.divider()

    st.subheader("Delete Individual Inspection")

    delete_label = st.selectbox(
        "Select inspection to delete",
        options=list(edit_record_options.keys()),
        index=None,
        placeholder="Choose a record to delete",
        key=f"history_delete_selection_{_hn}"
    )

    delete_record_id = edit_record_options.get(delete_label)

    confirm_single_delete = st.checkbox(
        "I confirm that I want to permanently delete this inspection record.",
        key=f"history_confirm_single_delete_{_hn}"
    )

    if st.button(
        "Delete Selected Inspection",
        type="secondary",
        key="history_delete_single_button"
    ):

        if delete_record_id is None:

            st.warning(
                "Select an inspection record to delete first."
            )

        elif not confirm_single_delete:

            st.warning(
                "Confirm the deletion using the checkbox first."
            )

        else:

            try:

                delete_inspection(delete_record_id)

                st.cache_data.clear()

                lm_flash(
                    "success",
                    "Deleted: " + str(delete_label)
                )

                st.session_state["history_nonce"] = _hn + 1

                st.rerun()

            except Exception as error:

                st.error("Record deletion failed.")

                st.exception(error)

    # --------------------------------------------------------
    # BULK RECORD DELETION
    # --------------------------------------------------------

    st.divider()

    st.subheader("Bulk Inspection Management")

    st.warning(
        "Bulk deletion permanently removes selected records "
        "from the inspection database. Download a backup first "
        "if you need to preserve the existing data."
    )

    bulk_delete_options = {
        f"{row[1]} | {row[3]} | {row[2]}": row[0]
        for row in history_rows
    }

    bulk_delete_labels = st.multiselect(
        "Select multiple inspection records",
        options=list(bulk_delete_options.keys()),
        key=f"history_bulk_delete_selection_{_hn}"
    )

    selected_delete_ids = [
        bulk_delete_options[label]
        for label in bulk_delete_labels
    ]

    st.metric(
        "Records selected for deletion",
        len(selected_delete_ids)
    )

    confirm_bulk_delete = st.checkbox(
        "I understand that the selected records will be permanently deleted.",
        key=f"history_confirm_bulk_delete_{_hn}"
    )

    if st.button(
        "Delete Selected Records",
        type="secondary",
        key="history_bulk_delete_button"
    ):

        if not selected_delete_ids:

            st.warning("Select at least one record.")

        elif not confirm_bulk_delete:

            st.warning("Confirm bulk deletion first.")

        else:

            try:

                delete_inspections(selected_delete_ids)

                st.cache_data.clear()

                lm_flash(
                    "success",
                    f"{len(selected_delete_ids)} record(s) deleted successfully."
                )

                st.session_state["history_nonce"] = _hn + 1

                st.rerun()

            except Exception as error:

                st.error("Bulk deletion failed.")

                st.exception(error)

    # --------------------------------------------------------
    # COMPLETE DATABASE BACKUP
    # --------------------------------------------------------

    st.divider()

    st.subheader("Database Backup")

    st.write(
        "Download a complete SQL backup of the inspection database. "
        "The backup includes the database tables and stored inspection data."
    )

    try:

        backup_data = make_database_backup()

        st.download_button(
            label="Download Complete Database Backup",
            data=backup_data,
            file_name=(
                "LegalMetrix_Database_Backup_"
                + datetime.now().strftime("%Y%m%d_%H%M%S")
                + ".sql"
            ),
            mime="application/sql",
            key="history_database_backup"
        )

    except Exception as error:

        st.error(
            "Database backup could not be generated."
        )

        st.exception(error)

    # --------------------------------------------------------
    # HISTORY DISCLAIMER
    # --------------------------------------------------------

    st.divider()

    st.caption(
        "Inspection history is maintained locally using SQLite. "
        "Editing historical product information does not automatically "
        "rerun the original AI extraction or legal rule evaluation. "
        "Historical inspection results should be interpreted with "
        "their original inspection context."
    )


# ============================================================
# END OF PART 6 OF 8
# PART 7: REPORTS AND ANALYTICS
# ============================================================
# ============================================================
# PART 7 OF 8 — REPORTS AND ANALYTICS
# PART 12A — ANALYTICS HELPER FUNCTIONS
# ============================================================


# ------------------------------------------------------------
# ANALYTICS DATA RETRIEVAL
# ------------------------------------------------------------

@st.cache_data(ttl=3, show_spinner=False)
def get_analytics_history():

    """
    Retrieve inspection records and stored processing metrics.

    Uses the existing inspection database.
    Does not modify existing records.
    """

    with sqlite3.connect(DB_PATH) as con:

        rows = con.execute("""
            SELECT
                id,
                inspection_id,
                date_time,
                product_name,
                mrp,
                net_quantity,
                total_checks,
                passed,
                needs_review,
                status,
                processing_seconds,
                manual_baseline_minutes,
                estimated_time_saved_minutes,
                inspection_mode,
                evidence_json,
                rule_results_json

            FROM inspections

            ORDER BY id DESC

        """).fetchall()

    columns = [
        "Database ID",
        "Inspection ID",
        "Date and Time",
        "Product Name",
        "MRP",
        "Net Quantity",
        "Total Checks",
        "Passed",
        "Needs Review",
        "Status",
        "Processing Seconds",
        "Manual Baseline Minutes",
        "Estimated Time Saved Minutes",
        "Inspection Mode",
        "Evidence JSON",
        "Rule Results JSON"
    ]

    return [
        dict(zip(columns, row))
        for row in rows
    ]


# ------------------------------------------------------------
# SELECTED INSPECTION EVIDENCE
# ------------------------------------------------------------

def get_inspection_evidence_detail(inspection_id):

    """Load image and evidence only for the selected analytics record."""

    with sqlite3.connect(DB_PATH) as con:

        row = con.execute(
            """
            SELECT image_blob, evidence_json, rule_results_json
            FROM inspections
            WHERE inspection_id = ?
            LIMIT 1
            """,
            (inspection_id,)
        ).fetchone()

    if not row:

        return None

    return {
        "image_blob": row[0],
        "evidence_json": row[1],
        "rule_results_json": row[2]
    }


# ------------------------------------------------------------
# ANALYTICS DATE PARSER
# ------------------------------------------------------------

def parse_inspection_datetime(value):

    if not value:

        return None

    try:

        return datetime.strptime(
            str(value),
            "%d-%m-%Y %H:%M:%S"
        )

    except (ValueError, TypeError):

        return None


# ------------------------------------------------------------
# ANALYTICS STATUS CLASSIFICATION
# ------------------------------------------------------------

def classify_inspection_status(status):

    status = str(status or "").upper()

    if "PRIORITY 1" in status:

        return "Critical Review"

    if "PRIORITY 2" in status:

        return "Human Review"

    if "PRIORITY 3" in status:

        return "Screening Passed"

    return "Other / Unknown"


# ------------------------------------------------------------
# REPORT CSV GENERATOR
# ------------------------------------------------------------

def make_analytics_csv(records):

    output = io.StringIO()

    writer = csv.writer(output)

    writer.writerow([
        "Inspection ID",
        "Inspection Mode",
        "Date and Time",
        "Product Name",
        "MRP",
        "Net Quantity",
        "Total Checks",
        "Passed",
        "Needs Review",
        "Status",
        "Processing Seconds",
        "Manual Baseline Minutes",
        "Estimated Time Saved Minutes"
    ])

    for item in records:

        writer.writerow([
            item["Inspection ID"],
            item.get("Inspection Mode", "Not recorded"),
            item["Date and Time"],
            item["Product Name"],
            item["MRP"],
            item["Net Quantity"],
            item["Total Checks"],
            item["Passed"],
            item["Needs Review"],
            item["Status"],
            item["Processing Seconds"],
            item["Manual Baseline Minutes"],
            item["Estimated Time Saved Minutes"]
        ])

    return output.getvalue().encode("utf-8-sig")


# ------------------------------------------------------------
# HTML MANAGEMENT REPORT GENERATOR
# ------------------------------------------------------------
def make_analytics_html_report(
    records,
    metrics,
    start_date,
    end_date
):

    def safe(value):

        return html.escape(
            str(
                value if value is not None
                else "Not available"
            )
        )

    table_rows = ""

    for item in records:

        table_rows += f"""
        <tr>
            <td>{safe(item['Inspection ID'])}</td>
            <td>{safe(item['Date and Time'])}</td>
            <td>{safe(item['Product Name'])}</td>
            <td>{safe(item['MRP'])}</td>
            <td>{safe(item['Net Quantity'])}</td>
            <td>{safe(item['Total Checks'])}</td>
            <td>{safe(item['Passed'])}</td>
            <td>{safe(item['Needs Review'])}</td>
            <td>{safe(item['Status'])}</td>
            <td>{safe(item['Processing Seconds'])}</td>
        </tr>
        """

    if not table_rows:

        table_rows = """
        <tr>
            <td colspan="10">
                No inspection records available.
            </td>
        </tr>
        """

    generated_at = datetime.now().strftime(
        "%d-%m-%Y %H:%M:%S"
    )

    return f"""
    <!DOCTYPE html>
    <html>
    <head>

        <meta charset="UTF-8">

        <title>LegalMetrix AI Analytics Report</title>

        <style>

            body {{
                font-family: Arial, sans-serif;
                background: #f8fafc;
                color: #1e293b;
                margin: 30px;
            }}

            h1, h2 {{
                color: #14532d;
            }}

            .header {{
                background: #14532d;
                color: white;
                padding: 25px;
                border-radius: 12px;
            }}

            .header h1 {{
                color: white;
            }}

            .metric-container {{
                display: grid;
                grid-template-columns: repeat(3, 1fr);
                gap: 15px;
                margin: 25px 0;
            }}

            .metric {{
                background: white;
                padding: 18px;
                border: 1px solid #bbf7d0;
                border-radius: 10px;
            }}

            .metric h3 {{
                color: #64748b;
                font-size: 13px;
            }}

            .metric p {{
                font-size: 24px;
                font-weight: bold;
                color: #14532d;
            }}

            table {{
                width: 100%;
                border-collapse: collapse;
                background: white;
                margin-top: 15px;
                font-size: 12px;
            }}

            th, td {{
                border: 1px solid #cbd5e1;
                padding: 9px;
                text-align: left;
            }}

            th {{
                background: #dcfce7;
            }}

            .notice {{
                background: #fef3c7;
                padding: 15px;
                border-radius: 8px;
                margin-top: 25px;
            }}

        </style>

    </head>

    <body>

        <div class="header">

            <h1>LegalMetrix AI</h1>

            <p>Inspection Reports and Analytics</p>

            <p>Reporting period:
            {safe(start_date)} to {safe(end_date)}</p>

            <p>Generated: {safe(generated_at)}</p>

        </div>

        <h2>Executive Summary</h2>

        <div class="metric-container">

            <div class="metric">
                <h3>Total Inspections</h3>
                <p>{metrics['total']}</p>
            </div>

            <div class="metric">
                <h3>Critical Reviews</h3>
                <p>{metrics['critical']}</p>
            </div>

            <div class="metric">
                <h3>Human Reviews</h3>
                <p>{metrics['human_review']}</p>
            </div>

            <div class="metric">
                <h3>Screening Passed</h3>
                <p>{metrics['passed']}</p>
            </div>

            <div class="metric">
                <h3>Average Processing Time</h3>
                <p>{metrics['average_processing']:.2f} sec</p>
            </div>

            <div class="metric">
                <h3>Recorded Time Saved</h3>
                <p>{metrics['time_saved']:.2f} min</p>
            </div>

        </div>

        <h2>Inspection Record Details</h2>

        <table>

            <thead>

                <tr>
                    <th>Inspection ID</th>
                    <th>Date</th>
                    <th>Product</th>
                    <th>MRP</th>
                    <th>Quantity</th>
                    <th>Total Checks</th>
                    <th>Passed</th>
                    <th>Review</th>
                    <th>Status</th>
                    <th>Processing Sec</th>
                </tr>

            </thead>

            <tbody>

                {table_rows}

            </tbody>

        </table>

        <div class="notice">

            <strong>Important Disclaimer</strong>

            <p>
                This report presents recorded automated screening
                and inspection statistics. Screening results do not
                establish final legal compliance or a legal violation.
                All findings require verification by an authorized officer.
            </p>

        </div>

    </body>
    </html>
    """


# ============================================================
# PART 12 — AI LEGAL ASSISTANT
# ============================================================

if selected_page == "AI Legal Assistant":

    st.title("AI Legal Assistant")

    st.caption(
        "Research Indian Legal Metrology requirements using "
        "indexed legal documents and evidence-grounded AI answers."
    )

    # --------------------------------------------------------
    # CHECK LEGAL RAG MODULE
    # --------------------------------------------------------

    if not LEGAL_RAG_AVAILABLE:

        st.error(
            "The Legal RAG module could not be loaded."
        )

        st.code(
            LEGAL_RAG_IMPORT_ERROR
            or "Unknown import error."
        )

        st.info(
            "Check that legal_rag.py is in the same folder "
            "as app.py and that its required dependencies are installed."
        )

        st.stop()

    # --------------------------------------------------------
    # LOAD GEMINI CLIENT
    # --------------------------------------------------------

    try:

        legal_client = require_gemini_client()

    except Exception as error:

        st.error(
            "Gemini client could not be initialized."
        )

        st.caption(f"Technical detail: {error}")

        st.stop()

    # --------------------------------------------------------
    # TABS
    # --------------------------------------------------------

    upload_tab, sources_tab, review_tab, ask_tab = st.tabs(
        [
            "Upload Legal PDF",
            "Source Library",
            "Verify Sources",
            "Ask Legal Questions"
        ]
    )

    # ========================================================
    # TAB 1 — UPLOAD AND INDEX LEGAL PDF
    # ========================================================

    with upload_tab:

        st.subheader("Upload an Official Legal Document")

        st.warning(
            "Only upload legal documents obtained from reliable "
            "official sources. Newly indexed documents are saved "
            "as DRAFT and are not used in normal answers until verified."
        )

        with st.form("legal_rag_upload_form"):

            uploaded_pdf = st.file_uploader(
                "Choose a legal PDF",
                type=["pdf"],
                key="legal_rag_pdf"
            )

            document_title = st.text_input(
                "Document title",
                placeholder="Example: Legal Metrology Act, 2009"
            )

            issuing_authority = st.text_input(
                "Issuing authority",
                placeholder="Example: Government of India"
            )

            document_type = st.selectbox(
                "Document type",
                [
                    "Act",
                    "Rules",
                    "Amendment",
                    "Notification",
                    "Order",
                    "Guidelines",
                    "Other"
                ]
            )

            source_url = st.text_input(
                "Official source URL (optional)"
            )

            published_date = st.text_input(
                "Publication date (optional)",
                placeholder="YYYY-MM-DD"
            )

            effective_date = st.text_input(
                "Effective date (optional)",
                placeholder="YYYY-MM-DD"
            )

            amendment_notes = st.text_area(
                "Amendment notes (optional)"
            )

            upload_submitted = st.form_submit_button(
                "Index Legal Document",
                use_container_width=True
            )

        if upload_submitted:

            if uploaded_pdf is None:

                st.error("Please upload a PDF document.")

            elif not document_title.strip():

                st.error("Document title is required.")

            elif not issuing_authority.strip():

                st.error("Issuing authority is required.")

            else:

                try:

                    with st.spinner(
                        "Extracting legal text and generating embeddings..."
                    ):

                        ingestion_result = legal_rag.ingest_pdf(
                            client=legal_client,
                            pdf_bytes=uploaded_pdf.getvalue(),
                            filename=uploaded_pdf.name,
                            title=document_title,
                            authority=issuing_authority,
                            document_type=document_type,
                            source_url=source_url,
                            published_date=published_date,
                            effective_date=effective_date,
                            amendment_notes=amendment_notes
                        )

                    st.success(
                        "Legal document indexed successfully."
                    )

                    st.write(
                        "**Document ID:**",
                        ingestion_result["source_id"]
                    )

                    st.write(
                        "**Title:**",
                        ingestion_result["title"]
                    )

                    st.write(
                        "**Pages extracted:**",
                        ingestion_result["pages"]
                    )

                    st.write(
                        "**Chunks created:**",
                        ingestion_result["chunks"]
                    )

                    st.write(
                        "**Pages processed using OCR:**",
                        ingestion_result["ocr_pages"]
                    )

                    st.warning(
                        "Status: DRAFT. A human reviewer must verify "
                        "this source before it is used in normal legal answers."
                    )

                except Exception as error:

                    st.error("Legal PDF indexing failed.")

                    st.caption(f"Technical detail: {error}")

    # ========================================================
    # TAB 2 — SOURCE LIBRARY
    # ========================================================

    with sources_tab:

        st.subheader("Indexed Legal Source Library")

        try:

            legal_sources = legal_rag.list_sources()

            if not legal_sources:

                st.info(
                    "No legal documents have been indexed yet. "
                    "Upload a PDF in the Upload Legal PDF tab."
                )

            else:

                st.write(
                    f"**Total indexed documents:** {len(legal_sources)}"
                )

                for source in legal_sources:

                    with st.expander(
                        f"{source.get('title', 'Untitled')} "
                        f"— {source.get('status', 'UNKNOWN')}"
                    ):

                        st.write(
                            "**Source ID:**",
                            source.get("source_id", "")
                        )

                        st.write(
                            "**Authority:**",
                            source.get("authority", "")
                        )

                        st.write(
                            "**Document type:**",
                            source.get("document_type", "")
                        )

                        st.write(
                            "**Publication date:**",
                            source.get("published_date") or "Not specified"
                        )

                        st.write(
                            "**Effective date:**",
                            source.get("effective_date") or "Not specified"
                        )

                        st.write(
                            "**Status:**",
                            source.get("status", "")
                        )

                        st.write(
                            "**Reviewer:**",
                            source.get("reviewer") or "Not reviewed"
                        )

                        st.write(
                            "**Review note:**",
                            source.get("review_note") or "Not available"
                        )

                        if source.get("source_url"):

                            st.markdown(
                                f"[Open official source]({source['source_url']})"
                            )

        except Exception as error:

            st.error("Could not load the legal source library.")

            st.caption(f"Technical detail: {error}")

    # ========================================================
    # TAB 3 — SOURCE VERIFICATION
    # ========================================================

    with review_tab:

        st.subheader("Human Review and Source Verification")

        st.caption(
            "Review the original legal document before changing its status."
        )

        try:

            review_sources = legal_rag.list_sources()

            if not review_sources:

                st.info("There are no indexed documents to review.")

            else:

                source_options = {
                    (
                        f"{item.get('title', 'Untitled')} "
                        f"({item.get('status', 'UNKNOWN')}) — "
                        f"{item.get('source_id', '')}"
                    ): item.get("source_id")
                    for item in review_sources
                }

                selected_source_label = st.selectbox(
                    "Select a legal document",
                    list(source_options.keys()),
                    key="legal_review_source"
                )

                selected_source_id = source_options[
                    selected_source_label
                ]

                selected_source = legal_rag.get_source(
                    selected_source_id
                )

                if selected_source:

                    st.write(
                        "**Current status:**",
                        selected_source.get("status", "")
                    )

                    st.write(
                        "**Issuing authority:**",
                        selected_source.get("authority", "")
                    )

                    st.write(
                        "**Official URL:**",
                        selected_source.get("source_url") or "Not provided"
                    )

                reviewer_name = st.text_input(
                    "Reviewer name",
                    key="legal_reviewer_name"
                )

                review_decision = st.selectbox(
                    "Review decision",
                    [
                        "VERIFIED",
                        "WITHDRAWN"
                    ]
                )

                review_note = st.text_area(
                    "Review basis / reason",
                    key="legal_review_note",
                    placeholder=(
                        "Explain what was checked, including the "
                        "official source and document authenticity."
                    )
                )

                if st.button(
                    "Save Source Review",
                    use_container_width=True
                ):

                    try:

                        review_result = legal_rag.review_source(
                            source_id=selected_source_id,
                            reviewer=reviewer_name,
                            decision=review_decision,
                            review_note=review_note
                        )

                        st.success(
                            "Source review saved successfully."
                        )

                        st.write(
                            "**New status:**",
                            review_result["decision"]
                        )

                        st.rerun()

                    except Exception as error:

                        st.error("Could not save the source review.")

                        st.caption(f"Technical detail: {error}")

                st.divider()

                st.markdown("**Previous review history**")

                review_history = legal_rag.get_source_reviews(
                    selected_source_id
                )

                if review_history:

                    st.dataframe(
                        review_history,
                        use_container_width=True,
                        hide_index=True
                    )

                else:

                    st.info("No previous reviews are recorded.")

        except Exception as error:

            st.error("Source verification section failed.")

            st.caption(f"Technical detail: {error}")

    # ========================================================
    # TAB 4 — ASK LEGAL QUESTIONS
    # ========================================================

    with ask_tab:

        st.subheader("Ask a Legal Metrology Question")

        st.caption(
            "Answers are generated from retrieved passages in "
            "your indexed legal document library."
        )

        legal_question = st.text_area(
            "Enter your legal question",
            placeholder=(
                "Example: What declarations are required "
                "on a pre-packaged commodity?"
            ),
            height=120,
            key="legal_rag_question"
        )

        col1, col2 = st.columns(2)

        with col1:

            top_k = st.slider(
                "Number of evidence passages",
                min_value=1,
                max_value=10,
                value=5
            )

        with col2:

            min_score = st.slider(
                "Minimum retrieval score",
                min_value=0.0,
                max_value=1.0,
                value=0.12,
                step=0.01
            )

        include_unverified = st.checkbox(
            "Include DRAFT sources",
            value=False,
            help=(
                "When enabled, DRAFT documents may be included. "
                "Their unverified status must be considered."
            )
        )

        if include_unverified:

            st.warning(
                "DRAFT sources are unverified. Answers using them "
                "must not be treated as confirmed legal requirements."
            )

        if st.button(
            "Generate Grounded Legal Answer",
            use_container_width=True
        ):

            if not legal_question.strip():

                st.warning("Please enter a legal question.")

            else:

                try:

                    with st.spinner(
                        "Retrieving legal evidence and generating an answer..."
                    ):

                        legal_result = legal_rag.answer_legal_question(
                            client=legal_client,
                            question=legal_question,
                            top_k=top_k,
                            include_unverified=include_unverified,
                            min_score=min_score
                        )

                    st.session_state["legal_rag_last_result"] = {
                        "question": legal_question,
                        "result": legal_result
                    }

                except Exception as error:

                    st.error(
                        "The Legal Assistant could not generate an answer."
                    )

                    st.caption(f"Technical detail: {error}")

        # ----------------------------------------------------
        # DISPLAY ANSWER
        # ----------------------------------------------------

        saved_legal_result = st.session_state.get(
            "legal_rag_last_result"
        )

        if saved_legal_result:

            st.divider()

            st.markdown("### Legal Research Answer")

            st.markdown(
                saved_legal_result["result"]["answer"]
            )

            st.write(
                "**Grounded in retrieved evidence:**",
                (
                    "Yes"
                    if saved_legal_result["result"]["grounded"]
                    else "No — sufficient evidence was not found"
                )
            )

            limitations = saved_legal_result["result"].get(
                "limitations",
                []
            )

            if limitations:

                st.warning("Evidence limitations")

                for limitation in limitations:

                    st.write(f"- {limitation}")

            # ------------------------------------------------
            # RETRIEVED SOURCE PASSAGES
            # ------------------------------------------------

            retrieved_sources = saved_legal_result[
                "result"
            ].get("sources", [])

            st.markdown("### Retrieved Legal Evidence")

            if retrieved_sources:

                for index, item in enumerate(
                    retrieved_sources,
                    start=1
                ):

                    citation = item.get(
                        "citation_id",
                        f"S{index}"
                    )

                    with st.expander(
                        f"[{citation}] "
                        f"{item.get('title', 'Legal document')} "
                        f"— Page {item.get('page_number', 'N/A')}"
                    ):

                        st.write(
                            "**Source ID:**",
                            item.get("source_id", "")
                        )

                        st.write(
                            "**Authority:**",
                            item.get("authority", "")
                        )

                        st.write(
                            "**Verification status:**",
                            item.get("status", "")
                        )

                        st.write(
                            "**PDF page:**",
                            item.get("page_number", "")
                        )

                        st.write(
                            "**Extraction method:**",
                            item.get("extraction_method", "")
                        )

                        st.write(
                            "**Retrieval score:**",
                            item.get("score", "")
                        )

                        st.markdown("**Retrieved legal text**")

                        st.write(
                            item.get("content", "")
                        )

                        if item.get("source_url"):

                            st.markdown(
                                f"[Open official source]({item['source_url']})"
                            )

            else:

                st.info(
                    "No sufficiently relevant verified passages "
                    "were found in the indexed source library."
                )

            st.caption(
                "LegalMetrix AI provides evidence-assisted legal research. "
                "Always check the original official document and verify "
                "the applicable law before making compliance decisions."
            )

# ============================================================
# REPORTS AND ANALYTICS PAGE
# ============================================================

if selected_page == "Reports & Analytics":

    st.title("Reports and Analytics")

    st.caption(
        "A consolidated view of inspection outcomes, rule-check evidence, "
        "product trends, processing performance and downloadable reports."
    )

    # --------------------------------------------------------
    # LOAD DATABASE RECORDS
    # --------------------------------------------------------

    try:

        all_analytics_records = get_analytics_history()

    except Exception as error:

        st.error(
            "Unable to retrieve analytics from the inspection database."
        )

        st.exception(error)

        st.stop()

    if not all_analytics_records:

        st.info(
            "No inspection records are available for analytics. "
            "Complete an inspection first."
        )

        st.stop()

    # --------------------------------------------------------
    # REPORTING PERIOD FILTER
    # --------------------------------------------------------

    st.divider()

    st.subheader("Select Reporting Period")

    valid_dates = []

    for item in all_analytics_records:

        parsed = parse_inspection_datetime(
            item["Date and Time"]
        )

        if parsed:
            valid_dates.append(parsed.date())

    if valid_dates:

        earliest_date = min(valid_dates)

        latest_date = max(valid_dates)

        filter_col1, filter_col2 = st.columns(2)

        with filter_col1:

            report_start_date = st.date_input(
                "Start date",
                value=earliest_date,
                min_value=earliest_date,
                max_value=latest_date,
                key="analytics_start_date"
            )

        with filter_col2:

            report_end_date = st.date_input(
                "End date",
                value=latest_date,
                min_value=earliest_date,
                max_value=latest_date,
                key="analytics_end_date"
            )

    else:

        report_start_date = date.min

        report_end_date = date.max

        st.warning(
            "Inspection dates could not be parsed. "
            "Records with unrecognized dates will not be included."
        )

    if report_start_date > report_end_date:

        st.error(
            "Start date cannot be later than end date."
        )

        st.stop()

    # --------------------------------------------------------
    # FILTER RECORDS
    # --------------------------------------------------------

    analytics_records = []

    for item in all_analytics_records:

        parsed = parse_inspection_datetime(
            item["Date and Time"]
        )

        if parsed is None:
            continue

        if (
            report_start_date
            <= parsed.date()
            <= report_end_date
        ):

            analytics_records.append(item)

    if not analytics_records:

        st.warning(
            "No inspection records exist in the selected period."
        )

        st.stop()

    # --------------------------------------------------------
    # MODE AND OUTCOME FILTERS
    # --------------------------------------------------------

    st.subheader("Refine Dashboard")

    available_modes = sorted({
        str(item.get("Inspection Mode") or "Not recorded")
        for item in analytics_records
    })

    outcome_options = [
        "All outcomes",
        "Critical Review",
        "Human Review",
        "Screening Passed",
        "Other / Unknown"
    ]

    mode_col, outcome_col = st.columns(2)

    with mode_col:

        selected_mode_filter = st.selectbox(
            "Inspection mode",
            ["All modes"] + available_modes,
            key="analytics_mode_filter"
        )

    with outcome_col:

        selected_outcome_filter = st.selectbox(
            "Screening outcome",
            outcome_options,
            key="analytics_outcome_filter"
        )

    if selected_mode_filter != "All modes":

        analytics_records = [
            item for item in analytics_records
            if str(item.get("Inspection Mode") or "Not recorded")
            == selected_mode_filter
        ]

    if selected_outcome_filter != "All outcomes":

        analytics_records = [
            item for item in analytics_records
            if classify_inspection_status(item.get("Status"))
            == selected_outcome_filter
        ]

    if not analytics_records:

        st.warning(
            "No records match the selected date, mode and outcome filters."
        )

        st.stop()

    # --------------------------------------------------------
    # CALCULATE REPORT METRICS
    # --------------------------------------------------------

    total_inspections = len(
        analytics_records
    )

    critical_inspections = sum(
        classify_inspection_status(
            item["Status"]
        ) == "Critical Review"
        for item in analytics_records
    )

    human_review_inspections = sum(
        classify_inspection_status(
            item["Status"]
        ) == "Human Review"
        for item in analytics_records
    )

    screening_passed = sum(
        classify_inspection_status(
            item["Status"]
        ) == "Screening Passed"
        for item in analytics_records
    )

    total_checks = sum(
        int(item["Total Checks"] or 0)
        for item in analytics_records
    )

    total_passed_checks = sum(
        int(item["Passed"] or 0)
        for item in analytics_records
    )

    total_review_checks = sum(
        int(item["Needs Review"] or 0)
        for item in analytics_records
    )

    processing_values = [
        max(0, float(item["Processing Seconds"] or 0))
        for item in analytics_records
    ]

    average_processing = (
        sum(processing_values) / len(processing_values)
        if processing_values
        else 0
    )

    total_processing = sum(
        processing_values
    )

    time_saved_values = [
        max(
            0,
            float(
                item["Estimated Time Saved Minutes"] or 0
            )
        )
        for item in analytics_records
    ]

    total_time_saved = sum(
        time_saved_values
    )

    average_time_saved = (
        total_time_saved / total_inspections
        if total_inspections
        else 0
    )

    # --------------------------------------------------------
    # OVERALL KPI DASHBOARD
    # --------------------------------------------------------

    st.divider()

    st.subheader("Overall Inspection Performance")

    st.metric(
        "Inspections in Selected Period",
        total_inspections
    )

    k1, k2, k3, k4 = st.columns(4)

    k1.metric("Critical Reviews", critical_inspections)
    k2.metric("Human Reviews", human_review_inspections)
    k3.metric("Screening Passed", screening_passed)
    k4.metric("Total Rule Checks", total_checks)

    k5, k6, k7, k8 = st.columns(4)

    k5.metric("Passed Checks", total_passed_checks)
    k6.metric("Checks Needing Review", total_review_checks)

    k7.metric(
        "Average Processing",
        f"{average_processing:.2f} sec"
    )

    k8.metric(
        "Recorded Time Saved",
        f"{total_time_saved:.2f} min"
    )

    st.divider()

    # --------------------------------------------------------
    # SCREENING STATUS DISTRIBUTION
    # --------------------------------------------------------

    st.subheader(
        "Inspection Status Distribution"
    )

    status_counts = {
        "Critical Review": critical_inspections,
        "Human Review": human_review_inspections,
        "Screening Passed": screening_passed,
        "Other / Unknown": sum(
            classify_inspection_status(
                item["Status"]
            ) == "Other / Unknown"
            for item in analytics_records
        )
    }

    status_rows = [
        {
            "Status": status,
            "Inspections": count
        }
        for status, count in status_counts.items()
    ]

    status_col1, status_col2 = st.columns(2)

    with status_col1:

        st.bar_chart(
            status_rows,
            x="Status",
            y="Inspections",
            height=320
        )

    with status_col2:

        st.dataframe(
            status_rows,
            use_container_width=True,
            hide_index=True
        )

    # --------------------------------------------------------
    # MONTHLY INSPECTION TREND
    # PART 12C CONTINUES HERE
    # --------------------------------------------------------
    # --------------------------------------------------------
    # MONTHLY INSPECTION TREND
    # --------------------------------------------------------

    st.divider()

    st.subheader(
        "Monthly Inspection Trends"
    )

    monthly_counts = {}

    for item in analytics_records:

        parsed = parse_inspection_datetime(
            item["Date and Time"]
        )

        if parsed is None:
            continue

        month_key = parsed.strftime(
            "%Y-%m"
        )

        monthly_counts[month_key] = (
            monthly_counts.get(month_key, 0) + 1
        )

    monthly_rows = [
        {
            "Month": month,
            "Inspections": count
        }
        for month, count in sorted(
            monthly_counts.items()
        )
    ]

    if monthly_rows:

        st.line_chart(
            monthly_rows,
            x="Month",
            y="Inspections",
            height=320
        )

        st.dataframe(
            monthly_rows,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "Monthly trends are unavailable."
        )

    with st.expander("More detailed analytics (optional)", expanded=False):

        # --------------------------------------------------------
        # PRODUCT-WISE ANALYSIS
        # --------------------------------------------------------

        st.divider()

        st.subheader(
            "Product-Wise Inspection Analysis"
        )

        product_counts = {}

        product_statuses = {}

        for item in analytics_records:

            product = str(
                item["Product Name"] or "Unknown Product"
            ).strip()

            product_counts[product] = (
                product_counts.get(product, 0) + 1
            )

            if product not in product_statuses:

                product_statuses[product] = {
                    "Critical Review": 0,
                    "Human Review": 0,
                    "Screening Passed": 0,
                    "Other / Unknown": 0
                }

            category = classify_inspection_status(
                item["Status"]
            )

            product_statuses[product][category] += 1

        product_rows = []

        for product, count in sorted(
            product_counts.items(),
            key=lambda pair: pair[1],
            reverse=True
        ):

            product_rows.append({
                "Product": product,
                "Inspections": count,
                **product_statuses[product]
            })

        if product_rows:

            st.bar_chart(
                [
                    {
                        "Product": item["Product"],
                        "Inspections": item["Inspections"]
                    }
                    for item in product_rows[:10]
                ],
                x="Product",
                y="Inspections",
                height=350
            )

            st.dataframe(
                product_rows,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info(
                "Product-wise analysis is unavailable."
            )

        # --------------------------------------------------------
        # DATE-WISE INSPECTION ANALYSIS
        # --------------------------------------------------------

        st.divider()

        st.subheader(
            "Daily Inspection Activity"
        )

        daily_counts = {}

        for item in analytics_records:

            parsed = parse_inspection_datetime(
                item["Date and Time"]
            )

            if parsed is None:
                continue

            day_key = parsed.strftime(
                "%Y-%m-%d"
            )

            daily_counts[day_key] = (
                daily_counts.get(day_key, 0) + 1
            )

        daily_rows = [
            {
                "Date": day,
                "Inspections": count
            }
            for day, count in sorted(
                daily_counts.items()
            )
        ]

        if daily_rows:

            st.bar_chart(
                daily_rows,
                x="Date",
                y="Inspections",
                height=300
            )

            st.dataframe(
                daily_rows,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info(
                "Daily inspection activity is unavailable."
            )

        # --------------------------------------------------------
        # PROCESSING PERFORMANCE
        # --------------------------------------------------------

        st.divider()

        st.subheader(
            "AI Processing Performance"
        )

        processing_col1, processing_col2, processing_col3 = st.columns(3)

        processing_col1.metric(
            "Total Processing Time",
            f"{total_processing:.2f} sec"
        )

        processing_col2.metric(
            "Average Processing Time",
            f"{average_processing:.2f} sec"
        )

        processing_col3.metric(
            "Total Processing Time",
            f"{total_processing / 60:.2f} min"
        )

        processing_rows = []

        for item in analytics_records:

            processing_rows.append({
                "Inspection ID": item["Inspection ID"],
                "Product": item["Product Name"],
                "Processing Seconds": float(
                    item["Processing Seconds"] or 0
                )
            })

        if processing_rows:

            st.bar_chart(
                processing_rows,
                x="Inspection ID",
                y="Processing Seconds",
                height=320
            )

            st.dataframe(
                processing_rows,
                use_container_width=True,
                hide_index=True
            )

        # --------------------------------------------------------
        # AUTOMATION TIME SAVINGS
        # --------------------------------------------------------

        st.divider()

        st.subheader(
            "Estimated Time Saved Through Automation"
        )

        st.write(
            "The application stores a manual inspection baseline "
            "and an estimated time-saving value for each inspection."
        )

        time_col1, time_col2, time_col3 = st.columns(3)

        time_col1.metric(
            "Recorded Time Saved",
            f"{total_time_saved:.2f} minutes"
        )

        time_col2.metric(
            "Average Time Saved",
            f"{average_time_saved:.2f} minutes"
        )

        time_col3.metric(
            "Recorded Time Saved",
            f"{total_time_saved / 60:.2f} hours"
        )

        time_rows = [
            {
                "Inspection ID": item["Inspection ID"],
                "Manual Baseline (min)": float(
                    item["Manual Baseline Minutes"] or 0
                ),
                "AI Processing (min)": (
                    float(item["Processing Seconds"] or 0) / 60
                ),
                "Recorded Time Saved (min)": float(
                    item["Estimated Time Saved Minutes"] or 0
                )
            }
            for item in analytics_records
        ]

        st.dataframe(
            time_rows,
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "Time savings are database-recorded estimates, not "
            "independently measured productivity improvements. "
            "Records with a zero saved-time value remain zero."
        )

        # --------------------------------------------------------
        # RULE CHECK STATISTICS
        # --------------------------------------------------------

        st.divider()

        st.subheader(
            "Rule Evaluation Statistics"
        )

        rule_rows = [
            {
                "Metric": "Total Rule Checks",
                "Count": total_checks
            },
            {
                "Metric": "Passed Checks",
                "Count": total_passed_checks
            },
            {
                "Metric": "Checks Needing Review",
                "Count": total_review_checks
            }
        ]

        st.bar_chart(
            rule_rows,
            x="Metric",
            y="Count",
            height=300
        )

        st.dataframe(
            rule_rows,
            use_container_width=True,
            hide_index=True
        )

        # --------------------------------------------------------
        # EVIDENCE COMPLETENESS AND RULE FINDINGS
        # --------------------------------------------------------

        evidence_field_counts = {}

        rule_finding_counts = {}

        evidence_records_available = 0

        for record_item in analytics_records:

            raw_evidence = record_item.get(
                "Evidence JSON"
            )

            raw_rules = record_item.get(
                "Rule Results JSON"
            )

            try:

                evidence_data = (
                    json.loads(raw_evidence)
                    if raw_evidence
                    else {}
                )

            except (TypeError, json.JSONDecodeError):

                evidence_data = {}

            try:

                rule_data = (
                    json.loads(raw_rules)
                    if raw_rules
                    else []
                )

            except (TypeError, json.JSONDecodeError):

                rule_data = []

            if isinstance(evidence_data, dict) and evidence_data:

                evidence_records_available += 1

                for field_name, field_value in evidence_data.items():

                    normalized_value = str(
                        field_value or ""
                    ).strip().upper()

                    if normalized_value not in {
                        "",
                        "NOT FOUND",
                        "NOT AVAILABLE",
                        "N/A",
                        "NONE",
                        "NULL",
                        "UNCERTAIN"
                    }:

                        evidence_field_counts[field_name] = (
                            evidence_field_counts.get(
                                field_name,
                                0
                            ) + 1
                        )

            if isinstance(rule_data, list):

                for rule_item in rule_data:

                    if not isinstance(rule_item, dict):
                        continue

                    finding = str(
                        rule_item.get("triage")
                        or rule_item.get("field_check_status")
                        or "UNCLASSIFIED"
                    ).replace(
                        "_",
                        " "
                    ).title()

                    rule_finding_counts[finding] = (
                        rule_finding_counts.get(
                            finding,
                            0
                        ) + 1
                    )

        st.divider()

        st.subheader(
            "Evidence Completeness & Rule Findings"
        )

        st.caption(
            f"Detailed evidence is available for "
            f"{evidence_records_available} of "
            f"{total_inspections} inspections. Older records created "
            "before this update remain in the dashboard but do not "
            "contain field-level evidence."
        )

        evidence_chart_col, rule_chart_col = st.columns(2)

        with evidence_chart_col:

            st.markdown(
                "**Most frequently extracted declarations**"
            )

            if evidence_field_counts:

                evidence_rows = [
                    {
                        "Field": field.replace(
                            "_",
                            " "
                        ).title(),
                        "Records": count
                    }
                    for field, count in sorted(
                        evidence_field_counts.items(),
                        key=lambda pair: pair[1],
                        reverse=True
                    )[:10]
                ]

                st.bar_chart(
                    evidence_rows,
                    x="Field",
                    y="Records",
                    height=300
                )

            else:

                st.info(
                    "Field-level evidence will appear here for inspections "
                    "completed after this update."
                )

        with rule_chart_col:

            st.markdown(
                "**Rule finding distribution**"
            )

            if rule_finding_counts:

                rule_rows = [
                    {
                        "Finding": label,
                        "Count": count
                    }
                    for label, count in sorted(
                        rule_finding_counts.items(),
                        key=lambda pair: pair[1],
                        reverse=True
                    )[:10]
                ]

                st.bar_chart(
                    rule_rows,
                    x="Finding",
                    y="Count",
                    height=300
                )

            else:

                st.info(
                    "Detailed rule findings will appear here for new inspections."
                )

        # --------------------------------------------------------
        # INSPECTION PERFORMANCE INSIGHTS
        # --------------------------------------------------------

        st.divider()

        st.subheader(
            "Inspection Performance Insights"
        )

        evidence_col1, evidence_col2 = st.columns(2)

        with evidence_col1:

            st.markdown(
                "**Rule-check completion**"
            )

            st.bar_chart(
                [
                    {
                        "Check type": "Passed",
                        "Count": total_passed_checks
                    },
                    {
                        "Check type": "Needs review",
                        "Count": total_review_checks
                    }
                ],
                x="Check type",
                y="Count",
                height=280
            )

        with evidence_col2:

            st.markdown(
                "**Inspection throughput by outcome**"
            )

            outcome_rows = [
                {
                    "Outcome": "Screening passed",
                    "Inspections": screening_passed
                },
                {
                    "Outcome": "Human review",
                    "Inspections": human_review_inspections
                },
                {
                    "Outcome": "Critical review",
                    "Inspections": critical_inspections
                }
            ]

            st.bar_chart(
                outcome_rows,
                x="Outcome",
                y="Inspections",
                height=280
            )

        if total_checks:

            check_completion_rate = (
                total_passed_checks / total_checks
            ) * 100

            st.metric(
                "Overall automated check pass rate",
                f"{check_completion_rate:.1f}%"
            )

        else:

            st.metric(
                "Overall automated check pass rate",
                "N/A"
            )

        # --------------------------------------------------------
        # COMPLETE ANALYTICS RECORDS
        # --------------------------------------------------------

        st.divider()

        st.subheader(
            "Detailed Inspection Dataset"
        )

        analytics_display_records = [
            {
                key: value
                for key, value in item.items()
                if key not in {
                    "Evidence JSON",
                    "Rule Results JSON"
                }
            }
            for item in analytics_records
        ]

        st.dataframe(
            analytics_display_records,
            use_container_width=True,
            hide_index=True
        )

    # --------------------------------------------------------
    # PART 12D CONTINUES HERE
    # INSPECTION EVIDENCE VIEWER AND REPORT EXPORTS
    # -------------------------------------------------------- 
    # PART 12D CONTINUES HERE
    # INSPECTION EVIDENCE VIEWER AND REPORT EXPORTS
# ============================================================
# PART 8 OF 8 — SETTINGS AND USER MANUAL
# PART 13 — APPLICATION SETTINGS
# ============================================================

if selected_page == "Settings":

    st.title("Application Settings")

    st.caption(
        "Application configuration, AI availability, "
        "database information, rule management and system health."
    )

    # --------------------------------------------------------
    # APPLICATION CONFIGURATION
    # --------------------------------------------------------

    try:
        with sqlite3.connect(DB_PATH) as _con:
            _records = _con.execute("SELECT COUNT(*) FROM inspections").fetchone()[0]
    except Exception:
        _records = "n/a"

    render_html(
        f"""
        <div class="lm-statusgrid">
            <div class="lm-statustile"><div class="lm-st-label">AI engine</div>
                <div class="lm-st-value">{"Connected" if GEMINI_API_KEY else "Not configured"}</div>
                <div class="lm-st-sub">{html.escape(str(GEMINI_MODEL))}</div></div>
            <div class="lm-statustile"><div class="lm-st-label">Database</div>
                <div class="lm-st-value">{"Available" if DB_PATH.exists() else "Missing"}</div>
                <div class="lm-st-sub">{html.escape(str(DB_PATH.name))}</div></div>
            <div class="lm-statustile"><div class="lm-st-label">Saved inspections</div>
                <div class="lm-st-value">{_records}</div>
                <div class="lm-st-sub">Stored locally</div></div>
            <div class="lm-statustile"><div class="lm-st-label">Rules</div>
                <div class="lm-st-value">rules.json</div>
                <div class="lm-st-sub">Legal Metrology rule set</div></div>
        </div>
        """
    )

    st.subheader(
        "Application Configuration"
    )

    settings_col1, settings_col2 = st.columns(2)

    with settings_col1:

        st.write("**Application Name**")
        st.write("LegalMetrix AI")

        st.write("**Application Type**")
        st.write(
            "AI-assisted legal and product-label inspection"
        )

        st.write("**AI Model**")

        st.code(
            str(GEMINI_MODEL)
        )

    with settings_col2:

        st.write("**Database File**")

        st.code(
            str(DB_PATH.name)
        )

        st.write("**Application Directory**")

        st.code(
            str(BASE_DIR)
        )

        st.write("**Rule Configuration File**")

        st.code("rules.json")

    st.divider()

    # --------------------------------------------------------
    # GEMINI API CONFIGURATION
    # --------------------------------------------------------

    st.subheader(
        "AI Configuration"
    )

    if GEMINI_API_KEY:

        st.success(
            "Gemini API key is configured."
        )

        st.write(
            "API key status: Available"
        )

        st.write(
            "Configured model:",
            GEMINI_MODEL
        )

    else:

        st.error(
            "Gemini API key is not configured."
        )

        st.write(
            "Add the following entry to your .env file:"
        )

        st.code(
            "GEMINI_API_KEY=your_api_key_here"
        )

        st.warning(
            "Do not paste or expose your actual API key "
            "in the application interface or source code."
        )

    st.divider()

    # --------------------------------------------------------
    # DATABASE STATUS
    # --------------------------------------------------------

    st.subheader(
        "Database Information"
    )

    database_exists = DB_PATH.exists()

    db_col1, db_col2, db_col3 = st.columns(3)

    db_col1.metric(
        "Database Available",
        "Yes" if database_exists else "No"
    )

    database_size_mb = (
        DB_PATH.stat().st_size / (1024 * 1024)
        if database_exists
        else 0
    )

    db_col2.metric(
        "Database Size",
        f"{database_size_mb:.3f} MB"
    )

    db_col3.metric(
        "Recorded Time Saved",
        f"{get_time_saved_total():.2f} min"
    )

    if database_exists:

        try:

            with sqlite3.connect(DB_PATH) as con:

                inspection_count = con.execute(
                    "SELECT COUNT(*) FROM inspections"
                ).fetchone()[0]

                latest_record = con.execute("""
                    SELECT date_time
                    FROM inspections
                    ORDER BY id DESC
                    LIMIT 1
                """).fetchone()

            st.success(
                "Inspection database is accessible."
            )

            st.metric(
                "Total Inspection Records",
                inspection_count
            )

            if latest_record:

                st.write(
                    "**Latest Inspection:**",
                    latest_record[0]
                )

            else:

                st.info(
                    "No inspection records have been saved yet."
                )

        except Exception as error:

            st.error(
                "Database exists, but it could not be read."
            )

            st.exception(error)

    else:

        st.warning(
            "The inspection database has not been created yet. "
            "It will normally be initialized when the application starts."
        )

    st.divider()

    # --------------------------------------------------------
    # RULE CONFIGURATION STATUS
    # --------------------------------------------------------

    st.subheader(
        "Legal Rule Configuration"
    )

    rules_file = BASE_DIR / "rules.json"

    version_manager_file = (
        BASE_DIR / "version_manager.py"
    )

    rule_col1, rule_col2 = st.columns(2)

    with rule_col1:

        if rules_file.exists():

            st.success(
                "rules.json is available."
            )

            st.write(
                "File size:",
                f"{rules_file.stat().st_size:,} bytes"
            )

            try:

                with open(
                    rules_file,
                    "r",
                    encoding="utf-8"
                ) as file:

                    rules_data = json.load(file)

                if isinstance(rules_data, list):

                    st.metric(
                        "Configured Rule Entries",
                        len(rules_data)
                    )

                elif isinstance(rules_data, dict):

                    st.metric(
                        "Top-Level Configuration Entries",
                        len(rules_data)
                    )

                else:

                    st.info(
                        "Rule configuration is present."
                    )

                with st.expander(
                    "View Rule Configuration Structure"
                ):

                    st.json(rules_data)

            except Exception as error:

                st.error(
                    "The rules.json file could not be parsed."
                )

                st.exception(error)

        else:

            st.error(
                "rules.json is missing from the application directory."
            )

    with rule_col2:

        if version_manager_file.exists():

            st.success(
                "version_manager.py is available."
            )

        else:

            st.warning(
                "version_manager.py was not found."
            )

    # --------------------------------------------------------
    # RULE VERSION HISTORY
    # --------------------------------------------------------

    st.divider()

    st.subheader(
        "Rule Version History"
    )

    if st.button(
        "Load Rule Version History",
        key="load_rule_history"
    ):

        try:

            version_history = load_rule_version_history()

            st.session_state.rule_version_history = (
                version_history
            )

            st.success(
                "Rule version history loaded."
            )

        except Exception as error:

            st.error(
                "Unable to load rule version history. "
                "Check version_manager.py and rules.json."
            )

            st.exception(error)

    if "rule_version_history" in st.session_state:

        version_history = (
            st.session_state.rule_version_history
        )

        if version_history:

            if isinstance(version_history, list):

                if all(
                    isinstance(item, dict)
                    for item in version_history
                ):

                    st.dataframe(
                        version_history,
                        use_container_width=True,
                        hide_index=True
                    )

                else:

                    st.json(
                        version_history
                    )

            elif isinstance(version_history, dict):

                st.json(
                    version_history
                )

            else:

                st.write(
                    version_history
                )

        else:

            st.info(
                "No rule version history is available."
            )

    st.divider()

    # --------------------------------------------------------
    # SYSTEM HEALTH CHECK
    # --------------------------------------------------------

    st.subheader(
        "System Health Check"
    )

    import importlib.util
    import platform
    import sys

    required_modules = [
        "streamlit",
        "sqlite3",
        "google.generativeai",
        "PIL",
        "pytesseract",
        "legal_rag",
        "version_manager"
    ]

    health_rows = []

    for module_name in required_modules:

        try:

            module_available = (
                importlib.util.find_spec(module_name)
                is not None
            )

        except (
            ImportError,
            ModuleNotFoundError,
            ValueError
        ):

            module_available = False

        health_rows.append({
            "Module": module_name,
            "Status": (
                "Available"
                if module_available
                else "Not Found"
            )
        })

    st.dataframe(
        health_rows,
        use_container_width=True,
        hide_index=True
    )

    st.write(
        "**Python Version:**",
        platform.python_version()
    )

    st.write(
        "**Operating System:**",
        platform.system()
    )

    st.write(
        "**Application Runtime:**",
        sys.executable
    )

    st.caption(
        "Module availability checks verify whether modules can "
        "be located. They do not guarantee that external API "
        "requests, OCR engines or every module function will work."
    )

    st.divider()

    # --------------------------------------------------------
    # SETTINGS SECURITY NOTICE
    # --------------------------------------------------------

    st.info(
        "Security: Keep your .env file, Gemini API key, "
        "database and legal source documents protected. "
        "Do not upload confidential information to public repositories."
    )


# ============================================================
# END SETTINGS SECTION
# ============================================================
# ============================================================
# PART 14 — USER MANUAL
# ============================================================

if selected_page == "User Manual":

    st.title("LegalMetrix AI – User Manual")

    st.caption(
        "A guide to using the application and understanding "
        "its inspection, AI and reporting features."
    )

    # --------------------------------------------------------
    # APPLICATION OVERVIEW
    # --------------------------------------------------------

    st.header("1. Application Overview")

    st.write(
        """
        LegalMetrix AI is an AI-assisted product-label inspection
        and legal information support application.

        It combines image extraction, OCR, configured rule-based
        screening, inspection history, reporting and a Legal RAG
        assistant to support product-label assessment.
        """
    )

    st.info(
        "The application supports inspection and preliminary "
        "screening. It does not independently certify a product "
        "as legally compliant or declare a final legal violation."
    )

    # --------------------------------------------------------
    # INSPECTOR MODE
    # --------------------------------------------------------

    with st.expander(
        "2. Inspector Mode – Product Inspection",
        expanded=True
    ):

        st.write(
            """
            Inspector Mode is intended for users performing
            product-label inspections.
            """
        )

        st.markdown(
            """
            **Steps:**

            1. Open Inspector Mode from the top navigation bar.
            2. Upload a clear image of the product label.
            3. Provide any requested product information.
            4. Start the inspection.
            5. Allow the AI extraction and rule-screening process to finish.
            6. Review extracted product information.
            7. Examine passed checks and findings requiring review.
            8. Review the preliminary inspection notice, if generated.
            9. Save and refer to the inspection record when needed.
            """
        )

        st.warning(
            "Always verify extracted text against the original "
            "product image. OCR may misread small, blurred or "
            "poorly illuminated text."
        )

    # --------------------------------------------------------
    # MULTI-ANGLE INSPECTION
    # --------------------------------------------------------

    with st.expander(
        "3. Multi-Angle Product Inspection"
    ):

        st.write(
            """
            Multi-angle inspection allows users to provide
            multiple images of different product-label sides.
            """
        )

        st.markdown(
            """
            **Steps:**

            1. Open the multi-angle inspection option.
            2. Upload images of the relevant product sides.
            3. Make sure the images are readable.
            4. Start the inspection.
            5. Review the extracted information and findings.
            6. Compare the available image evidence.
            7. Review any findings requiring human verification.
            """
        )

    # --------------------------------------------------------
    # BULK WAREHOUSE INSPECTION
    # --------------------------------------------------------

    with st.expander(
        "4. Bulk Warehouse Inspection"
    ):

        st.write(
            """
            Bulk Warehouse Inspection supports processing
            multiple product images through the bulk workflow.
            """
        )

        st.markdown(
            """
            **Steps:**

            1. Open Bulk Warehouse from the relevant inspection workflow.
            2. Prepare the supported ZIP file.
            3. Include readable product-label images.
            4. Upload the ZIP file.
            5. Allow the application to validate and process the images.
            6. Review the individual inspection results.
            7. Download or retain the generated results where available.
            """
        )

        st.warning(
            "Only upload files supported by the application's "
            "ZIP validation workflow. Avoid password-protected "
            "or corrupted archives."
        )

    # --------------------------------------------------------
    # E-COMMERCE AUDIT
    # --------------------------------------------------------

    with st.expander(
        "5. E-Commerce Audit"
    ):

        st.write(
            """
            E-Commerce Audit supports preliminary review of
            product information supplied through the available
            URL and screenshot workflow.
            """
        )

        st.markdown(
            """
            **Steps:**

            1. Open the E-Commerce Audit page.
            2. Enter the supported product URL or provide screenshots.
            3. Start the audit.
            4. Review the extracted product information.
            5. Examine any potential missing or inconsistent declarations.
            6. Review marketplace search links where provided.
            """
        )

        st.info(
            "Marketplace search links are not verified live prices. "
            "A search link does not confirm product availability "
            "or the accuracy of a seller's listing."
        )

    # --------------------------------------------------------
    # CONSUMER MODE
    # --------------------------------------------------------

    with st.expander(
        "6. Consumer Mode – Package Information"
    ):

        st.write(
            """
            Consumer Mode helps users examine package information
            and understand potential label-related concerns.
            """
        )

        st.markdown(
            """
            **Steps:**

            1. Open Consumer Mode.
            2. Upload the product package image.
            3. Start the analysis.
            4. Review the extracted product details.
            5. Examine date-related warnings.
            6. Review unit-price information where available.
            7. Read the screening findings.
            8. Use the consumer-care information and complaint
               resources provided by the application where relevant.
            """
        )

    # --------------------------------------------------------
    # INSPECTION HISTORY
    # --------------------------------------------------------

    with st.expander(
        "7. Inspection History and Record Management"
    ):

        st.markdown(
            """
            **Steps:**

            1. Open Inspection History.
            2. Search or filter existing inspection records.
            3. Select a record to view its details and image.
            4. Edit supported product information if required.
            5. Delete individual records when appropriate.
            6. Use bulk deletion carefully.
            7. Download the available CSV report.
            8. Create a database backup before performing
               important record-management operations.
            """
        )

        st.warning(
            "Deleting an inspection record is a permanent database "
            "operation unless a separate backup is available."
        )

    # --------------------------------------------------------
    # AI LEGAL ASSISTANT
    # --------------------------------------------------------

    with st.expander(
        "8. AI Legal Assistant – Legal RAG"
    ):

        st.markdown(
            """
            **Steps:**

            1. Open AI Legal Assistant.
            2. Enter a clear legal or regulatory question.
            3. Choose the number of retrieved passages.
            4. Set the minimum retrieval score.
            5. Keep DRAFT sources excluded unless you specifically
               need to inspect them.
            6. Click Ask Legal Assistant.
            7. Read the generated answer.
            8. Examine the retrieved legal passages and source metadata.
            9. Open and verify the original source where available.
            """
        )

        st.info(
            "The Legal RAG assistant uses retrieved documents "
            "from its configured knowledge base. A grounded answer "
            "does not automatically mean that every source is current "
            "or legally authoritative."
        )

    # --------------------------------------------------------
    # REPORTS AND ANALYTICS
    # --------------------------------------------------------

    with st.expander(
        "9. Reports and Analytics"
    ):

        st.markdown(
            """
            **Steps:**

            1. Open Reports & Analytics.
            2. Select the reporting start and end dates.
            3. Review the overall inspection KPIs.
            4. Examine inspection status distribution.
            5. Review monthly and daily inspection trends.
            6. Examine product-wise inspection statistics.
            7. Review AI processing time and recorded time savings.
            8. Download the CSV or HTML management report.
            """
        )

    # --------------------------------------------------------
    # SETTINGS
    # --------------------------------------------------------

    with st.expander(
        "10. Settings and System Information"
    ):

        st.markdown(
            """
            The Settings page provides:

            - Gemini API configuration status.
            - Database availability and record count.
            - Legal rules configuration status.
            - Rule-version history.
            - Python and operating-system information.
            - Application module availability checks.
            """
        )

    # --------------------------------------------------------
    # TROUBLESHOOTING
    # --------------------------------------------------------

    st.divider()

    st.header("11. Troubleshooting Guide")

    troubleshooting_rows = [
        {
            "Problem": "Gemini API key missing",
            "Possible Solution": (
                "Configure GEMINI_API_KEY in the .env file "
                "and restart the application."
            )
        },
        {
            "Problem": "Legal RAG module not found",
            "Possible Solution": (
                "Ensure legal_rag.py is in the same directory "
                "as app.py."
            )
        },
        {
            "Problem": "Legal RAG import error",
            "Possible Solution": (
                "Install the dependencies required by legal_rag.py "
                "and check its imports."
            )
        },
        {
            "Problem": "rules.json missing",
            "Possible Solution": (
                "Place the configured rules.json file in the "
                "application directory."
            )
        },
        {
            "Problem": "Rule version history unavailable",
            "Possible Solution": (
                "Check version_manager.py, rules.json and the "
                "version-history implementation."
            )
        },
        {
            "Problem": "OCR output is inaccurate",
            "Possible Solution": (
                "Upload a clearer image with better lighting, "
                "focus and readable text."
            )
        },
        {
            "Problem": "Inspection database unavailable",
            "Possible Solution": (
                "Check folder permissions and confirm that "
                "the application can access its database directory."
            )
        },
        {
            "Problem": "No analytics available",
            "Possible Solution": (
                "Complete and save inspections so the database "
                "contains records for the selected reporting period."
            )
        }
    ]

    st.dataframe(
        troubleshooting_rows,
        use_container_width=True,
        hide_index=True
    )

    # --------------------------------------------------------
    # IMPORTANT LIMITATIONS
    # --------------------------------------------------------

    st.divider()

    st.header("12. Important AI and Legal Limitations")

    st.markdown(
        """
        - OCR can make mistakes when reading product labels.
        - AI-generated extraction must be checked against the image.
        - Rule-based results depend on the configured rules.
        - Legal documents may become outdated or be amended.
        - Retrieval quality depends on the available knowledge base.
        - DRAFT and unverified documents must not be treated as
          authoritative legal sources.
        - A screening result is not a final legal determination.
        - Human verification is necessary before taking official action.
        """
    )

    st.warning(
        "LegalMetrix AI is an inspection-support and information "
        "retrieval system. It does not replace legal professionals, "
        "official regulatory sources or authorized inspection officers."
    )

    # --------------------------------------------------------
    # APPLICATION FOOTER
    # --------------------------------------------------------

    st.divider()

    render_html(
        """
        <div style="text-align:center; padding:20px;">
            <div style="font-size:20px;font-weight:700;">LegalMetrix AI</div>
            <div style="color:#3F4B4A;margin-top:6px;">
                AI-Assisted Product Inspection and Legal Information Support
            </div>
        </div>
        """
    )


# ============================================================
# END OF USER MANUAL
# END OF APP.PY
# ============================================================
