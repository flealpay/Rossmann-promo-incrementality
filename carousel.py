"""Build the LinkedIn carousel (PNG pages + one PDF) from results.json. White theme, pseudo-3D bars."""
import json, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.colors import to_rgb
from matplotlib.patches import Polygon, Rectangle, FancyBboxPatch

OUT = Path(sys.argv[1]); R = json.loads((OUT / "results.json").read_text())
res, chk = R["results"], R["checks"]
for f in fm.findSystemFonts():
    if "Inter" in f: fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "Inter"

BG, FG, Y, RED, GREY, LG = "#FFFFFF", "#111111", "#FFC800", "#E3242B", "#6B6B6B", "#D6D6D6"
W, H, N = 10.8, 13.5, 8
pct = lambda x: f"{'+' if x >= 0 else ''}{x*100:.0f}%"

def shade(c, k):
    r, g, b = to_rgb(c); return (r*k, g*k, b*k) if k < 1 else tuple(v + (1-v)*(k-1) for v in (r, g, b))

def bars3d(ax, labels, vals, colors, fmt=pct, ymin=0, ymax=None, width=0.56, depth=0.22, size=30):
    """Extruded bars: front face + lighter top + darker side, labels on top."""
    ymax = ymax or max(vals) * 1.3
    rng = ymax - ymin; dy = depth * rng / 3.2
    ax.set_xlim(-0.6, len(vals) - 0.25); ax.set_ylim(ymin, ymax + dy)
    for i, (v, c) in enumerate(zip(vals, colors)):
        x0, x1 = i - width/2, i + width/2
        lo, hi = min(0, v), max(0, v)
        ax.add_patch(Polygon([(x1, lo), (x1 + depth, lo + dy), (x1 + depth, hi + dy), (x1, hi)], color=shade(c, .72), lw=0))
        ax.add_patch(Polygon([(x0, hi), (x0 + depth, hi + dy), (x1 + depth, hi + dy), (x1, hi)], color=shade(c, 1.35), lw=0))
        ax.add_patch(Rectangle((x0, lo), width, hi - lo, color=c, lw=0))
        ty = hi + dy + rng*0.02 if v >= 0 else lo - rng*0.03
        ax.text(i + depth/2, ty, fmt(v), ha="center", va="bottom" if v >= 0 else "top", color=FG, fontsize=size, weight="bold")
    ax.set_xticks(range(len(vals))); ax.set_xticklabels(labels)
    ax.set_facecolor(BG); ax.set_yticks([])
    for s in ["top", "right", "left"]: ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(LG); ax.spines["bottom"].set_position(("data", 0)) if ymin < 0 else None
    ax.tick_params(colors=FG, labelsize=18, length=0, pad=12)

def page(i):
    fig = plt.figure(figsize=(W, H), dpi=100); fig.patch.set_facecolor(BG)
    fig.add_artist(Rectangle((0, 0), 1, 0.012, color=RED, transform=fig.transFigure))
    fig.text(0.07, 0.04, "Data: Rossmann Store Sales (public Kaggle dataset) · Analysis: Alpay Korkut", color=GREY, fontsize=13)
    fig.text(0.93, 0.04, f"{i}/{N}", color=GREY, fontsize=13, ha="right")
    fig.add_artist(Rectangle((0.07, 0.93), 0.08, 0.008, color=Y, transform=fig.transFigure))
    return fig

def head(fig, kicker, title, y=0.88, size=46):
    fig.text(0.07, y, kicker.upper(), color=RED, fontsize=18, weight="bold")
    fig.text(0.07, y - 0.03, title, color=FG, fontsize=size, weight="bold", va="top", linespacing=1.15)

def body(fig, text, y, size=22, color=FG):
    fig.text(0.07, y, text, color=color, fontsize=size, va="top", linespacing=1.45)

def card(fig, x, y, w, h, color):
    fig.add_artist(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.02", color=color,
                                  transform=fig.transFigure, zorder=0))

pages = []
# 1 hook: big 3D bar pair --------------------------------------------------------
f = page(1)
f.text(0.07, 0.86, "Do promotions\ncreate sales…", color=FG, fontsize=64, weight="bold", va="top", linespacing=1.05)
f.text(0.07, 0.675, "…or just borrow them\nfrom next week?", color=RED, fontsize=50, weight="bold", va="top", linespacing=1.08)
ax = f.add_axes([0.10, 0.19, 0.80, 0.31])
L = res["promo_day_sales_lift"]
bars3d(ax, ["Normal day", "Promo day"], [1.0, 1 + L], [LG, Y],
       fmt=lambda v: "100" if v == 1 else f"{v*100:.0f}", ymax=(1 + L) * 1.25, width=0.5, depth=0.25, size=40)
