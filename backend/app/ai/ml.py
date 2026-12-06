"""Classifier from scratch: TF-IDF + multinomial Naive Bayes + softmax logistic regression (NumPy only)."""
import csv, math, random, re, time
import numpy as np
from ..config import DATA
CLASSES = ["Career", "Study", "Relocation", "Financial", "Personal"]
STOP = set("""a an the and or but of to in on for with at by from is are am was were be been i me my we our you your it its this that
these those as if so do does did should would could can will shall not no yes have has had about into than then there their they them
he she his her what which who how when where why mein hai hain ka ki ke ko se ne par aur kya nahi hoga karna kar raha rahi chahiye
main mujhe mera meri hum tum aap bhi ya to hi toh""".split())
def tokenize(t): return [w for w in re.findall(r"[a-z']+", t.lower()) if w not in STOP and len(w) > 1]
def softmax(z):
    z = z - z.max(1, keepdims=True); e = np.exp(z); return e / e.sum(1, keepdims=True)
class Tfidf:
    def fit(s, docs):
        df = {}
        for d in docs:
            for w in set(tokenize(d)): df[w] = df.get(w, 0) + 1
        s.vocab = {w: i for i, w in enumerate(sorted(df))}; n = len(docs)
        s.idf = np.array([math.log((1 + n) / (1 + df[w])) + 1 for w in s.vocab]); return s
    def transform(s, docs):
        X = np.zeros((len(docs), len(s.vocab)))
        for r, d in enumerate(docs):
            for w in tokenize(d):
                c = s.vocab.get(w)
                if c is not None: X[r, c] += 1
        X = np.log1p(X) * s.idf; n = np.linalg.norm(X, axis=1, keepdims=True); n[n == 0] = 1
        return X / n
class NB:
    def fit(s, X, y, k, alpha=1.0):
        s.lp = np.log(np.bincount(y, minlength=k) / len(y))
        C = np.vstack([X[y == c].sum(0) for c in range(k)]) + alpha
        s.lt = np.log(C / C.sum(1, keepdims=True)); return s
    def proba(s, X): return softmax(X @ s.lt.T + s.lp)
class LR:
    def fit(s, X, y, k, lr=3.0, ep=400, l2=1e-3):
        n, d = X.shape; s.W = np.zeros((d, k)); s.b = np.zeros(k); Y = np.eye(k)[y]
        for _ in range(ep):
            G = (softmax(X @ s.W + s.b) - Y) / n
            s.W -= lr * (X.T @ G + l2 * s.W); s.b -= lr * G.sum(0)
        return s
    def proba(s, X): return softmax(X @ s.W + s.b)
def load():
    rows = list(csv.DictReader(open(DATA / "dilemmas.csv", encoding="utf-8")))
    return [r["text"] for r in rows], np.array([CLASSES.index(r["label"]) for r in rows])
def confusion(y, p, k=5):
    m = np.zeros((k, k), int)
    for a, b in zip(y, p): m[a, b] += 1
    return m
def macro_f1(m):
    f = []
    for c in range(len(m)):
        tp = m[c, c]; fp = m[:, c].sum() - tp; fn = m[c].sum() - tp
        f.append(2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0)
    return float(np.mean(f))
def folds(y, k, rng):
    out = [[] for _ in range(k)]
    for c in range(int(y.max()) + 1):
        idx = [i for i in range(len(y)) if y[i] == c]; rng.shuffle(idx)
        for j, i in enumerate(idx): out[j % k].append(i)
    return out
def _fit(kind, docs, y):
    tf = Tfidf().fit(docs); X = tf.transform(docs)
    return tf, (NB() if kind == "nb" else LR()).fit(X, y, len(CLASSES))
def evaluate(seed=7):
    docs, y = load(); rng = random.Random(seed); F = folds(y, 5, rng); res = {}
    for kind in ("nb", "lr"):
        test = F[0]; train = [i for f in F[1:] for i in f]
        t0 = time.time(); tf, m = _fit(kind, [docs[i] for i in train], y[train]); tt = time.time() - t0
        p = m.proba(tf.transform([docs[i] for i in test])).argmax(1); cm = confusion(y[test], p)
        cv = []
        for h in range(5):
            tr = [i for j, f in enumerate(F) if j != h for i in f]
            a, b = _fit(kind, [docs[i] for i in tr], y[tr])
            cv.append(macro_f1(confusion(y[F[h]], b.proba(a.transform([docs[i] for i in F[h]])).argmax(1))))
        res[kind] = {"accuracy": round(float((p == y[test]).mean()), 4), "macro_f1": round(macro_f1(cm), 4),
                     "cv5_macro_f1": round(float(np.mean(cv)), 4), "train_seconds": round(tt, 4), "confusion": cm.tolist()}
    return res
class Classifier:
    def __init__(s):
        docs, y = load(); s.models = {k: _fit(k, docs, y) for k in ("nb", "lr")}
    def predict(s, text, kind="nb"):
        tf, m = s.models[kind]; p = m.proba(tf.transform([text]))[0]; i = int(p.argmax())
        return CLASSES[i], float(p[i]), {c: round(float(v), 4) for c, v in zip(CLASSES, p)}
    def coverage(s, text):
        t = tokenize(text); v = s.models["nb"][0].vocab
        return (sum(w in v for w in t) / len(t)) if t else 0.0
_clf = None
def get_classifier():
    global _clf
    if _clf is None: _clf = Classifier()
    return _clf
