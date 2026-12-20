"""Generate the profile README SVG bands from the design.md tokens.

Every SVG embeds subset DM Sans / DM Mono as base64 woff2, because an SVG
shown through <img> on GitHub cannot fetch web fonts.
"""
import base64, io, os, sys
from xml.sax.saxutils import escape
from fontTools.ttLib import TTFont
from fontTools import subset

FONT_DIR, OUT = sys.argv[1], sys.argv[2]
COVER = sys.argv[3]
os.makedirs(OUT, exist_ok=True)

C = dict(
    primary="#eb1600", white="#ffffff", brand_red="#ff3621", coral="#ff5f46",
    coral_soft="#ff9e94", eyebrow_red="#bd2b26", link="#016bc1", mint="#9ed6c4",
    canvas="#ffffff", warm="#f9f7f4", stone="#eeede9", navy_deep="#0b2026",
    navy_card="#162a31", navy_pill="#21353b", navy_panel="#143d4a",
    navy_teal="#1b5162", ink="#1b3139", ink_muted="#5a6f77", ink_subtle="#90a5b1",
    ink_pale="#c4ccd6", hairline="#dce0e2",
)

FONTS = {  # key: (file, family, weight)
    "sans400": ("sans400.ttf", "DM Sans", 400),
    "sans500": ("sans500.ttf", "DM Sans", 500),
    "sans700": ("sans700.ttf", "DM Sans", 700),
    "mono400": ("mono400.ttf", "DM Mono", 400),
    "mono500": ("mono500.ttf", "DM Mono", 500),
}
_tt = {k: TTFont(os.path.join(FONT_DIR, v[0])) for k, v in FONTS.items()}


def width(text, font, size):
    tt = _tt[font]
    cmap, hmtx = tt.getBestCmap(), tt["hmtx"]
    upm = tt["head"].unitsPerEm
    return sum(hmtx[cmap.get(ord(ch), cmap[ord("?")])][0] for ch in text) * size / upm


class SVG:
    def __init__(self, w, h, label):
        self.w, self.h, self.label = w, h, label
        self.parts, self.used = [], {}  # font key -> set of chars
        self.css = []

    def add(self, s):
        self.parts.append(s)

    def rect(self, x, y, w, h, fill, rx=0, extra=""):
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}" {extra}/>')

    def text(self, x, y, s, font, size, fill, anchor="start", extra=""):
        self.used.setdefault(font, set()).update(s)
        fam, wt = FONTS[font][1], FONTS[font][2]
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-weight="{wt}" '
                 f'font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{escape(s)}</text>')
        return width(s, font, size)

    def font_css(self):
        out = []
        for key, chars in self.used.items():
            path, fam, wt = FONTS[key]
            opts = subset.Options(); opts.flavor = "woff2"; opts.layout_features = ["kern", "liga"]
            opts.name_IDs = []; opts.notdef_outline = True
            f = TTFont(os.path.join(FONT_DIR, path))
            sub = subset.Subsetter(opts); sub.populate(text="".join(chars) + " "); sub.subset(f)
            buf = io.BytesIO(); f.flavor = "woff2"; f.save(buf)
            b64 = base64.b64encode(buf.getvalue()).decode()
            out.append(f"@font-face{{font-family:'{fam}';font-weight:{wt};"
                       f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}")
        return "".join(out)

    def save(self, name):
        css = self.font_css() + "".join(self.css)
        doc = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
               f'width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" role="img" '
               f'aria-label="{escape(self.label)}"><title>{escape(self.label)}</title>'
               f'<style>{css}</style>' + "".join(self.parts) + "</svg>")
        with open(os.path.join(OUT, name), "w") as fh:
            fh.write(doc)
        print(f"{name}: {len(doc)/1024:.1f} KB")


