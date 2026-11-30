"""Fungsi analisis hasil manual framing coding (RQ2 + bagian framing RQ3).

Dipakai oleh notebooks/06_framing_analysis.ipynb. Semua proporsi dihitung DI DALAM kelompok
(kasus x platform x periode), sesuai aturan TK-3 §3.2: bandingkan proporsi, bukan jumlah absolut.
"""
import csv
import io
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy.stats import chi2_contingency, fisher_exact
from sklearn.metrics import cohen_kappa_score

from make_sample import CODES

# dimensi -> (kolom utama, kolom tambahan multi-kode atau None)
DIMS = {
    "resp": ("resp_utama", "resp_lain"),
    "sebab": ("sebab", None),
    "tuntutan": ("tuntutan_utama", "tuntutan_lain"),
    "frame": ("frame", None),
}
LABEL = {"resp": "Atribusi tanggung jawab", "sebab": "Penyebab yang diyakini",
         "tuntutan": "Tuntutan publik", "frame": "Level kegagalan (crisis framing)"}
GROUP_ORDER = ["sukoharjo_x", "sukoharjo_youtube", "karo_x_sebelum", "karo_x_sesudah",
               "karo_youtube_sebelum", "karo_youtube_sesudah"]
TEXT_COLS = ["alasan", "catatan", "resp_lain", "tuntutan_lain"]


# ---------------------------------------------------------------- muat & validasi
def load_sheet(path, sheet):
    df = pd.read_excel(path, sheet_name=sheet, dtype=str).fillna("")
    if "no" not in df.columns:   # header kolom pertama pernah tertimpa tak sengaja saat coding
        df = df.rename(columns={df.columns[0]: "no"})
    for col in ["relevan", "jenis", *[c for pair in DIMS.values() for c in pair if c]]:
        df[col] = df[col].str.upper().str.replace(" ", "", regex=False)
    return df


def validate(df):
    """Kembalikan tabel masalah: sel kosong, kode tidak dikenal, aturan relevan=TIDAK dilanggar."""
    issues = []
    need = ["relevan", "jenis", "resp_utama", "sebab", "tuntutan_utama", "frame"]
    for _, r in df.iterrows():
        for col in need:
            if r[col] == "":
                issues.append((r.no, r.doc_id, col, "kosong"))
            elif col in CODES and r[col] not in CODES[col]:
                issues.append((r.no, r.doc_id, col, f"kode tidak dikenal: {r[col]}"))
        for col, base in [("resp_lain", "resp_utama"), ("tuntutan_lain", "tuntutan_utama")]:
            for code in filter(None, r[col].split("|")):
                if code not in CODES[base]:
                    issues.append((r.no, r.doc_id, col, f"kode tidak dikenal: {code}"))
                elif code == r[base]:
                    issues.append((r.no, r.doc_id, col, f"{code} sudah jadi kode utama"))
        if r.relevan == "TIDAK" and any(r[c] not in ("", "NONE") for c in need[2:]):
            issues.append((r.no, r.doc_id, "relevan", "TIDAK tetapi ada kode selain NONE"))
        has_code = any(r[c] not in ("", "NONE") for c in need[2:])
        if r.relevan == "YA" and has_code and not r.alasan.strip():
            issues.append((r.no, r.doc_id, "alasan", "kosong padahal ada kode"))
    return pd.DataFrame(issues, columns=["no", "doc_id", "kolom", "masalah"])


def analysis_set(df, public_only=True):
    """Dokumen yang dianalisis: relevan=YA; bila public_only, tanpa jenis BERITA."""
    out = df[df.relevan == "YA"]
    return out[out.jenis != "BERITA"] if public_only else out


