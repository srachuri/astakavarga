from bhavatbhavam.engine import compute_bhavat_bhavam, ordinal
from bhavatbhavam.models import Chart, RASHI_ABBR

BASE_HOUSE = 5  # edit to inspect a different base house


def main():
    chart = Chart(
        lagna_rashi=5,
        planets={"Su": 3, "Mo": 10, "Ma": 7, "Me": 4, "Ju": 1, "Ve": 4, "Sa": 1},
        nodes={"Ra": 2, "Ke": 8},
    )

    results = compute_bhavat_bhavam(chart, BASE_HOUSE)

    print(f"Bhavat Bhavam from House {BASE_HOUSE}\n")
    for r in results:
        planets = ", ".join(r.planets_present) if r.planets_present else "-"
        marker = " *" if r.is_marquee else ""
        print(
            f"{ordinal(r.offset):>4s} -> House {r.derived_house:>2d} "
            f"({RASHI_ABBR[r.derived_rashi - 1]}){marker}  "
            f"Lord: {r.lord} (House {r.lord_house})  Planets: {planets}"
        )
        print(f"      {r.interpretation}")
        if r.marquee_note:
            print(f"      Note: {r.marquee_note}")

    print("\n* = classically significant offset (2nd/6th/11th/12th) or named combination")


if __name__ == "__main__":
    main()