def heart(svg, x, y, s, fill):
    """Small heart glyph (DM fonts have none), top-left at x,y, size s."""
    svg.add(f'<path transform="translate({x},{y}) scale({s/24})" fill="{fill}" '
            'd="M12 21.4 10.6 20C5.4 15.4 2 12.3 2 8.5 2 5.4 4.4 3 7.5 3c1.7 0 3.4.8 4.5 2.1C13.1 3.8 '
            '14.8 3 16.5 3 19.6 3 22 5.4 22 8.5c0 3.8-3.4 6.9-8.6 11.5L12 21.4z"/>')


def badge(svg, x, y, label, fill=C["mint"], color=C["ink"]):
    """featured-badge: mint, micro-mono uppercase, rounded 11, 20 tall, heart first. Scaled 1.4x."""
    k = 1.4
    h = 20 * k; size = 10 * k; pad = 8 * k
    tw = width(label, "mono500", size)
    w = pad + 10 * k + 4 * k + tw + pad
    svg.rect(x, y, w, h, fill, rx=11 * k)
    heart(svg, x + pad, y + (h - 10 * k) / 2, 10 * k, color)
    svg.text(x + pad + 14 * k, y + h / 2 + size * 0.36, label, "mono500", size, color)
    return w


def wrap(text, font, size, maxw):
    lines, cur = [], ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if width(t, font, size) <= maxw:
            cur = t
        else:
            lines.append(cur); cur = word
    lines.append(cur)
    return lines


W = 1280
G = 64  # gutter

# ---------------------------------------------------------------- hero (white band)
def hero():
    s = SVG(W, 520, "Hello there, Dhruv Salot here. AI developer, machine learning engineer and "
                    "data engineer based in Sydney.")
    s.rect(0, 0, W, 520, C["canvas"])
    s.text(G, 112, "AI DEVELOPER  ·  ML ENGINEER  ·  DATA ENGINEER", "mono400", 16, C["eyebrow_red"])
    s.text(G, 200, "Hello there,", "sans500", 80, C["brand_red"])
    s.text(G, 296, "Dhruv Salot here.", "sans500", 80, C["ink"])
    for i, line in enumerate(["I build machine learning models and the data",
                              "pipelines that feed them, from raw events to",
                              "dashboards people actually use."]):
        s.text(G, 360 + i * 32, line, "sans400", 24, C["ink_muted"])
    x = G
    x += badge(s, x, 448, "SYDNEY, AU") + 12
    x += badge(s, x, 448, "MSC DATA SCIENCE @ UNSW") + 12
    # memoji cover, right half
    with open(COVER, "rb") as fh:
        b64 = base64.b64encode(fh.read()).decode()
    iw = 500; ih = iw * 360 / 722
    s.add(f'<image x="{W - G - iw + 40}" y="{(520 - ih) / 2 + 10:.1f}" width="{iw}" height="{ih:.1f}" '
          f'href="data:image/png;base64,{b64}"/>')
    s.save("hero.svg")


# ---------------------------------------------------------------- logo strip (deep navy, scrolling)
STACK = ["Python", "PyTorch", "TensorFlow", "scikit-learn", "XGBoost", "spaCy", "Kafka",
         "PySpark", "Snowflake", "Hadoop", "Docker", "AWS", "SQL", "Streamlit", "Power BI", "Tableau"]


