from functools import cache

def solve(data: dict):
    problem = build_search_representation(data)
    return search(problem)


def build_search_representation(data: dict) -> dict:
    def actions(state):
        m, n = data["rows"], data["cols"]

        isPlayer1, pos1, pos2, visited = state
        if not isPlayer1:
            pos1, pos2 = pos2, pos1
        x, y = pos1
        move_dir = [(1, 0), (0, 1), (-1, 0), (0, -1)]
        remove_dir = [(1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1)]
        ans = []
        for dx, dy in move_dir:
            X, Y = x + dx, y + dy
            if X >= 0 and X < m and Y >= 0 and Y < n and (X, Y) not in visited and (X, Y) != pos2:
                for ddx, ddy in remove_dir:
                    rx, ry = X + ddx, Y + ddy
                    if rx >= 0 and rx < m and ry >= 0 and ry < n and (rx, ry) not in visited and (rx, ry) != pos2:
                        ans.append(((X, Y), (rx, ry)))
        return ans

    def transition(state, action):
        isPlayer1, pos1, pos2, visited = state
        move, removed = action
        if isPlayer1:
            return (False, move, pos2, visited | {removed})
        else:
            return (True, pos1, move, visited | {removed})

    def is_terminal(state):
        return not actions(state)

    def utility(state):
        return -1 if state[0] else 1

    return {
        "initial_state": ( # isPlayer1, pos1, pos2, visited
            True,
            tuple(data["starting_positions"][0]),
            tuple(data["starting_positions"][1]),
            frozenset(tuple(cell) for cell in data["removed_cells"])
        ),
        "actions": actions,
        "transition": transition,
        "is_terminal": is_terminal,
        "utility": utility
    }


def search(problem: dict):
    minimax.cache_clear()
    state = problem["initial_state"]
    actions, transition = problem["actions"], problem["transition"]
    is_terminal, utility = problem["is_terminal"], problem["utility"]
    path = []
    while not is_terminal(state):
        target = 1 if state[0] else -1
        acts = actions(state)
        best = next((a for a in acts if minimax(transition(state, a), actions, transition, is_terminal, utility) == target), acts[0])
        path.append(best)
        state = transition(state, best)
    return path


@cache
def minimax(state, actions, transition, is_terminal, utility):
    if is_terminal(state):
        return utility(state)

    acts = actions(state)
    if state[0]:
        return 1 if any(minimax(transition(state, a), actions, transition, is_terminal, utility) == 1 for a in acts) else -1
    else:
        return -1 if any(minimax(transition(state, a), actions, transition, is_terminal, utility) == -1 for a in acts) else 1
