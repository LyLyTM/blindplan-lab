"""Exact conformant (blind) planning census.

Model (lab's own formalisation, abstract-only source): finite states,
actions with non-empty successor sets, unique initial state, goal set.
The agent knows the model but observes nothing after acting, so its
knowledge is a belief set of possible states.

Plan notions studied:
- conformant: one finite action sequence whose belief ends inside goal.
- strong (observable): state-feedback policy, attractor fixpoint.
- weak: some execution reaches goal (cooperative nondeterminism).
- fair loop: ultimately periodic word repeated forever; every *fair*
  execution (a state/action pair recurring infinitely often takes each
  successor infinitely often) reaches goal.
- partial observability: observation partition splits beliefs, solved
  by an attractor over beliefs (agent picks action, adversary picks
  the observation class).
- probabilistic: uniform successors, best open-loop success probability.
All decisions exact (bitmasks, Fraction); floats only for reporting.
"""
from collections import deque
from fractions import Fraction
from itertools import product


class System:
    """trans[a][s] = bitmask of successors of state s under action a."""

    def __init__(self, n, trans, init=0, goal=None):
        self.n = n
        self.k = len(trans)
        self.trans = tuple(tuple(row) for row in trans)
        assert all(0 < m < (1 << n) for row in self.trans for m in row)
        assert all(len(row) == n for row in self.trans)
        self.init = init
        self.goal = (1 << (n - 1)) if goal is None else goal
        # belief_step[a][b]
        self._bstep = []
        for a in range(self.k):
            row = []
            for b in range(1 << n):
                u = 0
                for s in range(n):
                    if b >> s & 1:
                        u |= self.trans[a][s]
                row.append(u)
            self._bstep.append(tuple(row))

    def belief_step(self, belief, a):
        return self._bstep[a][belief]

    def is_goal_belief(self, belief):
        return belief != 0 and belief & ~self.goal == 0


def conformant(sys, start_belief=None):
    """Shortest blind sequence ending with belief inside goal.
    Returns (length, word tuple) or None. BFS over beliefs."""
    start = (1 << sys.init) if start_belief is None else start_belief
    if sys.is_goal_belief(start):
        return (0, ())
    seen = {start: ()}
    q = deque([start])
    while q:
        b = q.popleft()
        w = seen[b]
        for a in range(sys.k):
            nb = sys.belief_step(b, a)
            if nb in seen:
                continue
            nw = w + (a,)
            if sys.is_goal_belief(nb):
                return (len(nw), nw)
            seen[nb] = nw
            q.append(nb)
    return None


def reachable_beliefs(sys, start_belief=None):
    start = (1 << sys.init) if start_belief is None else start_belief
    seen = {start}
    q = deque([start])
    while q:
        b = q.popleft()
        for a in range(sys.k):
            nb = sys.belief_step(b, a)
            if nb not in seen:
                seen.add(nb)
                q.append(nb)
    return seen


def strong_ranks(sys):
    """Observable strong planning attractor. rank[s] = worst-case steps
    to goal under optimal feedback, or None if not strongly solvable."""
    rank = [None] * sys.n
    for s in range(sys.n):
        if sys.goal >> s & 1:
            rank[s] = 0
    changed = True
    while changed:
        changed = False
        for s in range(sys.n):
            if rank[s] is not None:
                continue
            best = None
            for a in range(sys.k):
                succ = [t for t in range(sys.n) if sys.trans[a][s] >> t & 1]
                if all(rank[t] is not None for t in succ):
                    cand = 1 + max(rank[t] for t in succ)
                    if best is None or cand < best:
                        best = cand
            if best is not None:
                rank[s] = best
                changed = True
    return rank


def weak_dist(sys):
    """Shortest cooperative execution length from each state (or None)."""
    dist = [None] * sys.n
    for s in range(sys.n):
        if sys.goal >> s & 1:
            dist[s] = 0
    changed = True
    while changed:
        changed = False
        for s in range(sys.n):
            if dist[s] is not None:
                continue
            best = None
            for a in range(sys.k):
                for t in range(sys.n):
                    if sys.trans[a][s] >> t & 1 and dist[t] is not None:
                        cand = 1 + dist[t]
                        if best is None or cand < best:
                            best = cand
            if best is not None:
                dist[s] = best
                changed = True
    return dist


