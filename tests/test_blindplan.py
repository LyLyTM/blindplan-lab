import random
import unittest
from fractions import Fraction

from blindplan.core import (
    System, best_open_loop_prob, census, conformant, fair_loop,
    fair_word_ok, partial_obs_ranks, partitions, prob_step,
    reachable_beliefs, strong_ranks, synchronizing, weak_dist,
)


def chain():
    # 0 -a0-> 1 -a0-> 2 (goal); a1 = self loops. Deterministic.
    return System(3, [[0b010, 0b100, 0b100], [0b001, 0b010, 0b100]])


class TestBasics(unittest.TestCase):
    def test_belief_step_unions_successors(self):
        s = System(3, [[0b011, 0b110, 0b100]])
        self.assertEqual(s.belief_step(0b001, 0), 0b011)
        self.assertEqual(s.belief_step(0b011, 0), 0b111)
        self.assertEqual(s.belief_step(0b100, 0), 0b100)

    def test_goal_belief(self):
        s = System(3, [[0b001, 0b010, 0b100]], goal=0b110)
        self.assertTrue(s.is_goal_belief(0b010))
        self.assertTrue(s.is_goal_belief(0b110))
        self.assertFalse(s.is_goal_belief(0b011))
        self.assertFalse(s.is_goal_belief(0))

    def test_deterministic_chain_all_notions_agree(self):
        s = chain()
        self.assertEqual(conformant(s), (2, (0, 0)))
        self.assertEqual(strong_ranks(s), [2, 1, 0])
        self.assertEqual(weak_dist(s), [2, 1, 0])
        self.assertEqual(fair_loop(s), (0,))

    def test_already_at_goal(self):
        s = System(3, [[0b001, 0b010, 0b100]], init=2)
        self.assertEqual(conformant(s), (0, ()))
        self.assertTrue(fair_word_ok(s, (0,)))

    def test_conformant_word_actually_works(self):
        rng = random.Random(42)
        for _ in range(300):
            trans = [[rng.randrange(1, 16) for _ in range(4)]
                     for _ in range(2)]
            s = System(4, trans)
            got = conformant(s)
            if got is None:
                # no reachable belief inside goal
                self.assertFalse(any(s.is_goal_belief(b)
                                     for b in reachable_beliefs(s)))
            else:
                length, word = got
                b = 1
                for a in word:
                    b = s.belief_step(b, a)
                self.assertTrue(s.is_goal_belief(b))
                self.assertEqual(length, len(word))


class TestFairLoop(unittest.TestCase):
    def test_fair_rescue_example(self):
        # a1: 0->{1}, 1->{0,2}, 2->{0}. Blind belief never sits inside
        # {2}, but repeating a1 fairly must eventually take 1->2.
        s = System(3, [[0b001, 0b001, 0b001], [0b010, 0b101, 0b001]])
        self.assertIsNone(conformant(s))
        self.assertIsNone(strong_ranks(s)[0])
        self.assertEqual(weak_dist(s)[0], 2)
        self.assertEqual(fair_loop(s), (1,))

    def test_weak_but_not_fair_example(self):
        # Weak path exists, yet a closed non-goal SCC traps fair runs
        # for every period <= 5 word (census example).
        s = System(3, [[0b001, 0b010, 0b001], [0b110, 0b010, 0b001]])
        self.assertIsNotNone(weak_dist(s)[0])
        self.assertIsNone(fair_loop(s, max_period=5))

    def test_fair_word_rejects_trap(self):
        # a0: 0->{0,2}: fair repetition must take 0->2 eventually.
        s = System(3, [[0b101, 0b010, 0b001]])
        self.assertTrue(fair_word_ok(s, (0,)))
        # a0: 0->{0,1}, 1->{1}: closed non-goal SCC {1} traps.
        s2 = System(3, [[0b011, 0b010, 0b001]])
        self.assertFalse(fair_word_ok(s2, (0,)))


