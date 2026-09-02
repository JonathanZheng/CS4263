from heapq import heappush, heappop
from collections import deque

# ---------------------------------------------------------------------------
# Cell encoding
#
# A cell's openings are packed into 4 bits: u=1, r=2, d=4, l=8.
# A clockwise rotation sends u -> r -> d -> l -> u, which is exactly a 1-bit
# left rotate inside those 4 bits, so it is a table lookup.
#
# The grid is a `bytes` object of length rows*cols, one byte per cell.  That
# gives O(1) indexing regardless of grid size, a C-speed copy on rotation and
# C-speed hashing.  A nested list cannot be hashed at all, and packing the
# whole grid into one big int makes every read O(grid size) because a Python
# big-int shift has to materialise a shifted copy.
#
# A state is (grid, cell_index).
# ---------------------------------------------------------------------------

_BIT = {"u": 1, "r": 2, "d": 4, "l": 8}
_ROT = [((c << 1) | (c >> 3)) & 15 for c in range(16)]
_ROTB = [bytes((r,)) for r in _ROT]

# Rotating a fully closed or fully open cell is a no-op, so that successor is
# never worth generating.
_ROT_USEFUL = [c not in (0, 15) for c in range(16)]

# Complementary opening for each direction slot (0=u, 1=r, 2=d, 3=l).
_OPP = (4, 8, 1, 2)

# For each of the 16 cell values, the openings it actually has, as
# (direction slot, complementary bit).  Iterating this instead of all four
# directions skips the walls that are not there.
_MOVES = tuple(tuple((i, _OPP[i]) for i in range(4) if c & (1 << i))
               for c in range(16))


def solve(data: dict):
    problem = build_search_representation(data)
    action_path = search(problem)

    return action_path


def build_search_representation(data: dict) -> dict:
    """Build the project-specific informed-search representation.

    Return a dictionary with at least these keys:
    - initial_state: the start state
    - actions(state): iterable of legal actions from state
    - transition(state, action): next state after applying action
    - is_goal(state): whether state is a goal
    - action_cost(state, action, next_state): step cost
    - heuristic(state): numeric estimate from state to a goal

    Extra keys are allowed
    """
    m, n = data["rows"], data["cols"]
    cells = data["cells"]
    move_cost = data["movement_cost"]
    rot_cost = data["rotation_cost"]

    masks = bytearray(m * n)
    for i in range(m):
        row = cells[i]
        base = i * n
        for j in range(n):
            v = 0
            for ch in row[j]:
                v |= _BIT[ch]
            masks[base + j] = v
    grid0 = bytes(masks)

    sr, sc = data["starting_position"]
    initial_state = (grid0, sr * n + sc)

    goal_idx = frozenset(g[0] * n + g[1] for g in data["goals"])

    # Neighbour table for the required API functions:
    # (action, neighbour index, my bit, their bit), bounds already applied.
    nbrs = []
    for i in range(m):
        for j in range(n):
            lst = []
            if i > 0:
                lst.append((1, (i - 1) * n + j, 1, 4))
            if j < n - 1:
                lst.append((2, i * n + j + 1, 2, 8))
            if i < m - 1:
                lst.append((3, (i + 1) * n + j, 4, 1))
            if j > 0:
                lst.append((4, i * n + j - 1, 8, 2))
            nbrs.append(tuple(lst))
    nbrs = tuple(nbrs)

    # ---- heuristic ---------------------------------------------------------
    # Multi-source BFS backwards from every goal, relaxing rotation away: a
    # cell with at least one opening can always be rotated to face a given
    # direction, so only fully closed cells are genuinely impassable.
    #
    # This is O(rows*cols) no matter how many goals there are, unlike a
    # per-node min() over the goal list, or an O(rows*cols*goals) distance
    # table.  It dominates Manhattan distance, since it can never be smaller
    # and is larger wherever the grid forces a detour, so it also expands
    # strictly fewer nodes.
    #
    # Admissible and consistent: every move shifts position by one cell at a
    # cost of exactly move_cost, and a rotation leaves h unchanged at a
    # non-negative cost.  Consistency is what lets the search close a state
    # the first time it is popped.
    dist = [-1] * (m * n)
    q = deque()
    for k in goal_idx:
        if dist[k] == -1:
            dist[k] = 0
            q.append(k)
    while q:
        k = q.popleft()
        nd = dist[k] + 1
        for _a, nk, _mb, _tb in nbrs[k]:
            if dist[nk] == -1 and masks[nk]:
                dist[nk] = nd
                q.append(nk)
    # None marks a cell that provably cannot reach any goal.
    h_table = tuple(d * move_cost if d >= 0 else None for d in dist)

    # Four-slot neighbour table (up, right, down, left) for the hot loop.
    # -1 means either out of bounds or provably unable to reach a goal, so
    # the search never has to test for either again.
    nb4 = []
    for i in range(m):
        for j in range(n):
            slot = [-1, -1, -1, -1]
            if i > 0 and dist[(i - 1) * n + j] >= 0:
                slot[0] = (i - 1) * n + j
            if j < n - 1 and dist[i * n + j + 1] >= 0:
                slot[1] = i * n + j + 1
            if i < m - 1 and dist[(i + 1) * n + j] >= 0:
                slot[2] = (i + 1) * n + j
            if j > 0 and dist[i * n + j - 1] >= 0:
                slot[3] = i * n + j - 1
            nb4.append(tuple(slot))
    nb4 = tuple(nb4)

    # ---- the six required functions ---------------------------------------
    def actions(state):
        grid, idx = state
        cell = grid[idx]
        out = []
        for a, nk, mb, tb in nbrs[idx]:
            # Legal only if this cell opens that way AND the neighbour has the
            # complementary opening facing back across the shared wall.
            if cell & mb and grid[nk] & tb:
                out.append(a)
        if _ROT_USEFUL[cell]:
            out.append(5)
        return out

    def transition(state, action):
        grid, idx = state
        if action == 5:
            return (grid[:idx] + _ROTB[grid[idx]] + grid[idx + 1:], idx)
        for a, nk, _mb, _tb in nbrs[idx]:
            if a == action:
                return (grid, nk)
        raise ValueError("illegal action %r" % (action,))

    def is_goal(state):
        return state[1] in goal_idx

    def action_cost(state, action, next_state):
        return rot_cost if action == 5 else move_cost

    def heuristic(state):
        h = h_table[state[1]]
        return float("inf") if h is None else h

    return {
        "initial_state": initial_state,
        "actions": actions,
        "transition": transition,
        "is_goal": is_goal,
        "action_cost": action_cost,
        "heuristic": heuristic,
        "rows": m,
        "cols": n,
        # Extra key: the same information the six functions above expose, in
        # precomputed form, so search() can run its inner loop without a
        # Python-level call per node.  search() works without it.
        "_tables": (nb4, h_table, goal_idx, move_cost, rot_cost, m * n),
    }


