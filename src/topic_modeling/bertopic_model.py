"""BERTopic: cache embedding, bangun model dari config, latih di sampel, tugaskan ke seluruh korpus."""
from pathlib import Path

import numpy as np


def embed_corpus(texts: list[str], doc_ids: list[str], model_name: str, cache_path: str | Path,
                 batch_size: int = 64, encoder=None) -> np.ndarray:
    """Embedding dengan cache .npz; cache dipakai hanya bila doc_ids (termasuk urutan), nama model, dan isi teks
    sama persis (hash) -- data TK-2 baru, aturan masking baru, atau model lain selalu menghitung ulang."""
    import hashlib
    cache_path = Path(cache_path)
    ids = np.asarray(doc_ids, dtype=str)
    key = hashlib.sha256(("".join(map(str, texts)) + "" + model_name).encode("utf-8")).hexdigest()
    if cache_path.exists():
        z = np.load(cache_path, allow_pickle=False)
        if ("key" in z and str(z["key"]) == key and z["doc_ids"].shape == ids.shape
                and (z["doc_ids"] == ids).all()):
            return z["embeddings"]
    if encoder is None:
        from sentence_transformers import SentenceTransformer
        encoder = SentenceTransformer(model_name, device="cpu")
    emb = np.asarray(encoder.encode(list(texts), batch_size=batch_size, show_progress_bar=True), dtype="float32")
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(cache_path, embeddings=emb, doc_ids=ids, key=np.asarray(key))
    return emb


def build_bertopic(cfg: dict, n_neighbors: int | None = None, min_cluster_size: int | None = None):
    from bertopic import BERTopic
    from hdbscan import HDBSCAN
    from sklearn.feature_extraction.text import CountVectorizer
    from umap import UMAP

    u, h, v = cfg["umap"], cfg["hdbscan"], cfg["vectorizer"]
    umap_model = UMAP(n_neighbors=n_neighbors or u["n_neighbors"], n_components=u["n_components"],
                      min_dist=u["min_dist"], metric=u["metric"], random_state=cfg["seed"])
    hdbscan_model = HDBSCAN(min_cluster_size=min_cluster_size or h["min_cluster_size"],
                            min_samples=h.get("min_samples"), metric=h["metric"],
                            cluster_selection_method=h["cluster_selection_method"],
                            prediction_data=h["prediction_data"])
    vectorizer = CountVectorizer(ngram_range=tuple(v["ngram_range"]), min_df=v["min_df"],
                                 stop_words=list(cfg["extra_stopwords"]))
    return BERTopic(umap_model=umap_model, hdbscan_model=hdbscan_model, vectorizer_model=vectorizer,
                    calculate_probabilities=False, verbose=False)


def fit_and_assign(model, docs: list[str], embeddings: np.ndarray, fit_mask: np.ndarray) -> np.ndarray:
    """Latih pada dokumen fit_mask, lalu transform seluruh korpus (docs = text_topic)."""
    docs = np.asarray(docs, dtype=object)
    fit_mask = np.asarray(fit_mask, dtype=bool)
    model.fit(list(docs[fit_mask]), embeddings[fit_mask])
    topics, _ = model.transform(list(docs), embeddings)
    return np.asarray(topics, dtype=int)


def reduce_outliers(model, docs: list[str], topics: np.ndarray, embeddings: np.ndarray,
                    threshold: float) -> np.ndarray:
    new = model.reduce_outliers(list(docs), list(topics), strategy="embeddings", embeddings=embeddings,
                                threshold=threshold)
    return np.asarray(new, dtype=int)


def topic_words(model, topn: int) -> dict[int, list[str]]:
    return {t: [w for w, _ in model.get_topic(t)[:topn]] for t in model.get_topics() if t != -1}