def _sccs(nodes, succ):
    """Tarjan SCCs; nodes iterable, succ dict node -> iterable."""
    index, low, onstack, stack, out = {}, {}, set(), [], []
    counter = [0]

    def visit(v):
        index[v] = low[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        onstack.add(v)
        for w in succ.get(v, ()):  # w must be in nodes set
            if w not in index:
                visit(w)
                low[v] = min(low[v], low[w])
            elif w in onstack:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop()
                onstack.discard(w)
                comp.append(w)
                if w == v:
                    break
            out.append(comp)

    for v in nodes:
        if v not in index:
            visit(v)
    return out


def fair_word_ok(sys, word):
    """Does repeating `word` forever guarantee every fair execution
    reaches a goal state? Exact criterion: in the time-expanded graph
    (phase, state), no reachable non-goal SCC is closed under all
    successors (a closed reachable SCC hosts a fair goal-avoiding
    execution; a fair goal-avoiding execution's infinitely-visited set
    contains such an SCC)."""
    p = len(word)
    if sys.goal >> sys.init & 1:
        return True
    nodes = [(ph, s) for ph in range(p) for s in range(sys.n)
             if not (sys.goal >> s & 1)]
    nodeset = set(nodes)
    succ_all, succ_in = {}, {}
    for ph, s in nodes:
        a = word[ph]
        nxt = [((ph + 1) % p, t) for t in range(sys.n)
               if sys.trans[a][s] >> t & 1]
        succ_all[(ph, s)] = nxt
        succ_in[(ph, s)] = [x for x in nxt if x in nodeset]
    # reachable avoiding goal
    reach = set()
    start = (0, sys.init)
    if start in nodeset:
        stack = [start]
        while stack:
            v = stack.pop()
            if v in reach:
                continue
            reach.add(v)
            stack.extend(succ_in[v])
    for comp in _sccs(sorted(reach), {v: succ_in[v] for v in reach}):
        cs = set(comp)
        if all(x in cs for v in comp for x in succ_all[v]):
            return False
    return True


def fair_loop(sys, max_period=3):
    """Shortest period word (<= max_period) that is fair-guaranteeing,
    or None. Words enumerated in lex order per period."""
    for p in range(1, max_period + 1):
        for word in product(range(sys.k), repeat=p):
            # skip words that are repetitions of a shorter period
            if any(p % d == 0 and word == word[:d] * (p // d)
                   for d in range(1, p)):
                continue
            if fair_word_ok(sys, word):
                return word
    return None


def partial_obs_ranks(sys, partition):
    """Attractor over beliefs with observation partition (tuple of
    class id per state). Returns dict belief -> worst-case steps or
    None entries absent. Agent picks action; adversary picks which
    observation class of the successor belief materialises."""
    beliefs = list(range(1, 1 << sys.n))
    rank = {b: 0 for b in beliefs if sys.is_goal_belief(b)}
    changed = True
    while changed:
        changed = False
        for b in beliefs:
            if b in rank:
                continue
            best = None
            for a in range(sys.k):
                nb = sys.belief_step(b, a)
                subs = {}
                for s in range(sys.n):
                    if nb >> s & 1:
                        subs[partition[s]] = subs.get(partition[s], 0) | (1 << s)
                if all(x in rank for x in subs.values()):
                    cand = 1 + max(rank[x] for x in subs.values())
                    if best is None or cand < best:
                        best = cand
            if best is not None:
                rank[b] = best
                changed = True
    return rank


def partitions(n):
    """All set partitions of range(n) as restricted-growth tuples."""
    if n == 0:
        yield ()
        return
    for rest in partitions(n - 1):
        m = (max(rest) + 1) if rest else 0
        for c in range(m + 1):
            yield rest + (c,)


def prob_step(sys, dist, a):
    """Uniform-successor distribution update, exact Fractions."""
    out = [Fraction(0)] * sys.n
    for s in range(sys.n):
        if dist[s] == 0:
            continue
        succ = [t for t in range(sys.n) if sys.trans[a][s] >> t & 1]
        share = dist[s] / len(succ)
        for t in succ:
            out[t] += share
    return tuple(out)


def best_open_loop_prob(sys, horizon):
    """Max over words of length <= horizon of P(final state in goal),
    exact Fraction, with an achieving word. DP over distributions."""
    start = tuple(Fraction(1) if s == sys.init else Fraction(0)
                  for s in range(sys.n))
    goal_mass = lambda d: sum(d[s] for s in range(sys.n)
                              if sys.goal >> s & 1)
    best = (goal_mass(start), ())
    frontier = {start: ()}
    for _ in range(horizon):
        nxt = {}
        for d, w in frontier.items():
            for a in range(sys.k):
                nd = prob_step(sys, d, a)
                if nd not in nxt:
                    nxt[nd] = w + (a,)
        frontier = nxt
        for d, w in frontier.items():
            gm = goal_mass(d)
            if gm > best[0]:
                best = (gm, w)
    return best


def synchronizing(sys):
    """Shortest word mapping the full belief to a singleton, or None."""
    full = (1 << sys.n) - 1
    if sys.n == 1:
        return (0, ())
    seen = {full: ()}
    q = deque([full])
    while q:
        b = q.popleft()
        w = seen[b]
        for a in range(sys.k):
            nb = sys.belief_step(b, a)
            if nb in seen:
                continue
            nw = w + (a,)
            if nb & (nb - 1) == 0:
                return (len(nw), nw)
            seen[nb] = nw
            q.append(nb)
    return None


def census(n, k, goal=None, init=0):
    """Yield every system: each (a, s) successor mask non-empty."""
    masks = list(range(1, 1 << n))
    for code in product(masks, repeat=k * n):
        trans = [code[a * n:(a + 1) * n] for a in range(k)]
        yield System(n, trans, init=init, goal=goal)


def max_nondet(sys):
    return max(bin(m).count("1") for row in sys.trans for m in row)
