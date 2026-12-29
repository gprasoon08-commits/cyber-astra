"""Prototype policy. Points express concern, never a statistical probability."""
WEIGHTS = {"reputation": 20, "shared": 25, "lost_money": 30, "request": 15, "ongoing": 10}
SUSPICIOUS = 10
BANDS = ((75, "CRITICAL"), (50, "HIGH"), (25, "MEDIUM"), (0, "LOW"))


def band(points: int):
    if type(points) is not int or not 0 <= points <= 100:
        raise ValueError("Expected integer points from 0 to 100")
    return next(name for minimum, name in BANDS if points >= minimum)
