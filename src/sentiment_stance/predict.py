"""Inferensi lokal model pretrained untuk sentimen dan stance (TK-3, Person 3). Tidak ada teks yang dikirim ke API luar.

    python src/sentiment_stance/predict.py sentiment      # 3 kandidat sentimen pada v_sentiment
    python src/sentiment_stance/predict.py stance         # zero-shot NLI pada v_stance (dengan konteks balasan)

Keluaran (private, per doc_id): outputs/private/sentiment_stance/scores_<tugas>_<model>.parquet berisi probabilitas
per kelas. Pemilihan model dan ambang dilakukan di notebook 04/05 pada set dev.
"""
from __future__ import annotations

import sys
import time

import numpy as np
import pandas as pd
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from common import PRIVATE, SEED, hf_revision, load_view, stance_input

SENT_MODELS = {
    "w11wo_roberta": "w11wo/indonesian-roberta-base-sentiment-classifier",
    "mdhugol_bert": "mdhugol/indonesia-bert-sentiment-classification",
    "cardiff_xlmr": "cardiffnlp/twitter-xlm-roberta-base-sentiment",
}
# model card mdhugol: LABEL_0 = positive, LABEL_1 = neutral, LABEL_2 = negative
LABEL_OVERRIDE = {"mdhugol_bert": {0: "positive", 1: "neutral", 2: "negative"}}

NLI_MODELS = {
    "mdeberta_xnli": "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7",
}
HYPOTHESES = {
    "oppose": "Penulis ingin program MBG dihentikan.",
    "support": "Penulis ingin program MBG tetap dilanjutkan.",
}

DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"
torch.manual_seed(SEED)


def _batches(texts, bs):
    order = np.argsort([len(t) for t in texts])   # urutkan panjang -> padding minimal
    for i in range(0, len(order), bs):
        yield order[i:i + bs]


def _revision(model):
    return hf_revision(model.name_or_path)


@torch.no_grad()
def run_classifier(key, name, texts, bs=64, max_len=128):
    tok = AutoTokenizer.from_pretrained(name)
    model = AutoModelForSequenceClassification.from_pretrained(name).to(DEVICE).eval()
    id2label = LABEL_OVERRIDE.get(key) or {i: l.lower() for i, l in model.config.id2label.items()}
    probs = np.zeros((len(texts), len(id2label)), dtype=np.float32)
    for idx in _batches(texts, bs):
        enc = tok([texts[i] for i in idx], truncation=True, max_length=max_len, padding=True, return_tensors="pt")
        out = model(**{k: t.to(DEVICE) for k, t in enc.items()}).logits.float().softmax(-1).cpu().numpy()
        probs[idx] = out
    cols = [f"p_{id2label[i]}" for i in range(len(id2label))]
    return pd.DataFrame(probs, columns=cols), _revision(model)


@torch.no_grad()
def run_nli(name, premises, bs=32, max_len=256):
    tok = AutoTokenizer.from_pretrained(name)
    model = AutoModelForSequenceClassification.from_pretrained(name).to(DEVICE).eval()
    l2i = {l.lower(): i for i, l in model.config.id2label.items()}
    ent, con = l2i["entailment"], l2i["contradiction"]
    res = {}
    for cls, hyp in HYPOTHESES.items():
        p_ent = np.zeros(len(premises), dtype=np.float32)
        p_ec = np.zeros(len(premises), dtype=np.float32)
        for idx in _batches(premises, bs):
            enc = tok([premises[i] for i in idx], [hyp] * len(idx), truncation="only_first", max_length=max_len,
                      padding=True, return_tensors="pt")
            logits = model(**{k: t.to(DEVICE) for k, t in enc.items()}).logits.float().cpu()
            p_ent[idx] = logits.softmax(-1)[:, ent].numpy()
            p_ec[idx] = logits[:, [ent, con]].softmax(-1)[:, 0].numpy()   # entail vs contradiction saja
        res[f"ent_{cls}"] = p_ent
        res[f"ec_{cls}"] = p_ec
    return pd.DataFrame(res), _revision(model)


def main(task):
    if task == "sentiment":
        v = load_view("v_sentiment")
        texts = v.text_clean.fillna("").tolist()
        for key, name in SENT_MODELS.items():
            t0 = time.time()
            df, rev = run_classifier(key, name, texts)
            df.insert(0, "doc_id", v.doc_id.values)
            df["model"], df["revision"], df["seed"] = name, rev, SEED
            df.to_parquet(PRIVATE / f"scores_sentiment_{key}.parquet", index=False)
            print(f"{key}: {len(df)} dok, {time.time() - t0:.0f} dtk, rev {rev}", flush=True)
    elif task == "stance":
        v = load_view("v_stance")
        premises = stance_input(v).fillna("").tolist()
        for key, name in NLI_MODELS.items():
            t0 = time.time()
            df, rev = run_nli(name, premises)
            df.insert(0, "doc_id", v.doc_id.values)
            df["model"], df["revision"], df["seed"] = name, rev, SEED
            df.to_parquet(PRIVATE / f"scores_stance_{key}.parquet", index=False)
            print(f"{key}: {len(df)} dok, {time.time() - t0:.0f} dtk, rev {rev}", flush=True)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
