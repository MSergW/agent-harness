"""Small executable model of the hold/echo incident. No network or workers."""
from collections import deque


def gateway(event):
    return ["held"] if event == "hold" else []


def simulate(already_held, peer, action):
    pending = deque([action])
    sends = 0
    held = False
    while pending and sends < 10:
        event = pending.popleft()
        if event == "held" and already_held(held):
            continue
        held = True
        sends += 1
        pending.extend(peer("hold" if event == "held" else event))
    return sends, bool(pending)


if __name__ == "__main__":
    for variant, done in [("before", lambda held: False), ("after", lambda held: held)]:
        for peer, send in [("stub", lambda event: []), ("echo", gateway)]:
            for action in ["call", "hold"]:
                outcome = simulate(done, send, action)
                print(variant, peer, action, outcome)
                loop = (variant, peer, action) == ("before", "echo", "hold")
                expected = (10, True) if loop else (1, False)
                if outcome != expected:
                    raise AssertionError((variant, peer, action, expected, outcome))