# ---------------------------------------------------------------- reliabilitas
def intra_coder_kappa(main, recode):
    m = main.merge(recode, on="doc_id", suffixes=("_1", "_2"))
    rows = []
    for col in ["relevan", "jenis", "resp_utama", "sebab", "tuntutan_utama", "frame"]:
        a, b = m[f"{col}_1"], m[f"{col}_2"]
        ok = (a != "") & (b != "")
        k = cohen_kappa_score(a[ok], b[ok]) if a[ok].nunique() > 1 or b[ok].nunique() > 1 else np.nan
        rows.append({"dimensi": col, "n": int(ok.sum()), "agreement_%": round(100 * (a[ok] == b[ok]).mean(), 1),
                     "cohen_kappa": round(k, 3), "interpretasi": _kappa_label(k)})
    return pd.DataFrame(rows), m


def _kappa_label(k):   # Landis & Koch (1977)
    if pd.isna(k):
        return "-"
    for lim, lab in [(0, "poor"), (.2, "slight"), (.4, "fair"), (.6, "moderate"), (.8, "substantial")]:
        if k <= lim:
            return lab
    return "almost perfect"


# ---------------------------------------------------------------- proporsi
def long_codes(df, dim, mode="utama"):
    """Satu baris per (dokumen, kode). mode='utama' = kode utama saja; 'semua' = utama + lain."""
    main_col, extra = DIMS[dim]
    rows = df[["doc_id", "strata", "kasus", "platform", "periode", main_col]].rename(columns={main_col: "kode"})
    if mode == "semua" and extra:
        ex = df[["doc_id", "strata", "kasus", "platform", "periode", extra]].copy()
        ex["kode"] = ex[extra].str.split("|")
        ex = ex.explode("kode").drop(columns=extra)
        rows = pd.concat([rows, ex[ex.kode.fillna("") != ""]]).drop_duplicates(["doc_id", "kode"])
    return rows


