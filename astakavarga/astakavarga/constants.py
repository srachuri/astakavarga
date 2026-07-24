# BAV_TABLES[target_planet][contributor] = tuple of offsets (1-12), counted
# inclusively from the contributor's own rashi, that are benefic ("bindu")
# points for target_planet. Transcribed from classical Parashari
# Ashtakavarga (BPHS). Verified against the well-known checksum: total
# bindus per planet are Su=48, Mo=49, Ma=39, Me=54, Ju=56, Ve=52, Sa=39,
# summing to 337 (the standard Sarvashtakavarga total across the 7 grahas).
# The "As" (Lagnashtakavarga) table is less universally standardized across
# sources than the 7 planet tables — verify against your preferred source
# before relying on it for real chart readings.

BAV_TABLES: dict[str, dict[str, tuple[int, ...]]] = {
    "Su": {
        "Su": (1, 2, 4, 7, 8, 9, 10, 11),
        "Mo": (3, 6, 10, 11),
        "Ma": (1, 2, 4, 7, 8, 9, 10, 11),
        "Me": (3, 5, 6, 9, 10, 11, 12),
        "Ju": (5, 6, 9, 11),
        "Ve": (6, 7, 12),
        "Sa": (1, 2, 4, 7, 8, 9, 10, 11),
        "As": (3, 4, 6, 10, 11, 12),
    },
    "Mo": {
        "Su": (3, 6, 7, 8, 10, 11),
        "Mo": (1, 3, 6, 7, 10, 11),
        "Ma": (2, 3, 5, 6, 9, 10, 11),
        "Me": (1, 3, 4, 5, 7, 8, 10, 11),
        "Ju": (1, 4, 7, 8, 10, 11, 12),
        "Ve": (3, 4, 5, 7, 9, 10, 11),
        "Sa": (3, 5, 6, 11),
        "As": (3, 6, 10, 11),
    },
    "Ma": {
        "Su": (3, 5, 6, 10, 11),
        "Mo": (3, 6, 11),
        "Ma": (1, 2, 4, 7, 8, 10, 11),
        "Me": (3, 5, 6, 11),
        "Ju": (6, 10, 11, 12),
        "Ve": (6, 8, 11, 12),
        "Sa": (1, 4, 7, 8, 9, 10, 11),
        "As": (1, 3, 6, 10, 11),
    },
    "Me": {
        "Su": (5, 6, 9, 11, 12),
        "Mo": (2, 4, 6, 8, 10, 11),
        "Ma": (1, 2, 4, 7, 8, 9, 10, 11),
        "Me": (1, 3, 5, 6, 9, 10, 11, 12),
        "Ju": (6, 8, 11, 12),
        "Ve": (1, 2, 3, 4, 5, 8, 9, 11),
        "Sa": (1, 2, 4, 7, 8, 9, 10, 11),
        "As": (1, 2, 4, 6, 8, 10, 11),
    },
    "Ju": {
        "Su": (1, 2, 3, 4, 7, 8, 9, 10, 11),
        "Mo": (2, 5, 7, 9, 11),
        "Ma": (1, 2, 4, 7, 8, 10, 11),
        "Me": (1, 2, 4, 5, 6, 9, 10, 11),
        "Ju": (1, 2, 3, 4, 7, 8, 10, 11),
        "Ve": (2, 5, 6, 9, 10, 11),
        "Sa": (3, 5, 6, 12),
        "As": (1, 2, 4, 5, 6, 7, 9, 10, 11),
    },
    "Ve": {
        "Su": (8, 11, 12),
        "Mo": (1, 2, 3, 4, 5, 8, 9, 11, 12),
        "Ma": (3, 4, 6, 9, 11, 12),
        "Me": (3, 5, 6, 9, 11),
        "Ju": (5, 8, 9, 10, 11),
        "Ve": (1, 2, 3, 4, 5, 8, 9, 10, 11),
        "Sa": (3, 4, 5, 8, 9, 10, 11),
        "As": (1, 2, 3, 4, 5, 8, 9, 11),
    },
    "Sa": {
        "Su": (1, 2, 4, 7, 8, 10, 11),
        "Mo": (3, 6, 11),
        "Ma": (3, 5, 6, 10, 11, 12),
        "Me": (6, 8, 9, 10, 11, 12),
        "Ju": (5, 6, 11, 12),
        "Ve": (6, 11, 12),
        "Sa": (3, 5, 6, 11),
        "As": (1, 3, 4, 6, 10, 11),
    },
    "As": {
        "Su": (3, 4, 6, 10, 11, 12),
        "Mo": (3, 6, 10, 11),
        "Ma": (1, 3, 6, 10, 11),
        "Me": (1, 2, 4, 6, 8, 10, 11),
        "Ju": (1, 2, 4, 5, 6, 7, 9, 10, 11),
        "Ve": (1, 2, 3, 4, 5, 8, 9),
        "Sa": (1, 3, 4, 6, 10, 11),
        "As": (3, 6, 10, 11),
    },
}
