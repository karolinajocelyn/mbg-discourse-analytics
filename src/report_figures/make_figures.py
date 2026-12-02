"""Membuat ulang diagram & chart laporan TK-3 ke outputs/figures/report_d*.png.

Jalankan dari root repo:  python src/report_figures/make_figures.py
D1 kerangka analitik, D2 desain/timeline, D3 alur metode, D5 kemarahan vs penolakan,
D6 pergeseran narasi, D7 triangulasi, D8 konsistensi pergeseran X vs YouTube.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import *  # noqa: F401,F403


def d1():
    fig, ax = canvas(6.6, 3.3)
    box(ax, 0.005, 0.58, 0.165, 0.34,
        "Data TK-2\nX API v2 +\nYouTube API v3\n\n2.431 tweet\n32.948 komentar\n(mentah)", fs=6.6)
    box(ax, 0.005, 0.06, 0.165, 0.42,
        "Validasi data\n58 cek otomatis:\n52 PASS · 6 WARN\n0 FAIL\n\nstruktur, missing,\nduplikat, waktu WIB,\nattrition, kesiapan RQ", fs=6.3)
    arrow(ax, 0.0875, 0.58, 0.0875, 0.48)
    ax.text(0.28, 0.965, "Subset analisis (view)", ha="center", fontsize=7.0, fontweight="bold")
    views = [("v_volume", "23.633", 0.80), ("v_topic", "14.946", 0.62), ("v_sentiment", "23.180", 0.44),
             ("v_stance", "21.737", 0.26), ("v_rq2", "11.794", 0.08)]
    for v, n, y in views:
        box(ax, 0.215, y, 0.13, 0.13, f"{v}\nn = {n}", fs=6.5)
    arrow(ax, 0.17, 0.27, 0.215, 0.27)
    ax.text(0.545, 0.965, "Workstream analitik", ha="center", fontsize=7.0, fontweight="bold")
    ws = [("Analitik deskriptif", "volume, temporal, engagement", "→ konteks semua RQ", 0.78, BLUE),
          ("Topic modeling", "BERTopic 22 topik vs LDA", "→ RQ1, RQ3", 0.56, VIOLET),
          ("Sentimen & stance", "IndoBERT, IndoBERTweet fine-tune", "→ RQ1, RQ3", 0.34, AQUA),
          ("Analisis framing", "coding manual 360 dok, 4 dimensi", "→ RQ2, RQ3", 0.08, ORANGE)]
    for t, s, r, y, c in ws:
        box(ax, 0.40, y, 0.29, 0.17, "", fc="white", ec=c, lw=1.3)
        ax.text(0.41, y + 0.125, t, fontsize=6.9, fontweight="bold", va="center")
        ax.text(0.41, y + 0.075, s, fontsize=6.1, va="center", color=TXT2)
        ax.text(0.41, y + 0.028, r, fontsize=6.1, va="center", color=TXT, fontweight="bold")
    arrow(ax, 0.345, 0.865, 0.40, 0.865)
    arrow(ax, 0.345, 0.685, 0.40, 0.645)
    arrow(ax, 0.345, 0.505, 0.40, 0.44)
    arrow(ax, 0.345, 0.325, 0.40, 0.41)
    arrow(ax, 0.345, 0.145, 0.40, 0.165)
    # triangulasi
    for y0, y1 in [(0.56, 0.51), (0.34, 0.25)]:
        arrow(ax, 0.545, y0, 0.545, y1, color=GRAY, ls=(0, (3, 2)), style="<|-|>")
    arrow(ax, 0.69, 0.64, 0.69, 0.165, color=GRAY, ls=(0, (3, 2)), style="<|-|>", rad=-0.45)
    ax.text(0.56, 0.535, "", fontsize=5)
    ax.text(0.748, 0.40, "triangu-\nlasi", fontsize=5.8, color=TXT2, va="center", ha="left")
    rqs = [("RQ1", "Tema, sentimen, stance:\nSukoharjo vs Karo", 0.66),
           ("RQ2", "Atribusi & tuntutan;\nsebelum vs sesudah\nlaporan kesehatan", 0.37),
           ("RQ3", "X vs YouTube;\nkonsistensi pergeseran\nantarplatform", 0.08)]
    for t, s, y in rqs:
        box(ax, 0.81, y, 0.185, 0.24, "", fc=FILL, ec=TXT2)
        ax.text(0.82, y + 0.19, t, fontsize=7.4, fontweight="bold", va="center")
        ax.text(0.82, y + 0.085, s, fontsize=5.9, va="center", linespacing=1.25)
    fig.savefig(os.path.join(OUT, "report_d1_framework.png"))
    plt.close(fig)


def d2():
    fig, ax = plt.subplots(figsize=(6.6, 2.2))
    ax.set_xlim(-1.5, 45.5)
    ax.set_ylim(-0.25, 2.4)
    ax.axis("off")
    for s in range(5):
        x0 = s * 9
        ax.add_patch(plt.Rectangle((x0, 0.15), 9, 1.85, fc="#f4f6f8" if s % 2 == 0 else "white", ec="none", zorder=0))
        ax.text(x0 + 4.5, 2.05, f"S{s+1}\nhari {x0}–{x0+8}", ha="center", va="bottom", fontsize=6.3, color=TXT2)
    for label, y, c in [("Karo\n13 Agu–26 Sep 2026", 1.35, ORANGE), ("Sukoharjo\n16 Jan–1 Mar 2025", 0.30, BLUE)]:
        ax.add_patch(FancyBboxPatch((0, y), 45, 0.45, boxstyle="round,pad=0,rounding_size=0.08", fc="white", ec=c, lw=1.3))
        ax.text(-1.2, y + 0.225, label, ha="right", va="center", fontsize=6.8, fontweight="bold")
    ax.add_patch(plt.Rectangle((0, 0.30), 9, 0.45, fc=BLUE, alpha=0.22, ec="none"))
    ax.text(4.5, 0.525, "85–98% dokumen di S1", ha="center", va="center", fontsize=6.4)
    ax.text(27, 0.525, "volume sangat kecil di S2–S5 → Sukoharjo dianalisis sebagai satu periode",
            ha="center", va="center", fontsize=6.3, color=TXT2)
    ax.add_patch(plt.Rectangle((0, 1.35), 26, 0.45, fc=ORANGE, alpha=0.12, ec="none"))
    ax.add_patch(plt.Rectangle((26, 1.35), 19, 0.45, fc=ORANGE, alpha=0.30, ec="none"))
    ax.text(13, 1.575, "SEBELUM laporan kesehatan (hari 0–25)", ha="center", va="center", fontsize=6.5)
    ax.text(35.5, 1.575, "SESUDAH (hari 26–44)\n62,9% komentar YouTube Karo", ha="center", va="center", fontsize=6.3)
    ax.plot([26, 26], [1.0, 2.0], color=TXT, lw=1.0, ls=(0, (3, 2)))
    ax.text(26.4, 1.12, "8 Sep 2026: laporan dampak kesehatan lanjutan (RSCM)", fontsize=6.2, va="center")
    ax.plot(1, 1.35, marker="v", color=ORANGE, ms=5, zorder=5)
    ax.plot(27, 1.35, marker="v", color=ORANGE, ms=5, zorder=5)
    ax.plot(1, 0.75, marker="^", color=BLUE, ms=5, zorder=5)
    ax.text(0, -0.15, "▲▼ hari puncak volume (Karo: hari 1 dan 27; Sukoharjo: hari 1). Window identik 45 hari WIB; antarkasus dibandingkan dengan proporsi.",
            fontsize=6.0, color=TXT2)
    fig.savefig(os.path.join(OUT, "report_d2_timeline.png"))
    plt.close(fig)


def d3():
    fig, ax = canvas(6.6, 3.9)
    lanes = [
        ("Topic\nmodeling", VIOLET, 0.69, [
            "v_topic\n14.946 dokumen;\n≤200 komentar/video",
            "Sampel latih seimbang:\n3.000 YT Karo\n+ 3 sel lain",
            "MiniLM-L12 → UMAP\n→ HDBSCAN (leaf)\n→ c-TF-IDF;\nlokasi dimasking",
            "25 topik → 22\n(3 digabung); label\ndireview manual\n20 dok/topik",
            "c_v, NPMI,\n% topik jelas vs LDA;\nsensitivitas (ARI)"]),
        ("Sentimen\n& stance", AQUA, 0.375, [
            "Sampel berstrata\n500 (125/sel),\nbobot inklusi;\ndev 150 / test 350",
            "Label usulan LLM\n(pedoman, 11 aturan),\ndivalidasi\npeneliti",
            "Kandidat: 3 model\nsentimen; NLI zero-\nshot, IndoBERTweet\nfine-tune, kata kunci",
            "Pilih macro-F1 dev\n→ lapor test\n(CI bootstrap)\n→ seluruh korpus",
            "Gemini Flash; cek silang\ncoding framing;\nmakro per video"]),
        ("Framing", ORANGE, 0.06, [
            "v_rq2 11.794 dok\n→ 6 strata × 60\n(kasus × platform\n× periode)",
            "Pilot 30 dok\n→ codebook v1.0\n(3 aturan\nkeputusan)",
            "Coding manual:\natribusi, penyebab,\ntuntutan, level\nkegagalan",
            "Suara publik\n(OPINI/INFO) n=243;\nbot & kampanye\ndikeluarkan",
            "Fisher + Holm;\nκ intra-coder (40);\ntriangulasi"]),
    ]
    xs = [0.115, 0.293, 0.471, 0.649, 0.827]
    w, h = 0.165, 0.245
    for title, c, y, steps in lanes:
        ax.add_patch(FancyBboxPatch((0.003, y - 0.02), 0.994, h + 0.04,
                                    boxstyle="round,pad=0,rounding_size=0.01", fc="white", ec=c, lw=1.2))
        ax.text(0.012, y + h / 2, title, fontsize=6.8, fontweight="bold", va="center", linespacing=1.2)
        for i, (x, s) in enumerate(zip(xs, steps)):
            box(ax, x, y, w, h, s, fs=5.9, fc=FILL)
            if i:
                arrow(ax, xs[i - 1] + w, y + h / 2, x, y + h / 2)
    fig.savefig(os.path.join(OUT, "report_d3_methods.png"))
    plt.close(fig)


def d8_shift():
    from matplotlib.lines import Line2D
    groups = [
        ("Searah", [("Atribusi PUSAT (framing)", 7.1, 11.9), ("Tuntutan tidak dinyatakan (framing)", 7.3, 22.0),
                    ("Sentimen Negative (model)", -7.1, -2.8)]),
        ("Stabil", [("Stance Oppose (model)", -0.7, -0.5), ("Topik tuntutan penghentian", -0.8, 1.4)]),
        ("Hanya X", [("Topik kondisi korban", 31.4, 0.8)]),
        ("Berlawanan", [("Penyebab KORUPSI (framing)", -6.9, 20.3), ("Bingkai SISTEMIK (framing)", -22.6, 10.2),
                        ("Atribusi BGN (framing)", 5.0, -5.1)]),
    ]
    rows, ys, gy = [], [], []
    y = 0
    for g, items in groups:
        gy.append((g, y))
        y -= 0.7
        for it in items:
            rows.append(it); ys.append(y); y -= 1
        y -= 0.3
    fig, ax = plt.subplots(figsize=(6.6, 3.3))
    h = 0.36
    for (lab, dx, dy), yy in zip(rows, ys):
        ax.barh(yy + h / 2, dx, height=h, color=TXT, edgecolor="white", lw=0.8)
        ax.barh(yy - h / 2, dy, height=h, color=VIOLET, edgecolor="white", lw=0.8)
        for v, off in [(dx, h / 2), (dy, -h / 2)]:
            ax.text(v + (0.6 if v >= 0 else -0.6), yy + off, f"{v:+.1f}".replace(".", ",").replace("-", "−"),
                    va="center", ha="left" if v >= 0 else "right", fontsize=5.8, color=TXT2)
    for g, yy in gy:
        ax.text(-34, yy, g, fontsize=7, fontweight="bold", va="center")
    ax.set_yticks(ys)
    ax.set_yticklabels([r[0] for r in rows], fontsize=6.6)
    ax.axvline(0, color=TXT2, lw=0.8)
    ax.axvspan(-5, 5, color="#f1f3f5", zorder=0)
    ax.set_xlim(-34, 36)
    ax.set_xlabel("Δ poin persentase (sesudah − sebelum 8 Sep); pita abu-abu = |Δ| < 5 pp", fontsize=6.8)
    ax.tick_params(axis="x", labelsize=6.5)
    ax.tick_params(axis="y", length=0)
    for sp in ["top", "right", "left"]:
        ax.spines[sp].set_visible(False)
    ax.legend(handles=[Line2D([], [], color=TXT, lw=6, label="X"), Line2D([], [], color=VIOLET, lw=6, label="YouTube")],
              ncol=2, frameon=False, fontsize=6.8, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    fig.savefig(os.path.join(OUT, "report_d8_shift_consistency.png"))
    plt.close(fig)


if __name__ == "__main__":
    d1(); d2(); d3()
    d5_anger_vs_opposition(); d6_shift(); d7_triangulation(); d8_shift()
    print("ditulis ke", OUT)
