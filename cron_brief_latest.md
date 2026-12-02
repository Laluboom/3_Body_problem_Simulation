# Daily brief — 3_Body_problem_Simulation (2026-12-02)

**Verdict: REVIVE**, with a changed plan. Next review ~2026-12-12.

## What I looked at

`git log` (7 commits total), then all four source files end to end: `Runge_kutta.py`
(the whole live project, 185 lines), plus the three dead ones — `formulas.py`,
`Position_Vector_Subtraction.java`, `matplotlib_guide.py`. Then the previous review's
`todo.md`, which was unusually specific and full of measured numbers, so I set out to
reproduce them.

matplotlib is not installed in this environment, so `python3 Runge_kutta.py` dies at
line 2 before touching any physics — no animation to look at, and this is not a web
project, so no browser check. Instead I injected a stub matplotlib into `sys.modules`,
imported the repo's real `Planet` / `gravitational_force` / `simulate` verbatim, wrote
an independent textbook RK4 reference, and ran both on the Chenciner–Montgomery
figure-eight orbit for one full period.

## The headline

**The integrator fix that shipped on 2026-11-01 (`bf77315`) did not work.** Its commit
message is accurate about what it changed and the 1.5× position overshoot really is
gone, but the scheme is still **first order**:

| dt | closure (HEAD) | energy drift (HEAD) | closure (correct RK4) | energy drift (correct) |
|---|---|---|---|---|
| 0.02 | 9.12e-01 | 24.1% | 7.52e-03 | 8.4e-08 |
| 0.01 | 4.67e-01 | 9.24% | 5.20e-03 | 2.6e-09 |
| 0.005 | 2.29e-01 | 4.20% | 1.16e-03 | 8.2e-11 |
| 0.001 | 4.56e-02 | 0.80% | 1.09e-04 | 1.6e-14 |

Observed convergence order of the energy drift: **HEAD ≈ 1.1–1.4, correct RK4 ≈ 5.0.**
The previous TODO predicted this fix would land at 1.3e-03 closure / 2.8e-10 drift. The
real numbers are 4.6e-02 and 8.0e-03 — seven orders of magnitude off on energy. I've
replaced that table in `todo.md` with one measured on HEAD.

## Why it keeps happening, and the root cause

Two reasons, and they compound.

First, **there is no test anywhere in this repo** — no test file, no CI, not a single
assertion. `bf77315` verified itself with one free body at zero force. At zero force the
stage weights sum to 6 under *both* the correct and the incorrect weighting, so that
test passes for any weighting. It could not have caught the remaining error.

Second, the actual defect is subtler than "a missing backup." The code advances the
velocity for a stage and *then* captures it as that stage's velocity, so every name is
shifted one slot: `v1` at `Runge_kutta.py:68` is really RK4's stage-2 velocity, `v2` at
`:82` is stage 3, `v3` at `:96` is stage 4, and `v4` at `:102` is the final averaged
velocity — not a stage velocity at all. The position update at `:104-106` therefore sums
`(kv2 + 2·kv3 + 2·kv4 + v_next)` where RK4 needs `(v0 + 2·kv2 + 2·kv3 + kv4)`. The first
term has to be the untouched `v0`. The weights still total 6, which is exactly why this
is quietly first-order rather than visibly divergent. The same shift corrupts the stage
positions at `:65-67` and `:79-81`.

I implemented the corrected pairing against the repo's own force function and measured
it: order 5.03, energy drift 9.3e-15 at dt=0.001. ~15 lines in one function.

The second structural bug from the last review is real and I reproduced it.
`simulate()` at `:121-123` commits each body's new position before stepping the next, so
`planet_B` sees `planet_A` already advanced. On the shipped demo config momentum drift is
**38.9 against |P₀| = 5.1** today, 3.5e-02 with the pairing fixed, and 6.8e-15 with
synchronized stages.

## What I'm proposing

I inverted the ordering. The last two reviews put the integrator fix first; it shipped
twice and failed twice. So:

1. **[QUICK WIN ~15min]** Wrap `Runge_kutta.py:163-184` in `if __name__ == "__main__":`
   and drop the duplicate `plt.show()`. Right now the demo config, figure, animation and
   `plt.show()` all run at import time, which is why I had to fake matplotlib to measure
   anything. This is the hard prerequisite for a test.
2. **[TEST]** The figure-eight closure test, with today's numbers written in as the
   baseline and honest thresholds: `closure < 5e-3` / `energy drift < 1e-12` fail on HEAD
   and pass after task 3. Add the momentum assertion only after task 4 — it fails with
   task 3 alone.
3. **[BUG]** The off-by-one stage pairing.
4. **[BUG]** Synchronized stage sweeps across all bodies.
5. **[CHORE]** Delete the ~110 lines of dead weight.

Tasks 1→3 are one session and the repo is genuinely correct at the end of it.

## One correction to the record

The previous TODO claimed the shipped demo config is "a bounded, cyclic-symmetric
equilateral triple" whose pair separations "stay identical to 9 decimal places," and
recommended a ±2 axis box on that basis. Measured under a correct integrator, that's
false: separations are 1.1179 / 1.1220 / 1.1374 at t=1 (spread 2e-02, not 1e-09) and
5.048 / 0.217 / 4.872 at t=6 — bodies A and C collapse into a tight pair while B is
ejected. Subtracting `v_com` doesn't bound it either; in the COM frame a body reaches
x ≈ 11, y ≈ −10.9 by t=8. It's a disruption, which is a fine chaotic demo, but it won't
sit in a ±2 box. I've struck the claim and put the real extents in `todo.md`.

## Honest note on the verdict

This is the third consecutive REVIVE. I still think it's right — this is not a
markdown-only stub, it's real working code two small changes away from correct, and I've
verified both changes myself. But I wrote a downgrade condition into `last_run.json`: if
the next session ships task 3 and the figure-eight gate still fails, PARK it rather than
REVIVE a fourth time.
