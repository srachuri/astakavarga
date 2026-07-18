from astakavarga.models import build_chart, PLANETS
from astakavarga.engine import compute_all_bhinnashtakavarga

RASHI_NAMES = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]

RASHI_ABBR = ["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sgr", "Cap", "Aqu", "Pis"]


def print_prastharaka(planet, matrix):
    print(f"\n{planet} Prastharaka (rows = contributor, columns = rashi)")
    print("      " + " ".join(f"{r:>3s}" for r in RASHI_ABBR))
    for contributor in PLANETS:
        row = matrix[contributor]
        cells = " ".join(f"{v:3d}" for v in row)
        print(f"  {contributor:2s}  {cells}")


def main():
    chart = build_chart(
        lagna_rashi=1,
        planet_houses={
            "Su": 10,
            "Mo": 2,
            "Ma": 5,
            "Me": 11,
            "Ju": 4,
            "Ve": 12,
            "Sa": 7,
            "As": 1,
        },
    )

    result = compute_all_bhinnashtakavarga(chart)

    for planet in PLANETS:
        matrix = result[planet]["matrix"]
        totals = result[planet]["totals"]

        print_prastharaka(planet, matrix)

        print(f"\n{planet} Ashtakavarga (total bindus: {sum(totals)})")
        for rashi_index, count in enumerate(totals):
            print(f"  {RASHI_NAMES[rashi_index]:12s}: {count}")


if __name__ == "__main__":
    main()
