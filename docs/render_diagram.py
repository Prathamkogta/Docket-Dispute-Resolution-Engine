import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.lines import Line2D

INK = "#16212C"
PAPER = "#F1F3EF"
CARD = "#FBFBF8"
LINE = "#B9BFB2"
BRASS = "#B8842E"
CM = "#2F6F5E"
MC = "#5C4B8A"

fig, ax = plt.subplots(figsize=(13, 7.5), dpi=200)
fig.patch.set_facecolor(PAPER)
ax.set_facecolor(PAPER)
ax.set_xlim(0, 13)
ax.set_ylim(0, 7.5)
ax.axis("off")


def box(x, y, w, h, text, fc=CARD, ec=INK, tc=INK, fs=10.5, weight="normal"):
    r = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                        linewidth=1.2, edgecolor=ec, facecolor=fc, zorder=3)
    ax.add_patch(r)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            color=tc, weight=weight, zorder=4, wrap=True)
    return (x, y, w, h)


def arrow(b1, b2, side="down", label=None, color=INK):
    x1, y1, w1, h1 = b1
    x2, y2, w2, h2 = b2
    if side == "down":
        p1 = (x1 + w1 / 2, y1)
        p2 = (x2 + w2 / 2, y2 + h2)
    elif side == "right":
        p1 = (x1 + w1, y1 + h1 / 2)
        p2 = (x2, y2 + h2 / 2)
    else:
        p1, p2 = (x1, y1 + h1 / 2), (x2 + w2, y2 + h2 / 2)
    a = FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=14,
                         linewidth=1.3, color=color, zorder=2)
    ax.add_patch(a)
    if label:
        mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        ax.text(mx + 0.15, my, label, fontsize=8, color="#5A6570", style="italic")


ax.text(0.15, 7.2, "Docket — Frictionless Dispute & Chargeback Resolution", fontsize=15,
        color=INK, weight="bold", family="serif")
ax.text(0.15, 6.85, "System architecture", fontsize=10, color="#5A6570")

# Row 1: clients
b_cm = box(0.3, 5.7, 3.0, 0.7, "Card Member App\n(file dispute, submit evidence)", fc=f"#E4EFEA", ec=CM, tc=CM)
b_mc = box(9.7, 5.7, 3.0, 0.7, "Merchant Portal\n(submit counter-evidence)", fc="#EAE5F2", ec=MC, tc=MC)

# API layer
b_api = box(4.6, 5.7, 3.8, 0.7, "FastAPI Gateway\n/disputes  ·  /evidence  ·  /resolve", fc=INK, tc="white")
arrow(b_cm, b_api, side="right")
arrow(b_api, b_mc, side="right")

# Auto-gather
b_gather = box(0.3, 4.4, 3.6, 0.75, "Auto-Gather Layer\ntransaction record, prior history", fc=CARD, ec=LINE)
arrow(b_api, b_gather, side="left")

# Evidence parser
b_parse = box(4.4, 4.4, 4.2, 0.75, "Evidence Parser\nregex/NLP fact extraction + confidence heuristic", fc=CARD, ec=LINE)
arrow(b_api, b_parse, side="down")

# Reason code engine
b_reason = box(9.1, 4.4, 3.6, 0.75, "Reason-Code Engine\nVisa/MC/Amex category rules", fc=CARD, ec=LINE)
arrow(b_api, b_reason, side="right")

# Scoring engine
b_score = box(3.6, 3.1, 5.8, 0.8, "Fair-Weighing Scoring Engine\nper-evidence weight × confidence − contradiction penalty  →  0–100 split", fc="#EFE7D6", ec=BRASS, tc="#5A4415", weight="bold")
arrow(b_gather, b_score, side="down")
arrow(b_parse, b_score, side="down")
arrow(b_reason, b_score, side="down")

# Reasoning layer
b_reasoning = box(3.6, 1.9, 5.8, 0.75, "Transparent Reasoning Layer\nClaude API (fluent explanation) with deterministic template fallback", fc=CARD, ec=LINE)
arrow(b_score, b_reasoning, side="down")

# DB
b_db = box(0.3, 1.9, 2.7, 0.75, "PostgreSQL / SQLite\ndisputes · evidence · trace", fc=CARD, ec=LINE)
arrow(b_score, b_db, side="left")

# Output
b_out = box(3.6, 0.6, 5.8, 0.75, "Real-Time Status + Evidence Ledger UI\nscore split, cited evidence, decision summary", fc="#E4EFEA", ec=CM, tc=CM)
arrow(b_reasoning, b_out, side="down")

# Audit trail note
b_audit = box(9.6, 1.9, 3.1, 0.75, "Immutable Audit Log\nevery weight + decision stored", fc=CARD, ec=LINE)
arrow(b_score, b_audit, side="right")

plt.tight_layout()
plt.savefig("/home/claude/dispute-resolution-ai/docs/architecture.png", facecolor=PAPER, bbox_inches="tight")
print("saved")
