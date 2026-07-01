import pytest
from scraper import extract_deal_info, match_restaurant

def test_extract_deal_info_valid():
    has_sig, price, sig = extract_deal_info("Get $5 off your next Burger King order")
    assert has_sig == True
    assert price == 5.0
    assert sig == "$"

    has_sig, price, sig = extract_deal_info("50% off pizza promo")
    assert has_sig == True
    assert price == None
    assert sig == "%"

    has_sig, price, sig = extract_deal_info("Free fries with any purchase")
    assert has_sig == True
    assert price == None
    assert sig == "free"

def test_extract_deal_info_invalid():
    # Should exclude general discussions
    has_sig, price, sig = extract_deal_info("Is the new McDonald's chicken sandwich worth it?")
    assert has_sig == False
    assert price == None
    assert sig == None

    has_sig, price, sig = extract_deal_info("My favorite chicken nuggets are from Wendy's")
    assert has_sig == False
    assert price == None
    assert sig == None

    # No inventing prices
    has_sig, price, sig = extract_deal_info("Limited-time spicy taco at Taco Bell")
    assert has_sig == True # has 'limited-time'
    assert price == None

def test_match_restaurant():
    assert match_restaurant("Domino's mix and match") == "Domino"
    assert match_restaurant("Mcdonald's daily deal") == "Mcdonald"
    assert match_restaurant("Just some random local diner") == None
    assert match_restaurant("Burger King $5 meal") == "Burger King"

if __name__ == "__main__":
    test_extract_deal_info_valid()
    test_extract_deal_info_invalid()
    test_match_restaurant()
    print("All strict filtering tests passed.")
