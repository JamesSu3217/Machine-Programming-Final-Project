"""Discrete Bayesian networks for the bnlearn seeds: read a .bif file, and solve a query exactly in fractions.

Used by bif.py (which writes the fact list and the WebPPL reference program) and by the generated
verify/<seed>.py files. The exact solver here is plain variable elimination in Python fractions; it shares only
the network description with the WebPPL program, never its code.

A network is a dict:
  {"order": [node, ...] (parents before children),
   "values": {node: [value, ...]},
   "parents": {node: [parent, ...]},
   "rows": {node: [[parent values...], ...]}   one entry per row of the node's table, in file order
   "probs": {node: [[p, ...], ...]}}           the probabilities of each row (same order as "rows")
"""
import itertools, re
from fractions import Fraction


def parse_bif(path):
    text = open(path, encoding="utf-8").read()
    values, parents, rows, probs = {}, {}, {}, {}
    for m in re.finditer(r"variable\s+(\S+)\s*\{\s*type\s+discrete\s*\[\s*(\d+)\s*\]\s*\{([^}]*)\}", text):
        name, n, vals = m.group(1), int(m.group(2)), [v.strip() for v in m.group(3).split(",")]
        if len(vals) != n:
            raise ValueError("%s: %d values listed, %d declared" % (name, len(vals), n))
        values[name] = vals
    for m in re.finditer(r"probability\s*\(\s*([^|)]+?)\s*(?:\|\s*([^)]*))?\)\s*\{(.*?)\}", text, re.S):
        node = m.group(1).strip()
        pars = [p.strip() for p in m.group(2).split(",")] if m.group(2) else []
        body = m.group(3)
        parents[node], rows[node], probs[node] = pars, [], []
        if not pars:
            t = re.search(r"table\s+([^;]*);", body)
            rows[node].append([])
            probs[node].append([float(x) for x in t.group(1).split(",")])
            continue
        for r in re.finditer(r"\(([^)]*)\)\s*([^;]*);", body):
            rows[node].append([v.strip() for v in r.group(1).split(",")])
            probs[node].append([float(x) for x in r.group(2).split(",")])
    net = {"order": topo_order(values, parents), "values": values, "parents": parents, "rows": rows, "probs": probs}
    check(net)
    return net


def topo_order(values, parents):
    order, done = [], set()
    while len(order) < len(values):
        ready = [v for v in values if v not in done and all(p in done for p in parents[v])]
        if not ready:
            raise ValueError("the network has a cycle")
        for v in ready:                       # keep the file's order among nodes that are ready together
            order.append(v)
            done.add(v)
    return order


def check(net):
    """Every node has a complete table: one row per parent combination, each row sums to 1."""
    for node in net["order"]:
        pars = net["parents"][node]
        want = set(itertools.product(*[net["values"][p] for p in pars]))
        have = [tuple(r) for r in net["rows"][node]]
        if set(have) != want or len(have) != len(want):
            raise ValueError("%s: table rows do not cover the parent combinations exactly once" % node)
        for r, p in zip(have, net["probs"][node]):
            if len(p) != len(net["values"][node]):
                raise ValueError("%s %s: %d probabilities for %d values" % (node, r, len(p), len(net["values"][node])))
            if abs(sum(p) - 1) > 1e-6:
                raise ValueError("%s %s: probabilities sum to %s" % (node, r, sum(p)))


def ancestors(net, nodes):
    """The nodes plus all their ancestors."""
    out, todo = set(), list(nodes)
    while todo:
        v = todo.pop()
        if v not in out:
            out.add(v)
            todo.extend(net["parents"][v])
    return out


def restrict(net, keep):
    """The part of the network made of the nodes in keep (keep must contain the parents of each of its nodes)."""
    keep = set(keep)
    for v in keep:
        if not set(net["parents"][v]) <= keep:
            raise ValueError("%s needs its parents %s" % (v, net["parents"][v]))
    return {"order": [v for v in net["order"] if v in keep],
            **{k: {v: net[k][v] for v in net[k] if v in keep} for k in ("values", "parents", "rows", "probs")
               if net.get(k) is not None}}


# ------------------------------------------------------------------ exact solution (variable elimination)

