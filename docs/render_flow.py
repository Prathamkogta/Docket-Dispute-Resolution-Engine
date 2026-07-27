import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

INK = "#16212C"
PAPER = "#F1F3EF"
CARD = "#FBFBF8"
LINE = "#B9BFB2"
BRASS = "#B8842E"
CM = "#2F6F5E"
MC = "#5C4B8A"
DANGER = "#A6432F"

fig, ax = plt.subplots(figsize=(13, 4.6), dpi=200)
fig.patch.set_facecolor(PAPER)
ax.set_facecolor(PAPER)
ax.set_xlim(0, 13)
ax.set_ylim(0, 4.6)
ax.axis("off")


def box(x, y, w, h, text, fc=CARD, ec=INK, tc=INK, fs=10, weight="normal"):
    r = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                        linewidth=1.2, edgecolor=ec, facecolor=fc, zorder=3)
    ax.add_patch(r)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            color=tc, weight=weight, zorder=4)
    return (x, y, w, h)


def arrow(b1, b2, label=None):
    x1, y1, w1, h1 = b1
    x2, y2, w2, h2 = b2
    p1 = (x1 + w1, y1 + h1 / 2)
    p2 = (x2, y2 + h2 / 2)
    a = FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=14,
                         linewidth=1.3, color=INK, zorder=2)
    ax.add_patch(a)
    if label:
        ax.text((p1[0] + p2[0]) / 2, p1[1] + 0.22, label, fontsize=8, color="#5A6570",
                ha="center", style="italic")


ax.text(0.1, 4.3, "Case lifecycle", fontsize=13, weight="bold", family="serif", color=INK)

b1 = box(0.1, 1.7, 2.0, 0.9, "Submitted\n(card member\nfiles dispute)")
b2 = box(2.6, 1.7, 2.2, 0.9, "Gathering\nEvidence\n(auto + manual)")
b3 = box(5.3, 1.7, 2.0, 0.9, "Under\nReview\n(scoring runs)")
arrow(b1, b2)
arrow(b2, b3, "both sides submit evidence")

b4 = box(7.9, 3.1, 2.6, 0.85, "Resolved · Card Member", fc="#E4EFEA", ec=CM, tc=CM)
b5 = box(7.9, 2.1, 2.6, 0.85, "Resolved · Merchant", fc="#EAE5F2", ec=MC, tc=MC)
b6 = box(7.9, 1.1, 2.6, 0.85, "Resolved · Split", fc="#EFE7D6", ec=BRASS, tc="#5A4415")
b7 = box(7.9, 0.1, 2.6, 0.85, "Needs Human Review", fc="#F3E1DC", ec=DANGER, tc=DANGER)

for b, lbl in [(b4, ">15pt gap, card member ahead"), (b5, ">15pt gap, merchant ahead"),
               (b6, "gap <15pt"), (b7, "evidence too thin / gap <8pt")]:
    arrow(b3, b, lbl)

plt.tight_layout()
plt.savefig("/home/claude/dispute-resolution-ai/docs/flow.png", facecolor=PAPER, bbox_inches="tight")
print("saved")
