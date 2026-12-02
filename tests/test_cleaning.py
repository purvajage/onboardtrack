import pandas as pd
from src.cleaning import clean_flag, clean_text

def test_clean_flag():
    assert clean_flag("Yes") == 1
    assert clean_flag("False") == 0
    assert clean_flag("") is None

def test_clean_text():
    assert clean_text("  Follow Up ") == "Follow Up"
    assert clean_text(None) is None
