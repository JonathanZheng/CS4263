from collections import deque

def solve(data: dict):
    problem = build_search_representation(data)
    action_path = search(problem)
    
    # Convert the path into the exact output format required by this
    # project. The required output may be a path, a cost, a list of
    # states/actions, or another JSON-serialisable structure.
    return action_path

def build_search_representation(data: dict) -> dict:
    """Build the project-specific search representation.

    Return a dictionary with at least these keys:
    - initial_state: the start state
    - actions(state): iterable of legal actions from state
    - transition(state, action): next state after applying action
    - is_goal(state): whether state is a goal
    - action_cost(state, action, next_state): step cost

    Extra keys are allowed
    """
    def actions(state): # return list of tuples to pop the bubble
        grid = [x.copy() for x in state]
        m, n = len(grid), len(grid[0])
        ans = []
        visited = set()
        dir = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        q = deque()

        def bfs(i, j, target):
            count = 1
            while q:
                x, y = q.popleft()
                for dx, dy in dir:
                    X, Y = x+dx, y+dy
                    if (X, Y) not in visited and X >= 0 and Y >= 0 and X < m and Y < n and grid[X][Y] == target:
                        count += 1
                        visited.add((X, Y))
                        q.append((X, Y))
            if count >= 3:
                ans.append((i, j))

        for i in range(m):
            for j in range(n):
                if grid[i][j] and (i, j) not in visited:
                    q.append((i, j))
                    visited.add((i, j))
                    bfs(i, j, grid[i][j])
                    
        return ans

    def transition(state, action):
        grid = [x.copy() for x in state]
        m, n = len(grid), len(grid[0])
        target = grid[action[0]][action[1]]
        dir = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        q = deque()
        q.append(action)
        grid[action[0]][action[1]] = 0

        while q:
            x, y = q.popleft()
            for dx, dy in dir:
                X, Y = x+dx, y+dy
                if X >= 0 and Y >= 0 and X < m and Y < n and grid[X][Y] == target:
                    q.append((X, Y))
                    grid[X][Y] = 0

        mat = [list(row) for row in zip(*grid[::-1])] # rotate 90 clock
        for row in range(n): # n columns m rows
            lst = mat[row]
            j = 0
            for i in range(m):
                if lst[i]:
                    lst[i], lst[j] = lst[j], lst[i]
                    j += 1
        ans = [list(row) for row in zip(*mat)][::-1] # rotate 90 anticlock
        return ans

    def is_goal(state):
        m, n = len(state), len(state[0])
        for i in range(m):
            for j in range(n):
                if state[i][j]:
                    return False
        return True

    return {
        "initial_state": data["grid"],
        "actions": actions,
        "transition": transition,
        "is_goal": is_goal,
        "action_cost": 0
    }

def search(problem: dict):
    """Run the required uninformed search algorithm.

    This function must work using at least the required problem keys:
    initial_state, actions, transition, is_goal, action_cost.

    Return a list of actions. The solve(data) function is responsible for
    converting this action path into the exact output required by the project.
    """
    actions, transition, is_goal = problem["actions"], problem["transition"], problem["is_goal"]

    if is_goal(problem["initial_state"]):
        return []
    
    q = deque()
    q.append((problem, []))
    visited = {tuple(map(tuple, problem["initial_state"]))}
    while q:
        d, lst = q.popleft()
        state = d["initial_state"]
        actionLst = d["actions"](state)
        if actionLst:
            for action in actionLst:
                new_state = d["transition"](state, action)
                if is_goal(new_state):
                    return lst + [action]
                elif tuple(map(tuple, new_state)) not in visited:
                    visited.add(tuple(map(tuple, new_state)))
                    q.append((
                        {
                            "initial_state": new_state,
                            "actions": actions,
                            "transition": transition,
                            "is_goal": is_goal,
                            "action_cost": 0
        
                        },
                        lst + [action]
                    ))

    return None