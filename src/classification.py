"""Transparent, rule-based situation classification for call and onboarding data."""
import re
import pandas as pd
from src.call_classifier import classify_call_remark, add_call_classification
import re


def _normalise(value):
    if pd.isna(value):
        return ""
    return re.sub(r"\\s+", " ", str(value).strip().lower())


def classify_onboarding_stage(stage):
    text = _normalise(stage)
    if not text:
        return "Stage Not Available"
    stage_rules = [
        ("Aadhaar / DigiLocker Step", ["digilocker", "aadhaar"]),
        ("Mobile Number Entry", ["enter mobile"]),
        ("Mobile Verification", ["mobile verified", "mobile verification"]),
        ("Review Details", ["review details"]),
        ("Bank Verification Step", ["bank initiated", "bank"]),
        ("Demat Verification", ["demat"]),
        ("Completed", ["completed", "complete"]),
    ]
    for group, keywords in stage_rules:
        if any(word in text for word in keywords):
            return group
    return "Other / Needs Review"


def add_onboarding_situations(df):
    result = df.copy()
    result["onboarding_situation"] = result["funnel_stage"].apply(classify_onboarding_stage)
    # Keep every blocker as an independent flag: a record can have more than one.
    blocker_columns = {
        "OCR Pending": ("ocr_push_status", "pending"),
        "KYC Compliance Pending": ("is_kyc_compliant", 0),
        "KRA Verification Pending": ("is_kra_verified", 0),
        "Bank Verification Pending": ("is_bank_verified", 0),
        "FATCA Verification Pending": ("is_fatca_verified", 0),
        "Gmail Verification Pending": ("is_gmail_verified", 0),
        "Truecaller Verification Pending": ("is_truecaller_verified", 0),
        "Aadhaar-PAN Link Pending": ("is_aadhar_linked_pan", 0),
    }
    for label, (column, expected) in blocker_columns.items():
        if column not in result:
            result[label] = False
        elif expected == "pending":
            result[label] = result[column].fillna("").astype(str).str.strip().str.lower().eq("pending")
        else:
            result[label] = pd.to_numeric(result[column], errors="coerce").eq(expected)
    return result


ONBOARDING_BLOCKERS = [
    "OCR Pending", "KYC Compliance Pending", "KRA Verification Pending",
    "Bank Verification Pending", "FATCA Verification Pending",
    "Gmail Verification Pending", "Truecaller Verification Pending",
    "Aadhaar-PAN Link Pending",
]


def add_call_situations(df):
    return add_call_classification(df)
