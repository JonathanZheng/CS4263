TABLE_CAP = 100
RESTART_BASE = 100
RESTART_GROWTH = 1.5
def solve(data: dict):
    problem = build_search_representation(data)
    assignment = search(problem)
    if assignment is None:
        return None
    n = data["n"]
    return [[assignment[(r, c)] for c in range(n)] for r in range(n)]
def sum_rel(target, n):
    def rel(*vals):
        s = 0
        k = 0
        for v in vals:
            if v is None:
                k += 1
            else:
                s += v
        return s + k <= target <= s + k * n
    return rel
def prod_rel(target, n):
    def rel(*vals):
        p = 1
        k = 0
        for v in vals:
            if v is None:
                k += 1
            else:
                p *= v
        if k == 0:
            return p == target
        return target % p == 0 and target // p <= n ** k
    return rel
def diff_rel(target):
    def rel(a, b):
        return a is None or b is None or abs(a - b) == target
    return rel
def div_rel(target):
    def rel(a, b):
        if a is None or b is None:
            return True
        if a < b:
            a, b = b, a
        return a == b * target
    return rel
def neq(a, b):
    return a != b
def sum_prune(target):
    def prune(doms):
        lo = [min(d) for d in doms]
        hi = [max(d) for d in doms]
        slo = sum(lo)
        shi = sum(hi)
        return [[v for v in d if target - shi + h <= v <= target - slo + l] for d, l, h in zip(doms, lo, hi)]
    return prune
def prod_prune(target):
    def prune(doms):
        lo = [min(d) for d in doms]
        hi = [max(d) for d in doms]
        plo = 1
        phi = 1
        fixed = 1
        for l, h in zip(lo, hi):
            plo *= l
            phi *= h
            if l == h:
                fixed *= l
        out = []
        for d, l, h in zip(doms, lo, hi):
            olo = plo // l
            ohi = phi // h
            of = fixed // l if l == h else fixed
            out.append([v for v in d if target % (v * of) == 0 and v * olo <= target <= v * ohi])
        return out
    return prune
def build_search_representation(data: dict) -> dict:
    n = data["n"]
    variables = [(r, c) for r in range(n) for c in range(n)]
    domains = {v: list(range(1, n + 1)) for v in variables}
    constraints = []
    for i in range(n):
        for j in range(n):
            for k in range(j + 1, n):
                constraints.append({"scope": ((i, j), (i, k)), "rel": neq})
                constraints.append({"scope": ((j, i), (k, i)), "rel": neq})
    for cells, op, target in data["sections"]:
        scope = tuple((r, c) for r, c in cells)
        if len(scope) == 1:
            domains[scope[0]] = [target] if 1 <= target <= n else []
            continue
        if op == "+":
            rel = sum_rel(target, n)
        elif op == "*":
            rel = prod_rel(target, n)
        elif op == "-":
            rel = diff_rel(target)
        else:
            rel = div_rel(target)
        con = {"scope": scope, "rel": rel}
        if len(scope) > 2 and op in "+*":
            con["prune"] = sum_prune(target) if op == "+" else prod_prune(target)
        constraints.append(con)
    return {
        "variables": variables,
        "domain_values": domains.__getitem__,
        "constraints": constraints,
    }