def strip():
    H = 168
    s = SVG(W, H, "Tools I ship with: " + ", ".join(STACK))
    s.rect(0, 0, W, H, C["navy_deep"])
    s.text(W / 2, 52, "TOOLS I SHIP WITH", "mono400", 16, C["white"], anchor="middle")
    s.rect(G, 76, W - 2 * G, 1, C["navy_panel"])
    # one run of names, then the same run again for a seamless loop
    gap = 56
    items, x = [], 0.0
    for name in STACK:
        items.append((x, name)); x += width(name, "sans500", 24) + gap
    run = x
    g = []
    for rep in (0, 1):
        for ix, name in items:
            s.used.setdefault("sans500", set()).update(name)
            g.append(f'<text x="{ix + rep * run:.1f}" y="128" font-family="DM Sans" font-weight="500" '
                     f'font-size="24" fill="{C["white"]}">{escape(name)}</text>')
            # small square separator in coral, squares keep the geometry square
            g.append(f'<rect x="{ix + rep * run - gap / 2 - 3:.1f}" y="117" width="6" height="6" fill="{C["coral"]}"/>')
    s.css.append("@keyframes run{from{transform:translateX(0)}to{transform:translateX(-%.1fpx)}}"
                 ".run{animation:run 45s linear infinite}"
                 "@media (prefers-reduced-motion:reduce){.run{animation:none}}" % run)
    s.add('<defs><linearGradient id="fade" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
          '<stop offset=".08" stop-color="#fff"/><stop offset=".92" stop-color="#fff"/>'
          '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
          f'<mask id="m"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask></defs>')
    s.add(f'<g mask="url(#m)"><g class="run">{"".join(g)}</g></g>')
    s.save("strip.svg")


# ---------------------------------------------------------------- proof band (warm paper, stats)
def stats():
    H = 360
    s = SVG(W, H, "At a glance: 2+ years building ML and data systems, 25 tools across ML, cloud and "
                  "data visualisation, Master of Data Science at UNSW Sydney.")
    s.rect(0, 0, W, H, C["warm"])
    s.text(G, 88, "AT A GLANCE", "mono400", 16, C["eyebrow_red"])
    s.text(G, 140, "Data in, ", "sans500", 40, C["ink"])
    lead = width("Data in, ", "sans500", 40)
    s.text(G + lead, 140, "decisions out.", "sans500", 40, C["brand_red"])
    col = (W - 2 * G) / 3
    data = [("2+", "YRS", "Building ML models and the", "data systems around them"),
            ("25", "TOOLS", "Across deep learning, cloud,", "streaming and data vis"),
            ("MSc", "UNSW", "Master of Data Science,", "University of New South Wales")]
    for i, (fig, unit, l1, l2) in enumerate(data):
        x = G + i * col + (0 if i == 0 else 32)
        if i:
            s.rect(G + i * col, 188, 1, 124, C["hairline"])
        fw = s.text(x, 258, fig, "mono400", 72, C["ink"])
        s.text(x + fw + 10, 258, unit, "mono500", 16, C["primary"])
        s.text(x, 290, l1, "sans400", 16, C["ink_muted"])
        s.text(x, 312, l2, "sans400", 16, C["ink_muted"])
    s.save("stats.svg")


# ---------------------------------------------------------------- section header bands
def section(name, eyebrow, title_lead, title_rest, sub, dark):
    H = 236
    s = SVG(W, H, f"{eyebrow.title()}: {title_lead}{title_rest}")
    s.rect(0, 0, W, H, C["navy_deep"] if dark else C["stone"])
    s.text(G, 88, eyebrow, "mono400", 16, C["coral_soft"] if dark else C["eyebrow_red"])
    lw = s.text(G, 144, title_lead, "sans500", 40, C["brand_red"] if not dark else C["coral"])
    s.text(G + lw, 144, title_rest, "sans500", 40, C["white"] if dark else C["ink"])
    s.text(G, 184, sub, "sans400", 20, C["ink_pale"] if dark else C["navy_teal"])
    s.save(name)