class TestPartialObs(unittest.TestCase):
    def test_no_observation_equals_conformant(self):
        rng = random.Random(3)
        for _ in range(200):
            trans = [[rng.randrange(1, 8) for _ in range(3)]
                     for _ in range(2)]
            s = System(3, trans)
            rank = partial_obs_ranks(s, (0, 0, 0))
            conf = conformant(s)
            self.assertEqual(1 in rank, conf is not None)
            if conf is not None:
                self.assertEqual(rank[1], conf[0])

    def test_full_observation_equals_strong(self):
        rng = random.Random(4)
        for _ in range(200):
            trans = [[rng.randrange(1, 8) for _ in range(3)]
                     for _ in range(2)]
            s = System(3, trans)
            rank = partial_obs_ranks(s, (0, 1, 2))
            self.assertEqual(1 in rank, strong_ranks(s)[0] is not None)
            if strong_ranks(s)[0] is not None:
                self.assertEqual(rank[1], strong_ranks(s)[0])

    def test_partitions_count(self):
        self.assertEqual(len(list(partitions(3))), 5)
        self.assertEqual(len(list(partitions(4))), 15)


class TestProbabilistic(unittest.TestCase):
    def test_prob_step_exact(self):
        s = System(3, [[0b101, 0b010, 0b001]])
        d = prob_step(s, (Fraction(1), Fraction(0), Fraction(0)), 0)
        self.assertEqual(d, (Fraction(1, 2), Fraction(0), Fraction(1, 2)))

    def test_best_open_loop_exact(self):
        # a0: 0->{0,2} each repeat halves failure; a1 useless.
        s = System(3, [[0b101, 0b010, 0b100], [0b001, 0b010, 0b100]])
        # goal absorbing under a0, so P = 1 - (1/2)^H
        for h in range(1, 7):
            p, w = best_open_loop_prob(s, h)
            self.assertEqual(p, 1 - Fraction(1, 2) ** h)
            self.assertEqual(w, (0,) * h)
        self.assertIsNone(conformant(s))  # probability 1 never reached

    def test_prob_one_iff_conformant_sample(self):
        rng = random.Random(11)
        for _ in range(150):
            trans = [[rng.randrange(1, 8) for _ in range(3)]
                     for _ in range(2)]
            s = System(3, trans)
            p, _ = best_open_loop_prob(s, 4)
            if conformant(s) is not None:
                self.assertEqual(p, 1)
            else:
                self.assertLess(p, 1)


class TestCensus(unittest.TestCase):
    def test_census_n2_counts(self):
        counts = {"t": 0, "conf": 0, "strong": 0, "fair": 0, "weak": 0}
        for s in census(2, 2):
            counts["t"] += 1
            counts["conf"] += conformant(s) is not None
            counts["strong"] += strong_ranks(s)[0] is not None
            counts["fair"] += fair_loop(s, 3) is not None
            counts["weak"] += weak_dist(s)[0] is not None
        self.assertEqual(counts, {"t": 81, "conf": 45, "strong": 45,
                                  "fair": 72, "weak": 72})

    def test_inclusions_sample_n4(self):
        # conformant => strong => fair(period<=2 may miss) is NOT
        # asserted for fair; conformant => strong => weak and
        # fair => weak are the theorem-grade inclusions.
        rng = random.Random(2026)
        for _ in range(500):
            trans = [[rng.randrange(1, 16) for _ in range(4)]
                     for _ in range(2)]
            s = System(4, trans)
            if conformant(s) is not None:
                self.assertIsNotNone(strong_ranks(s)[0])
            if strong_ranks(s)[0] is not None:
                self.assertIsNotNone(weak_dist(s)[0])
                # empirical on this seeded sample (census-exact at
                # n=3): strong solvability comes with a fair word
                # of period <= 3
                self.assertIsNotNone(fair_loop(s, 3))
            if fair_loop(s, 2) is not None:
                self.assertIsNotNone(weak_dist(s)[0])

    def test_synchronizing_example(self):
        # a0 maps everything to 1; a1 identity-ish.
        s = System(3, [[0b010, 0b010, 0b010], [0b001, 0b010, 0b100]])
        self.assertEqual(synchronizing(s), (1, (0,)))
        # identity only: never synchronizes, but conformant from 0
        # also impossible (goal 2 unreachable).
        s2 = System(3, [[0b001, 0b010, 0b100]])
        self.assertIsNone(synchronizing(s2))
        self.assertIsNone(conformant(s2))

    def test_unknown_initial_belief(self):
        s = chain()
        # From unknown start, a0 twice: beliefs {0,1,2}->{1,2}->{2}.
        self.assertEqual(conformant(s, start_belief=0b111), (2, (0, 0)))


if __name__ == "__main__":
    unittest.main()
