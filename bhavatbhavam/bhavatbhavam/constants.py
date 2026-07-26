"""
Bhavat Bhavam constants: sign lordships (classical Parashari rulerships,
unambiguous across sources) plus the two generation tables used to build
templated interpretation sentences — HOUSE_SIGNIFICATIONS (the "subject"
when a house is the base) and POSITIONAL_MEANING (what counting N
positions from a base conceptually represents).

HOUSE_SIGNIFICATIONS and POSITIONAL_MEANING are a generation aid, not a
hand-curated prediction library. Verify specific readings against your
preferred classical source — same spirit as the BAV_TABLES disclaimer in
astakavarga/constants.py.
"""

SIGN_LORDS: dict[int, str] = {
    1: "Ma",   # Aries
    2: "Ve",   # Taurus
    3: "Me",   # Gemini
    4: "Mo",   # Cancer
    5: "Su",   # Leo
    6: "Me",   # Virgo
    7: "Ve",   # Libra
    8: "Ma",   # Scorpio
    9: "Ju",   # Sagittarius
    10: "Sa",  # Capricorn
    11: "Sa",  # Aquarius
    12: "Ju",  # Pisces
}

HOUSE_SIGNIFICATIONS: dict[int, str] = {
    1: "self & identity",
    2: "wealth & family",
    3: "effort & siblings",
    4: "home & mother",
    5: "children & creativity",
    6: "obstacles & service",
    7: "partnership & marriage",
    8: "transformation & longevity",
    9: "fortune & dharma",
    10: "career & status",
    11: "gains & aspirations",
    12: "loss & liberation",
}

POSITIONAL_MEANING: dict[int, str] = {
    1: "the identity/self of",
    2: "the resources/support of",
    3: "the effort behind",
    4: "the comfort/foundation of",
    5: "the creative fruits of",
    6: "obstacles/debts to",
    7: "the counterpart/opposition to",
    8: "the transformation/crisis within",
    9: "the fortune/expansion of",
    10: "the culmination/action of",
    11: "the gains from",
    12: "the loss/expenditure of",
}

MARQUEE_OFFSETS: tuple[int, ...] = (2, 6, 11, 12)

MARQUEE_NAMED: dict[tuple[int, int], str] = {
    (7, 7): "7th-from-7th collapses back to the 1st — partner's partner is self.",
    (8, 8): "8th-from-8th — longevity/crisis compounded.",
    (10, 10): "10th-from-10th — career as seen through career (public standing).",
    (12, 12): "12th-from-12th — loss of loss (recovery/hidden gain).",
}
