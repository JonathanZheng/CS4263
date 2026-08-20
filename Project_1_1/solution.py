import functools

def solve(data: dict):
    problem = build_search_representation(data)
    action_path = search(problem)

    # Convert the path into the exact output format required by this
    # project. The required output may be a path, a cost, a list of
    # states/actions, or another JSON-serialisable structure.
    raise NotImplementedError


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
    raise NotImplementedError


def search(problem: dict):
    """Run the required uninformed search algorithm.

    This function must work using at least the required problem keys:
    initial_state, actions, transition, is_goal, action_cost.

    Return a list of actions. The solve(data) function is responsible for
    converting this action path into the exact output required by the project.
    """
    raise NotImplementedError
