import os
"""Hybrid retrieval: BM25 (word) + char-ngram TF-IDF, fused by RRF, page-type priors, coverage gate."""
import math
import numpy as np
from scipy import sparse
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from . import config, lang

class Index:
    def __init__(self, chunks):
        self.chunks = chunks
        ctx = [c["ctx"] for c in chunks]
        self.cv = CountVectorizer(analyzer=lang.analyze)
        tf = self.cv.fit_transform(ctx).tocsc().astype(np.float32)
        self.vocab = self.cv.vocabulary_
        N = tf.shape[0]
        df = np.diff(tf.indptr)
        self.idf = np.log(1 + (N - df + 0.5) / (df + 0.5)).astype(np.float32)
        self.dl = np.asarray(tf.sum(axis=1)).ravel()
        self.avgdl = float(self.dl.mean()) if N else 1.0
        self.tf = tf
        self.cng = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=1, lowercase=True)
        self.cmat = self.cng.fit_transform(ctx)
        self.prior = np.array([config.PAGE_PRIOR.get(c["ptype"], 1.0) for c in chunks], dtype=np.float32)
        self.chunk_terms = [None] * N

    # ---- scoring
    def bm25(self, terms, k1=1.5, b=0.75):
        s = np.zeros(self.tf.shape[0], dtype=np.float32)
        for t in set(terms):
            j = self.vocab.get(t)
            if j is None:
                continue
            a, z = self.tf.indptr[j], self.tf.indptr[j + 1]
            rows, f = self.tf.indices[a:z], self.tf.data[a:z]
            denom = f + k1 * (1 - b + b * self.dl[rows] / self.avgdl)
            s[rows] += self.idf[j] * f * (k1 + 1) / denom
        return s

    def char_sim(self, text):
        q = self.cng.transform([text])
        return np.asarray((self.cmat @ q.T).todense()).ravel()

    def terms_of(self, i):
        if self.chunk_terms[i] is None:
            self.chunk_terms[i] = set(lang.analyze(self.chunks[i]["ctx"]))
        return self.chunk_terms[i]

    def _inverted(self, field):
        """term -> array of chunk ids whose title/heading contains it (distinct per chunk), built once."""
        inv = {}
        cache = {}
        for i, c in enumerate(self.chunks):
            key = c[field]
            if key not in cache: cache[key] = set(lang.analyze(key))
            for t in cache[key]: inv.setdefault(t, []).append(i)
        return {t: np.array(v, dtype=np.int64) for t, v in inv.items()}

    def search(self, qtext, k=None, cap=None):
        k = k or config.TOP_K; cap = cap or config.MAX_CHUNKS_PER_URL
        if os.environ.get("AUREKA_NO_CACHE") == "1":   # for honest cold-path load tests
            return self._search(qtext, k, cap)
        ck = (qtext, k, cap)
        cache = self.__dict__.setdefault("_qcache", {})
        if ck in cache:
            r, t = cache[ck]; return list(r), list(t)
        r, t = self._search(qtext, k, cap)
        if len(cache) > 2000: cache.clear()
        cache[ck] = (list(r), list(t))
        return r, t

    def _search(self, qtext, k, cap):
        terms = lang.analyze(qtext)
        b = self.bm25(terms)
        c = self.char_sim(qtext) if qtext.strip() else np.zeros(len(self.chunks))
        score = np.zeros(len(self.chunks), dtype=np.float64)
        for arr in (b, c):
            top = np.argsort(-arr)[: config.CAND_K]
            for r, i in enumerate(top):
                if arr[i] > 0:
                    score[i] += 1.0 / (config.RRF_K + r + 1)
        score *= self.prior
        qs = set(terms)
        if qs:
            if not hasattr(self, "title_inv"):
                self.title_inv = self._inverted("title"); self.head_inv = self._inverted("heading")
            n = len(self.chunks)
            for inv, w in ((self.title_inv, 1.0), (self.head_inv, 0.6)):
                cnt = np.zeros(n)
                for t in qs:
                    ids = inv.get(t)
                    if ids is not None: cnt[ids] += 1
                score *= 1 + w * cnt / len(qs)
        order = np.argsort(-score)
        res, per_url, over = [], {}, []
        for i in order:
            if score[i] <= 0 or (len(res) >= k and len(over) >= 3):
                break
            u = self.chunks[i]["url"]
            if per_url.get(u, 0) >= cap:
                if len(over) < 3: over.append((int(i), float(score[i])))
                continue
            if len(res) < k:
                per_url[u] = per_url.get(u, 0) + 1
                res.append((int(i), float(score[i])))
        # keep the diverse top-3 unchanged, then add the best extra chunks from the same pages (more recall for the answer step)
        res = res[:3] + over[:2] + res[3:]
        return res, terms

    def coverage(self, terms, hits):
        """idf-weighted share of query terms found in the best hits. Unknown terms count as missing."""
        if not terms:
            return 0.0
        mx = float(self.idf.max()) if len(self.idf) else 1.0
        if not hits:
            return 0.0
        sets = [self.terms_of(i) for i, _ in hits[:3]]
        seen = set().union(*sets)
        tot = got = unk = best = 0.0
        for t in set(terms):
            j = self.vocab.get(t)
            w = float(self.idf[j]) if j is not None else mx * 1.2
            tot += w
            if j is None and t.isalpha() and t.isascii() and len(t) >= 5:
                unk += w
            if t in seen:
                got += w
                if t in sets[0]:
                    best += w
        cov = (0.3 * got + 0.7 * best) / tot if tot else 0.0
        return cov * 0.5 if tot and unk / tot > 0.15 else cov   # out-of-vocabulary content word -> be conservative
