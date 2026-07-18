from astakavarga.models import build_chart
from astakavarga.engine import compute_all_bhinnashtakavarga
from astakavarga.report import generate_html

OUTPUT_PATH = "astakavarga_report.html"


def main():
    chart = build_chart(
        lagna_rashi=1,
        planet_houses={
            "Su": 3,
            "Mo": 10,
            "Ma": 7,
            "Me": 4,
            "Ju": 1,
            "Ve": 4,
            "Sa": 1,
            "As": 2,
        },
    )

    result = compute_all_bhinnashtakavarga(chart)
    html = generate_html(result)

    with open(OUTPUT_PATH, "w") as f:
        f.write(html)

    print(f"Wrote {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
