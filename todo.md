# TODOs — 3 Body Problem Simulation

**Verdict 2026-12-02: REVIVE** — third consecutive REVIVE, but with a *changed plan*,
because the last two attempts both shipped and both failed to fix the physics.

## Read this before touching anything

The 2026-11-01 review ranked "fix `runge_kutta_step`" first. The doer implemented it
(`bf77315`) and its commit message claims the 1.5× overshoot was eliminated. **The
overshoot is gone, but the integrator is still first-order.** Re-measured from scratch
today against a textbook RK4 reference on the Chenciner–Montgomery figure-eight:

| dt | closure (repo, as shipped) | energy drift (repo) | closure (correct RK4) | energy drift (correct) |
|---|---|---|---|---|
| 0.02 | 9.12e-01 | 24.1% | 7.52e-03 | 8.4e-08 |
| 0.01 | 4.67e-01 | 9.24% | 5.20e-03 | 2.6e-09 |
| 0.005 | 2.29e-01 | 4.20% | 1.16e-03 | 8.2e-11 |
| 0.001 | 4.56e-02 | **0.80%** | 1.09e-04 | 1.6e-14 |

Observed convergence order of the energy drift: **repo ≈ 1.1–1.4**, correct RK4 ≈ 5.0.
The previous TODO predicted 1.3e-03 closure / 2.8e-10 drift for exactly this fix. The
real post-fix numbers are 4.6e-02 and 8.0e-03 — **seven orders of magnitude off on
energy.** Don't trust the old table; the one above is measured on HEAD.

Why it keeps happening: **there is no test in this repo, so a wrong fix is
indistinguishable from a right one.** `bf77315` "verified" itself with a single free body
at zero force, where the stage weights sum to 6 either way and *any* weighting passes.
So task 1 below is the test, not the fix. That ordering is the actual change this review
is making.

---

### 1. `[QUICK WIN ~15min]` Guard the demo behind `__main__` — `Runge_kutta.py:163-184`

Lines 163-184 build planets, create a figure, start `FuncAnimation` and call `plt.show()`
**at module import time**. Consequence: you cannot `import Runge_kutta` to test the
physics without matplotlib installed and a display attached. To measure anything today I
had to inject a fake `matplotlib` into `sys.modules` first — matplotlib is not installed
in this environment at all, so `python Runge_kutta.py` currently dies on
`ModuleNotFoundError` at line 2 before reaching any physics.

Wrap lines 163-184 in `if __name__ == "__main__":` and move the matplotlib imports
(lines 2-3) inside a `main()`. Also drop the duplicate `plt.show()` — it is called at
both line 182 and line 184; the second is a no-op.

This is 15 minutes, it is visible progress, and it is a hard prerequisite for task 2.

### 2. `[TEST]` Add `test_figure_eight.py` with today's numbers as the baseline

Standalone script, no pytest needed, no matplotlib needed once task 1 lands. G=1, all
masses 1, period **T = 6.32591398**:

```
body0 pos (0.97000436, -0.24308753, 0)   vel (0.46620369, 0.43236573, 0)
body1 pos (-0.97000436, 0.24308753, 0)   vel (0.46620369, 0.43236573, 0)
body2 pos (0, 0, 0)                      vel (-0.93240737, -0.86473146, 0)
```

Integrate one period at dt=0.001, then assert and *print* three numbers: max per-body
closure distance, relative energy drift, and momentum drift.

Thresholds, measured today rather than guessed:

| state | closure | energy drift | momentum drift |
|---|---|---|---|
| HEAD today | 4.56e-02 | 7.96e-03 | 9.5e-05 |
| after task 3 | 1.28e-03 | 9.3e-15 | 3.5e-02 |
| after tasks 3+4 | 1.09e-04 | 1.6e-14 | 6.8e-15 |

So: `closure < 5e-3` and `energy_drift < 1e-12` pass after task 3 and fail on HEAD —
that is the gate you want. Add `momentum_drift < 1e-12` only *after* task 4; it fails
with task 3 alone. Write the HEAD numbers into the file as a comment so the next person
can see at a glance whether they moved.

Note: the figure-eight is planar (z=0), so it renders as a flat ribbon in the 3D axes.
Fine for a test; if you make it the demo, set `ax.view_init(elev=90, azim=-90)`.

### 3. `[BUG]` The stage pairing is off by one — `Runge_kutta.py:62-106`

This is the actual root cause, and it is why the last two fixes missed.

The code updates the velocity for a stage and *then* captures it as that stage's
velocity. So the names are shifted one slot:

- line 68 `v1` = `v0 + k1·dt/2` — that is RK4's **stage-2** velocity, not stage 1
- line 82 `v2` = `v0 + k2·dt/2` — stage **3**
- line 96 `v3` = `v0 + k3·dt` — stage **4**
- line 102 `v4` = the final RK4-averaged velocity — **not a stage velocity at all**

The position update at lines 104-106 therefore computes
`(kv2 + 2·kv3 + 2·kv4 + v_{n+1})·dt/6` where RK4 needs
`(v0 + 2·kv2 + 2·kv3 + kv4)·dt/6`. **The first term must be the unmodified `v0`.** The
weights still sum to 6, which is exactly why this is quietly first-order instead of
obviously divergent — and why a zero-force test cannot detect it.