build_csp_representation = build_search_representation
def search(problem: dict):
    variables = list(problem["variables"])
    domain_values = problem["domain_values"]
    index = {v: i for i, v in enumerate(variables)}
    nv = len(variables)
    vals = []
    vid = {}
    dom = []
    for v in variables:
        m = 0
        for x in domain_values(v):
            if x not in vid:
                vid[x] = len(vals)
                vals.append(x)
            m |= 1 << vid[x]
        dom.append(m)
    nk = len(vals)
    full = (1 << nk) - 1
    blist = [tuple(b for b in range(nk) if m >> b & 1) for m in range(1 << nk)]
    comp = [dict() for _ in range(nv)]
    nary = []
    for con in problem["constraints"]:
        scope = tuple(index[v] for v in con["scope"])
        rel = con["rel"]
        if len(scope) == 1:
            x = scope[0]
            dom[x] &= sum(1 << a for a in blist[dom[x]] if rel(vals[a]))
        elif len(scope) == 2:
            x, y = scope
            if y not in comp[x]:
                comp[x][y] = [full] * nk
                comp[y][x] = [full] * nk
            fx = comp[x][y]
            fy = comp[y][x]
            for a in range(nk):
                ma = 0
                for b in range(nk):
                    if rel(vals[a], vals[b]):
                        ma |= 1 << b
                    else:
                        fy[b] &= ~(1 << a)
                fx[a] &= ma
        else:
            nary.append((scope, rel, con.get("prune")))
    if not all(dom):
        return None
    neigh = [tuple(comp[x].items()) for x in range(nv)]
    ac_neigh = [tuple((y, f) for y, f in comp[x].items() if any(f[a] | 1 << a != full for a in range(nk))) for x in range(nv)]
    diff = [set(y for y, f in comp[x].items() if all(not f[a] >> a & 1 for a in range(nk))) for x in range(nv)]
    seen = set()
    cliques = []
    for x in range(nv):
        for y in diff[x]:
            if y < x:
                continue
            cl = [x, y]
            for z in sorted(diff[x] & diff[y]):
                if all(z in diff[w] for w in cl):
                    cl.append(z)
            key = frozenset(cl)
            if len(cl) > 2 and key not in seen:
                seen.add(key)
                cliques.append(tuple(cl))
    clique_of = [[] for _ in range(nv)]
    for qi, cl in enumerate(cliques):
        for x in cl:
            clique_of[x].append(qi)
    nary_of = [[] for _ in range(nv)]
    for ci, con in enumerate(nary):
        for x in con[0]:
            nary_of[x].append(ci)
    tables = []
    for scope, rel, _ in nary:
        k = len(scope)
        rows = []
        cur = [None] * k
        pick = [0] * k
        def enum(i):
            if len(rows) > TABLE_CAP:
                return
            if i == k:
                rows.append(tuple(1 << p for p in pick))
                return
            x = scope[i]
            for a in blist[dom[x]]:
                for j in range(i):
                    f = comp[scope[j]].get(x)
                    if f is not None and not f[pick[j]] >> a & 1:
                        break
                else:
                    cur[i] = vals[a]
                    if rel(*cur):
                        pick[i] = a
                        enum(i + 1)
            cur[i] = None
        enum(0)
        tables.append(rows if len(rows) <= TABLE_CAP else None)
    eager = [tables[ci] is not None or nary[ci][2] is not None for ci in range(len(nary))]
    def revise_nary(d, ci, changed):
        scope, rel, prune = nary[ci]
        t = tables[ci]
        if t is not None:
            k = len(scope)
            sup = [0] * k
            ds = [d[x] for x in scope]
            for row in t:
                for i in range(k):
                    if not ds[i] & row[i]:
                        break
                else:
                    for i in range(k):
                        sup[i] |= row[i]
            for i in range(k):
                if sup[i] != ds[i]:
                    if not sup[i]:
                        return False
                    d[scope[i]] = sup[i]
                    changed.append(scope[i])
            return True
        args = []
        unk = []
        for i, x in enumerate(scope):
            m = d[x]
            if m & (m - 1):
                args.append(None)
                unk.append(i)
            else:
                args.append(vals[m.bit_length() - 1])
        if not unk:
            return rel(*args)
        if prune is not None:
            ds = [d[x] for x in scope]
            res = prune([[vals[a] for a in blist[m]] for m in ds])
            for i, x in enumerate(scope):
                m = 0
                for v in res[i]:
                    m |= 1 << vid[v]
                if m != ds[i]:
                    if not m:
                        return False
                    d[x] = m
                    changed.append(x)
            return True
        for i in unk:
            x = scope[i]
            m = d[x]
            keep = 0
            for a in blist[m]:
                args[i] = vals[a]
                if rel(*args):
                    keep |= 1 << a
            args[i] = None
            if keep != m:
                if not keep:
                    return False
                d[x] = keep
                changed.append(x)
        return True
    def revise_clique(d, qi, changed):
        cl = cliques[qi]
        s1 = 0
        s2 = 0
        for x in cl:
            m = d[x]
            s2 |= s1 & m
            s1 |= m
        c = s1.bit_count()
        if c < len(cl):
            return False
        if c > len(cl):
            return True
        once = s1 & ~s2
        if once:
            for x in cl:
                m = d[x]
                u = m & once
                if u and u != m:
                    if u & (u - 1):
                        return False
                    d[x] = u
                    changed.append(x)
        return True
    wt = [1.0 + len(neigh[x]) + len(nary_of[x]) for x in range(nv)]
    def propagate(d, queue):
        while queue:
            x = queue.pop()
            m = d[x]
            if not m & (m - 1):
                a = m.bit_length() - 1
                for y, f in neigh[x]:
                    my = d[y]
                    ny = my & f[a]
                    if ny != my:
                        if not ny:
                            wt[x] += 1
                            wt[y] += 1
                            return False
                        d[y] = ny
                        queue.append(y)
                for ci in nary_of[x]:
                    if not revise_nary(d, ci, queue):
                        for z in nary[ci][0]:
                            wt[z] += 1
                        return False
            else:
                for y, f in ac_neigh[x]:
                    my = d[y]
                    s = 0
                    for a in blist[m]:
                        s |= f[a]
                    ny = my & s
                    if ny != my:
                        if not ny:
                            wt[x] += 1
                            wt[y] += 1
                            return False
                        d[y] = ny
                        queue.append(y)
                for ci in nary_of[x]:
                    if eager[ci] and not revise_nary(d, ci, queue):
                        for z in nary[ci][0]:
                            wt[z] += 1
                        return False
            for qi in clique_of[x]:
                if not revise_clique(d, qi, queue):
                    for z in cliques[qi]:
                        wt[z] += 1
                    return False
        return True
    budget = [0]
    def backtrack(d):
        best = -1
        bs = 1e18
        for x in range(nv):
            m = d[x]
            if m & (m - 1):
                sc = m.bit_count() / wt[x]
                if sc < bs:
                    bs = sc
                    best = x
        if best < 0:
            return d
        for a in blist[d[best]]:
            nd = d[:]
            nd[best] = 1 << a
            if propagate(nd, [best]):
                r = backtrack(nd)
                if r is not None:
                    return r
            else:
                budget[0] -= 1
                if budget[0] == 0:
                    raise StopIteration
        return None
    d = dom[:]
    if not propagate(d, list(range(nv))):
        return None
    limit = RESTART_BASE
    while True:
        budget[0] = limit
        try:
            d = backtrack(d)
            break
        except StopIteration:
            limit = int(limit * RESTART_GROWTH) + 1
    if d is None:
        return None
    return {variables[x]: vals[d[x].bit_length() - 1] for x in range(nv)}