def wilson(k, n, z=1.96):
    if n == 0:
        return np.nan, np.nan
    p = k / n
    d = 1 + z ** 2 / n
    c = (p + z ** 2 / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / d
    return min(max(c - h, 0.0), p), max(min(c + h, 1.0), p)   # jepit: hindari galat floating-point di p=0/1


def proportions(df, dim, by="strata", mode="utama", drop_none=False):
    """Proporsi dokumen per kode di dalam tiap kelompok `by`, dengan CI Wilson 95%.

    Penyebut = jumlah dokumen di kelompok (mode 'semua': total bisa > 100% karena multi-kode).
    drop_none=True: penyebut hanya dokumen yang punya kode selain NONE.
    """
    by = [by] if isinstance(by, str) else list(by)
    base = df if not drop_none else df[df[DIMS[dim][0]] != "NONE"]
    n = base.groupby(by).doc_id.nunique().rename("n")
    lc = long_codes(base, dim, mode)
    if drop_none:
        lc = lc[lc.kode != "NONE"]
    k = lc.groupby(by + ["kode"]).doc_id.nunique().rename("k").reset_index()
    full = (n.reset_index().merge(pd.DataFrame({"kode": CODES[DIMS[dim][0]]}), how="cross")
            .merge(k, how="left", on=by + ["kode"]).fillna({"k": 0}))
    if drop_none:
        full = full[full.kode != "NONE"]
    full["k"] = full.k.astype(int)
    full["prop"] = full.k / full.n
    ci = full.apply(lambda r: wilson(r.k, r.n), axis=1, result_type="expand")
    full["ci_lo"], full["ci_hi"] = ci[0], ci[1]
    return full


def wide(prop, by="strata"):
    t = prop.pivot_table(index="kode", columns=by, values="prop").mul(100).round(1)
    cols = [c for c in GROUP_ORDER if c in t.columns] if by == "strata" else t.columns
    return t[cols]


# ---------------------------------------------------------------- uji perbandingan
def compare_two(df, dim, col, a, b, mode="utama", within=None):
    """Bandingkan proporsi tiap kode antara df[col]==a vs df[col]==b (Fisher exact per kode, koreksi Holm).

    Dipakai untuk sebelum vs sesudah (col='periode') dan X vs YouTube (col='platform').
    `within`: dict filter tambahan, mis. {'kasus': 'karo', 'platform': 'x'}.
    """
    d = df.copy()
    for c, v in (within or {}).items():
        d = d[d[c] == v]
    d = d[d[col].isin([a, b])]
    n = d.groupby(col).doc_id.nunique()
    lc = long_codes(d, dim, mode)
    rows = []
    for code in CODES[DIMS[dim][0]]:
        ka = lc[(lc[col] == a) & (lc.kode == code)].doc_id.nunique()
        kb = lc[(lc[col] == b) & (lc.kode == code)].doc_id.nunique()
        na, nb = n.get(a, 0), n.get(b, 0)
        if na == 0 or nb == 0:
            continue
        _, p = fisher_exact([[ka, na - ka], [kb, nb - kb]])
        rows.append({"grup_a": a, "grup_b": b, "kode": code, "pct_a": 100 * ka / na, "pct_b": 100 * kb / nb,
                     "selisih_pp": 100 * (kb / nb - ka / na), "n_a": na, "n_b": nb, "p_fisher": p})
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    out["p_holm"] = _holm(out.p_fisher.values)
    chi = pd.crosstab(d[col], d[DIMS[dim][0]])
    _, p_chi, dof, exp = chi2_contingency(chi) if chi.shape[0] > 1 and chi.shape[1] > 1 else (np.nan,) * 4
    out.attrs["chi2_p"], out.attrs["chi2_expected_lt5_%"] = p_chi, (
        float((np.asarray(exp) < 5).mean() * 100) if exp is not np.nan else np.nan)
    return out.round({"pct_a": 1, "pct_b": 1, "selisih_pp": 1, "p_fisher": 4, "p_holm": 4})


def _holm(p):
    order = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    run = 0.0
    for i, idx in enumerate(order):
        run = max(run, (m - i) * p[idx])
        adj[idx] = min(run, 1.0)
    return adj


def shift_consistency(df, dim, mode="utama"):
    """RQ3: apakah arah pergeseran sebelum->sesudah (Karo) sama di X dan YouTube?"""
    res = {}
    for plat in ["x", "youtube"]:
        c = compare_two(df, dim, "periode", "sebelum", "sesudah", mode, within={"kasus": "karo", "platform": plat})
        res[plat] = c.set_index("kode")["selisih_pp"]
    t = pd.DataFrame({"delta_pp_X": res["x"], "delta_pp_YouTube": res["youtube"]})
    big_x, big_y = t.delta_pp_X.abs() >= 5, t.delta_pp_YouTube.abs() >= 5
    same = np.sign(t.delta_pp_X) == np.sign(t.delta_pp_YouTube)
    t["pola"] = np.select(
        [big_x & big_y & same, big_x & big_y & ~same, big_x ^ big_y],
        ["konsisten (arah sama)", "berlawanan", "berubah di satu platform saja"], "stabil di keduanya (<5pp)")
    return t


# ---------------------------------------------------------------- bobot (angka gabungan)
def strata_weights(v_rq2, sample):
    """Bobot = populasi strata / sampel strata. Pakai hanya bila menggabungkan lintas strata."""
    pop = v_rq2.groupby("strata").size()
    smp = sample.groupby("strata").size()
    return (pop / smp).rename("bobot")


# ---------------------------------------------------------------- visualisasi
PAL = {"x": "#1f77b4", "youtube": "#d62728", "sebelum": "#7f7f7f", "sesudah": "#ff7f0e"}


def plot_distribution(prop, dim, title=None, ax=None, hue="strata"):
    """Bar horizontal: proporsi per kode, satu warna per kelompok (dengan CI)."""
    ax = ax or plt.subplots(figsize=(9, 0.45 * prop.kode.nunique() * max(1, prop[hue].nunique() / 2) + 1.5))[1]
    order = prop.groupby("kode", observed=True).prop.mean().sort_values(ascending=False).index
    hues = [h for h in GROUP_ORDER if h in prop[hue].unique()] if hue == "strata" else sorted(prop[hue].unique())
    h = 0.8 / len(hues)
    for i, g in enumerate(hues):
        d = prop[prop[hue] == g].set_index("kode").reindex(order)
        y = np.arange(len(order)) + i * h - 0.4 + h / 2
        ax.barh(y, d.prop * 100, height=h, label=g, color=PAL.get(g),
                xerr=[(d.prop - d.ci_lo) * 100, (d.ci_hi - d.prop) * 100], error_kw={"lw": .8, "alpha": .6})
    ax.set_yticks(np.arange(len(order)), order)
    ax.invert_yaxis()
    ax.set_xlabel("% dokumen dalam kelompok (CI 95%)")
    ax.set_title(title or LABEL[dim])
    ax.legend(fontsize=8, loc="lower right")
    return ax


def plot_before_after(df, dim, mode="utama", drop_none=True, fname=None):
    """Karo: sebelum vs sesudah 8 Sep, terpisah untuk X dan YouTube (dumbbell)."""
    d = df[df.kasus == "karo"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True)
    p = proportions(d, dim, by=["platform", "periode"], mode=mode, drop_none=drop_none)
    order = p.groupby("kode").prop.mean().sort_values(ascending=False).index
    for ax, plat in zip(axes, ["x", "youtube"]):
        q = p[p.platform == plat].pivot(index="kode", columns="periode", values="prop").reindex(order) * 100
        y = np.arange(len(order))
        ax.hlines(y, q.sebelum, q.sesudah, color="#bbb", lw=2)
        ax.scatter(q.sebelum, y, color=PAL["sebelum"], label="sebelum 8 Sep", zorder=3)
        ax.scatter(q.sesudah, y, color=PAL["sesudah"], label="sesudah 8 Sep", zorder=3)
        ax.set_yticks(y, order)
        ax.set_title(f"Karo — {'X' if plat == 'x' else 'YouTube'}")
        ax.set_xlabel("% dokumen")
        ax.set_xlim(left=0)
    axes[0].invert_yaxis()
    axes[1].legend(fontsize=8)
    fig.suptitle(f"{LABEL[dim]}: sebelum vs sesudah laporan kesehatan" + (" (tanpa NONE)" if drop_none else ""))
    fig.tight_layout()
    _save(fig, fname)
    return fig


def plot_cross_platform(df, dim, mode="utama", drop_none=True, fname=None):
    """X vs YouTube per kasus (Karo digabung sebelum+sesudah tanpa bobot = 120 vs 120 dokumen)."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True)
    p = proportions(df, dim, by=["kasus", "platform"], mode=mode, drop_none=drop_none)
    for ax, kasus in zip(axes, ["sukoharjo", "karo"]):
        plot_distribution(p[p.kasus == kasus], dim, title=kasus.capitalize(), ax=ax, hue="platform")
    fig.suptitle(f"{LABEL[dim]}: X vs YouTube" + (" (tanpa NONE)" if drop_none else ""))
    fig.tight_layout()
    _save(fig, fname)
    return fig


def plot_heatmap(df, dims=("resp", "sebab", "tuntutan", "frame"), drop_none=True, fname=None):
    """Heatmap semua dimensi x 6 kelompok (% dokumen)."""
    fig, axes = plt.subplots(len(dims), 1, figsize=(9, 2.2 * len(dims) + 1))
    for ax, dim in zip(np.atleast_1d(axes), dims):
        t = wide(proportions(df, dim, drop_none=drop_none))
        sns.heatmap(t, annot=True, fmt=".0f", cmap="Blues", vmin=0, vmax=max(60, np.nanmax(t.values)), ax=ax,
                    cbar=False, linewidths=.5)
        ax.set_title(LABEL[dim], fontsize=10, loc="left")
        ax.set_ylabel("")
        ax.set_xlabel("")
        ax.tick_params(axis="x", labelrotation=20, labelsize=8)
    fig.suptitle("Distribusi framing per kelompok (% dokumen" + (", tanpa NONE)" if drop_none else ")"))
    fig.tight_layout()
    _save(fig, fname)
    return fig


def _save(fig, fname):
    if fname:
        Path(fname).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(fname, dpi=200, bbox_inches="tight")


# ---------------------------------------------------------------- triangulasi dengan topik (Person 2)
def load_topics(path):
    """Baca topic_assignments.csv (Person 2). Memperbaiki baris yang seluruh isinya tersimpan di kolom pertama
    (terjadi bila label topik mengandung koma dan file disimpan ulang dengan kutip ganda di seluruh baris)."""
    t = pd.read_csv(path, encoding="utf-8-sig", dtype=str)
    bad = t[t.columns[1]].isna() & t[t.columns[0]].str.contains(",", na=False)
    if bad.any():
        fixed = pd.DataFrame([next(csv.reader(io.StringIO(s))) for s in t.loc[bad, t.columns[0]]], columns=t.columns)
        t = pd.concat([t[~bad], fixed], ignore_index=True)
    t.attrs["n_rows_repaired"] = int(bad.sum())
    t["topic"] = pd.to_numeric(t["topic"]).astype("Int64")
    return t


def _has_code(df, col, code):
    has = df[col] == code
    extra = {"resp_utama": "resp_lain", "tuntutan_utama": "tuntutan_lain"}.get(col)
    if extra:
        has = has | df[extra].str.split("|").apply(lambda xs: code in xs)
    return has


def topic_convergence(A, topic_map):
    """Per pasangan (kode framing, kelompok topik): % dokumen berkode itu di dalam vs di luar topik.
    `A` = himpunan analisis yang sudah digabung dengan kolom `topic` (outlier -1 dibuang)."""
    rows = []
    for code, (col, topics) in topic_map.items():
        in_t = A.topic.isin(topics)
        has = _has_code(A, col, code)
        k_in, n_in, k_out, n_out = int(has[in_t].sum()), int(in_t.sum()), int(has[~in_t].sum()), int((~in_t).sum())
        _, p = fisher_exact([[k_in, n_in - k_in], [k_out, n_out - k_out]])
        rows.append({"kode": code, "topik": ",".join(map(str, topics)), "n_di_topik": n_in,
                     "pct_kode_di_topik": 100 * k_in / n_in if n_in else np.nan, "n_di_luar": n_out,
                     "pct_kode_di_luar": 100 * k_out / n_out if n_out else np.nan, "p_fisher": p})
    out = pd.DataFrame(rows)
    out["p_holm"] = _holm(out.p_fisher.values)
    return out.round({"pct_kode_di_topik": 1, "pct_kode_di_luar": 1, "p_fisher": 4, "p_holm": 4})


def topic_triangulation(topics, coded, topic_map):
    """% dokumen per strata: kelompok topik (seluruh korpus topik) vs kode framing (sampel manual)."""
    rows = []
    for code, (col, tps) in topic_map.items():
        t_share = topics.assign(h=topics.topic.isin(tps)).groupby("strata").h.mean() * 100
        f_share = coded.assign(h=_has_code(coded, col, code)).groupby("strata").h.mean() * 100
        for s in GROUP_ORDER:
            rows.append({"kode": code, "strata": s, "pct_topik_korpus": t_share.get(s, np.nan),
                         "pct_kode_sampel": f_share.get(s, np.nan)})
    return pd.DataFrame(rows).round(1)


# ---------------------------------------------------------------- akun/konten tidak autentik
BOT_AUTHORS = ["a18a76622c79b435"]   # bot AI yang membalas pengguna X ("Gue AI, bukan aparat...")


def coordinated_campaign_mask(v):
    """Kampanye terkoordinasi di X Karo, 17 Agustus 2026 (WIB): puluhan tweet original bertemplat dari banyak akun,
    memuji rencana sanksi BGN terhadap SPPG, masing-masing 0 like. Aturan sengaja sempit dan bisa diulang."""
    t = v.text_clean.fillna("").str.lower()
    return ((v.platform == "x") & (v.kasus == "karo") & (v.date_wib.astype(str) == "2026-08-17")
            & (v.doc_type == "original") & (v.like_count.fillna(0) == 0)
            & t.str.contains(r"\bbgn\b") & t.str.contains(r"\bsanksi\b") & t.str.contains("berastagi"))
