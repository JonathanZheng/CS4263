# ===== LOCKED (do not edit) =================================================

from logic import Environment, KnowledgeBase, pretty
import environment


def solve(data):
    env = Environment(data)
    answer = run_agent(env)
    return {"answer": answer, "episode": env.result()}



# ===== YOUR CODE (everything below is your Coursemology submission) =========
from pprint import pprint


def run_agent(env: Environment) -> list[[tuple[int, int]]]:

    raise NotImplementedError
