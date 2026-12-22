"""Statistické jádro: odhad, zda obchod vede pivovar, když jeho sortiment neznáme.

logit P = w · rysy + c, kde c dopočítáme tak, aby součet šancí odpovídal velikosti sortimentu.
Velikost u neznámého obchodu neznáme, proto průměrujeme přes velikosti skutečně pozorované u stejného typu.
"""
import numpy as np

S = lambda z: 1 / (1 + np.exp(-np.clip(z, -35, 35)))


def vzdal(P, pos):
    a, b = np.radians(P[:, 0]), np.radians(pos[0])
    return 12742 * np.arcsin(np.sqrt(np.sin((a - b) / 2) ** 2 + np.cos(a) * np.cos(b) * np.sin(np.radians(P[:, 1] - pos[1]) / 2) ** 2))


def rysy(Y, SP, i, pos, dist, okruh=60.0):
    """Rysy obchodu na místě pos; i = řádek, který se nesmí použít (sám obchod), nebo None"""
    m = np.ones(len(Y), bool)
    if i is not None: m[i] = False
    y, vel = Y[m], Y[m].sum(1, keepdims=True)
    pop = (y.sum(0) + .3) / (m.sum() + 1)
    w = np.exp(-vzdal(SP[m], pos) / okruh)
    mist = ((w[:, None] * y).sum(0) + 1.5 * pop) / (w.sum() + 1.5)       # obliba v okolí, stažená k celostátní
    zn = ~np.isnan(dist)
    return np.stack([np.log(pop), np.log(mist) - np.log(pop), np.where(zn, -np.log1p(np.nan_to_num(dist) / 15), 0), (~zn).astype(float)], -1)


def posun(z, vel):
    lo, hi = -25.0, 25.0
    for _ in range(45):
        c = (lo + hi) / 2
        if S(z + c).sum() > vel: hi = c
        else: lo = c
    return c


def nauc(Xs, Y, l2=2.0):
    """Společné váhy, každý obchod má vlastní posun podle velikosti sortimentu"""
    w, vel = np.array([1.2, .6, .5, -1.0]), Y.sum(1)
    X, y = np.concatenate(Xs), Y.ravel(); n = Y.shape[1]
    for _ in range(12):
        c = np.repeat([posun(x @ w, v) for x, v in zip(Xs, vel)], n)
        p = S(X @ w + c); g = X.T @ (p - y) + l2 * (w - np.array([1, .5, .5, 0]))
        d = np.linalg.solve((X * (p * (1 - p))[:, None]).T @ X + l2 * np.eye(len(w)), g)
        w = w - d
        if np.abs(d).max() < 1e-4: break
    return w


def odhad(X, w, velikosti):
    z = X @ w
    return np.mean([S(z + posun(z, v)) if v > 0 else np.zeros(len(z)) for v in velikosti], 0)


def auc(y, p):
    from numpy import argsort, arange, empty
    u, inv, k = np.unique(p, return_inverse=True, return_counts=True); r = (np.cumsum(k) - (k - 1) / 2)[inv]; n = y.sum()
    return float((r[y == 1].sum() - n * (n + 1) / 2) / (n * (len(y) - n)))


def kvantily(v, n=9):
    v = sorted(v); return [v[int((i + .5) / n * len(v))] for i in range(n)] if v else [0]


def kalibrace(y, p, meze=(0, .05, .15, .3, .5, .7, 1.01)):
    return [[round(float(p[q].mean()), 2), round(float(y[q].mean()), 2), int(q.sum())] for a, b in zip(meze, meze[1:]) for q in [(p >= a) & (p < b)] if q.sum() >= 10]
