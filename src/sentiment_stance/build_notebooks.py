"""Membuat ulang notebooks/04_sentiment_analysis.ipynb dan notebooks/05_stance_detection.ipynb (TK-3, Person 3).

    python src/sentiment_stance/build_notebooks.py
"""
from pathlib import Path

import nbformat as nbf

NB = Path(__file__).resolve().parents[2] / "notebooks"

SETUP = r'''import sys, warnings
from pathlib import Path
REPO = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(REPO / "src" / "sentiment_stance"))
warnings.filterwarnings("ignore")

import numpy as np, pandas as pd, matplotlib.pyplot as plt
from common import *
from evaluate import *
from analysis import *

COLOR = {"sukoharjo": "#257de0", "karo": "#f47230"}
CLS_COLOR = {"negative": "#d64545", "neutral": "#9aa0a6", "positive": "#2e9e5b",
             "oppose": "#d64545", "support": "#2e9e5b"}
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 200, "savefig.bbox": "tight", "font.size": 9,
    "axes.edgecolor": INK2, "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False})
pd.set_option("display.width", 200, "display.max_rows", 200)

def savefig(fig, name):
    fig.savefig(FIGS / f"{name}.png"); plt.show()

gold = load_gold()
print(gold.split.value_counts().to_dict(), "| annotator2 terisi:", "sentiment_a2" in gold and gold.sentiment_a2.notna().sum())'''

STACKED = r'''def stacked(ax, d, classes, title, order):
    """Bar bertumpuk 100% per kelompok, dengan n di label sumbu."""
    piv = d.pivot_table(index="kelompok", columns="kelas", values="pct").reindex(index=order, columns=classes)
    n = d.drop_duplicates("kelompok").set_index("kelompok").n.reindex(order)
    left = np.zeros(len(piv))
    for c in classes:
        ax.barh(range(len(piv)), piv[c], left=left, color=CLS_COLOR[c], label=LABEL.get(c, c), height=0.65)
        for i, (l, w) in enumerate(zip(left, piv[c])):
            if w >= 6: ax.text(l + w / 2, i, f"{w:.0f}%", ha="center", va="center", fontsize=7.5, color="white")
        left += piv[c].values
    ax.set_yticks(range(len(piv)), [f"{k}\n(n={n[k]:,})".replace(",", ".") + (" *" if n[k] < THIN else "") for k in piv.index])
    ax.invert_yaxis(); ax.set_xlim(0, 100); ax.set_xlabel("% dokumen dalam kelompok"); ax.set_title(title)
    ax.grid(axis="y", visible=False)
    ax.legend(ncol=3, loc="lower center", bbox_to_anchor=(0.5, -0.32), fontsize=8)

def group_label(df):
    return df.platform.map(LABEL) + " " + df.kasus.map(LABEL)
ORDER = ["X Sukoharjo", "X Karo", "YouTube Sukoharjo", "YouTube Karo"]'''


def md(s):
    return nbf.v4.new_markdown_cell(s)


def code(s):
    return nbf.v4.new_code_cell(s)


