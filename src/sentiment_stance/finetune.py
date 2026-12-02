"""Fine-tune IndoBERTweet untuk stance (dan sentimen) pada label anotasi dengan validasi silang (TK-3, Person 3).

    python src/sentiment_stance/finetune.py stance      # atau: sentiment

- 5-fold stratified CV atas 500 dokumen anotasi -> prediksi out-of-fold (OOF) untuk evaluasi; tidak ada dokumen
  yang diprediksi oleh model yang melihat labelnya.
- Model akhir dilatih pada seluruh 500 dokumen lalu dipakai untuk seluruh view (v_stance / v_sentiment).
- Kelas tidak seimbang -> class-weighted cross-entropy.
Keluaran (private): oof_<tugas>_indobertweet.csv, scores_<tugas>_indobertweet.parquet
"""
from __future__ import annotations

import sys
import time

import numpy as np
import pandas as pd
import torch
from sklearn.model_selection import StratifiedKFold
from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup

from common import PRIVATE, SEED, SENT, STANCE, hf_revision, load_view, stance_input

NAME = "indolem/indobertweet-base-uncased"
EPOCHS, LR, BS, MAX_LEN = 5, 3e-5, 8, 128
# Latih di CPU: pelatihan di MPS dengan panjang input berubah-ubah menimbun memori GPU (RAM 8 GB -> swap).
# Inferensi ke seluruh korpus memakai MPS bila ada.
DEVICE = "cpu"
INFER_DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"
torch.set_num_threads(8)


def set_seed(s):
    np.random.seed(s)
    torch.manual_seed(s)


def train(texts, y, n_cls):
    tok = AutoTokenizer.from_pretrained(NAME)
    model = AutoModelForSequenceClassification.from_pretrained(NAME, num_labels=n_cls).to(DEVICE)
    counts = np.bincount(y, minlength=n_cls)
    w = torch.tensor(len(y) / (n_cls * np.maximum(counts, 1)), dtype=torch.float32, device=DEVICE)
    loss_fn = torch.nn.CrossEntropyLoss(weight=w)
    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=0.01)
    steps = EPOCHS * int(np.ceil(len(y) / BS))
    sch = get_linear_schedule_with_warmup(opt, int(0.1 * steps), steps)
    rng = np.random.default_rng(SEED)
    model.train()
    for _ in range(EPOCHS):
        order = rng.permutation(len(y))
        for i in range(0, len(order), BS):
            idx = order[i:i + BS]
            enc = tok([texts[j] for j in idx], truncation=True, max_length=MAX_LEN, padding=True, return_tensors="pt")
            logits = model(**{k: t.to(DEVICE) for k, t in enc.items()}).logits
            loss = loss_fn(logits, torch.tensor(y[idx], device=DEVICE))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sch.step()
            opt.zero_grad()
    model.eval()
    return tok, model


@torch.no_grad()
def predict(tok, model, texts, bs=32, device=DEVICE):
    model.to(device)
    out = np.zeros((len(texts), model.config.num_labels), dtype=np.float32)
    order = np.argsort([len(t) for t in texts])
    for i in range(0, len(order), bs):
        idx = order[i:i + bs]
        enc = tok([texts[j] for j in idx], truncation=True, max_length=MAX_LEN, padding=True, return_tensors="pt")
        out[idx] = model(**{k: t.to(device) for k, t in enc.items()}).logits.float().softmax(-1).cpu().numpy()
    return out


def main(task):
    set_seed(SEED)
    classes = STANCE if task == "stance" else SENT
    s = pd.read_csv(PRIVATE / "annotation_sample.csv", dtype={"doc_id": str})
    g = pd.read_csv(PRIVATE / "annotation_labels.csv", dtype={"doc_id": str})
    s = s.merge(g, on="doc_id")
    texts = (s.stance_text if task == "stance" else s.text_clean).fillna("").tolist()
    y = s[f"{task}_gold"].map({c: i for i, c in enumerate(classes)}).values

    # 1) CV out-of-fold
    oof = np.zeros((len(y), len(classes)), dtype=np.float32)
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    for k, (tr, te) in enumerate(skf.split(texts, y)):
        cache = PRIVATE / f"_oof_{task}_fold{k}.npy"   # bisa dilanjutkan bila proses terhenti
        if cache.exists():
            oof[te] = np.load(cache)
            continue
        t0 = time.time()
        tok, model = train([texts[i] for i in tr], y[tr], len(classes))
        oof[te] = predict(tok, model, [texts[i] for i in te])
        np.save(cache, oof[te])
        print(f"fold {k}: {time.time() - t0:.0f} dtk", flush=True)
        del model
    o = pd.DataFrame(oof, columns=[f"p_{c}" for c in classes])
    o.insert(0, "doc_id", s.doc_id.values)
    o.to_csv(PRIVATE / f"oof_{task}_indobertweet.csv", index=False)

    # 2) model akhir pada semua label -> seluruh view
    tok, model = train(texts, y, len(classes))
    v = load_view("v_stance" if task == "stance" else "v_sentiment")
    vt = (stance_input(v) if task == "stance" else v.text_clean).fillna("").tolist()
    p = predict(tok, model, vt, bs=64, device=INFER_DEVICE)
    df = pd.DataFrame(p, columns=[f"p_{c}" for c in classes])
    df.insert(0, "doc_id", v.doc_id.values)
    df["model"] = f"{NAME} (fine-tuned, {EPOCHS} epoch, lr {LR}, 500 label)"
    df["revision"] = hf_revision(NAME)
    df["seed"] = SEED
    df.to_parquet(PRIVATE / f"scores_{task}_indobertweet.parquet", index=False)
    print("selesai", task, len(df), flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "stance")
