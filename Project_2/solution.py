def solve(data: dict):
    problem = build_csp_representation(data)
    assignment = search(problem)

    # Convert the assignment into the exact output format required by this
    # project. The required output may be a list of variable/value pairs, a
    # grid, or another JSON-serialisable structure; an unsatisfiable case
    # (assignment is None) usually maps to null.
    raise NotImplementedError


def build_csp_representation(data: dict) -> dict:
    """Build the project-specific CSP representation.

    Return a dictionary with at least these keys:
    - variables: sequence of hashable variable identifiers in a stable order
    - domain_values(variable): candidate values for that variable, in a
      stable order
    - constraints: sequence of {"scope": (variables...), "rel": callable}
      entries where rel takes one value per scope variable (in scope order)
      and returns whether the constraint is satisfied

    Extra keys are allowed
    """
    raise NotImplementedError


def search(problem: dict):
    """Run backtracking search over the CSP.

    This function must work using at least the required problem keys:
    variables, domain_values, constraints. Derive any indexes you need from
    them once at the start - for example constraints grouped by variable, so
    consistency checks only visit the constraints touching the variable just
    assigned.

    Return a dictionary mapping every variable to a domain value that
    satisfies all constraints, or None when no such assignment exists. The
    solve(data) function is responsible for converting the assignment into
    the exact output required by the project.
    """
    raise NotImplementedError
