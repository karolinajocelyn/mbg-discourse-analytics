"""Pelabelan sentimen & stance dengan Gemini Flash lewat API (pembanding pendekatan model lokal; TK-3, Person 3).

    export GEMINI_API_KEY=...            # JANGAN di-commit; atau simpan di file ../.gemini_key (di luar repo)
    python src/sentiment_stance/gemini_label.py [model]

Hanya 500 dokumen sampel anotasi yang dikirim ke API (cukup untuk evaluasi pada set dev/test).
Pedoman yang dipakai sebagai prompt = pedoman_anotasi.md (sama dengan annotator), zero-shot, temperature 0.
Keluaran (private, bisa dilanjutkan bila terhenti): gemini_labels.csv
"""
from __future__ import annotations

import json
import os
import sys
import time

import pandas as pd
from google import genai
from google.genai import types

from common import PRIVATE, PUBLIC, REPO

MODEL = sys.argv[1] if len(sys.argv) > 1 else "gemini-3.8-flash"
BATCH = 20
OUT = PRIVATE / "gemini_labels.csv"


def api_key():
    k = os.environ.get("GEMINI_API_KEY")
    if not k:
        f = REPO.parent / ".gemini_key"
        k = f.read_text().strip() if f.exists() else None
    if not k:
        sys.exit("Set GEMINI_API_KEY")
    return k


SCHEMA = {
    "type": "ARRAY",
    "items": {
        "type": "OBJECT",
        "properties": {
            "id": {"type": "INTEGER"},
            "sentiment": {"type": "STRING", "enum": ["positive", "negative", "neutral"]},
            "stance": {"type": "STRING", "enum": ["support", "oppose", "neutral"]},
        },
        "required": ["id", "sentiment", "stance"],
    },
}


def doc_block(i, r):
    parts = [f"[{i}]"]
    if isinstance(r.parent_text_clean, str) and r.parent_text_clean.strip():
        parts.append(f"Membalas: {r.parent_text_clean[:400]}")
    if isinstance(r.quoted_text_clean, str) and r.quoted_text_clean.strip():
        parts.append(f"Mengutip: {r.quoted_text_clean[:400]}")
    parts.append(f"Komentar: {r.text_clean}")
    return "\n".join(parts)


def main():
    client = genai.Client(api_key=api_key())
    guide = (PUBLIC / "pedoman_anotasi.md").read_text()
    system = ("Anda annotator untuk penelitian wacana publik tentang program Makan Bergizi Gratis (MBG) di Indonesia. "
              "Label setiap komentar mengikuti pedoman berikut dengan ketat. Kembalikan satu objek per komentar "
              "dengan id yang sama.\n\n" + guide)
    s = pd.read_csv(PRIVATE / "annotation_sample.csv", dtype={"doc_id": str})
    done = pd.read_csv(OUT, dtype={"doc_id": str}) if OUT.exists() else pd.DataFrame(columns=["doc_id"])
    todo = s[~s.doc_id.isin(done.doc_id)].reset_index(drop=True)
    print(f"{MODEL}: {len(todo)} dokumen tersisa", flush=True)
    t_all = time.time()
    for b in range(0, len(todo), BATCH):
        chunk = todo.iloc[b:b + BATCH]
        prompt = "\n\n".join(doc_block(i, r) for i, r in enumerate(chunk.itertuples()))
        for attempt in range(5):
            try:
                t0 = time.time()
                resp = client.models.generate_content(
                    model=MODEL, contents=prompt,
                    config=types.GenerateContentConfig(system_instruction=system, temperature=0,
                                                       response_mime_type="application/json",
                                                       response_schema=SCHEMA))
                res = {d["id"]: d for d in json.loads(resp.text)}
                assert set(res) == set(range(len(chunk))), "id tidak lengkap"
                break
            except Exception as e:  # rate limit / JSON rusak -> coba lagi
                print("  ulang:", str(e)[:150], flush=True)
                time.sleep(10 * (attempt + 1))
        else:
            sys.exit("gagal berulang; jalankan lagi untuk melanjutkan")
        u = resp.usage_metadata
        rows = pd.DataFrame({"doc_id": chunk.doc_id.values,
                             "sentiment_gemini": [res[i]["sentiment"] for i in range(len(chunk))],
                             "stance_gemini": [res[i]["stance"] for i in range(len(chunk))],
                             "model": MODEL, "sec_batch": round(time.time() - t0, 1),
                             "tok_in_batch": u.prompt_token_count, "tok_out_batch": u.candidates_token_count})
        rows.to_csv(OUT, mode="a", header=not OUT.exists(), index=False)
        print(f"  {b + len(chunk)}/{len(todo)}  {time.time() - t0:.1f} dtk", flush=True)
    print(f"selesai, {time.time() - t_all:.0f} dtk", flush=True)


if __name__ == "__main__":
    main()
