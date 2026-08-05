from bhavatbhavam.engine import compute_full_matrix
from bhavatbhavam.models import Chart
from bhavatbhavam.report import render_report

OUTPUT_PATH = "bhavatbhavam_report.html"


def main():
    chart = Chart(
        lagna_rashi=5,
        planets={"Su": 3, "Mo": 10, "Ma": 7, "Me": 4, "Ju": 1, "Ve": 4, "Sa": 1},
        nodes={"Ra": 2, "Ke": 8},
    )

    matrix = compute_full_matrix(chart)
    html = render_report(chart, matrix)

    with open(OUTPUT_PATH, "w") as f:
        f.write(html)

    print(f"Wrote {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
