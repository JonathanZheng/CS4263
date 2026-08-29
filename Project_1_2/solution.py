from heapq import heappush, heappop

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
    d = {
        "u": [1, 0, 0, 0], "d": [0, 0, 1, 0], "l": [0, 0, 0, 1], "r": [0, 1, 0, 0],
        "ud": [1, 0, 1, 0], "ul": [1, 0, 0, 1], "ur": [1, 1, 0, 0], "dl": [0, 0, 1, 1], "dr": [0, 1, 1, 0], "lr": [0, 1, 0, 1], 
        "udl": [1, 0, 1, 1], "udr": [1, 1, 1, 0], "ulr": [1, 1, 0, 1], "dlr": [0, 1, 1, 1],
        "udlr": [1, 1, 1, 1],
    }

    m, n = data["rows"], data["cols"]
    grid = [[0] * n for _ in range(m)]
    for i in range(m):
        for j in range(n):
            grid[i][j] = d[data["cells"][i][j]]

    initial_state = (grid, tuple(data["starting_position"]))

    def actions(state):
        grid, pos = state
        x, y = pos
        dir = [(-1, 0), (0, 1), (1, 0), (0, -1)]
        ans = []
        actionLst = grid[pos[0]][pos[1]]
        for i in range(4):
            if actionLst[i]:
                X, Y = x + dir[i][0], y + dir[i][1]
                if X >= 0 and Y >= 0 and X < m and Y < n and grid[X][Y][(i+2) % 4]:
                    ans.append(i+1)
        return ans + [5]
        
    def transition(state, action):
        action_map = [None, (-1, 0), (0, 1), (1, 0), (0, -1)]
        prev_grid, pos = state

        if action < 5:
            return (prev_grid, (pos[0] + action_map[action][0], pos[1] + action_map[action][1]))
        else:
            grid = prev_grid.copy()
            grid[pos[0]] = prev_grid[pos[0]].copy()
            temp = prev_grid[pos[0]][pos[1]]
            temp = [temp[-1]] + temp[:3]
            grid[pos[0]][pos[1]] = temp
            return (grid, pos)

    def is_goal(state):
        return list(state[1]) in data["goals"]    

    def action_cost(state, action, next_state):
        return data["movement_cost"] if action < 5 else data["rotation_cost"]

    def heuristic(state):
        r, c = state[1]
        return min(abs(r - gr) + abs(c - gc) for gr, gc in data["goals"]) * data["movement_cost"]
    
    return {
        "initial_state": initial_state,
        "actions": actions,
        "transition": transition,
        "is_goal": is_goal,
        "action_cost": action_cost,
        "heuristic": heuristic,
        "rows": data["rows"],
        "cols": data["cols"],
    }

def search(problem: dict):
    """Run the required informed search algorithm.

    This function must work using at least the required problem keys:
    initial_state, actions, transition, is_goal, action_cost, heuristic.
    It must use heuristic(state) to score states.

    Return a list of actions. The solve(data) function is responsible for
    converting this action path into the exact output required by the project.
    """
    actions, transition, is_goal, action_cost, heuristic = problem["actions"], problem["transition"], problem["is_goal"], problem["action_cost"], problem["heuristic"]
    dir = [None, (-1, 0), (0, 1), (1, 0), (0, -1), (0,0)]
    visited = set()
    h = []
    counter = 0
    heappush(h, (0, 0, counter, problem["initial_state"], []))
    m, n = problem["rows"], problem["cols"]
    while h:
        estimate, neg_curr_cost, counter, state, path = heappop(h)
        grid, pos = state
        curr_cost = -neg_curr_cost
        if is_goal(state):
            return (path, curr_cost)
        actionLst = actions(state)
        ori = tuple(grid[pos[0]][pos[1]])
        if (pos, ori) in visited:
            continue
        visited.add((pos, ori))
        for a in actionLst:
            new_state = transition(state, a)
            new_curr_cost = curr_cost + action_cost(state, a, new_state)
            counter += 1
            heappush(h, (heuristic(new_state) + new_curr_cost, -new_curr_cost, counter, new_state, path + [a]))
    
    return ([], -1)