ax.annotate("", xy=(1.12, 1 + L), xytext=(0.12, 1.0), arrowprops=dict(arrowstyle="-|>", color=RED, lw=4,
            connectionstyle="arc3,rad=-0.25", mutation_scale=30))
ax.text(0.62, 1 + L + 0.08, pct(L), color=RED, fontsize=34, weight="bold", ha="center")
body(f, f"{chk['rows']:,} store-days · {chk['stores']:,} German drugstores · 2013–2015", 0.14, 19, GREY)
f.text(0.93, 0.085, "Swipe →", color=RED, fontsize=24, weight="bold", ha="right")
pages.append(f)

# 2 setup ------------------------------------------------------------------------
f = page(2)
head(f, "The setup", "Why this is\nharder than it looks")
body(f, "• Promos run chain-wide, every other week.\n  So every 'normal' week follows a promo.", 0.68, 26)
# mini calendar strip: P . P . P P . P .
seq = [1, 0, 1, 0, 1, 1, 0, 1, 0]
for i, p in enumerate(seq):
    x = 0.07 + i * 0.095
    f.add_artist(FancyBboxPatch((x, 0.47), 0.08, 0.06, boxstyle="round,pad=0,rounding_size=0.01",
                 color=Y if p else LG, transform=f.transFigure))
    f.text(x + 0.04, 0.50, "P" if p else "–", ha="center", va="center", fontsize=22, weight="bold", color=FG)
f.add_artist(Rectangle((0.07 + 4*0.095 - 0.005, 0.455), 2*0.095 - 0.005, 0.09, fill=False, ec=RED, lw=3, transform=f.transFigure))
f.text(0.07 + 5*0.095 - 0.01, 0.435, "2 promo weeks in a row", color=RED, fontsize=18, weight="bold", ha="center", va="top")
body(f, "• Test: this happened 11 times. If promos only\n  borrow sales, week 2 fades and the week after dips.\n\n"
        f"• Each store vs. itself. {chk['stores_with_gap']} stores with missing\n  2014 data handled. Holidays removed.", 0.36, 22)
pages.append(f)

# 3 traffic vs basket ------------------------------------------------------------
f = page(3)
head(f, "Finding 1", f"A promo day sells\n{pct(res['promo_day_sales_lift'])} more")
ax = f.add_axes([0.07, 0.25, 0.86, 0.40])
bars3d(ax, ["Sales", "Customers", "Spend per\ncustomer"],
       [res["promo_day_sales_lift"], res["promo_day_customer_lift"], res["basket_lift"]], [Y, FG, RED])
body(f, f"vs. the same store, same weekday, same month without promo.\nHalf is more shoppers, half is bigger baskets\n(€{res['basket_off']:.2f} → €{res['basket_promo']:.2f} per customer).", 0.17, 20, GREY)
pages.append(f)

# 4 weekday ----------------------------------------------------------------------
f = page(4)
bw = res["by_weekday"]; mt = bw["1"]["share_of_extra"] + bw["2"]["share_of_extra"]
head(f, "Finding 2", f"Monday and Tuesday\nbring {mt*100:.0f}% of the uplift")
ax = f.add_axes([0.07, 0.25, 0.86, 0.40])
bars3d(ax, ["Mon", "Tue", "Wed", "Thu", "Fri"], [bw[str(i)]["lift"] for i in range(1, 6)],
       [Y, Y, LG, LG, LG], width=0.6, depth=0.18, size=26)
body(f, "Sales lift by day of the promo week. Shoppers react on day 1,\nthen it fades. That's where stock, staff and ads matter most.", 0.17, 20, GREY)
pages.append(f)

# 5 second week ------------------------------------------------------------------
f = page(5)
wt = res["week_types"]
head(f, "Finding 3", f"A 2nd promo week\nin a row still adds {pct(wt['promo_2nd_week']['mean_lift'])}")
ax = f.add_axes([0.07, 0.25, 0.86, 0.40])
bars3d(ax, ["Normal\npromo week", "1st week\nof a double", "2nd week\nof a double"],
       [wt["promo_single"]["mean_lift"], wt["promo_1st_of_double"]["mean_lift"], wt["promo_2nd_week"]["mean_lift"]],
       [LG, LG, Y])
