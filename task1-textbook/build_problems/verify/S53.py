"""S53 learning from a procrastinator: joint posterior over the reward, the soft-max exponent and the hyperbolic
discount rate of a possibly naive-discounting agent who waits and works on the last useful day. Solved from the fact
list by dynamic programming over (day state, delay) in floating point (choices use exp); independent of the WebPPL
program."""
import json, math
from fractions import Fraction
from functools import lru_cache


SIZE = {}  # hand-computation count: decision situations and their action cells (plus the outer posterior)


def solve(params):
    rewards, discounts = params["rewards"], params["discounts"]
    alphas = [params["alpha%d" % i] for i in range(5)]
    alpha_prior = params["alphaPrior"]
    T, wait_cost, work_cost = int(params["T"]), params["waitCost"], params["workCost"]
    SIZE.update(normalizations=1, cells=len(rewards) * len(alphas) * len(discounts) * 2)

    def make_agent(reward, alpha, k):
        # state: (kind, days waited, time left); kind "wait" or "reward"
        def actions(s):
            return ("wait", "work") if s[0] == "wait" else ("relax",)

        def utility(s, a):
            if s[0] == "reward":
                return reward + s[1] * wait_cost
            return work_cost if a == "work" else 0

        def ends(s):
            return s[0] == "reward" or s[2] == 1

        def step(s, a):
            return ("wait", s[1] + 1, s[2] - 1) if a == "wait" else ("reward", s[1], s[2] - 1)

        @lru_cache(maxsize=None)
        def act(s, d):
            SIZE['normalizations'] += 1
            SIZE['cells'] += len(actions(s))
            eus = [eu(s, a, d) for a in actions(s)]
            m = max(eus)
            w = [math.exp(alpha * (e - m)) for e in eus]
            z = sum(w)
            return {a: x / z for a, x in zip(actions(s), w)}

        @lru_cache(maxsize=None)
        def eu(s, a, d):
            u = utility(s, a) / (1 + k * d)
            if ends(s):
                return u
            nxt = step(s, a)
            pol = act(nxt, d + 1)                       # naive: the future self uses the delays seen from now
            return u + sum(p * eu(nxt, b, d + 1) for b, p in pol.items())

        return act

    waits = int(params["waits"])                       # state at step t: ("wait", t - 1, T - t + 1)
    observed = [(("wait", t - 1, T - t + 1), "wait" if t <= waits else "work") for t in range(1, waits + 2)]
    last_chance = ("wait", waits, T - waits)
    out = {}
    for reward in rewards:
        for alpha, pa in zip(alphas, alpha_prior):
            for k in discounts:
                act = make_agent(reward, alpha, k)
                w = pa / (len(rewards) * len(discounts))
                for s, a in observed:
                    w *= act(s, 0)[a]
                p_work = act(last_chance, 0)["work"]
                for pred, pp in ((True, p_work), (False, 1 - p_work)):
                    if w * pp > 0:
                        key = json.dumps({"reward": reward, "alpha": alpha, "discount": k,
                                          "predictWorkLastMinute": pred}, sort_keys=True)
                        out[key] = out.get(key, 0) + w * pp
    z = sum(out.values())
    return {k: Fraction(v / z) for k, v in out.items()}


if __name__ == "__main__":
    p = {"rewards": [0.5, 2, 3, 4, 5, 6, 7, 8], "discounts": [0, 0.5, 1, 2, 4], "alphaPrior": [0.1, 0.2, 0.2, 0.2, 0.3],
         "alpha0": 0.1, "alpha1": 1, "alpha2": 10, "alpha3": 100, "alpha4": 1000, "T": 10, "waits": 8,
         "waitCost": -0.1, "workCost": -1}
    d = solve(p)
    er = sum(float(v) * json.loads(k)["reward"] for k, v in d.items())
    pw = sum(float(v) for k, v in d.items() if json.loads(k)["predictWorkLastMinute"])
    pk = sum(float(v) for k, v in d.items() if json.loads(k)["discount"] > 0)
    print("E[reward]", er, "P(predict work)", pw, "P(k>0)", pk, SIZE)
