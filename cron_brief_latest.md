# Daily brief — 3_Body_problem_Simulation — 2026-12-17

**Verdict: REVIVE** (fourth consecutive, and stated in `todo.md` as the last one on faith)

## What I looked at

All nine commits, `Runge_kutta.py` in full (188 lines), the three dead files, the README,
and the 2026-11-01 and 2026-12-02 review notes. matplotlib is not installed here and this
is not a web project, so **no browser or visual check** — but the module imports cleanly
headless since `3cb6760`, so I measured the physics directly: I imported the repo's own
`Planet`, `gravitational_force` and `simulate` into a scratch harness and ran them
against a textbook RK4 reference I wrote alongside, plus two partial-fix variants.

## Verifying the previous review

The 2026-12-02 diagnosis was right and I reproduced its headline numbers to three
significant figures: figure-eight closure 4.556e-02 and energy drift 7.960e-03 at
dt=0.001, convergence order 1.0–1.4 against a correct RK4's 5.0. The integrator really
is first-order, for the off-by-one stage-pairing reason it identified. Its predicted
post-fix numbers (1.28e-03 closure, 1.09e-04 with both fixes) also came out exactly as
stated. That review did real work.

**But it also struck a true claim from the record using bad data**, and that false
correction was sitting in `todo.md` as an instruction to the next implementer. It
declared the bundled demo config "a disruption" where "A and C collapse into a tight pair
while B is flung out," retracting the 2026-11-01 reading that it was a bounded symmetric
triple. Its numbers reproduce *exactly* from my pairing-fix-only variant — the one that
still carries the sequential-stepping bug that same review had just diagnosed as its own
task 4. It measured with a known-broken integrator and then corrected the record with the
result. Under a fully correct integrator the three separations are equal to **1.2e-13**.
The collapse is an artifact.

## The actually interesting finding

The demo configuration at `Runge_kutta.py:166-168` is a **Lagrange equilateral
homographic solution** — an exact three-body solution that holds for arbitrary masses,
which is why the 1/3/4 mass split doesn't break it. Integrated correctly the triangle
stays equilateral to machine epsilon while pulsating by about 4× (AB: 1.414 → 1.131 →
0.690 → 1.501 → 0.390 → 1.003 over t=0…8). And masses 1/3/4 sit far outside the Gascheau
stability bound (19/64 = 0.297 vs 1/27), so the symmetry is linearly unstable: rounding
error grows out of it at λ ≈ 3.5, one order of magnitude per 0.66 time units, reaching
O(1) by t≈10.

**The repo's own demo is already the Lyapunov-exponent experiment that
`Runge_kutta.py:7` asks for as a research note.** Nobody noticed because the integrator
destroys the symmetry thousands of times faster than physics does, and because
`ax.clear()` re-autoscales every frame while lines 145-147 strip the ticks that would
have shown the pulsation — so the viewer sees a roughly constant blob.

## What I'm proposing, and why the ordering changed again

The one thing that explains three failed rounds: **there is no test, so a wrong fix is
indistinguishable from a right one.** `bf77315` verified itself on a single free body at
zero force, where the RK4 stage weights sum to 6 regardless of pairing and *any*
weighting passes.

The previous review drew the same conclusion and specified a figure-eight test with a
hand-tabulated threshold table and a two-phase momentum assertion. I'm replacing it with
something strictly better that fell out of the Lagrange finding: **assert the three pair
separations stay equal.** Because the symmetry commutes with the integrator, this is
exact at *any* timestep, so it tests structure rather than accuracy — no reference
trajectory, no period constant, and **20 steps at dt=0.05 is enough**, where HEAD spreads
1.7e+00 and a correct integrator holds 5.6e-15. Fifteen orders of signal, instant to run.
Crucially it is also red for a *partial* fix, which the zero-force check was not.

That is task 1, a genuine 15-minute quick win. Task 2 merges the previous review's tasks
3 and 4 into one synchronized `rk4_step(planets, dt)` rewrite, because the new test goes
green only when both defects are gone and splitting them creates throwaway work on a
signature that has to change anyway. The momentum evidence for the sequential bug is
stark: drift of 3.89e+01 against a total momentum of 5.0990. Tasks 3–5 are the
figure-eight accuracy complement, the dead-code sweep plus the record correction, and
making the animation actually show the pulsation it currently hides.

## Honest note on the verdict

Four REVIVEs with two failed fixes is the point at which a repo normally earns a RETIRE.
I'm not calling it, for one reason: the failures were all the same failure — unverifiable
fixes — and there is now a cheap test that cannot be faked. The physics is real, the
root cause is pinned, and the remaining work is one session. If the next round ships task
1 and task 2 and the equilateral test is green, this stops being a stub. If it doesn't,
retire it.
