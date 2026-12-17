# TODOs — 3 Body Problem Simulation

**Verdict 2026-12-17: REVIVE** — fourth consecutive REVIVE, and the last one this repo
gets on faith. Two shipped "fixes" (`10dd819`, `bf77315`) both claimed success and both
left the integrator first-order. The difference this round: there is now a **20-step,
dependency-free test that cannot be faked**, and it is task 1.

## Read this before touching anything

Everything below was re-measured on HEAD today, not carried over.

The 2026-12-02 review's diagnosis was **correct** and I reproduced its figure-eight
numbers to three significant figures (closure 4.556e-02, energy drift 7.960e-03 at
dt=0.001; observed convergence order ~1.0–1.4 against a textbook RK4's 5.0). The
integrator is genuinely first-order, for the reason that review identified.

But that review also "struck from the record" a true claim, using numbers from a
**half-fixed** integrator — see task 4. Its replacement numbers (1.1179 / 1.1220 /
1.1374 at t=1; 5.048 / 0.217 / 4.872 at t=6) reproduce *exactly* from the
pairing-fix-only variant, i.e. the one that still carries the task-2 sequential bug it
had itself just diagnosed. Under a correct integrator those separations are **equal to
1.2e-13**. Don't act on that "correction."

### What the shipped demo config actually is

`Runge_kutta.py:166-168` is not an arbitrary toy. Positions `(1,1,2) (1,2,1) (2,1,1)`
with velocities `(0,1,0) (1,0,0) (0,0,1)` form an **equilateral triangle** (all pair
separations 1.41421 at t=0) and it is a **Lagrange homographic solution** — which holds
for *arbitrary* masses, so the 1/3/4 mass split doesn't break it. Under a correct
integrator the triangle stays equilateral to machine epsilon forever while *pulsating*:
AB goes 1.414 → 1.131 → 1.165 → 1.398 → 0.690 → 1.501 → 0.390 → 1.459 → 1.003 at
t = 0…8.

Masses 1/3/4 put it far outside the Gascheau stability bound
(`(m₁m₂+m₁m₃+m₂m₃)/(Σm)² = 19/64 = 0.297` vs the `1/27 = 0.037` limit), so the symmetry
is linearly **unstable** and rounding error grows out of it exponentially — spread
3.9e-15 at t=0.5 → 1.2e-13 at t=1 → 4.7e-10 at t=4 → 1.1e-03 at t=8 → 5.3e-01 at t=10.
That is λ ≈ 3.5, one order of magnitude per 0.66 time units. **This repo's own demo is
already the Lyapunov-exponent experiment written as a wish at `Runge_kutta.py:7`.**
Nobody noticed because the integrator destroys the symmetry long before physics does.

---

### 1. `[QUICK WIN ~15min]` Add `test_equilateral.py` — the oracle that ends the guessing

Build the three bodies from `Runge_kutta.py:166-168`, step to t=1.0, compute the three
pair separations, assert `max(seps) - min(seps) < 1e-9`. Print the spread either way.

Why this and not the figure-eight the last review specified: **it is dt-independent.**
The equilateral symmetry is exact in exact arithmetic at *any* timestep, because the
symmetry commutes with the integrator — so this tests the integrator's *structure*, not
its accuracy, and needs no reference trajectory and no magic period constant. Measured
spread at t=1.0:

| dt | steps | HEAD | pairing-fix only | correct |
|---|---|---|---|---|
| 0.05 | 20 | 1.72e+00 | 8.54e+00 | 5.6e-15 |
| 0.01 | 100 | 1.13e+00 | 2.00e-01 | 1.2e-14 |
| 0.001 | 1000 | 2.12e-02 | 1.95e-02 | 1.2e-13 |

**Use dt=0.05 — 20 steps, instant, and still 15 orders of magnitude of signal.** It goes
red on HEAD and green only when task 2 is *fully* done. Critically, it stays red for a
partial fix, which is exactly the failure mode that let `bf77315` ship: that commit
verified itself on a single free body at zero force, where the stage weights sum to 6
either way and *any* weighting passes.

### 2. `[BUG]` Replace `runge_kutta_step` with a synchronized `rk4_step(planets, dt)` — `Runge_kutta.py:49-121`

Two defects, one rewrite. They are not separable: task 1 goes green only when both are
gone, and fixing one requires changing the signature the other lives in.

**Defect A — the stage pairing is off by one (`Runge_kutta.py:60-104`).** The code
updates the velocity for a stage and *then* captures it as that stage's velocity, so
every name is shifted one slot: `v1` (line 66) is RK4's stage-2 velocity, `v2` (line 80)
is stage 3, `v3` (line 94) is stage 4, and `v4` (line 100) is the final averaged velocity
— not a stage velocity at all. The position update at lines 102-104 therefore computes
`(kv2 + 2·kv3 + 2·kv4 + v_{n+1})·dt/6` where RK4 needs `(v0 + 2·kv2 + 2·kv3 + kv4)·dt/6`
— **the first term must be the untouched `v0`.** The weights still sum to 6, which is
why this is quietly first-order rather than obviously divergent. The same shift corrupts
the stage *positions*: line 63 samples k2's force at `x0 + (v0 + k1·dt/2)·dt/2` instead
of `x0 + v0·dt/2`.

**Defect B — bodies are advanced one at a time (`Runge_kutta.py:119-121`).**
`simulate()` loops `for planet in planets: runge_kutta_step(planet, dt, planets)`, and
each call commits that body's new position before the next body is stepped — so
`planet_B` computes its forces against `planet_A`'s already-advanced position. Pair
forces stop being equal and opposite. On the shipped demo at dt=0.01, t=1.0, where
`|P₀| = 5.0990`, momentum drift is **3.89e+01 — larger than the total momentum itself.**
A per-body integrator cannot be correct for a coupled system; this is structural.

Correct structure — four synchronized sweeps over *all* bodies, then one commit:

```
kv1 = v0;              a1 = accel(x0)
x = x0 + kv1*dt/2;     kv2 = v0 + a1*dt/2;   a2 = accel(x)
x = x0 + kv2*dt/2;     kv3 = v0 + a2*dt/2;   a3 = accel(x)
x = x0 + kv3*dt;       kv4 = v0 + a3*dt;     a4 = accel(x)
v_new = v0 + dt/6*(a1 + 2*a2 + 2*a3 + a4)
x_new = x0 + dt/6*(kv1 + 2*kv2 + 2*kv3 + kv4)
```

Measured for this exact structure against the repo's own `gravitational_force`:
convergence order **5.03**; figure-eight closure 4.56e-02 → 1.09e-04; energy drift
7.96e-03 → 2.1e-14; momentum drift 9.5e-05 → 1.3e-14; equilateral spread 2.1e-02 →
1.2e-13. Roughly 40 lines.

While you are in there, `update_position` (`:22-25`) and `update_velocity` (`:27-33`) are
already dead — grep confirms definitions and zero call sites. Delete them rather than
porting them.

### 3. `[TEST]` Add the figure-eight accuracy check as a second test

Task 1 proves the *structure* is right but is blind to accuracy — it passes at dt=0.05
where the trajectory is visibly wrong. Add the complement: Chenciner–Montgomery
figure-eight, G=1, all masses 1, period **T = 6.32591398**:

```
body0 pos (0.97000436, -0.24308753, 0)   vel (0.46620369, 0.43236573, 0)
body1 pos (-0.97000436, 0.24308753, 0)   vel (0.46620369, 0.43236573, 0)
body2 pos (0, 0, 0)                      vel (-0.93240737, -0.86473146, 0)
```

Integrate one period at dt=0.001 and assert `closure < 5e-3`, `energy_drift < 1e-12`,
`momentum_drift < 1e-12`. Measured post-task-2: 1.09e-04 / 2.1e-14 / 1.3e-14 — three to
nine orders of margin. Better still, run dt=0.02 and 0.01 and assert the energy drift
ratio is ≥ 16, pinning the order directly; that is the one assertion neither shipped
"fix" could ever have passed.

Note the figure-eight is planar (z=0) so it renders as a flat ribbon in the 3D axes; if
you promote it to the demo, set `ax.view_init(elev=90, azim=-90)`.

### 4. `[CHORE]` Delete the dead weight, and strike the *actual* false claim

Three files untouched since `e333961` (`git log` on those paths returns only the initial
commit):

- `formulas.py` — abandoned earlier draft carrying a duplicate `Planet` class (`:26-37`),
  stubs `runge_kutta_step_1/2` (`:16-24`) that `return` nothing, and
  `G = 6.67408e-11` (`:3`) contradicting `Runge_kutta.py:35`. It **prints on import**
  (`:45-46`).
- `Position_Vector_Subtraction.java` — 49 lines of unused Java vector arithmetic.
- `matplotlib_guide.py` — 17-line scratch file; its `Axes3D` import (`:2`) has been
  unnecessary for years.
- `Runge_kutta.py:169-170` — `earth` and `mars` are built and never added to `planets`
  (`:171`). Both sit on the +x axis with velocity purely along +x (radial), so they would
  fly straight out rather than orbit, and SI values cannot share `dt = 0.01` with the toy
  bodies anyway.
- `Runge_kutta.py:119, 123, 125` — the `method` parameter is never read; a vestige of an
  intended Euler-vs-RK4 comparison. Implement the comparison or drop the argument.

**And correct the record properly.** The 2026-11-01 claim that the demo is a bounded,
cyclic-symmetric equilateral triple was *right*; the 2026-12-02 review's retraction of it
was wrong, because it measured with the sequential-stepping bug still in place. Its
vivid detail — "bodies A and C collapse into a tight pair while B is flung out" — is an
artifact of that bug, not physics. Under a correct integrator nothing collapses; the
triangle pulsates and stays equilateral. Both prior claims are now in `reference.md`
with the measurement conditions attached, which is the part that was missing.

### 5. `[IMPROVEMENT]` Make the demo actually show what it is — `Runge_kutta.py:126-159, 166-171`

Three things conspire to hide the physics. `ax.clear()` (`:126`) re-autoscales every
frame; `set_xlim/ylim/zlim` appear **zero** times in the file; and `:145-147` strip the
ticks that would have revealed the rescaling. So the triangle pulsates by 4× and the
viewer sees a roughly constant blob.

Pin the axes. Measured extents over the demo's own 100-frame horizon (dt=0.01, t=1.0)
under a correct integrator: `x ∈ [1.000, 2.259]`, `y ∈ [0.869, 2.000]`,
`z ∈ [1.000, 2.206]`. For the full pulsation through t=12, ±2.5 about the centroid.

Then say what it is. The README describes a generic N-body simulation and never mentions
that the bundled configuration is a Lagrange solution sitting on an unstable manifold —
which is the single most interesting thing in the repo. 100 frames at dt=0.01 only
reaches t=1, well before the symmetry breaks; run to t=10 and the ejection becomes
visible, and you have the Lyapunov demo for free.
