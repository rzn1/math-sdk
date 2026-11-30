"""Vendemonium's book weighting: a smooth replacement for the SDK's Rust optimizer.

The SDK optimizer builds weights out of bell curves centred near each fence's average win, which cuts off
the tails (big bonuses fell 10-60x below their simulated frequency). Here every pool keeps the natural shape
of the simulated outcomes and is only tilted smoothly:

    weight(book) ~ (1 + win) ** -theta      (theta solved by bisection so the pool hits its target mean)

Spin modes (base, extra_coin) are split into three pools with exact probabilities:
    wincap books   P = 1 / cap_one_in
    free spins     P = 1 / fs_one_in, tilted to fs_mean (None = keep the simulated mean, theta 0)
    base spins     the rest; its winners are tilted so the mode lands on the RTP, and its zero-win books
                   are weighted so the overall hit rate is 1 / hit_one_in
Buy modes: wincap books P = 1 / cap_one_in, the feature books tilted to make the RTP exact.

Writes library/publish_files/lookUpTable_<mode>_0.csv (id, integer weight, payout x100), the same file the
Rust optimizer writes, so generate_configs / the stat sheet / the RGS checks work unchanged.
"""

import csv
import math
import os

RTP = 0.965
CAP = 20000.0
TOTAL_WEIGHT = 10**15

TARGETS = {
    "base": {"cost": 1.0, "cap_one_in": 5e6, "fs_one_in": 400, "fs_mean": None, "hit_one_in": 3.5},
    "extra_coin": {"cost": 1.25, "cap_one_in": 5e6, "fs_one_in": 200, "fs_mean": None, "hit_one_in": 3.5},
    "after_hours": {"cost": 100.0, "cap_one_in": 5e4},
    "possessed_start": {"cost": 400.0, "cap_one_in": 2.5e4},
}


def tilt(wins, target_mean):
    """Weights (summing to 1) of the form (1 + w)^-theta whose mean is target_mean, and theta."""
    logs = [math.log1p(w) for w in wins]

    def mean_for(theta):
        # stabilised: subtract the max exponent before exponentiating
        ex = [-theta * l for l in logs]
        top = max(ex)
        ws = [math.exp(e - top) for e in ex]
        s = sum(ws)
        return sum(w * x for w, x in zip(ws, wins)) / s, ws, s

    lo, hi = -3.0, 12.0
    m_lo, m_hi = mean_for(lo)[0], mean_for(hi)[0]
    if not (m_hi <= target_mean <= m_lo):
        raise ValueError(f"target mean {target_mean:.3f} outside reachable range [{m_hi:.3f}, {m_lo:.3f}]")
    for _ in range(200):
        mid = (lo + hi) / 2
        if mean_for(mid)[0] > target_mean:
            lo = mid
        else:
            hi = mid
    theta = (lo + hi) / 2
    _, ws, s = mean_for(theta)
    return [w / s for w in ws], theta


def read_mode(library, mode):
    seg = {}
    with open(os.path.join(library, "lookup_tables", f"lookUpTableSegmented_{mode}.csv")) as f:
        for sid, crit, _b, _fr in csv.reader(f):
            seg[int(sid)] = crit
    books = []
    with open(os.path.join(library, "lookup_tables", f"lookUpTable_{mode}.csv")) as f:
        for sid, _w, pay in csv.reader(f):
            books.append((int(sid), seg[int(sid)], int(pay)))
    return books


def weight_mode(library, mode):
    t = TARGETS[mode]
    cost = t["cost"]
    books = read_mode(library, mode)
    probs = {}  # book id -> probability
    report = {}

    # every book that pays the cap (forced wincap books and natural ones) shares the max-win probability
    cap_books = [b for b in books if b[2] >= CAP * 100]
    p_cap = 1.0 / t["cap_one_in"]
    for b in cap_books:
        probs[b[0]] = p_cap / len(cap_books)
    rtp_left = RTP * cost - p_cap * CAP  # x bet still to distribute

    fs_books = [b for b in books if b[1] == "freegame" and b[2] < CAP * 100]
    fs_wins = [b[2] / 100 for b in fs_books]

    if "fs_one_in" in t:
        p_fs = 1.0 / t["fs_one_in"]
        fs_target = t["fs_mean"] if t["fs_mean"] is not None else sum(fs_wins) / len(fs_wins)
        fs_w, theta_fs = tilt(fs_wins, fs_target) if t["fs_mean"] is not None else ([1 / len(fs_wins)] * len(fs_wins), 0.0)
        for b, w in zip(fs_books, fs_w):
            probs[b[0]] = p_fs * w
        rtp_left -= p_fs * fs_target

        pool = [b for b in books if b[1] in ("0", "basegame") and b[2] < CAP * 100]
        p_pool = 1.0 - p_cap - p_fs
        winners = [b for b in pool if b[2] > 0]
        zeros = [b for b in pool if b[2] == 0]
        p_hit = 1.0 / t["hit_one_in"]
        p_win_pool = p_hit - p_cap - p_fs  # absolute probability of a winning base spin
        win_target = rtp_left / p_win_pool
        win_w, theta_base = tilt([b[2] / 100 for b in winners], win_target)
        for b, w in zip(winners, win_w):
            probs[b[0]] = p_win_pool * w
        for b in zeros:
            probs[b[0]] = (p_pool - p_win_pool) / len(zeros)
        report.update(theta_fs=theta_fs, theta_base=theta_base, base_win_mean=win_target, fs_mean=fs_target)
    else:
        p_fs = 1.0 - p_cap
        fs_target = rtp_left / p_fs
        fs_w, theta_fs = tilt(fs_wins, fs_target)
        for b, w in zip(fs_books, fs_w):
            probs[b[0]] = p_fs * w
        report.update(theta_fs=theta_fs, fs_mean=fs_target)

    # integer weights; every book keeps at least weight 1
    out = os.path.join(library, "publish_files", f"lookUpTable_{mode}_0.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tw = tp = 0
    with open(out, "w", newline="") as f:
        for sid, _crit, pay in sorted(books):
            w = max(1, int(round(probs[sid] * TOTAL_WEIGHT)))
            tw += w
            tp += w * pay
            f.write(f"{sid},{w},{pay}\n")
    report["rtp"] = tp / tw / 100 / cost
    return report


def apply_weights(config, modes):
    library = os.path.join(config.library_path) if hasattr(config, "library_path") else None
    if library is None or not os.path.isdir(library):
        library = os.path.join(os.path.dirname(os.path.abspath(__file__)), "library")
    for mode in modes:
        r = weight_mode(library, mode)
        print(f"weights {mode:12} " + "  ".join(f"{k}={v:.4f}" for k, v in r.items()))
