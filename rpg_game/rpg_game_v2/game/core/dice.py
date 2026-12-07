"""Nguồn ngẫu nhiên và đồng hồ dùng chung. Test thay `rng.seed(...)`, `dice.clock` hoặc `dice.chance` ở đây."""
import random
import time

rng = random.Random()
clock = time.time


def chance(p):
    """True với xác suất p phần trăm."""
    return rng.random() * 100 < p

