# Reference — 3 Body Problem Simulation

**What it is:** a ~185-line single-file Newtonian N-body simulation in 3D with a
hand-rolled Runge–Kutta integrator and a matplotlib 3D animation. Not a stub — the
physics, the integrator and the animation all exist and are wired together. Reviewed
2026-12-02.

**State:** runs, animates, and is **numerically wrong**. The integrator is first-order
(measured convergence order ≈ 1.1–1.4) despite being written as RK4, and momentum is not
conserved. See `todo.md` for the measured table and the root cause.

## Layout

| path | what it is |
|---|---|
| `Runge_kutta.py` | the whole project: `Planet`, forces, `runge_kutta_step`, `simulate`, `animate`, demo config, animation |
| `formulas.py` | dead first draft. Prints on import. `G = 6.67408e-11`, contradicting `Runge_kutta.py:37` |
| `Position_Vector_Subtraction.java` | dead. Java vector class, unused by the Python |
| `matplotlib_guide.py` | dead. 17-line matplotlib 3D scratch pad |
| `requirements.txt` | one line: `matplotlib` |

Only `Runge_kutta.py` is live. The other three have not been touched since the initial
commit (`e333961`).

## How to run

```bash
pip install -r requirements.txt     # matplotlib; not installed in the review env
python3 Runge_kutta.py
```

Opens a matplotlib window and animates 100 frames at `dt = 0.01` (`Runge_kutta.py:126`,
`:177`), i.e. **t_end = 1.0** time units. Needs a display.

Caveat: the demo config, the figure, `FuncAnimation` and `plt.show()` all live at module
top level (lines 163-184), so importing the module *starts the animation*. The physics
cannot currently be exercised without matplotlib and a display — `todo.md` task 1.

## Physics as written

- `G = 1.0` (`Runge_kutta.py:37`) — dimensionless units. Was `1e-11` until `10dd819`.
- `gravitational_force` (`:39-49`) — plain Newtonian 1/r², **no softening**. Divides by
  `distance_squared` at line 45, so coincident bodies raise `ZeroDivisionError`. The
  shipped demo reaches a min pair separation of 0.117 (forces ~70× their initial value),
  so this is reachable, not theoretical.
- `runge_kutta_step` (`:51-108`) — four force evaluations per body per step, but the
  stage velocities are captured one slot late and the position sum omits `v0`. First
  order in practice.
- `simulate` (`:121-123`) — steps bodies **sequentially**, committing each before the
  next, so bodies see partially-advanced neighbours. Breaks momentum conservation.
- `method` argument on `simulate`/`animate` is never read — leftover from an intended
  Euler-vs-RK4 comparison that was never built.

## Demo configuration (`Runge_kutta.py:164-169`)

Three bodies, masses 1 / 3 / 4, positions (1,1,2) (1,2,1) (2,1,1), velocities (0,1,0)
(1,0,0) (0,0,1). Total momentum (3,1,4) over total mass 8, so the centre of mass coasts
at |v_com| = 0.637. Under a correct integrator this triple **disrupts**: A and C collapse
to a 0.22 separation while B is ejected. `earth` and `mars` (`:167-168`) are built in SI
units and never added to `planets`.

## Testing

None. No test file, no CI, no assertion anywhere in the repo. This is the reason two
successive integrator "fixes" shipped without anyone noticing they didn't work. The
recommended acceptance test is the Chenciner–Montgomery figure-eight closure check —
constants and measured thresholds are in `todo.md` task 2.

## Review docs

`todo.md` (ranked tasks), `cron_brief_latest.md` (latest brief), `last_run.json`
(machine-readable record). Rewritten by the daily routine; the routine does not touch
source.