def sentiment_nb():
    c = [md("""# 04 · Analisis sentimen (TK-3, Person 3)

Sentimen = nada emosional teks (Positive / Negative / Neutral), dihitung pada `v_sentiment` (23.180 dokumen) dari
`text_clean`. Model pretrained dijalankan **lokal** (`src/sentiment_stance/predict.py`); tidak ada teks yang dikirim ke API.

Alur: (1) pilih model pada set *dev* (150 dok) → (2) angka akhir pada set *test* (350 dok) → (3) analisis kesalahan →
(4) distribusi per kasus × platform, ketahanan YouTube, tren waktu Karo, sensitivitas konten tidak autentik.

> Label rujukan dibuat dengan **anotasi berbantuan LLM** (lihat `outputs/sentiment_stance/anotasi_log.md`);
> kesepakatan dengan annotator manusia dilaporkan sebagai κ. Notebook ini tidak menampilkan teks atau `doc_id`."""),
         code(SETUP), code(STACKED),
         md("## 1. Pemilihan model pada set dev"),
         code(r'''cands = {}
for key in SENT_KEYS:
    f = PRIVATE / f"scores_sentiment_{key}.parquet"
    if not f.exists(): continue
    sc = sentiment_scores(key)
    lab, conf = argmax_label(sc, SENT)
    cands[key] = pd.DataFrame({"doc_id": sc.doc_id, "pred": lab, "conf": conf})
# IndoBERTweet fine-tune: evaluasi memakai prediksi out-of-fold (CV 5-fold), bukan model akhir
oof_f = PRIVATE / "oof_sentiment_indobertweet.csv"
if oof_f.exists():
    o = pd.read_csv(oof_f, dtype={"doc_id": str}); lab, conf = argmax_label(o, SENT)
    cands["indobertweet"] = pd.DataFrame({"doc_id": o.doc_id, "pred": lab, "conf": conf})

rows = []
for key, p in cands.items():
    m = gold.merge(p, on="doc_id")
    for split in ["dev", "test"]:
        d = m[m.split == split]
        rows.append({"model": key, "split": split, "n": len(d),
                     "macro_f1": f1_score(d.sentiment_gold, d.pred, labels=SENT, average="macro"),
                     "accuracy": (d.sentiment_gold == d.pred).mean()})
sel = pd.DataFrame(rows).round(3)
save(sel, "sent_model_selection")
dev_rank = sel[sel.split == "dev"].sort_values("macro_f1", ascending=False)
BEST = dev_rank.model.iloc[0]
print("Model terpilih (macro-F1 dev tertinggi):", BEST)
sel.pivot(index="model", columns="split", values="macro_f1")'''),
         md("Pemilihan hanya berdasarkan kolom *dev*; kolom *test* ditampilkan untuk transparansi dan **tidak** dipakai memilih."),
         md("## 2. Evaluasi akhir pada set test"),
         code(r'''m = gold.merge(cands[BEST], on="doc_id")
t = m[m.split == "test"]
mt = metrics_table(t.sentiment_gold, t.pred, SENT)
lo, hi = bootstrap_macro_f1(t.sentiment_gold, t.pred, SENT)
mt_w = metrics_table(t.sentiment_gold, t.pred, SENT, weight=t.w_incl)
mt["f1_tertimbang_populasi"] = mt_w.f1.values
save(mt.assign(model=BEST, macro_f1_ci95=f"[{lo}, {hi}]"), "sent_test_metrics")
print(f"macro-F1 test = {mt.loc[mt.kelas=='macro_avg','f1'].item():.3f} (bootstrap 95% CI {lo}–{hi}), n = {len(t)}")
mt'''),
         code(r'''per_g = []
for g_, d in t.groupby("group"):
    per_g.append({"kelompok": g_, "n": len(d), "macro_f1": f1_score(d.sentiment_gold, d.pred, labels=SENT, average="macro"),
                  "accuracy": (d.sentiment_gold == d.pred).mean()})
per_g = pd.DataFrame(per_g).round(3); save(per_g, "sent_test_metrics_by_group"); per_g'''),
         code(r'''cm = confusion(t.sentiment_gold, t.pred, SENT)
save(cm.reset_index(), "sent_confusion_matrix")
fig, ax = plt.subplots(figsize=(4.2, 3.6))
plot_confusion(ax, cm, f"Confusion matrix sentimen — {BEST} (test, n={len(t)})", [LABEL[c] for c in SENT])
savefig(fig, "sent_fig1_confusion_matrix")'''),
         md("## 3. Reliabilitas anotasi (Cohen's κ)"),
         code(r'''if "sentiment_a2" in gold:
    k = kappa_table(gold, [("sentimen", "sentiment_gold", "sentiment_a2", SENT), ("stance", "stance_gold", "stance_a2", STANCE)])
    save(k, "sent_stance_kappa"); display(k)
else:
    print("Lembar annotator kedua belum ada: letakkan di outputs/private/sentiment_stance/annotator2_sheet_filled.xlsx")'''),
         md("## 4. Analisis kesalahan (set test)"),
         code(r'''err_f = PRIVATE / "error_analysis.csv"
if err_f.exists():
    e = pd.read_csv(err_f, dtype={"doc_id": str})
    e = e[e.tugas == "sentimen"]
    tab = e.groupby(["kategori"]).size().rename("n").reset_index().sort_values("n", ascending=False)
    tab["pct"] = (100 * tab.n / tab.n.sum()).round(1)
    save(tab, "sent_error_categories"); display(tab)
wrong = t[t.sentiment_gold != t.pred]
pd.crosstab(wrong.sentiment_gold, wrong.pred)'''),
         md("## 5. Penerapan ke seluruh `v_sentiment`"),
         code(r'''v = load_view("v_sentiment")
sc = sentiment_scores(BEST) if BEST != "indobertweet" else sentiment_scores("indobertweet")
lab, conf = argmax_label(sc, SENT)
v = v.merge(pd.DataFrame({"doc_id": sc.doc_id, "sentiment": lab, "sentiment_conf": conf}), on="doc_id")
d = dist_by_case_platform(v, "sentiment", SENT)
save(d, "sent_dist_case_platform")
d.pivot_table(index=["platform", "kasus", "n"], columns="kelas", values="pct")'''),
         md("Proporsi di atas adalah keluaran model. Sebagai cek bias, bandingkan dengan proporsi menurut **label anotasi** pada sampel berstrata (125 dok per kelompok, dibobot balik ke populasi, CI Wilson 95%)."),
         code(r'''gm = gold_vs_model(v, "sentiment", SENT, gold, "sentiment_gold"); save(gm, "sent_gold_vs_model")
gm.pivot_table(index=["platform", "kasus", "kelas"], values=["pct_model", "pct_anotasi", "ci_lo", "ci_hi", "model_di_luar_ci"], aggfunc="first")'''),
         code(r'''d["kelompok"] = group_label(d)
fig, ax = plt.subplots(figsize=(6.4, 3.0))
stacked(ax, d, ["negative", "neutral", "positive"], "Distribusi sentimen per kasus dan platform (v_sentiment)", ORDER)
savefig(fig, "sent_fig2_distribution")'''),
         md("### 5a. Ketahanan YouTube: makro per video dan tanpa video *capped*"),
         code(r'''rob = youtube_robustness(v, "sentiment", SENT)
save(rob, "sent_youtube_robustness")
rob.pivot_table(index=["kasus", "kelas"], columns="versi", values="pct")'''),
         md("### 5b. Tren waktu Karo (segmen S1–S5 dan sebelum/sesudah 8 Sep)"),
         code(r'''seg, per = karo_time(v, "sentiment", SENT)
save(seg, "sent_karo_segmen"); save(per, "sent_karo_before_after")
fig, axes = plt.subplots(1, 2, figsize=(8, 3), sharey=True)
for ax, plat in zip(axes, PLATFORMS):
    s = seg[(seg.platform == plat) & (seg.kelas == "negative")].set_index("segmen").reindex(SEGS)
    ax.plot(SEGS, s.pct, marker="o", color=CLS_COLOR["negative"])
    ax.fill_between(SEGS, s.ci_lo, s.ci_hi, color=CLS_COLOR["negative"], alpha=0.15)
    for x, r in s.iterrows():
        ax.annotate(f"n={int(r.n)}" + ("*" if r.n < THIN else ""), (x, r.ci_lo), textcoords="offset points",
                    xytext=(0, -11), ha="center", fontsize=7, color=INK2)
    ax.set_title(f"{LABEL[plat]} Karo: % sentimen negatif per segmen"); ax.set_ylim(0, 100)
    ax.axvline(2.9, color=INK, ls="--", lw=0.8)  # 8 Sep = hari 26 (awal S3/S4)
axes[0].set_ylabel("% dokumen (CI Wilson 95%)")
savefig(fig, "sent_fig3_karo_trend")
per.pivot_table(index=["platform", "periode", "n"], columns="kelas", values="pct")'''),
         md("Garis putus-putus = laporan dampak kesehatan 8 September 2026 (hari ke-26, di dalam S3). `*` = sel < 30 dokumen."),
         md("### 5c. Sensitivitas: tanpa kampanye terkoordinasi 17 Agustus dan bot AI (X Karo)"),
         code(r'''sens = sensitivity_inauthentic(v, "sentiment", SENT)
save(sens, "sent_sensitivity_inauthentic")
sens.pivot_table(index=["versi", "n", "n_dibuang"], columns="kelas", values="pct")'''),
         code(r'''# simpan label per doc_id (private) untuk notebook 05 dan Person 4
v[["doc_id", "sentiment", "sentiment_conf"]].assign(sentiment_model=sc.model.iloc[0], sentiment_rev=sc.revision.iloc[0]) \
    .to_parquet(PRIVATE / "labels_sentiment.parquet", index=False)'''),
         ]
    return c


