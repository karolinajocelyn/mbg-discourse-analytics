"""Gaya bersama + chart/diagram laporan TK-3: D5 (kemarahan vs penolakan), D6 (pergeseran narasi), D7 (triangulasi).

Angka disalin dari outputs/tables/*.csv (lihat README). Dipanggil lewat make_figures.py."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "outputs", "figures"))
os.makedirs(OUT, exist_ok=True)

TXT = "#191919"
TXT2 = "#666666"
GRID = "#e6e6e6"
BLUE = "#257de0"     # Sukoharjo
ORANGE = "#f47230"   # Karo
AQUA = "#00b894"
VIOLET = "#6a4ce2"
RED = "#ec4647"      # Oppose
GREEN = "#008a17"    # Support
GRAY = "#9c9c9c"     # Neutral
FILL = "#f4f6f8"
EDGE = "#c9cfd6"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 8, "text.color": TXT,
    "axes.edgecolor": TXT2, "axes.labelcolor": TXT, "xtick.color": TXT2,
    "ytick.color": TXT2, "savefig.dpi": 300, "savefig.bbox": "tight",
    "savefig.pad_inches": 0.04,
})


def box(ax, x, y, w, h, text, fc=FILL, ec=EDGE, fs=7.2, bold=False, tc=TXT, lw=0.9, ha="center"):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.012",
                       fc=fc, ec=ec, lw=lw, mutation_aspect=1)
    ax.add_patch(p)
    tx = x + w / 2 if ha == "center" else x + 0.01
    ax.text(tx, y + h / 2, text, ha=ha, va="center", fontsize=fs,
            fontweight="bold" if bold else "normal", color=tc, linespacing=1.25, wrap=False)
    return p


def arrow(ax, x1, y1, x2, y2, color=TXT2, lw=0.9, style="-|>", ls="-", rad=0.0):
    a = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, mutation_scale=8,
                        color=color, lw=lw, linestyle=ls,
                        connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0)
    ax.add_patch(a)


def canvas(w, h):
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    return fig, ax


def d5_anger_vs_opposition():
    # stance di antara dokumen yang diprediksi Negative (model, P3 sent_x_stance_crosstab)
    groups = ["X Sukoharjo (n=195)", "X Karo (n=489)", "YouTube Sukoharjo (n=842)", "YouTube Karo (n=14.965)",
              "Label rujukan, semua sel (n=298)", "Coding manual framing: kritik\ntanpa tuntutan henti (n=140)"]
    opp = [4.1, 4.7, 14.8, 31.0, 20.5, 15.7]
    sup = [3.1, 0.4, 12.2, 1.9, None, 7.1]
    neu = [92.8, 94.9, 72.9, 67.1, None, 77.1]
    # rujukan: hanya oppose dilaporkan; sisanya neutral+support
    fig, ax = plt.subplots(figsize=(6.6, 2.35))
    ys = list(range(len(groups)))[::-1]
    for y, o, n, s in zip(ys, opp, neu, sup):
        if n is None:
            ax.barh(y, o, color=RED, height=0.6, edgecolor="white", lw=1.2)
            ax.barh(y, 100 - o, left=o, color="#d9d9d9", height=0.6, edgecolor="white", lw=1.2)
            ax.text(o + (100 - o) / 2, y, "Neutral + Support 79,5", ha="center", va="center", fontsize=6.6)
        else:
            ax.barh(y, o, color=RED, height=0.6, edgecolor="white", lw=1.2)
            ax.barh(y, n, left=o, color="#d9d9d9", height=0.6, edgecolor="white", lw=1.2)
            ax.barh(y, s, left=o + n, color=GREEN, height=0.6, edgecolor="white", lw=1.2)
            ax.text(o + n / 2, y, f"Neutral {n:.1f}".replace(".", ","), ha="center", va="center", fontsize=6.6)
        ax.text(o + 0.8 if o < 8 else o / 2, y, f"{o:.1f}".replace(".", ","), ha="left" if o < 8 else "center",
                va="center", fontsize=6.6, color="white" if o >= 8 else TXT, fontweight="bold")
    ax.axhline(1.5, color=TXT2, lw=0.6, ls=(0, (2, 2)))
    ax.set_yticks(ys)
    ax.set_yticklabels(groups, fontsize=6.8)
    ax.set_xlim(0, 100)
    ax.set_xlabel("% dokumen (baris = 100%)", fontsize=7)
    ax.tick_params(axis="x", labelsize=6.6)
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=RED, label="Oppose (menolak program)"), Patch(color="#d9d9d9", label="Neutral"),
                       Patch(color=GREEN, label="Support")], ncol=3, fontsize=6.6, frameon=False,
              loc="lower center", bbox_to_anchor=(0.4, 1.0))
    ax.text(101, 4, "Stance di antara\ndokumen ber-\nsentimen Negative\n(prediksi model)", fontsize=6.0, color=TXT2, va="center")
    ax.text(101, 0.5, "Ukuran\nindependen", fontsize=6.0, color=TXT2, va="center")
    fig.savefig(os.path.join(OUT, "report_d5_anger_vs_opposition.png"))
    plt.close(fig)


def d6_shift():
    fig, ax = canvas(6.6, 2.75)
    box(ax, 0.005, 0.06, 0.34, 0.86, "", fc="white", ec=BLUE, lw=1.4)
    box(ax, 0.655, 0.06, 0.34, 0.86, "", fc="white", ec=ORANGE, lw=1.4)
    ax.text(0.175, 0.85, "SUKOHARJO (Jan 2025)", ha="center", fontsize=8, fontweight="bold", color=BLUE)
    ax.text(0.175, 0.77, "“insiden teknis yang bisa diperbaiki”", ha="center", fontsize=7, style="italic")
    ax.text(0.825, 0.85, "KARO (Agu–Sep 2026)", ha="center", fontsize=8, fontweight="bold", color=ORANGE)
    ax.text(0.825, 0.77, "“kegagalan sistemik program”", ha="center", fontsize=7, style="italic")
    L = ["Penyebab: kondisi makanan\n(PANGAN 37,5% suara publik X)",
         "Tuntutan: EVALUASI prosedur\n(31,5% komentar YouTube)",
         "Bingkai SISTEMIK 20,4% (YouTube)",
         "Topik keamanan makanan 11–14%;\nusulan perbaikan 8,7%"]
    R = ["Atribusi: pemerintah PUSAT\n(21–36% dokumen)",
         "Tuntutan: HENTIKAN program\n(≈30% komentar YouTube, stabil)",
         "Bingkai SISTEMIK 44,1% (YouTube)",
         "Oppose 28,8% vs 14,7% (YouTube);\nsesudah 8 Sep: KORUPSI 6,8→27,1%"]
    ys = [0.61, 0.44, 0.29, 0.14]
    for y, l, r in zip(ys, L, R):
        ax.text(0.025, y, "•  " + l, fontsize=6.6, va="center", linespacing=1.2)
        ax.text(0.675, y, "•  " + r, fontsize=6.6, va="center", linespacing=1.2)
    # panah tengah
    arrow(ax, 0.36, 0.49, 0.64, 0.49, color=TXT, lw=2.2)
    ax.text(0.5, 0.72, "Pergeseran", ha="center", fontsize=7.6, fontweight="bold")
    ax.text(0.5, 0.62, "masalah DAPUR  →  masalah PROGRAM", ha="center", fontsize=6.8)
    ax.text(0.5, 0.36, "Penjelasan yang mungkin:", ha="center", fontsize=6.4, fontweight="bold", color=TXT2)
    ax.text(0.5, 0.22, "riwayat krisis berulang (SCCT)\nepisodik → tematik (Iyengar)\nskala & keparahan insiden",
            ha="center", fontsize=6.2, color=TXT2, linespacing=1.3)
    fig.savefig(os.path.join(OUT, "report_d6_shift.png"))
    plt.close(fig)


def d7_triangulation():
    fig, ax = canvas(6.6, 2.7)
    box(ax, 0.36, 0.36, 0.28, 0.28,
        "Kesimpulan bersama\n\n(1) penolakan YouTube Karo\n≈ 2× Sukoharjo, stabil 45 hari\n(2) kritik ≠ penolakan\n(3) YouTube menuntut, X informatif",
        fc="#fff6ef", ec=ORANGE, lw=1.4, fs=6.4)
    nodes = [
        (0.01, 0.70, "Model stance\nIndoBERTweet, seluruh korpus\nOppose YT Karo 28,8%"),
        (0.71, 0.70, "Label rujukan (usulan LLM,\ndivalidasi peneliti), dibobot\nOppose YT Karo 27,8%"),
        (0.01, 0.04, "Coding manual framing\n243 dok suara publik\nHENTIKAN YT Karo ≈30%"),
        (0.71, 0.04, "Topik BERTopic\n14.946 dok\n'Tuntutan penghentian' YT Karo 14,7%"),
    ]
    for x, y, t in nodes:
        box(ax, x, y, 0.28, 0.24, t, fs=6.3)
    links = [
        ((0.29, 0.76), (0.36, 0.60), ""), ((0.71, 0.76), (0.64, 0.60), ""),
        ((0.29, 0.22), (0.36, 0.40), ""), ((0.71, 0.22), (0.64, 0.40), ""),
    ]
    for (a, b, _) in links:
        arrow(ax, a[0], a[1], b[0], b[1], color=TXT2, lw=1.0)
    # silang antar sumber
    ax.annotate("", xy=(0.71, 0.84), xytext=(0.29, 0.84),
                arrowprops=dict(arrowstyle="<|-|>", color=GRAY, lw=0.8, ls=(0, (3, 2))))
    ax.text(0.5, 0.88, "arah semua perbandingan utama sama; model meremehkan Support", ha="center", fontsize=5.9, color=TXT2)
    ax.annotate("", xy=(0.15, 0.28), xytext=(0.15, 0.70),
                arrowprops=dict(arrowstyle="<|-|>", color=GRAY, lw=0.8, ls=(0, (3, 2))))
    ax.text(0.16, 0.49, "78,3% dok HENTIKAN\ndilabeli Oppose", fontsize=5.9, color=TXT2, va="center")
    ax.annotate("", xy=(0.71, 0.12), xytext=(0.29, 0.12),
                arrowprops=dict(arrowstyle="<|-|>", color=GRAY, lw=0.8, ls=(0, (3, 2))))
    ax.text(0.5, 0.06, "6/7 pasangan kode–topik konvergen (p-Holm < 0,05)", ha="center", fontsize=5.9, color=TXT2)
    ax.annotate("", xy=(0.85, 0.28), xytext=(0.85, 0.70),
                arrowprops=dict(arrowstyle="<|-|>", color=GRAY, lw=0.8, ls=(0, (3, 2))))
    ax.text(0.84, 0.49, "topik penghentian:\n61,6% Oppose", fontsize=5.9, color=TXT2, va="center", ha="right")
    fig.savefig(os.path.join(OUT, "report_d7_triangulation.png"))
    plt.close(fig)
