# Bhavat Bhavam

Computes Bhavat Bhavam ("house from house") for a D1 chart with a real
Lagna: treats every house (1-12) in turn as a temporary Lagna and counts
all 12 positions from it, reporting the derived house, its sign, any
planets occupying it, its lord, the lord's own house, and a templated
interpretation. Classically significant offsets (2nd/6th/11th/12th from
any house) and a handful of specifically named combinations (7th-from-7th,
8th-from-8th, 10th-from-10th, 12th-from-12th) are highlighted.

Requires Python 3.11+ and [pytest](https://pytest.org) (stdlib only
otherwise, no other dependencies).

## Run it as a web form

```
python3 webapp.py
```

Then open `http://127.0.0.1:8000/` in a browser. Mark your Lagna and place
each of the 7 planets (Rahu/Ketu optional) into their rashi, then submit
to see the full house-from-house matrix.

## Generate an HTML report file

```
python3 html_report.py
```

Computes a fixed demo chart (edit the `Chart(...)` call in
[html_report.py](html_report.py) to use your own) and writes the result to
`bhavatbhavam_report.html` in the project root. Open that file in a
browser.

## Run the console example directly

```
python3 example.py
```

Prints one base house's full house-from-house table to the terminal (edit
`BASE_HOUSE` and the `Chart(...)` call in [example.py](example.py) to use
your own).

## Run the tests

```
python3 -m pytest
```
