# Reference — 3 Body Problem Simulation

**State as of 2026-12-17: early-stage, single working file, no tests, integrator broken.**
Verdict: REVIVE (fourth consecutive — see `todo.md` for the condition attached).

## What this is

A 3D gravitational N-body simulation in plain Python + `math`, animated with
matplotlib's `FuncAnimation`. One real source file. Nine commits total, five of which are
automated review notes.

## Layout

| File | Lines | State |
|---|---|---|
| `Runge_kutta.py` | 188 | The project. Planet class, Newtonian force, RK4 step, 3D animation. |
| `formulas.py` | 46 | Dead. Earlier draft; duplicate `Planet`, stub RK functions, prints on import, `G = 6.67e-11`. |
| `matplotlib_guide.py` | 17 | Dead. Scratch notes on 3D axes. |
| `Position_Vector_Subtraction.java` | 49 | Dead. Unused Java vector arithmetic. |
| `requirements.txt` | 1 | `matplotlib`, unpinned. |

The three dead files have not been touched since the initial commit.

## How to run

```bash
pip install -r requirements.txt
python3 Runge_kutta.py
```

Since `3cb6760` the demo is behind `if __name__ == "__main__"` and the matplotlib imports
live inside `main()`, so `import Runge_kutta` works headless with no matplotlib installed
— which is how all physics measurement in these reviews is done. matplotlib is **not**
installed in the review environment, so the animation itself has never been viewed by an
automated review; every claim here comes from running the physics directly.

## Conventions

- `G = 1.0` (`Runge_kutta.py:35`), set by `10dd819`. The file's own header comment
  (`:3`) wishes for SI units; the repo went the other way and nobody wrote that down.
  The `earth`/`mars` bodies at `:169-170` are SI leftovers and are unused.
- Units are dimensionless throughout; `dt = 0.01` hardcoded in `animate` (`:124`).
- Each `Planet` accumulates its full trail in `orbit_rk`; `animate` redraws all of it
  every frame.

## Known state of the physics

Measured on HEAD today, not inherited:

- **The integrator is first-order, not 4th-order.** Observed convergence order of the
  energy drift is 1.0–1.4 against a textbook RK4's 5.0. On the figure-eight at dt=0.001:
  closure 4.56e-02, relative energy drift 7.96e-03. Cause is an off-by-one in the stage
  pairing at `:60-104`.
- **Momentum is not conserved.** `simulate` (`:119-121`) advances bodies one at a time,
  so each sees its predecessors already moved. On the demo config at dt=0.01, t=1.0,
  momentum drift is 3.89e+01 against `|P₀| = 5.0990` — larger than the momentum itself.
- `update_position` (`:22-25`) and `update_velocity` (`:27-33`) are dead — zero call
  sites. The `method` parameter (`:119, 123`) is never read.
- No softening in `gravitational_force` (`:37-47`): coincident bodies raise
  `ZeroDivisionError`. Not reached by the bundled demo, which survives to t=40.
- **No tests exist.** This is the root cause of the repeat failures: `bf77315` verified
  itself on a single free body at zero force, where any stage weighting passes.

## The bundled demo configuration

`Runge_kutta.py:166-168` is a **Lagrange equilateral homographic solution** — three
bodies on an equilateral triangle (pair separations all 1.41421 at t=0), which is an
exact solution for arbitrary masses, so the 1/3/4 split does not break it. Correctly
integrated, the triangle stays equilateral to machine epsilon while pulsating (AB: 1.414
→ 1.131 → 0.690 → 1.501 → 0.390 → 1.003 at t = 0…8).

Masses 1/3/4 give `(m₁m₂+m₁m₃+m₂m₃)/(Σm)² = 19/64 = 0.297`, far above the Gascheau bound
of `1/27`, so the configuration is linearly unstable and rounding error grows out of it
at λ ≈ 3.5 (one order of magnitude per 0.66 time units; O(1) by t≈10). That makes the
demo a ready-made Lyapunov-exponent experiment — the thing the header comment at `:7`
asks for.

Two earlier reviews disagreed about this. 2026-11-01 called it bounded and symmetric
(right); 2026-12-02 retracted that and called it a disruption (wrong — it measured with
the sequential-stepping bug still present, which destroys the symmetry well before
physics does).