def stance_nb():
    c = [md("""# 05 · Deteksi stance terhadap keberlanjutan MBG (TK-3, Person 3)

Stance = sikap penulis terhadap **keberlanjutan program MBG** (Support / Oppose / Neutral), bukan terhadap insiden,
pejabat, atau SPPG. Dihitung pada `v_stance` (21.737 dokumen); balasan diberi konteks
`Membalas: <induk> | Komentar: <teks>`.

Kandidat: (a) zero-shot NLI `mDeBERTa-v3-base-xnli` dengan dua hipotesis bahasa Indonesia dan ambang Neutral yang
diatur pada set *dev*; (b) `IndoBERTweet` fine-tune pada 500 label (evaluasi = prediksi out-of-fold, CV 5-fold)."""),
         code(SETUP), code(STACKED),
         md("## 1. Zero-shot NLI: memilih ambang pada set dev"),
         code(r'''nli = stance_scores("mdeberta_xnli")
m = gold[["doc_id", "split", "group", "stance_gold", "w_incl"]].merge(nli, on="doc_id")
grid = []
for kind in ["ent", "ec"]:
    for thr in np.round(np.arange(0.30, 0.96, 0.05), 2):
        lab, _ = nli_label(m, thr, kind)
        d = m.split == "dev"
        grid.append({"skor": kind, "ambang": thr,
                     "macro_f1_dev": f1_score(m.stance_gold[d], lab[d], labels=STANCE, average="macro")})
grid = pd.DataFrame(grid).round(3); save(grid, "stance_nli_threshold_dev")
best = grid.sort_values("macro_f1_dev", ascending=False).iloc[0]
KIND, THR = best.skor, float(best.ambang)
print(f"ambang terpilih: skor={KIND}, ambang={THR}, macro-F1 dev={best.macro_f1_dev}")
grid.pivot(index="ambang", columns="skor", values="macro_f1_dev").T'''),
         md("`ent` = probabilitas entailment dari tiga kelas NLI; `ec` = entailment dinormalisasi terhadap contradiction saja."),
         md("## 2. Perbandingan kandidat (dev untuk memilih, test untuk melapor)"),
         code(r'''cands = {}
lab, conf = nli_label(nli, THR, KIND)
cands["mdeberta_xnli"] = pd.DataFrame({"doc_id": nli.doc_id, "pred": lab, "conf": conf})
oof_f = PRIVATE / "oof_stance_indobertweet.csv"
if oof_f.exists():
    o = pd.read_csv(oof_f, dtype={"doc_id": str}); lab, conf = argmax_label(o, STANCE)
    cands["indobertweet"] = pd.DataFrame({"doc_id": o.doc_id, "pred": lab, "conf": conf})
# baseline kata kunci (bukan kandidat, hanya pembanding kewajaran)
vv = load_view("v_stance")
kw = vv[["doc_id"]].assign(pred=np.where(vv.kw_hentikan, "oppose", np.where(vv.kw_lanjutkan, "support", "neutral")), conf=1.0)
cands["baseline_kata_kunci"] = kw
rows = []
for key, p in cands.items():
    mm = gold.merge(p, on="doc_id")
    for split in ["dev", "test"]:
        d = mm[mm.split == split]
        f = f1_score(d.stance_gold, d.pred, labels=STANCE, average=None)
        rows.append({"model": key, "split": split, "n": len(d),
                     "macro_f1": f1_score(d.stance_gold, d.pred, labels=STANCE, average="macro"),
                     **{f"f1_{c}": x for c, x in zip(STANCE, f)}})
sel = pd.DataFrame(rows).round(3); save(sel, "stance_model_selection")
BEST = sel[(sel.split == "dev") & (sel.model != "baseline_kata_kunci")].sort_values("macro_f1", ascending=False).model.iloc[0]
print("Model terpilih:", BEST)
sel'''),
         md("## 3. Evaluasi akhir pada set test"),
         code(r'''mm = gold.merge(cands[BEST], on="doc_id"); t = mm[mm.split == "test"]
mt = metrics_table(t.stance_gold, t.pred, STANCE)
lo, hi = bootstrap_macro_f1(t.stance_gold, t.pred, STANCE)
mt["f1_tertimbang_populasi"] = metrics_table(t.stance_gold, t.pred, STANCE, weight=t.w_incl).f1.values
save(mt.assign(model=BEST, macro_f1_ci95=f"[{lo}, {hi}]"), "stance_test_metrics")
print(f"macro-F1 test = {mt.loc[mt.kelas=='macro_avg','f1'].item():.3f} (bootstrap 95% CI {lo}–{hi}), n = {len(t)}")
per_g = pd.DataFrame([{"kelompok": g_, "n": len(d), "macro_f1": f1_score(d.stance_gold, d.pred, labels=STANCE, average="macro"),
                       "accuracy": (d.stance_gold == d.pred).mean()} for g_, d in t.groupby("group")]).round(3)
save(per_g, "stance_test_metrics_by_group")
display(mt); per_g'''),
         code(r'''fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.6))
for ax, key in zip(axes, ["mdeberta_xnli", BEST if BEST != "mdeberta_xnli" else "baseline_kata_kunci"]):
    d = gold.merge(cands[key], on="doc_id"); d = d[d.split == "test"]
    cm = confusion(d.stance_gold, d.pred, STANCE)
    save(cm.reset_index(), f"stance_confusion_{key}")
    plot_confusion(ax, cm, f"{key} (test, n={len(d)})", [LABEL[c] for c in STANCE])
axes[1].set_ylabel(""); fig.subplots_adjust(wspace=0.35)
fig.suptitle("Confusion matrix stance (set test)", x=0.02, ha="left", fontweight="bold")
savefig(fig, "stance_fig1_confusion_matrix")'''),
         md("## 4. Analisis kesalahan (set test)"),
         code(r'''err_f = PRIVATE / "error_analysis.csv"
if err_f.exists():
    e = pd.read_csv(err_f, dtype={"doc_id": str}); e = e[e.tugas == "stance"]
    tab = e.groupby("kategori").size().rename("n").reset_index().sort_values("n", ascending=False)
    tab["pct"] = (100 * tab.n / tab.n.sum()).round(1); save(tab, "stance_error_categories"); display(tab)
wrong = t[t.stance_gold != t.pred]
pd.crosstab(wrong.stance_gold, wrong.pred)'''),
         md("## 5. Penerapan ke seluruh `v_stance`"),
         code(r'''v = load_view("v_stance")
if BEST == "mdeberta_xnli":
    lab, conf = nli_label(nli, THR, KIND); sc = nli
else:
    sc = stance_scores(BEST); lab, conf = argmax_label(sc, STANCE)
v = v.merge(pd.DataFrame({"doc_id": sc.doc_id, "stance": lab, "stance_conf": conf}), on="doc_id")
sent = pd.read_parquet(PRIVATE / "labels_sentiment.parquet")
v = v.merge(sent, on="doc_id", how="left")
d = dist_by_case_platform(v, "stance", STANCE); save(d, "stance_dist_case_platform")
d["kelompok"] = group_label(d)
fig, ax = plt.subplots(figsize=(6.4, 3.0))
stacked(ax, d, ["oppose", "neutral", "support"], "Distribusi stance per kasus dan platform (v_stance)", ORDER)
savefig(fig, "stance_fig2_distribution")
d.pivot_table(index=["platform", "kasus", "n"], columns="kelas", values="pct")'''),
         code(r'''gm = gold_vs_model(v, "stance", STANCE, gold, "stance_gold"); save(gm, "stance_gold_vs_model")
gm.pivot_table(index=["platform", "kasus", "kelas"], values=["pct_model", "pct_anotasi", "ci_lo", "ci_hi", "model_di_luar_ci"], aggfunc="first")'''),
         md("### 5a. Uji beda proporsi Oppose: antarkasus (per platform) dan antarplatform (per kasus)"),
         code(r'''rows = []
def k_n(df, c): return int((df.stance == c).sum()), len(df)
for plat in PLATFORMS:
    for c in ["oppose", "support"]:
        a, b = v[(v.platform == plat) & (v.kasus == "sukoharjo")], v[(v.platform == plat) & (v.kasus == "karo")]
        z, p = two_prop_test(*k_n(a, c), *k_n(b, c))
        rows.append({"perbandingan": f"{plat}: sukoharjo vs karo", "kelas": c, "pct_a": 100 * k_n(a, c)[0] / len(a),
                     "n_a": len(a), "pct_b": 100 * k_n(b, c)[0] / len(b), "n_b": len(b), "z": z, "p": p})
for kasus in CASES:
    for c in ["oppose", "support"]:
        a, b = v[(v.kasus == kasus) & (v.platform == "x")], v[(v.kasus == kasus) & (v.platform == "youtube")]
        z, p = two_prop_test(*k_n(a, c), *k_n(b, c))
        rows.append({"perbandingan": f"{kasus}: x vs youtube", "kelas": c, "pct_a": 100 * k_n(a, c)[0] / len(a),
                     "n_a": len(a), "pct_b": 100 * k_n(b, c)[0] / len(b), "n_b": len(b), "z": z, "p": p})
tests = pd.DataFrame(rows)
from statsmodels.stats.multitest import multipletests
tests["p_holm"] = multipletests(tests.p, method="holm")[1]
tests = tests.round({"pct_a": 1, "pct_b": 1, "z": 2, "p": 4, "p_holm": 4}); save(tests, "stance_prop_tests"); tests'''),
         md("### 5b. Ketahanan YouTube"),
         code(r'''rob = youtube_robustness(v, "stance", STANCE); save(rob, "stance_youtube_robustness")
rob.pivot_table(index=["kasus", "kelas"], columns="versi", values="pct")'''),
         md("### 5c. Waktu (Karo)"),
         code(r'''seg, per = karo_time(v, "stance", STANCE)
save(seg, "stance_karo_segmen"); save(per, "stance_karo_before_after")
fig, axes = plt.subplots(1, 2, figsize=(8, 3), sharey=True)
for ax, plat in zip(axes, PLATFORMS):
    for c in ["oppose", "support"]:
        s = seg[(seg.platform == plat) & (seg.kelas == c)].set_index("segmen").reindex(SEGS)
        ax.plot(SEGS, s.pct, marker="o", color=CLS_COLOR[c], label=LABEL[c])
        ax.fill_between(SEGS, s.ci_lo, s.ci_hi, color=CLS_COLOR[c], alpha=0.12)
    ns = seg[(seg.platform == plat) & (seg.kelas == "oppose")].set_index("segmen").reindex(SEGS).n
    ax.set_xticks(range(5), [f"{s_}\nn={int(n_)}" + ("*" if n_ < THIN else "") for s_, n_ in ns.items()])
    ax.set_title(f"{LABEL[plat]} Karo: stance per segmen"); ax.axvline(2.9, color=INK, ls="--", lw=0.8)
axes[0].set_ylabel("% dokumen (CI Wilson 95%)"); axes[0].legend()
savefig(fig, "stance_fig3_karo_trend")
per.pivot_table(index=["platform", "periode", "n"], columns="kelas", values="pct")'''),
         md("## 6. Sentimen × stance: apakah kritik terhadap insiden sama dengan menolak program?"),
         code(r'''ct = crosstab_sent_stance(v); save(ct, "sent_x_stance_crosstab")
neg = ct[ct.sentimen == "negative"].pivot_table(index=["kasus", "platform", "n_sentimen"], columns="stance", values="pct_dalam_sentimen")
neg["neutral_atau_support"] = neg.neutral + neg.support
neg'''),
         code(r'''fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.2))
for ax, kasus in zip(axes, CASES):
    g = v[v.kasus == kasus]
    tab = pd.crosstab(g.sentiment, g.stance, normalize="index").reindex(index=SENT, columns=STANCE).fillna(0) * 100
    n = g.sentiment.value_counts().reindex(SENT).fillna(0).astype(int)
    ax.imshow(tab.values, cmap="Blues", vmin=0, vmax=100); ax.grid(False)
    ax.set_xticks(range(3), [LABEL[c] for c in STANCE]); ax.set_yticks(range(3), [f"{LABEL[s]}\n(n={n[s]:,})".replace(",", ".") for s in SENT])
    for i in range(3):
        for j in range(3):
            ax.text(j, i, f"{tab.values[i, j]:.0f}%", ha="center", va="center", fontsize=8,
                    color="white" if tab.values[i, j] > 55 else INK)
    ax.set_title(LABEL[kasus]); ax.set_xlabel("Stance"); ax.set_ylabel("Sentimen")
fig.suptitle("% stance di dalam tiap kelas sentimen (baris = 100%)", x=0.02, ha="left", fontweight="bold")
fig.subplots_adjust(wspace=0.45)
savefig(fig, "stance_fig4_sent_x_stance")'''),
         md("## 7. Triangulasi dengan topik (Person 2)"),
         code(r'''tri = topic_triangulation(v, "stance", STANCE)
print("irisan v_stance ∩ topic_assignments (topik ≥ 0):", tri.attrs["n_irisan"], "| baris CSV diperbaiki:", tri.attrs["n_rows_repaired"])
save(tri, "stance_by_topic")
w = tri.pivot_table(index=["topic", "label_topik", "n"], columns="kelas", values="pct").reset_index()
w[w.topic.isin([4, 5, 6, 7, 10, 11, 17, 18, 20, 22, 23])]'''),
         code(r'''tri_s = topic_triangulation(v, "sentiment", SENT); save(tri_s, "sent_by_topic")
tri_s.pivot_table(index=["topic", "label_topik", "n"], columns="kelas", values="pct").reset_index().query("topic in [4,5,6,10]")'''),
         md("## 8. Sensitivitas: kampanye terkoordinasi dan bot AI (X Karo)"),
         code(r'''sens = sensitivity_inauthentic(v, "stance", STANCE); save(sens, "stance_sensitivity_inauthentic")
sens.pivot_table(index=["versi", "n", "n_dibuang"], columns="kelas", values="pct")'''),
         md("## 9. Ekspor label per dokumen (private, untuk Person 4)"),
         code(r'''out = v[["doc_id", "platform", "kasus", "segmen", "after_health_report", "sentiment", "sentiment_conf",
           "sentiment_model", "stance", "stance_conf"]].copy()
out["stance_model"] = sc.model.iloc[0] + (f" (zero-shot, skor={KIND}, ambang={THR})" if BEST == "mdeberta_xnli" else "")
out["seed"] = SEED
out.to_csv(PRIVATE / "sentiment_stance.csv", index=False, encoding="utf-8")
print(len(out), "dokumen ->", PRIVATE / "sentiment_stance.csv")
# format yang diminta Person 4: tepat 5 kolom, semua dokumen v_stance, langsung dari pandas (jangan buka-simpan di Excel)
p4 = out[["doc_id", "sentiment", "sentiment_conf", "stance", "stance_conf"]].round({"sentiment_conf": 4, "stance_conf": 4})
assert p4.stance.isin(STANCE).all() and p4.doc_id.is_unique and len(p4) == len(load_view("v_stance"))
p4.to_csv(PRIVATE / "sentiment_stance_for_person4.csv", index=False, encoding="utf-8")
print(len(p4), "dokumen ->", PRIVATE / "sentiment_stance_for_person4.csv")'''),
         ]
    return c


def write(cells, name):
    nb = nbf.v4.new_notebook()
    nb.cells = cells
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    nbf.write(nb, NB / name)
    print("ditulis", NB / name)


if __name__ == "__main__":
    write(sentiment_nb(), "04_sentiment_analysis.ipynb")
    write(stance_nb(), "05_stance_detection.ipynb")
