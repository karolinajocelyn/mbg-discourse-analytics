"""LDA (gensim) sebagai model pembanding."""
import numpy as np


def tokenize(texts: list[str], stopwords: list[str]) -> list[list[str]]:
    stop = set(stopwords)
    return [[w for w in (t or "").split() if w not in stop] for t in texts]


def fit_lda(tokens: list[list[str]], k: int, passes: int, no_below: int, no_above: float, seed: int):
    from gensim.corpora import Dictionary
    from gensim.models import LdaModel

    dic = Dictionary(tokens)
    dic.filter_extremes(no_below=no_below, no_above=no_above, keep_n=None)
    corpus = [dic.doc2bow(t) for t in tokens]
    model = LdaModel(corpus=corpus, id2word=dic, num_topics=k, passes=passes, random_state=seed,
                     alpha="auto", eta="auto")
    return model, dic


def lda_top_words(model, topn: int) -> dict[int, list[str]]:
    return {t: [w for w, _ in model.show_topic(t, topn=topn)] for t in range(model.num_topics)}


def lda_assign(model, dictionary, tokens: list[list[str]]) -> np.ndarray:
    out = np.full(len(tokens), -1, dtype=int)
    for i, t in enumerate(tokens):
        bow = dictionary.doc2bow(t)
        if bow:
            dist = model.get_document_topics(bow, minimum_probability=0.0)
            out[i] = max(dist, key=lambda x: x[1])[0]
    return out
