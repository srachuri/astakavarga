"""
Shared visual theme for the Astakavarga web pages.

Concept: the chart-caster's desk at dusk. Deep indigo night sky, brass
instrument linework, and a single vermillion (kumkum-red) accent reserved
for bindu marks — the literal scored points in the domain. Everything else
stays quiet brass-on-indigo.
"""

VIEWPORT_META = '<meta name="viewport" content="width=device-width, initial-scale=1">'

FONT_IMPORT = (
    "@import url('https://fonts.googleapis.com/css2?"
    "family=Marcellus&family=Archivo:wght@400;500;600;700"
    "&family=IBM+Plex+Mono:wght@400;500;600&display=swap');"
)

THEME_BASE = f"""
{FONT_IMPORT}
:root {{
  --ink: #12142b;
  --panel: #1c1e3e;
  --panel-2: #242759;
  --brass: #c6a15b;
  --brass-dim: #6b6142;
  --parchment: #efe7d8;
  --vermillion: #d6572e;
  --muted: #7377a0;
  --font-display: 'Marcellus', Georgia, serif;
  --font-body: 'Archivo', -apple-system, BlinkMacSystemFont, sans-serif;
  --font-mono: 'IBM Plex Mono', ui-monospace, 'SFMono-Regular', monospace;
}}
* {{ box-sizing: border-box; }}
body {{
  background:
    radial-gradient(ellipse at top, rgba(198,161,91,0.07), transparent 55%),
    var(--ink);
  color: var(--parchment);
  font-family: var(--font-body);
  margin: 0;
  padding: 3rem 1.5rem 4rem;
  line-height: 1.5;
}}
.page {{ max-width: 880px; margin: 0 auto; }}
a {{ color: var(--brass); }}
::selection {{ background: var(--vermillion); color: var(--ink); }}
:focus-visible {{
  outline: 2px solid var(--vermillion);
  outline-offset: 2px;
  border-radius: 2px;
}}
.eyebrow {{
  font-family: var(--font-mono);
  font-size: 0.72rem;
  letter-spacing: 0.22em;
  text-transform: uppercase;
  color: var(--brass);
  margin: 0 0 0.6rem;
}}
h1 {{
  font-family: var(--font-display);
  font-weight: 400;
  font-size: 2.4rem;
  letter-spacing: 0.01em;
  margin: 0 0 0.75rem;
  color: var(--parchment);
}}
p.hint {{
  color: var(--muted);
  max-width: 62ch;
  margin: 0 0 2.25rem;
  font-size: 0.98rem;
}}
.btn {{
  font-family: var(--font-body);
  font-weight: 600;
  font-size: 0.95rem;
  letter-spacing: 0.02em;
  color: var(--ink);
  background: var(--vermillion);
  border: none;
  border-radius: 3px;
  padding: 0.65rem 1.4rem;
  cursor: pointer;
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}}
.btn:hover {{
  box-shadow: 0 0 0 3px rgba(214,87,46,0.25);
}}
.btn:active {{ transform: translateY(1px); }}
.btn-ghost {{
  display: inline-block;
  font-family: var(--font-body);
  font-size: 0.85rem;
  color: var(--brass);
  text-decoration: none;
  border: 1px solid var(--brass-dim);
  border-radius: 3px;
  padding: 0.4rem 0.85rem;
  transition: border-color 0.15s ease, color 0.15s ease;
}}
.btn-ghost:hover {{ border-color: var(--brass); color: var(--parchment); }}
.error {{
  color: var(--vermillion);
  font-weight: 600;
}}
@media (prefers-reduced-motion: reduce) {{
  * {{ transition: none !important; animation: none !important; }}
}}
"""