def _row(row):
    """One table row as exact fractions (through the decimal text, so 0.15 is 15/100), divided by its sum. Rows
    drawn by draw_numbers.py sum to exactly 1; some source rows sum to 1 only within 1e-6, and WebPPL's
    Categorical divides by the sum too, so both solutions read a row the same way."""
    ps = [Fraction(str(p)) for p in row]
    z = sum(ps)
    return [p / z for p in ps]


def _factor(net, node, table, evidence):
    vars_ = [p for p in net["parents"][node] if p not in evidence] + ([node] if node not in evidence else [])
    f = {}
    for row, ps in zip(net["rows"][node], table):
        assign = dict(zip(net["parents"][node], row))
        if any(p in evidence and assign[p] != evidence[p] for p in net["parents"][node]):
            continue
        for val, p in zip(net["values"][node], ps):
            if node in evidence and val != evidence[node]:
                continue
            assign[node] = val
            key = tuple(assign[v] for v in vars_)
            f[key] = f.get(key, Fraction(0)) + p
    return vars_, f


def _multiply(f1, f2, values):
    v1, t1 = f1
    v2, t2 = f2
    vs = v1 + [v for v in v2 if v not in v1]
    out = {}
    for key in itertools.product(*[values[v] for v in vs]):
        a = dict(zip(vs, key))
        x = t1.get(tuple(a[v] for v in v1))
        y = t2.get(tuple(a[v] for v in v2))
        if x is not None and y is not None:
            out[key] = x * y
    return vs, out


def _sum_out(f, var):
    vs, t = f
    i = vs.index(var)
    out = {}
    for key, p in t.items():
        k = key[:i] + key[i + 1:]
        out[k] = out.get(k, Fraction(0)) + p
    return vs[:i] + vs[i + 1:], out


def solve(net, tables, query, evidence):
    """Exact P(query | evidence) as {value: Fraction}. tables: {node: [[p, ...], ...]} (rows in net order);
    evidence: {node: value}."""
    keep = ancestors(net, [query] + list(evidence))
    sub = restrict(net, keep)
    exact = {n: [_row(row) for row in tables[n]] for n in sub["order"]}
    factors = [_factor(sub, n, exact[n], evidence) for n in sub["order"]]
    hidden = [v for v in sub["order"] if v != query and v not in evidence]
    while hidden:                                       # eliminate the variable that makes the smallest product
        def cost(v):
            vs = set()
            for fv, _ in factors:
                if v in fv:
                    vs |= set(fv)
            n = 1
            for x in vs:
                n *= len(sub["values"][x])
            return n
        v = min(hidden, key=cost)
        hidden.remove(v)
        inside = [f for f in factors if v in f[0]]
        factors = [f for f in factors if v not in f[0]]
        prod = inside[0]
        for f in inside[1:]:
            prod = _multiply(prod, f, sub["values"])
        factors.append(_sum_out(prod, v))
    prod = factors[0]
    for f in factors[1:]:
        prod = _multiply(prod, f, sub["values"])
    vs, t = prod
    i = vs.index(query)
    dist = {}
    for key, p in t.items():
        dist[key[i]] = dist.get(key[i], Fraction(0)) + p
    z = sum(dist.values())
    return {v: dist.get(v, Fraction(0)) / z for v in sub["values"][query]}


def brute_force(net, tables, query, evidence):
    """The same answer by summing the full joint table (for testing solve on small networks only)."""
    keep = ancestors(net, [query] + list(evidence))
    sub = restrict(net, keep)
    exact = {n: {tuple(r): _row(row) for r, row in zip(sub["rows"][n], tables[n])}
             for n in sub["order"]}
    dist = {v: Fraction(0) for v in sub["values"][query]}
    for combo in itertools.product(*[sub["values"][v] for v in sub["order"]]):
        a = dict(zip(sub["order"], combo))
        if any(a[e] != evidence[e] for e in evidence):
            continue
        w = Fraction(1)
        for n in sub["order"]:
            w *= exact[n][tuple(a[p] for p in sub["parents"][n])][sub["values"][n].index(a[n])]
        dist[a[query]] += w
    z = sum(dist.values())
    return {v: p / z for v, p in dist.items()}