c = res["second_week_vs_single"]["ci95"]
body(f, f"Mon–Fri sales vs. the store's own non-promo weeks (±8 weeks).\nGap to a normal promo week is within noise\n(95% CI {c[0]*100:+.0f} to {c[1]*100:+.0f} points). No clear promo fatigue.", 0.17, 20, GREY)
pages.append(f)

# 6 hangover: big number cards ---------------------------------------------------
f = page(6)
h = res["hangover_extra"]
head(f, "Finding 4", "The week after:\nno real hangover")
for j, (lab, v, col) in enumerate([("Week after a\n1-week promo", wt["off_after_single"]["mean_lift"], "#F2F2F2"),
                                   ("Week after a\n2-week promo", wt["off_after_double"]["mean_lift"], Y)]):
    x = 0.07 + j * 0.445
    f.add_artist(FancyBboxPatch((x + 0.012, 0.348), 0.415, 0.30, boxstyle="round,pad=0,rounding_size=0.02",
                 color="#00000022", transform=f.transFigure, zorder=-1))  # drop shadow
    card(f, x, 0.36, 0.415, 0.30, col)
    f.text(x + 0.2075, 0.56, f"{v*100:+.1f}%", ha="center", va="center", fontsize=64, weight="bold", color=FG)
    f.text(x + 0.2075, 0.43, lab, ha="center", va="center", fontsize=20, color=FG, linespacing=1.3)
worst = -h["ci95"][0] / wt["promo_2nd_week"]["mean_lift"]
f.text(0.5, 0.28, f"Difference: {h['diff']*100:+.0f} point", ha="center", fontsize=30, weight="bold", color=RED)
body(f, f"95% CI {h['ci95'][0]*100:+.0f} to {h['ci95'][1]*100:+.0f} points. Even in the worst case, the dip gives\nback about {worst*100:.0f}% of the extra week's {pct(wt['promo_2nd_week']['mean_lift'])}.", 0.22, 20, GREY)
pages.append(f)

# 7 caveats ----------------------------------------------------------------------
f = page(7)
head(f, "Be honest", "What this does\nNOT prove")
items = ["Revenue, not profit. No margin data.",
         "Not a controlled test: the chain chose\nwhen to run double promos.",
         "Shows a longer promo adds no extra dip,\nnot the size of a normal pull-forward.",
         "Small sample: 11 double-promo events."]
for k, txt in enumerate(items):
    y = 0.62 - k * 0.12
    card(f, 0.07, y - 0.045, 0.86, 0.095, "#F4F4F4")
    f.add_artist(Rectangle((0.07, y - 0.045), 0.012, 0.095, color=RED, transform=f.transFigure))
    f.text(0.11, y + 0.002, txt, va="center", fontsize=22, color=FG, linespacing=1.3)
pages.append(f)

# 8 takeaways --------------------------------------------------------------------
f = page(8)
head(f, "So what?", "3 takeaways\nfor retail teams")
tk = ["Judge a promo on the full cycle,\nincluding the week after.", "Split lift into traffic vs. basket.",
      "Front-load stock, staff and media.\nDay 1 does the most work."]
for k, txt in enumerate(tk):
    y = 0.64 - k * 0.12
    f.add_artist(plt.Circle((0.105, y), 0.032, color=Y, transform=f.transFigure))
    f.text(0.105, y, str(k + 1), ha="center", va="center", fontsize=26, weight="bold", color=FG)
    f.text(0.16, y, txt, va="center", fontsize=24, color=FG, linespacing=1.3)
card(f, 0.07, 0.15, 0.86, 0.14, RED)
f.text(0.5, 0.22, "How does your team check if a promo\nwas really incremental?", ha="center", va="center",
       color="white", fontsize=27, weight="bold", linespacing=1.25)
f.text(0.07, 0.095, "Code on GitHub · link in comments", color=GREY, fontsize=18)
pages.append(f)

with PdfPages(OUT / "rossmann_promo_carousel.pdf") as pdf:
    for i, f in enumerate(pages, 1):
        f.savefig(OUT / f"page_{i}.png", facecolor=BG); pdf.savefig(f, facecolor=BG); plt.close(f)
print("ok")