The same off-by-one corrupts the stage *positions*: lines 65-67 sample k2's force at
`x0 + (v0 + k1·dt/2)·dt/2`, but RK4 samples it at `x0 + v0·dt/2`. Lines 79-81 sample k3
at `x0 + kv3·dt/2` where it should be `x0 + kv2·dt/2`.

Correct structure — capture each `kv` *before* overwriting, pairing position-from-stage-i
with accel-from-stage-i:

```
a1 = accel(x0);                    kv1 = v0
x = x0 + kv1*dt/2;  kv2 = v0 + a1*dt/2;  a2 = accel(x)
x = x0 + kv2*dt/2;  kv3 = v0 + a2*dt/2;  a3 = accel(x)
x = x0 + kv3*dt;    kv4 = v0 + a3*dt;    a4 = accel(x)
v_new = v0 + dt/6*(a1 + 2*a2 + 2*a3 + a4)
x_new = x0 + dt/6*(kv1 + 2*kv2 + 2*kv3 + kv4)
```

I implemented exactly this against the repo's own `gravitational_force` and measured it:
convergence order 5.03, energy drift **9.3e-15** at dt=0.001 (from 7.96e-03). Closure
4.56e-02 → 1.28e-03. One function, ~15 lines, and it is 99.9% of the remaining win.

### 4. `[BUG]` Advance all bodies from the same state — `Runge_kutta.py:121-123`

`simulate()` loops `for planet in planets: runge_kutta_step(planet, dt, planets)`, and
each call commits that body's new position before the next body is stepped. So
`planet_B` computes its forces against `planet_A`'s already-advanced position. Pair
forces stop being equal and opposite and total momentum stops being conserved.

Measured on the shipped demo config (masses 1, 3, 4; dt=0.01; t=1.0), where
`|P₀| = 5.0990`:

| state | momentum drift |
|---|---|
| HEAD today | 3.89e+01 (larger than \|P₀\| itself) |
| task 3 only | 3.49e-02 |
| tasks 3+4 | 6.79e-15 |

Fix: hoist the stage loop out of the per-body function — compute every body's `k1` from
the shared current state, then every body's `k2` from the shared midpoint state, and so
on. Four synchronized sweeps, then one commit. A per-body integrator cannot be correct
for a coupled system; this is structural.

Caveat worth knowing so the numbers don't confuse you: task 3 alone shows *lower* energy
drift than tasks 3+4 at coarse dt (9.4e-09 vs 8.4e-08 at dt=0.02). That is error
cancellation, not accuracy — closure is 3× worse and momentum is 13 orders worse. Judge
this task on momentum and closure, not energy.

### 5. `[CHORE]` Delete the dead weight, and correct one false note in these docs

Four files untouched since `e333961` (confirmed: `git log` on those paths returns only
the initial commit):

- `formulas.py` — abandoned earlier draft. `runge_kutta_step_1/2` (lines 16-24) are stubs
  that `return` nothing; `runge_kutta_step_1` takes `force` as a scalar and divides by
  mass. It **prints on import** (lines 45-46) and still carries `G = 6.67408e-11`
  (line 3), contradicting `Runge_kutta.py:37`.
- `Position_Vector_Subtraction.java` — 49 lines of Java vector arithmetic, unused.
- `matplotlib_guide.py` — 17-line scratch file; its `Axes3D` import (line 2) has been
  unnecessary for years.
- `Runge_kutta.py:167-168` — `earth` and `mars` are built and never added to `planets`
  (line 169). Both sit on the +x axis with velocity purely along +x (radial), so they
  would fly straight out rather than orbit, and SI values cannot share `dt = 0.01 s`
  with the toy bodies anyway.
- `Runge_kutta.py:121, 125` — the `method` parameter is never read; vestige of an
  intended Euler-vs-RK4 comparison. Implement the comparison or drop the argument.

**And strike this claim from the record:** the 2026-11-01 TODO asserted the shipped demo
config is "a bounded, cyclic-symmetric equilateral triple" whose three pair separations
"stay identical to 9 decimal places." That is false. Measured under a correct integrator
at dt=0.001, the separations are 1.1179 / 1.1220 / 1.1374 at t=1 (spread 2e-02, not
1e-09), and 5.048 / 0.217 / 4.872 at t=6 — bodies A and C collapse into a tight pair
while B is flung out. Subtracting `v_com` does **not** make it sit still either: in the
COM frame a body reaches x ≈ 11, y ≈ −10.9 by t=8. It is a disruption, which is a
perfectly good chaotic demo, but don't box it at ±2.

If you do pin axis limits (`set_xlim/ylim/zlim` appear **zero** times in the file, and
`ax.clear()` at line 128 re-autoscales every frame while lines 147-149 strip the ticks
that would reveal it), the honest numbers are: figure-eight needs x ∈ ±1.2, y ∈ ±0.5;
the demo config over its own 100-frame horizon spans x ∈ [1.0, 2.3], y ∈ [0.9, 2.0],
z ∈ [1.0, 2.2].
