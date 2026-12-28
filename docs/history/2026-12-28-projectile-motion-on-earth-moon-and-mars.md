# Projectile motion on Earth, Moon and Mars (Compare tab addition)

2026-12-28, Le Minh Ngo. Feature (v1), built with Module Foundry.

## Goal

In the Compare tab only: let the learner choose Earth, Moon or Mars for each of the two throws, and show a small table with range, maximum height and flight time for both. For Earth use the same g = 9.8 as the Explore tab. Do not change the Explore tab.

## Features

- Pick Earth, Moon or Mars for each throw
- Table of range, maximum height and flight time for both throws
- Range sweep that follows each throw's gravity
- Ratio row in the table (throw B divided by throw A)

## Acceptance criteria

- AC1: Each of the two throws in the Compare tab has a selector with exactly the choices Earth, Moon and Mars, placed next to that throw's angle control.
- AC2: With Earth selected for both throws, the range, maximum height and flight time of each throw match the closed-form ideal values at g = 9.8 within 1e-6 relative tolerance.
- AC3: For a given speed and angle, the table range, maximum height and flight time for Moon and Mars match the closed-form values at g = 1.62 and g = 3.71 within 1e-6 relative tolerance.
- AC4: The results table shows one row per throw with its planet, g, launch angle, range, maximum height and flight time, and a ratio row (throw B divided by throw A) for range, height and time.
- AC5: The ratio row equals the inverse ratio of the gravities (g_A / g_B) within 1e-6 relative tolerance for range, height and flight time when speed and angle are equal.
- AC6: The range sweep draws one curve per throw, each computed with that throw's own gravity, and the peak of each curve lies at 45 degrees in ideal motion.
- AC7: Changing a throw's planet updates its path, its table row, its sweep curve and the ratio row without an error.
- AC8: Invalid speed or height input shows a visible error message and does not crash the Compare tab, as in the existing module.
- AC9: The Explore tab, the engine oracle tests and the existing Compare tab controls and sections behave exactly as before.
- AC10: The Compare tab descriptive text and guide match the new planet selectors, the table and the per-throw sweep.

## Main decisions

- Method: Closed-form ideal projectile with per-throw gravity. The learner needs exact numbers, so an analytic formula is the simplest method that delivers them; no learned model is appropriate. Reuse the existing engine functions (flight_time, range_m, peak_height, trajectory) and pass g per throw f…
- Not used: Numerical ODE integration with solve_ivp (Gives the same values as the closed form but adds integration error and compute, so the 1e-6 criteria become harder to meet.)
- Not used: Fitted or learned regressor (neural network or polynomial) (Output mismatch: the table needs exact values, a fit would introduce approximation error, and training is unnecessary.)
- …
