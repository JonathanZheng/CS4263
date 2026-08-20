"""Grader-style verifier for Project 1.1.

Replays each returned path against an INDEPENDENT implementation of the rules
in the PDF (group = >=3 same colour, 4-adjacent; gravity per column, downward).
Does not use anything from solution.py except solve().

  python3 verify.py            # verify solution.py as it is on disk
"""
import json, os, signal, sys, types
from collections import deque

SRC  = "/Users/jonathan/CS4263/Project_1_1/solution.py"
BASE = "/Users/jonathan/CS4263/Project_1_1/CS4263 [2610] Project 1.1 - Test Cases"
LIMIT = 20

# ---- independent rules implementation -------------------------------------
def group_at(grid, r, c):
    """Connected same-colour component containing (r,c), or None if empty cell."""
    colour = grid[r][c]
    if colour == 0:
        return None
    rows, cols = len(grid), len(grid[0])
    seen, q = {(r, c)}, deque([(r, c)])
    while q:
        y, x = q.popleft()
        for dy, dx in ((-1,0),(1,0),(0,-1),(0,1)):
            ny, nx = y+dy, x+dx
            if 0 <= ny < rows and 0 <= nx < cols and (ny,nx) not in seen and grid[ny][nx] == colour:
                seen.add((ny,nx)); q.append((ny,nx))
    return seen

def apply_pop(grid, r, c):
    """Pop the group at (r,c) and apply gravity. Returns (new_grid, size) or (None, reason)."""
    rows, cols = len(grid), len(grid[0])
    if not (0 <= r < rows and 0 <= c < cols):
        return None, f"({r},{c}) out of bounds"
    g = group_at(grid, r, c)
    if g is None:
        return None, f"({r},{c}) is an empty cell"
    if len(g) < 3:
        return None, f"({r},{c}) group has only {len(g)} bubble(s), needs >=3"
    new = [[0]*cols for _ in range(rows)]
    for x in range(cols):                       # gravity: per column, downward
        col = [grid[y][x] for y in range(rows) if (y,x) not in g and grid[y][x] != 0]
        for k, v in enumerate(col):
            new[rows-len(col)+k][x] = v
    return new, len(g)

def cleared(grid):
    return all(v == 0 for row in grid for v in row)

# ---- load solution --------------------------------------------------------
src = open(SRC).read()
sol = types.ModuleType("sol")
exec(compile(src, SRC, "exec"), sol.__dict__)

def on_alarm(*a): raise TimeoutError(f"exceeded {LIMIT}s")
signal.signal(signal.SIGALRM, on_alarm)

# ---- verify ---------------------------------------------------------------
ok = bad = 0
for name in sorted(os.listdir(os.path.join(BASE, "input"))):
    data = json.load(open(os.path.join(BASE, "input", name)))
    ref  = json.load(open(os.path.join(BASE, "output", name)))
    signal.alarm(LIMIT)
    try:
        got = sol.solve(data)
        signal.alarm(0)
    except Exception as e:
        signal.alarm(0)
        print(f"{name:16} REJECT  raised {type(e).__name__}: {e}"); bad += 1; continue

    if got is None:
        if ref is None:
            print(f"{name:16} ok      None (unsolvable), matches reference"); ok += 1
        else:
            print(f"{name:16} REJECT  returned None but a {len(ref)}-move solution exists"); bad += 1
        continue

    if ref is None:
        print(f"{name:16} REJECT  returned a path but the grid is unsolvable"); bad += 1; continue

    grid, err, popped = data["grid"], None, 0
    for step, a in enumerate(got):
        try:
            r, c = a
        except Exception:
            err = f"move {step} is not a (row,col) pair: {a!r}"; break
        grid, info = apply_pop(grid, r, c)
        if grid is None:
            err = f"move {step}: {info}"; break
        popped += info
    if err is None and not cleared(grid):
        err = f"grid not cleared after {len(got)} moves"
    if err:
        print(f"{name:16} REJECT  {err}"); bad += 1
    else:
        opt = "optimal" if len(got) == len(ref) else f"len {len(got)} vs reference {len(ref)}"
        exact = "exact match" if [list(x) for x in got] == ref else "alternative path"
        print(f"{name:16} ok      cleared in {len(got):2} moves ({popped} bubbles) | {opt} | {exact}"); ok += 1

print(f"\n{ok} accepted, {bad} rejected, out of {ok+bad}")
