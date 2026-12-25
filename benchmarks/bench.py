"""Benchmark tables for blindplan-lab. Run: python3 -m benchmarks.bench
Census: all 3-state, 2-action systems (7^6 = 117649), init 0, goal {2},
unless stated. Exact counts; floats only for rates/means."""
import random
import statistics
import time
from collections import Counter

from blindplan.core import (
    System, best_open_loop_prob, census, conformant, fair_loop,
    max_nondet, partial_obs_ranks, partitions, reachable_beliefs,
    strong_ranks, synchronizing, weak_dist,
)


def pct(a, b):
    return f"{100.0 * a / b:.2f}%"


def main():
    t0 = time.time()
    head, clen, slen, fairp, venn = Counter(), Counter(), Counter(), Counter(), Counter()
    deg, gap, blow, sync_c = {}, Counter(), Counter(), Counter()
    part = {p: Counter() for p in partitions(3)}
    goal2, unk, abl, absorb = Counter(), Counter(), Counter(), Counter()
    examples = {}
    for s in census(3, 2):
        conf = conformant(s)
        sr = strong_ranks(s)[0]
        wk = weak_dist(s)[0]
        fl = fair_loop(s, 3)
        head["total"] += 1
        head["conf"] += conf is not None
        head["strong"] += sr is not None
        head["fair"] += fl is not None
        head["weak"] += wk is not None
        if conf:
            clen[conf[0]] += 1
        if sr is not None:
            slen[sr] += 1
        if fl:
            fairp[len(fl)] += 1
        venn[(conf is not None, sr is not None, fl is not None,
              wk is not None)] += 1
        if conf is None and fl and "fair_rescue" not in examples:
            examples["fair_rescue"] = (s.trans, fl)
        if wk is not None and fl is None and "weak_not_fair" not in examples:
            examples["weak_not_fair"] = s.trans
        d = max_nondet(s)
        e = deg.setdefault(d, Counter())
        e["t"] += 1
        e["conf"] += conf is not None
        e["strong"] += sr is not None
        e["fair"] += fl is not None
        if conf and sr is not None:
            gap[conf[0] - sr] += 1
        rb = reachable_beliefs(s)
        blow[max(bin(b).count("1") for b in rb)] += 1
        sy = synchronizing(s)
        sync_c["sync"] += sy is not None
        sync_c["both"] += sy is not None and conf is not None
        sync_c["sync_only"] += sy is not None and conf is None
        sync_c["conf_only"] += sy is None and conf is not None
        for p in part:
            r = partial_obs_ranks(s, p)
            part[p]["sol"] += 1 in r
            if 1 in r:
                part[p]["maxrank"] = max(part[p]["maxrank"], r[1])
        s2 = System(3, s.trans, goal=0b110)
        goal2["conf"] += conformant(s2) is not None
        unk["conf"] += conformant(s, start_belief=0b111) is not None
        det = System(3, [[m & -m for m in row] for row in s.trans])
        abl["det_conf"] += conformant(det) is not None
        abl["det_eq_strong"] += (conformant(det) is not None) == (sr is not None)
        one = System(3, [s.trans[0]])
        abl["one_action_conf"] += conformant(one) is not None
        tr = [list(row) for row in s.trans]
        for a in range(2):
            tr[a][2] = 0b100
        s3 = System(3, tr)
        absorb["conf"] += conformant(s3) is not None
        absorb["eq_strong"] += (conformant(s3) is not None) == (sr is not None)

    T = head["total"]
    print("== 1. Census n=3, k=2, init 0, goal {2} ==")
    for name in ["conf", "strong", "fair", "weak"]:
        print(f"  {name:7s} {head[name]:7d}  {pct(head[name], T)}")
    print("  Venn (conf,strong,fair,weak):",
          sorted((k, v) for k, v in venn.items() if v))
    print("== 2. Lengths: conformant word / strong rank / fair period ==")
    print("  conformant", sorted(clen.items()))
    print("  strong    ", sorted(slen.items()))
    print("  fair period", sorted(fairp.items()))
    print("  gap conformant-strong", sorted(gap.items()))
    print("== 3. By max nondeterminism degree ==")
    for d in sorted(deg):
        e = deg[d]
        print(f"  degree {d}: total {e['t']} conf {pct(e['conf'], e['t'])}"
              f" strong {pct(e['strong'], e['t'])} fair {pct(e['fair'], e['t'])}")
    print("== 4. Goal size / unknown initial state ==")
    print(f"  goal {{1,2}} conformant {goal2['conf']} {pct(goal2['conf'], T)}")
    print(f"  unknown init (belief=all) conformant {unk['conf']}"
          f" {pct(unk['conf'], T)}")
    print(f"  goal-absorbing variant conformant {absorb['conf']}"
          f" (=strong count, per-system equal {absorb['eq_strong']}/{T})")
    print("== 5. Partial observability partitions of {0,1,2} ==")
    for p in sorted(part):
        print(f"  partition {p}: solvable {part[p]['sol']}"
              f" {pct(part[p]['sol'], T)} maxrank {part[p]['maxrank']}")
    print("== 6. Belief blow-up and synchronizing words ==")
    print("  max reachable belief size", sorted(blow.items()))
    print("  synchronizing", dict(sync_c))
    print("== 7. Ablations ==")
    print(f"  one action only conformant {abl['one_action_conf']}"
          f" {pct(abl['one_action_conf'], T)}")
    print(f"  determinized (lowest successor) conformant {abl['det_conf']},"
          f" equals strong per-system {abl['det_eq_strong']}/{T}")
    print("  examples:", examples)

    print("== 8. Smaller/other censuses ==")
    for n, k in [(2, 2), (3, 1), (4, 1)]:
        c = Counter()
        for s in census(n, k):
            c["t"] += 1
            c["conf"] += conformant(s) is not None
            c["strong"] += strong_ranks(s)[0] is not None
            c["fair"] += fair_loop(s, 3) is not None
            c["weak"] += weak_dist(s)[0] is not None
        print(f"  n={n} k={k}:", dict(c),
              {x: pct(c[x], c['t']) for x in ['conf', 'strong', 'fair', 'weak']})

    print("== 9. Random larger systems (2000 each, seed 20261226) ==")
    rng = random.Random(20261226)
    for n, k in [(4, 2), (5, 2), (6, 2), (8, 2), (6, 3), (10, 3)]:
        c, lens = Counter(), []
        for _ in range(2000):
            trans = [[rng.randrange(1, 1 << n) for _ in range(n)]
                     for _ in range(k)]
            s = System(n, trans)
            conf = conformant(s)
            c["conf"] += conf is not None
            c["strong"] += strong_ranks(s)[0] is not None
            c["fair"] += fair_loop(s, 2) is not None
            c["weak"] += weak_dist(s)[0] is not None
            if conf:
                lens.append(conf[0])
        print(f"  n={n} k={k}: conf {pct(c['conf'], 2000)}"
              f" strong {pct(c['strong'], 2000)} fair {pct(c['fair'], 2000)}"
              f" weak {pct(c['weak'], 2000)}"
              f" mean conf len {statistics.mean(lens):.2f}"
              f" max {max(lens)}" if lens else f"  n={n} k={k}: none")

    print("== 10. Probabilistic open loop (uniform successors) ==")
    print("  300 random n=3 systems, seed 7, exact Fraction DP")
    for h in [1, 2, 3, 4, 6, 8]:
        rng = random.Random(7)
        vals, confs = [], 0
        for _ in range(300):
            trans = [[rng.randrange(1, 8) for _ in range(3)]
                     for _ in range(2)]
            s = System(3, trans)
            vals.append(float(best_open_loop_prob(s, h)[0]))
            confs += conformant(s) is not None
        print(f"  horizon {h}: mean best P {statistics.mean(vals):.4f}"
              f" frac P=1 {sum(v == 1 for v in vals) / len(vals):.4f}"
              f" conformant frac {confs / len(vals):.4f}")
    print(f"total bench seconds {time.time() - t0:.1f}")


if __name__ == "__main__":
    main()
