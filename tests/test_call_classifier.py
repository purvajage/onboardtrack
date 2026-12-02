import pandas as pd
from src.call_classifier import (
    normalise_remark, classify_remark, classify_call_remark,
    add_call_classification,
)


def test_examples_from_requirements():
    examples = {
        "Customer not answering": "Unable to Connect",
        "Line busy": "Unable to Connect",
        "Will start trading next week": "Interested – Start Later",
        "Not interested": "Not Interested",
        "Funds unavailable": "Funds Not Available",
        "Started trading": "Already Started",
        "Understands only Kannada": "Language Barrier",
        "Unknown remark": "Needs Review",
    }
    for remark, expected in examples.items():
        assert classify_call_remark(remark) == expected


def test_priority_specific_phrase_wins():
    assert classify_call_remark("Already started trading; not interested now") == "Already Started"
    assert classify_call_remark("Not interested because funds unavailable") == "Not Interested"


def test_normalisation_removes_punctuation_and_spaces():
    assert normalise_remark("  LINE---BUSY!!  ") == "line busy"
    assert classify_call_remark("LINE---BUSY!!") == "Unable to Connect"


def test_original_remark_is_preserved_in_classification():
    df = pd.DataFrame({"remarks": ["Customer not answering", "Unclear note"]})
    result = add_call_classification(df)
    assert result.loc[0, "remarks"] == "Customer not answering"
    assert result.loc[0, "situation_group"] == "Unable to Connect"
    assert result.loc[0, "classification_status"] == "Auto Classified"
    assert result.loc[1, "situation_group"] == "Needs Review"
    assert result.loc[1, "classification_status"] == "Needs Review"
