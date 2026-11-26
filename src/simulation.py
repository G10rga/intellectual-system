"""Small synthetic retention environment used by the notebook and the demo."""
from random import Random

STATES = ("low", "medium", "high")
ACTIONS = ("discount", "message", "skip")
INITIAL_STATE = "medium"
COSTS = {"discount": 0.20, "message": 0.05, "skip": 0.0}
RETENTION = {
    "low": {"discount": 0.98, "message": 0.96, "skip": 0.94},
    "medium": {"discount": 0.90, "message": 0.84, "skip": 0.70},
    "high": {"discount": 0.74, "message": 0.60, "skip": 0.38},
}
ALPHA = 0.20
GAMMA = 0.85


def empty_values():
    return {state: dict.fromkeys(ACTIONS, 0.0) for state in STATES}


def outcome_reward(action, retained):
    return (1.0 if retained else -1.0) - COSTS[action]


def retained_state(state, action):
    direction = 1 if action == "skip" else -1
    index = max(0, min(len(STATES) - 1, STATES.index(state) + direction))
    return STATES[index]


def action_outlook(state, action):
    """Return both outcome probabilities and their mean immediate reward."""
    stay = RETENTION[state][action]
    leave = 1.0 - stay
    return {
        "stay": stay,
        "leave": leave,
        "cost": COSTS[action],
        "state_if_retained": retained_state(state, action),
        "expected_reward": stay * outcome_reward(action, True) + leave * outcome_reward(action, False),
    }


def step(values, state, action, draw):
    """Apply one Q-learning update; draw is a uniform sample in [0, 1)."""
    retained = draw < RETENTION[state][action]
    next_state = retained_state(state, action) if retained else None
    reward = outcome_reward(action, retained)
    old = values[state][action]
    future = max(values[next_state].values()) if next_state is not None else 0.0
    updated = old + ALPHA * (reward + GAMMA * future - old)
    values[state][action] = updated
    return {
        "state": state, "action": action, "retained": retained, "next_state": next_state,
        "reward": reward, "old": old, "future": future, "updated": updated,
    }


def learn(episodes=3000, max_steps=30, seed=42):
    rng = Random(seed)
    values = empty_values()
    trace = []
    for episode in range(1, episodes + 1):
        state = INITIAL_STATE
        epsilon = max(0.10, 1 / (1 + episode / 200))
        for turn in range(1, max_steps + 1):
            if rng.random() < epsilon:
                action = rng.choice(ACTIONS)
            else:
                best = max(values[state].values())
                action = rng.choice([a for a in ACTIONS if values[state][a] == best])
            result = step(values, state, action, rng.random())
            if len(trace) < 10:
                trace.append({"episode": episode, "turn": turn, **result})
            state = result["next_state"]
            if state is None:
                break
    return values, trace
