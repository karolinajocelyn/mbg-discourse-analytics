from topic_modeling.lda_model import fit_lda, lda_assign, lda_top_words, tokenize

TOK = [["racun", "anak", "sekolah"], ["racun", "anak"], ["anggaran", "korupsi", "dana"], ["dana", "korupsi"]] * 10


def test_fit_lda_and_assign():
    m, dic = fit_lda(TOK, k=2, passes=5, no_below=1, no_above=1.0, seed=42)
    a = lda_assign(m, dic, TOK + [[]])
    assert a.shape == (41,) and a[-1] == -1 and set(a[:-1]) <= {0, 1}
    assert all(len(w) == 3 for w in lda_top_words(m, 3).values())


def test_tokenize_drops_stopwords():
    assert tokenize(["mbg racun anak"], ["mbg"]) == [["racun", "anak"]]
