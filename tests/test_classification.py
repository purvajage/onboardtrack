import pandas as pd
from src.classification import classify_call_remark, add_onboarding_situations


def test_call_remark_groups():
    assert classify_call_remark("Ringing") == "Unable to Connect"
    assert classify_call_remark("Client told me not interested") == "Not Interested"
    assert classify_call_remark("Client will start trading next week") == "Interested – Start Later"
    assert classify_call_remark("") == "No Remark"
    assert classify_call_remark("some completely new phrase") == "Needs Review"


def test_onboarding_blockers_are_independent():
    frame = pd.DataFrame([{
        "funnel_stage": "Digilocker Aadhaar Landing", "ocr_push_status": "Pending",
        "is_kyc_compliant": 0, "is_kra_verified": 0, "is_bank_verified": 1,
        "is_fatca_verified": 0, "is_gmail_verified": 1,
        "is_truecaller_verified": 0, "is_aadhar_linked_pan": 1,
    }])
    result = add_onboarding_situations(frame).iloc[0]
    assert result["onboarding_situation"] == "Aadhaar / DigiLocker Step"
    assert bool(result["OCR Pending"])
    assert bool(result["KYC Compliance Pending"])
    assert not bool(result["Bank Verification Pending"])
