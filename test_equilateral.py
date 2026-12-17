import math

from Runge_kutta import Planet, simulate


def test_equilateral():
    # Same construction as Runge_kutta.py:166-168: an equilateral
    # triangle (side sqrt(2)) of unequal masses. The equilateral
    # symmetry is exact in exact arithmetic at any timestep, so this
    # is a dt-independent check of the integrator's structure rather
    # than its accuracy.
    planet_A = Planet(1, 1, 2, 0.1, "red", 1, 0, 1, 0)
    planet_B = Planet(1, 2, 1, 0.1, "green", 3, 1, 0, 0)
    planet_C = Planet(2, 1, 1, 0.1, "blue", 4, 0, 0, 1)
    planets = [planet_A, planet_B, planet_C]

    dt = 0.05
    steps = 20  # steps * dt == 1.0
    for _ in range(steps):
        simulate(planets, dt, "runge_kutta")

    def separation(p1, p2):
        return math.sqrt(
            (p1.x - p2.x) ** 2 + (p1.y - p2.y) ** 2 + (p1.z - p2.z) ** 2
        )

    seps = [
        separation(planet_A, planet_B),
        separation(planet_A, planet_C),
        separation(planet_B, planet_C),
    ]
    spread = max(seps) - min(seps)
    print(f"equilateral spread at t=1.0: {spread:.3e}")
    assert spread < 1e-9


if __name__ == "__main__":
    test_equilateral()
