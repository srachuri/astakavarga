# Astakavarga

Computes Bhinnashtakavarga (classical Parashari Ashtakavarga) for a D1 chart:
prastharaka grids and 12-rashi totals for Su, Mo, Ma, Me, Ju, Ve, Sa, and the
Ascendant (As). Houses are Kalapurusha-fixed — House 1 is always Aries,
House 2 always Taurus, and so on through House 12 = Pisces.

Requires Python 3.11+ and [pytest](https://pytest.org) (stdlib only otherwise,
no other dependencies).

## Run it as a web form

```
python3 webapp.py
```

Then open `http://127.0.0.1:8000/` in a browser. Place each of the 7 planets
and the Ascendant into a house on the chart grid and submit to compute the
Ashtakavarga report.

## Generate an HTML report file

```
python3 html_report.py
```

Computes a fixed demo chart (edit the `planet_houses` dict in
[html_report.py](html_report.py) to use your own) and writes the result to
`astakavarga_report.html` in the project root. Open that file in a browser.

## Run the console example directly

```
python3 example.py
```

Computes the same kind of chart and prints each planet's prastharaka grid
and Bhinnashtakavarga totals straight to the terminal — no file or server
needed. Edit the `planet_houses` dict in [example.py](example.py) to use
your own chart.

## Run the tests

```
python3 -m pytest
```
