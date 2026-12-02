import pandas as pd

def clean_text(value):
    if pd.isna(value):
        return None
    value = str(value).strip()
    return value or None

def clean_date(series):
    return pd.to_datetime(series, errors="coerce", dayfirst=True).dt.strftime("%Y-%m-%d")

def clean_flag(value):
    if pd.isna(value):
        return None
    value = str(value).strip().lower()
    if value in {"true", "1", "yes", "y"}:
        return 1
    if value in {"false", "0", "no", "n"}:
        return 0
    return None

def clean_call_frame(df):
    df = df.copy()
    for col in df.columns:
        df[col] = df[col].map(clean_text)
    if "activity_date" in df:
        df["activity_date"] = clean_date(df["activity_date"])
    if "follow_up_date" in df:
        df["follow_up_date"] = clean_date(df["follow_up_date"])
    if "call_type" in df:
        df["call_type"] = df["call_type"].str.strip().str.title()
    if "contact_status" in df:
        df["contact_status"] = df["contact_status"].str.strip().str.title()
    return df

def clean_onboarding_frame(df):
    df = df.copy()
    date_cols = ["created_timestamp", "updated_timestamp"]
    for col in date_cols:
        if col in df:
            df[col] = pd.to_datetime(df[col], errors="coerce").dt.strftime("%Y-%m-%d %H:%M:%S")
    flag_cols = [
        "is_kyc_compliant", "is_kra_verified", "is_bank_verified",
        "is_fatca_verified", "is_aadhar_linked_pan",
        "is_gmail_verified", "is_truecaller_verified"
    ]
    for col in flag_cols:
        if col in df:
            df[col] = df[col].map(clean_flag)
    if "stage_order" in df:
        df["stage_order"] = pd.to_numeric(df["stage_order"], errors="coerce").astype("Int64")
    return df
