"""Rebuild of the FSC cycle scanner from its public description (plan-scanner.md).
Input: log prices of one window (length L). No data after the end of the window."""
import numpy as np
from scipy.linalg import solveh_banded

L = 2000
P_MIN, P_MAX = 10, L // 6          # 10 ... 333
PC = 2 * P_MAX                      # cut-off period of the HP filter: 666 bars
LAM = 1.0 / (4 * (1 - np.cos(2 * np.pi / PC)) ** 2)
ANTEILE = (1.0, 0.875, 0.75)        # averaged spectrum: windows with the same end
PERIODEN = np.arange(P_MIN, P_MAX + 1)


def hp_trend(y, lam=LAM):
    """Hodrick-Prescott trend: (I + lam D'D) tau = y, symmetric pentadiagonal."""
    n = len(y)
    d0 = np.full(n, 6.0); d0[[0, -1]] = 1; d0[[1, -2]] = 5
    d1 = np.full(n - 1, -4.0); d1[[0, -1]] = -2
    d2 = np.ones(n - 2)
    ab = np.zeros((3, n))
    ab[2] = 1 + lam * d0
    ab[1, 1:] = lam * d1
    ab[0, 2:] = lam * d2
    return solveh_banded(ab, y)


def bereinigen(x, art="hp"):
    """Remove the trend, then the line from the first to the last value."""
    if art == "hp":
        r = x - hp_trend(x)
    else:
        t = np.arange(len(x)); r = x - np.polyval(np.polyfit(t, x, 1), t)
    n = len(r)
    return r - (r[0] + (r[-1] - r[0]) / (n - 1) * np.arange(n))


_BASIS = {}


def _basis(n):
    if n not in _BASIS:
        t = np.arange(n)
        _BASIS[n] = np.exp(-2j * np.pi * np.outer(1.0 / PERIODEN, t))
    return _BASIS[n]


def amplituden(r):
    """Goertzel amplitude 2/N*|sum r_t e^{-i2πt/P}| per period (equals the DFT at period P)."""
    return 2.0 / len(r) * np.abs(_basis(len(r)) @ r)


def spektrum(x, art="hp"):
    """Mean power over three windows with the same end, square root. x: log prices, length L."""
    leist = []
    for a in ANTEILE:
        n = int(round(a * len(x)))
        leist.append(amplituden(bereinigen(x[-n:], art)) ** 2)
    return np.sqrt(np.mean(leist, axis=0))


def bartels(r, P):
    """Bartels test after Armstrong 1973 on the detrended series r; segments of length P from the end."""
    n = len(r) // P
    seg = r[len(r) - n * P:].reshape(n, P)
    t = np.arange(P)
    A = 2.0 / P * seg @ np.cos(2 * np.pi * t / P)
    B = 2.0 / P * seg @ np.sin(2 * np.pi * t / P)
    mittel = np.hypot(A.mean(), B.mean())
    erwart = np.sqrt(np.mean(A ** 2 + B ** 2) / n)
    K = mittel / erwart if erwart > 0 else 0.0
    return K, float(np.exp(-K ** 2))


def sinus_anpassung(r, P):
    """Amplitude and phase by least squares over the last 3P bars; returns (a, b, t_end)."""
    m = min(3 * P, len(r)); y = r[-m:]; t = np.arange(len(r) - m, len(r))
    X = np.column_stack([np.cos(2 * np.pi * t / P), np.sin(2 * np.pi * t / P), np.ones(m)])
    a, b, _ = np.linalg.lstsq(X, y, rcond=None)[0]
    return a, b, len(r) - 1


def richtung(zyklen, h):
    """Sign of s(T+h) - s(T) for a sum of sines (a, b, T, P)."""
    d = 0.0
    for a, b, T, P in zyklen:
        w = 2 * np.pi / P
        d += a * (np.cos(w * (T + h)) - np.cos(w * T)) + b * (np.sin(w * (T + h)) - np.sin(w * T))
    return 1 if d > 0 else -1


def scan(x, art="hp"):
    """Scan one window. Returns the candidates (by falling strength) with
    P, amplitude, strength, K, p, and the detrended full-window series."""
    amp = spektrum(x, art)
    r = bereinigen(x, art)
    i = np.where((amp[1:-1] > amp[:-2]) & (amp[1:-1] >= amp[2:]))[0] + 1
    kand = []
    for j in i:
        P = int(PERIODEN[j]); K, p = bartels(r, P)
        kand.append(dict(P=P, amp=float(amp[j]), staerke=float(amp[j] / P), K=float(K), p=p))
    kand.sort(key=lambda c: -c["staerke"])
    return kand, r


def prognose(kand, r, h, echt=None, komposit=False):
    """Direction over h from the strongest (or the three strongest) candidates that satisfy echt(c).
    echt=None: unfiltered. Returns (direction, dominant P) or (0, None) without a genuine cycle."""
    wahl = [c for c in kand if echt is None or echt(c)]
    if not wahl:
        return 0, None
    wahl = wahl[:3] if komposit else wahl[:1]
    zyk = [(*sinus_anpassung(r, c["P"]), c["P"]) for c in wahl]
    return richtung(zyk, h), wahl[0]["P"]