def search(problem: dict):
    """Run the required informed search algorithm.

    This function must work using at least the required problem keys:
    initial_state, actions, transition, is_goal, action_cost, heuristic.
    It must use heuristic(state) to score states.

    Return a list of actions. The solve(data) function is responsible for
    converting this action path into the exact output required by the project.
    """
    tables = problem.get("_tables")
    if tables is None:
        return _search_generic(problem)
    nb4, h_table, goal_idx, move_cost, rot_cost, ncells = tables

    start = problem["initial_state"]
    h0 = h_table[start[1]]
    if h0 is None:
        return ([], -1)

    # A* with a consistent heuristic, so the first time a state is popped its
    # g is already optimal and it can be closed immediately.
    #
    # The state carries the real grid, so every generated move is legal by
    # construction.  Two states count as the same search node when they share
    # (cell index, orientation of the cell being stood on), which is packed
    # into a single int: idx * 16 + orientation.  Integer keys hash and
    # compare far faster than tuples, and let the closed set be a flat
    # bytearray with no hashing at all.
    #
    # parent[i] = (parent node id, action taken); node 0 is the root.
    parent = [(-1, 0)]
    heap = [(h0, 0, 0, start, 0)]
    closed = bytearray(ncells * 16)
    g_best = {}
    tie = 0

    heappush_ = heappush
    heappop_ = heappop
    rotb = _ROTB
    rot_useful = _ROT_USEFUL
    rot = _ROT
    moves = _MOVES
    g_get = g_best.get
    parent_append = parent.append

    while heap:
        _f, neg_g, _t, state, node = heappop_(heap)
        grid, idx = state
        cell = grid[idx]
        key = idx * 16 + cell
        if closed[key]:
            continue
        closed[key] = 1

        if idx in goal_idx:
            path = []
            while node:
                node, a = parent[node]
                path.append(a)
            path.reverse()
            return (path, -neg_g)

        g = -neg_g
        slots = nb4[idx]

        # --- move successors: a move never touches the grid ----------------
        ng = g + move_cost
        neg_ng = -ng
        for i, tb in moves[cell]:
            nk = slots[i]
            if nk >= 0:
                ncell = grid[nk]
                if ncell & tb:
                    nkey = nk * 16 + ncell
                    if closed[nkey]:
                        continue
                    prev = g_get(nkey)
                    if prev is not None and prev <= ng:
                        continue
                    g_best[nkey] = ng
                    parent_append((node, i + 1))
                    tie += 1
                    heappush_(heap, (ng + h_table[nk], neg_ng, tie,
                                     (grid, nk), len(parent) - 1))

        # --- rotation successor: stays put, rewrites one byte of the grid ---
        if rot_useful[cell]:
            rg = g + rot_cost
            nkey = idx * 16 + rot[cell]
            if not closed[nkey]:
                prev = g_get(nkey)
                if prev is None or prev > rg:
                    g_best[nkey] = rg
                    parent_append((node, 5))
                    tie += 1
                    heappush_(heap,
                              (rg + h_table[idx], -rg, tie,
                               (grid[:idx] + rotb[cell] + grid[idx + 1:], idx),
                               len(parent) - 1))

    return ([], -1)


def _search_generic(problem: dict):
    """A* using only the six required problem keys.

    Kept so search() still works if handed a problem dictionary built by
    something other than build_search_representation above.
    """
    actions = problem["actions"]
    transition = problem["transition"]
    is_goal = problem["is_goal"]
    action_cost = problem["action_cost"]
    heuristic = problem["heuristic"]

    start = problem["initial_state"]
    parent = [(-1, 0)]
    heap = [(heuristic(start), 0, 0, start, 0)]
    closed = set()
    tie = 0

    while heap:
        _f, neg_g, _t, state, node = heappop(heap)
        grid, idx = state
        key = (idx, grid[idx])
        if key in closed:
            continue
        closed.add(key)

        if is_goal(state):
            path = []
            while node:
                node, a = parent[node]
                path.append(a)
            path.reverse()
            return (path, -neg_g)

        g = -neg_g
        for a in actions(state):
            ns = transition(state, a)
            if (ns[1], ns[0][ns[1]]) in closed:
                continue
            ng = g + action_cost(state, a, ns)
            h = heuristic(ns)
            if h == float("inf"):
                continue
            parent.append((node, a))
            tie += 1
            heappush(heap, (ng + h, -ng, tie, ns, len(parent) - 1))

    return ([], -1)
