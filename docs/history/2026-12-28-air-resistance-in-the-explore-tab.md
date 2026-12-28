# Air resistance in the Explore tab

2026-12-28, Hoang Quan Ngo. Feature (v2), built with Module Foundry.

## Goal

In the Explore tab only: add air resistance. A slider sets how strong the drag is, and the path without air stays visible as a dashed line. Do not change the Compare tab.

## Features

- Drag the air-resistance slider and watch the path bend
- Dashed no-air path stays on the plot
- Readouts for range, maximum height and flight time, with and without air
- Apex marker and a mirror guide showing the path is no longer symmetric

## Acceptance criteria

- AC1: With the drag slider at zero, the numerical drag trajectory reproduces the closed-form ideal range, maximum height and flight time within the tolerance stated in the research brief.
- AC2: With drag above zero, the drawn path with air lies below and shorter than the dashed no-air parabola, and increasing the drag slider increases the gap between them.
- AC3: The drag-strength slider exists in the Explore tab, starts at no drag when the tab opens, and changing it redraws the drag path.
- AC4: The no-air path remains visible on the plot as a dashed line at all drag settings.
- AC5: Readouts show range, maximum height and flight time with and without air side by side, together with the difference for each quantity.
- AC6: The apex marker sits at the maximum height of the drag path, and a mirror guide shows the no-air symmetry so the asymmetric descent is visible.
- AC7: The predict-then-reveal routine asks, for range, maximum height and flight time, whether each value goes up, down or stays the same with drag, and reveals the correct answer.
- AC8: Invalid or out-of-range drag input shows a visible error message and does not crash the Explore tab.
- AC9: The Compare tab and the closed-form engine module produce the same outputs as before the change.
- AC10: All Explore tab controls build and every callback runs without error, and the description pages match the controls, including short drag additions to the guide text and questions.

## Main decisions

- Method: Quadratic-drag projectile integrated numerically. The learner needs a simulated path with air, not an equation discovered from data, so this is a forward physics model. Model: dx/dt=vx, dy/dt=vy, dvx/dt=-k*s*vx, dvy/dt=-g-k*s*vy, s=sqrt(vx^2+vy^2), g=9.8 m/s^2, k in 1/m (k=c_d*rho*A/(2m)).…
- Not used: Closed-form drag approximation (linearised or small-k expansion) (Quadratic drag has no exact closed form in 2D; expansions are inaccurate at strong drag and break the k=0 oracle consistency.)
- Not used: Fixed-step explicit Euler (First-order error biases range and flight time and gives visible asymmetry artefacts; RK45 is just as simple with scipy and meets a 1e-6 tolerance.)
- Not used: Linear drag (force proportional to v) (It has an analytic solution but conflicts with the confirmed quadratic-in-speed decision and is less realistic for ball-sized objects.)

## What was checked

- Automated tests: passed (56 tests)
- …
