"""Zkoušky modelu. Každý obchod předpovídáme, jako bychom o něm nevěděli nic než polohu a typ."""
import json, math, sys
import numpy as np
from jadro_modelu import *
from spolecne import nacti, uloz

DOBRY = 8


def data(D, mista, K, I):
    podle = {}
    for m in mista:
        if m["web"] in D["obchody"] and m["typ"] != "retez": podle.setdefault(m["web"], m)
    S_ = [(w, m, {k for k in D["obchody"][w] if k in I}) for w, m in podle.items()]
    return [s for s in S_ if len(s[2]) >= DOBRY]


def naslepo(Y, SP, dist, okruh=60.0, sloupce=(0, 1, 2, 3)):
    N, pr = len(Y), np.zeros_like(Y)
    for i in range(N):
        t = [j for j in range(N) if j != i]
        X = [rysy(Y[t], SP[t], a, SP[j], dist[j], okruh)[:, list(sloupce)] for a, j in enumerate(t)]
        W = np.zeros(4); W[list(sloupce)] = 1
        w = nauc2(X, Y[t], sloupce)
        pr[i] = odhad(rysy(Y[t], SP[t], None, SP[i], dist[i], okruh)[:, list(sloupce)], w, kvantily(Y[t].sum(1)))
    return pr


def nauc2(X, Y, sl):
    if len(sl) == 4: return nauc(X, Y)
    Z = [np.concatenate([x, np.zeros((len(x), 4 - x.shape[1]))], 1) for x in X]      # méně rysů: zbytek nulový
    return nauc(Z, Y)[:len(sl)]


def cesty(Y, SP, pr, okruh=25.0, body=None):
    """Chci konkrétní pivovar a mám jeden pokus. Jak často uspěju v nejbližší pivotéce a jak často tam, kam pošle model?
    Počítáme jen situace, kdy ho v okruhu má aspoň jeden, ale ne každý ze známých obchodů."""
    r = {"nejblizsi": [], "model": [], "nahoda": []}
    for b in body if body is not None else SP:
        d = vzdal(SP, b); q = np.where(d <= okruh)[0]
        if len(q) < 2: continue
        for k in range(Y.shape[1]):
            y = Y[q, k]
            if not 0 < y.sum() < len(q): continue
            r["nejblizsi"].append(y[np.argmin(d[q])]); r["nahoda"].append(y.mean())
            r["model"].append(y[np.argmax(pr[q, k] * np.exp(-d[q] / 200))])
    return {k: round(float(np.mean(v)) * 10, 1) for k, v in r.items()} | {"situaci": len(r["model"])} if r["model"] else {}


def shrnuti(Y, pr):
    y, p = Y.ravel(), pr.ravel()
    return {"auc": round(auc(y, p), 3), "brier": round(float(((p - y) ** 2).mean()), 4), "prvnich10": round(float(np.mean([y_[np.argsort(-p_)[:10]].mean() for y_, p_ in zip(Y, pr)])) * 10, 1), "ocekavano": round(float(p.sum() / len(Y)), 1), "skutecnost": round(float(y.sum() / len(Y)), 1)}
