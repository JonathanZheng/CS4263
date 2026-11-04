# ===== LOCKED (do not edit) =================================================

from logic import Environment, KnowledgeBase, pretty
import environment


def solve(data):
    env = Environment(data)
    answer = run_agent(env)
    return {"answer": answer, "episode": env.result()}



# ===== YOUR CODE (everything below is your Coursemology submission) =========
from collections import deque


def run_agent(env: Environment) -> list[[tuple[int, int]]]:
    config = env.config
    rows, cols = config["rows"], config["cols"]
    kb = KnowledgeBase()
    gold = []

    def neighbours(r, c):
        return [
            (r + dr, c + dc)
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1))
            if 0 <= r + dr < rows and 0 <= c + dc < cols
        ]

    def name(prefix, cell):
        return f"{prefix}_{cell[0]}_{cell[1]}"

    visited = set()
    frontier = set()
    unknown = []
    safe = deque()
    anchor = None
    paired = set()

    def add_uniqueness(cell):
        for other in anchor:
            if other != cell and frozenset((cell, other)) not in paired:
                paired.add(frozenset((cell, other)))
                kb.tell(f"~({name('W', cell)} & {name('W', other)})")

    def perceive(cell, percept):
        nonlocal anchor
        visited.add(cell)
        frontier.discard(cell)
        kb.tell(f"~{name('P', cell)} & ~{name('W', cell)}")
        around = neighbours(*cell)
        pits = " | ".join(name("P", n) for n in around)
        wumpi = " | ".join(name("W", n) for n in around)
        kb.tell(f"{name('B', cell)} <=> ({pits})")
        kb.tell(f"{name('S', cell)} <=> ({wumpi})")
        kb.tell(name("B", cell) if percept["breeze"] else f"~{name('B', cell)}")
        kb.tell(name("S", cell) if percept["stench"] else f"~{name('S', cell)}")
        if percept["glitter"]:
            kb.tell(name("G", cell))
            gold.append(cell)
        for n in around:
            if n not in visited and n not in frontier:
                frontier.add(n)
                unknown.append(n)
                kb.tell(f"~({name('P', n)} & {name('W', n)})")
                if anchor is not None:
                    add_uniqueness(n)
        if percept["stench"] and anchor is None:
            anchor = around
            for n in frontier:
                add_uniqueness(n)

    def prove_safe():
        still_unknown = []
        for cell in unknown:
            if cell in visited:
                continue
            if kb.ask(f"~{name('P', cell)} & ~{name('W', cell)}"):
                kb.tell(f"~{name('P', cell)}")
                kb.tell(f"~{name('W', cell)}")
                safe.append(cell)
            else:
                still_unknown.append(cell)
        unknown[:] = still_unknown

    percept = env.get_percept()
    perceive((0, 0), percept)
    while not percept["is_terminal"]:
        while safe and safe[0] in visited:
            safe.popleft()
        if not safe:
            prove_safe()
            if not safe:
                break
            continue
        r, c = safe.popleft()
        env.act("move", r, c)
        percept = env.get_percept()
        perceive((r, c), percept)

    return gold