# ---------------------------------------------------------------- project cards (navy card, square)
def card(name, title, label, desc, tags, glyph):
    Wc, Hc, P = 620, 300, 32
    s = SVG(Wc, Hc, f"{title}: {desc}")
    s.rect(0, 0, Wc, Hc, C["navy_card"])
    # coral icon tile with a mono glyph
    s.rect(P, P, 56, 56, C["coral"])
    s.text(P + 28, P + 36, glyph, "mono500", 20, C["ink"], anchor="middle")
    # arrow, top right
    s.text(Wc - P, P + 26, "↗", "sans500", 28, C["ink_subtle"], anchor="end")
    s.text(P + 76, P + 22, label, "mono400", 13, C["coral_soft"])
    s.text(P + 76, P + 52, title, "sans700", 26, C["white"])
    for i, line in enumerate(wrap(desc, "sans400", 17, Wc - 2 * P)):
        s.text(P, 140 + i * 26, line, "sans400", 17, C["ink_subtle"])
    x = P
    for t in tags:
        tw = width(t, "mono400", 13) + 24
        s.rect(x, Hc - P - 30, tw, 30, C["navy_pill"])
        s.text(x + 12, Hc - P - 10, t, "mono400", 13, C["ink_pale"])
        x += tw + 8
    s.save(name)


# ---------------------------------------------------------------- toolkit (stone platform panel)
TOOLKIT = [
    ("LANGUAGES", ["Python", "R", "Java", "SQL", "C#"]),
    ("ML + DL", ["PyTorch", "TensorFlow", "spaCy", "scikit-learn", "XGBoost", "NumPy", "Pandas",
                 "Unity ML-Agents"]),
    ("CLOUD + DATA", ["Kafka", "Hadoop", "Docker", "PySpark", "Snowflake", "AWS"]),
    ("DATA VIS", ["Streamlit", "Power BI", "Tableau", "Matplotlib", "Seaborn", "ggplot2"]),
]


def toolkit():
    rows = len(TOOLKIT)
    H = 128 + rows * 64 + 96
    s = SVG(W, H, "Toolkit. " + ". ".join(f"{k.title()}: {', '.join(v)}" for k, v in TOOLKIT)
            + ". Ask me about data engineering, deep learning and Python.")
    s.rect(0, 0, W, H, C["stone"])
    y = 48
    for i, (cat, items) in enumerate(TOOLKIT):
        top = y + i * 64
        s.text(G, top + 26, cat, "mono400", 14, C["ink_muted"])
        x = G + 200
        for it in items:
            tw = width(it, "sans500", 18) + 32
            s.rect(x, top, tw, 40, C["canvas"])
            s.text(x + 16, top + 26, it, "sans500", 18, C["ink"])
            x += tw + 8
        if i < rows - 1:
            s.rect(G, top + 52, W - 2 * G, 1, C["hairline"])
    y = 48 + rows * 64 + 24
    s.rect(G, y - 24, W - 2 * G, 1, C["ink_pale"])
    s.text(G, y + 34, "ASK ME ABOUT", "mono400", 14, C["ink_muted"])
    x = G + 200
    for t in ["DATA ENGINEERING", "DEEP LEARNING", "PYTHON"]:
        x += badge(s, x, y + 14, t) + 10
    s.save("toolkit.svg")


# ---------------------------------------------------------------- closing cta panel (ink)
def cta():
    H = 340
    s = SVG(W, H, "Get in touch. Let's build with data + AI.")
    s.rect(0, 0, W, H, C["ink"])
    s.text(W / 2, 104, "GET IN TOUCH", "mono400", 16, C["coral_soft"], anchor="middle")
    s.text(W / 2, 192, "Let's build with data + AI.", "sans500", 64, C["warm"], anchor="middle")
    s.text(W / 2, 248, "Happy to talk machine learning, data pipelines, or anything in between.",
           "sans400", 20, C["ink_pale"], anchor="middle")
    s.save("cta.svg")


# ---------------------------------------------------------------- buttons (square, 50 tall)
def button(name, label, kind):
    size, P, H = 16, 24, 50
    tw = width(label, "sans500", size)
    Wb = round(tw + 2 * P)
    s = SVG(Wb, H, label)
    if kind == "primary":
        s.rect(0, 0, Wb, H, C["primary"])
    else:
        s.rect(0, 0, Wb, H, C["ink"])
        s.rect(0.5, 0.5, Wb - 1, H - 1, "none", extra=f'stroke="{C["ink_subtle"]}" stroke-width="1"')
    s.text(P, H / 2 + size * 0.36, label, "sans500", size, C["white"])
    s.save(name)


# ---------------------------------------------------------------- footer (ink, coral headings)
def footer():
    H = 236
    cols = [("Based in", ["Sydney, Australia"]),
            ("Studying", ["Master of Data Science", "UNSW Sydney"]),
            ("Before that", ["Bachelor's in Computer Science", "DJ Sanghvi College"]),
            ("Ask me about", ["Data engineering", "Deep learning  ·  Python"])]
    s = SVG(W, H, "Based in Sydney, Australia. Studying a Master of Data Science at UNSW Sydney. "
                  "Bachelor's in Computer Science from DJ Sanghvi College.")
    s.rect(0, 0, W, H, C["ink"])
    s.rect(G, 0, W - 2 * G, 1, C["navy_panel"])
    cw = (W - 2 * G) / 4
    for i, (h, lines) in enumerate(cols):
        x = G + i * cw
        s.text(x, 64, h, "sans500", 16, C["coral"])
        for j, l in enumerate(lines):
            s.text(x, 96 + j * 22, l, "sans400", 15, C["white"] if j == 0 else C["ink_subtle"])
    s.rect(G, 168, W - 2 * G, 1, C["navy_panel"])
    s.text(G, 204, "© 2026 Dhruv Salot", "sans400", 12, C["ink_subtle"])
    s.text(W - G, 204, "github.com/swiftcynic", "mono400", 12, C["ink_subtle"], anchor="end")
    s.save("footer.svg")


hero(); strip(); stats()
section("section-work.svg", "SELECTED WORK", "Things I've built, ", "end to end.",
        "Streaming pipelines, forecasting systems, training tooling and an RL agent.", dark=True)
section("section-toolkit.svg", "TOOLKIT", "The stack ", "I reach for.",
        "Languages, ML frameworks, data platforms and the tools that make results legible.", dark=False)
card("card-wsla.svg", "Web Server Log Analysis", "STREAMING ANALYTICS",
     "A dockerised streaming pipeline: Filebeat ships access logs to Kafka, Faust enriches them, "
     "Apache Pinot serves them and Superset surfaces DDoS patterns in real time.",
     ["KAFKA", "FAUST", "PINOT", "SUPERSET"], "01")
card("card-retailiq.svg", "RetailIQ", "DEMAND FORECASTING",
     "Retail demand forecasting on the M5 dataset: Snowflake ingestion, Snowpark features, XGBoost "
     "models tracked in MLflow, SHAP explanations and a Streamlit dashboard.",
     ["SNOWFLAKE", "XGBOOST", "MLFLOW", "STREAMLIT"], "02")
card("card-frcnn.svg", "frcnn-utils", "PYTORCH TOOLING",
     "Drop-in helpers for PyTorch training loops: metric logging with ETA, distributed sync and "
     "memory tracking that works across CUDA, MPS and CPU.",
     ["PYTORCH", "DISTRIBUTED", "PYTHON"], "03")
card("card-wingstinct.svg", "Wingstinct", "REINFORCEMENT LEARNING",
     "A hummingbird agent that learns to find and feed on flowers, trained with Unity ML-Agents, "
     "wrapped in a playable Unity game.",
     ["UNITY", "ML-AGENTS", "C#"], "04")
toolkit(); cta(); footer()
button("btn-work.svg", "Explore my work  →", "primary")
button("btn-contact.svg", "Get in touch", "dark")
button("btn-linkedin.svg", "Connect on LinkedIn  →", "primary")
button("btn-x.svg", "X / Twitter", "dark")
button("btn-stackoverflow.svg", "Stack Overflow", "dark")
button("btn-instagram.svg", "Instagram", "dark")
