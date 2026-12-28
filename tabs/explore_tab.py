"""Explore tab: one trajectory with readouts, markers, arrows, dots and air drag."""
import math

import numpy as np
from bokeh.layouts import column, row
from bokeh.models import (
    Arrow,
    Button,
    ColumnDataSource,
    Div,
    NumericInput,
    OpenHead,
    Select,
    Slider,
)
from bokeh.plotting import figure

from engine.drag import drag_trajectory, readouts_with_and_without_air, predict_direction, validate_drag_k
from module_theme import CONTROL_WIDTH, MAIN_HEIGHT, DIAGNOSTIC_HEIGHT, status_div, ok, error, section_label

TAB = {"id": "explore", "title": "Explore", "order": 1}

INTRO = ("Predict the range, peak height and flight time first, then set speed, angle "
         "and height and check the path against your guess. Drag the air-resistance "
         "slider to see how air bends the path; the dashed line is the ideal path with no air.")

PREDICT_CHOICES = [("", "choose"), ("up", "up"), ("down", "down"), ("same", "same")]

# Starts at no drag (AC3). The first reveal still shows a visible gap because
# the learner is asked to move the slider; the intro says so.
DEFAULT_DRAG_K = 0.0


def _parse_pred(text):
    """Return a float from a prediction box, or None when empty."""
    text = (text or "").strip()
    if not text:
        return None
    return float(text)


def _fmt_diff(value, unit):
    """Signed difference rounded to 3 decimals; a zero (or rounds to zero) shows as plain 0."""
    rounded = round(float(value), 3)
    if rounded == 0:
        return f"0 {unit}"
    return f"{rounded:+.3f} {unit}"


def explore_tab_layout(engine, storage):
    """Build the Explore tab. Returns (layout, actions)."""
    pred_range = NumericInput(title="Your prediction: range (m)", value=None, width=CONTROL_WIDTH)
    pred_height = NumericInput(title="Your prediction: peak height (m)", value=None, width=CONTROL_WIDTH)
    pred_time = NumericInput(title="Your prediction: flight time (s)", value=None, width=CONTROL_WIDTH)

    speed = Slider(start=1, end=30, value=20, step=0.5, title="Launch speed (m/s)", width=CONTROL_WIDTH)
    angle = Slider(start=0, end=90, value=45, step=0.5, title="Launch angle (°)", width=CONTROL_WIDTH)
    height = Slider(start=0, end=20, value=0, step=0.5, title="Starting height (m)", width=CONTROL_WIDTH)
    time_step = Slider(start=0.1, end=1.0, value=0.5, step=0.05, title="Dot time step (s)", width=CONTROL_WIDTH)
    drag_slider = Slider(start=0, end=0.05, value=DEFAULT_DRAG_K, step=0.001,
                         title="Air resistance (none to strong)", width=CONTROL_WIDTH)
    predict_select = Select(title="Predict: range, height, time with air (up / down / same)",
                            value="", options=PREDICT_CHOICES, width=CONTROL_WIDTH)
    reveal_btn = Button(label="Reveal path and readouts", button_type="primary", width=CONTROL_WIDTH)

    status = status_div()
    prediction_msg = Div(text="", width=CONTROL_WIDTH)

    path_src = ColumnDataSource(data={"x": [], "y": []})
    ideal_src = ColumnDataSource(data={"x": [], "y": []})
    launch_src = ColumnDataSource(data={"x": [], "y": []})
    apex_src = ColumnDataSource(data={"x": [], "y": []})
    land_src = ColumnDataSource(data={"x": [], "y": []})
    dots_src = ColumnDataSource(data={"x": [], "y": []})
    mirror_src = ColumnDataSource(data={"x": [], "y": []})
    gap_src = ColumnDataSource(data={"x": [], "y": []})

    fig = figure(height=MAIN_HEIGHT, sizing_mode="stretch_width",
                 title="Trajectory", x_axis_label="horizontal distance (m)",
                 y_axis_label="height (m)")
    fig.line("x", "y", source=ideal_src, line_width=2, line_dash="dashed", color="#2c3e50",
             legend_label="ideal path, no air (dashed)", name="ideal")
    fig.line("x", "y", source=path_src, line_width=2, color="#1f77b4",
             legend_label="path with air (solid)", name="drag_path")
    fig.line("x", "y", source=mirror_src, line_width=1.5, line_dash="dotted", color="#8a94a0",
             legend_label="mirror guide of ascent", name="mirror")
    fig.scatter("x", "y", source=launch_src, size=10, color="green", legend_label="launch")
    fig.scatter("x", "y", source=apex_src, size=10, color="orange", marker="diamond",
                legend_label="apex (highest point)")
    fig.scatter("x", "y", source=land_src, size=10, color="red", marker="square", legend_label="landing")
    fig.scatter("x", "y", source=dots_src, size=5, color="gray", legend_label="equal time steps")
    fig.legend.location = "top_right"
    fig.legend.click_policy = "hide"
    arrow_h = Arrow(end=OpenHead(size=8), x_start=0, y_start=0, x_end=0, y_end=0, line_color="blue", line_width=2)
    arrow_v = Arrow(end=OpenHead(size=8), x_start=0, y_start=0, x_end=0, y_end=0, line_color="purple", line_width=2)
    fig.add_layout(arrow_h)
    fig.add_layout(arrow_v)

    gap_fig = figure(height=DIAGNOSTIC_HEIGHT, sizing_mode="stretch_width",
                     title="Gap below the ideal path", x_axis_label="horizontal distance (m)",
                     y_axis_label="gap (m)")
    gap_fig.line("x", "y", source=gap_src, line_width=2,
                 legend_label="gap: ideal minus drag height, smoothed", name="gap")
    gap_fig.legend.location = "top_right"

    readout_range = Div(text="", width=CONTROL_WIDTH)
    readout_height = Div(text="", width=CONTROL_WIDTH)
    readout_time = Div(text="", width=CONTROL_WIDTH)
    readout_table = Div(text="", sizing_mode="stretch_width")

    state = {"revealed": False}

    def _readout_text(label, value, unit, guess):
        txt = f"<b>{label}:</b> {value:.3f} {unit}"
        if guess is not None:
            diff = abs(guess - value)
            rel = diff / abs(value) if value else diff
            verdict = "close" if rel <= 0.1 else "off"
            txt += f" (your guess {guess:g}, {verdict})"
        return txt

    def _table(r):
        rows = [("Range", "range", "m"), ("Peak height", "height", "m"), ("Flight time", "time", "s")]
        body = "".join(
            f"<tr><td>{lbl}</td><td>{r[k + '_air']:.3f} {u}</td><td>{r[k + '_no_air']:.3f} {u}</td>"
            f"<td>{_fmt_diff(r[k + '_diff'], u)}</td></tr>"
            for lbl, k, u in rows)
        return ("<table><tr><th>quantity</th><th>with air</th><th>no air</th><th>difference</th></tr>"
                + body + "</table>")

    def guess_for(widget, st):
        """Return the learner's guess once the path is revealed, else None."""
        if not st["revealed"] or widget.value is None:
            return None
        return _parse_pred(str(widget.value))

    def refresh():
        """Recompute the path, markers, arrows, dots, drag path and readouts."""
        try:
            s, a, h, dt = engine.check_input(speed.value, angle.value, height.value, time_step.value)
        except ValueError as exc:
            status.text = error(str(exc))
            return
        try:
            k = validate_drag_k(drag_slider.value)
            traj = drag_trajectory(s, a, h, k)
            readouts = readouts_with_and_without_air(s, a, h, k)
        except (ValueError, RuntimeError) as exc:
            status.text = error(str(exc))
            return
        # Ideal reference from the closed form (read only).
        T = engine.flight_time(s, a, h)
        t, x, y = engine.trajectory(s, a, h)
        ideal_src.data = {"x": x.tolist(), "y": y.tolist()}
        path_src.data = {"x": traj["x"], "y": traj["y"]}
        mirror_src.data = {"x": traj["mirror_x"], "y": traj["mirror_y"]}
        launch_src.data = {"x": [0.0], "y": [h]}
        apex_src.data = {"x": [traj["apex_x"]], "y": [traj["apex_y"]]}
        land_src.data = {"x": [traj["range_m"]], "y": [0.0]}
        # Gap: ideal height minus drag height, sampled on a uniform x grid and
        # smoothed with a short moving average so the trend reads as a curve,
        # not as sampling noise. Zero drag gives a flat zero line.
        xd = np.asarray(traj["x"])
        yd = np.asarray(traj["y"])
        yi = np.interp(xd, x, y, right=np.nan)
        gap = yi - yd
        mask = np.isfinite(gap)
        xg, gg = xd[mask], gap[mask]
        if xg.size > 9:
            grid = np.linspace(xg[0], xg[-1], 200)
            gg = np.interp(grid, xg, gg)
            xg = grid
            kernel = np.ones(9) / 9.0
            gg = np.convolve(np.pad(gg, 4, mode="edge"), kernel, mode="valid")
        gap_src.data = {"x": xg.tolist(), "y": gg.tolist()}
        _, dx, dy = engine.equal_time_dots(s, a, h, dt)
        dots_src.data = {"x": dx.tolist(), "y": dy.tolist()}
        # Velocity arrows at three sample times, horizontal and vertical parts (ideal motion).
        scale = 0.5
        ax1, ay1, ax2, ay2 = [], [], [], []
        ax_x, ax_y = [], []
        for frac in (0.25, 0.5, 0.75):
            tt = frac * T
            px = s * math.cos(math.radians(a)) * tt
            py = h + s * math.sin(math.radians(a)) * tt - 0.5 * engine.G * tt * tt
            vx, vy = engine.velocity_at(s, a, np.array([tt]))
            ax_x.append(px)
            ax_y.append(py)
            ax1.append(px + scale * float(vx[0]))
            ay1.append(py)
            ax2.append(px)
            ay2.append(py + scale * float(vy[0]))
        arrow_h.x_start, arrow_h.y_start = ax_x[0], ax_y[0]
        arrow_h.x_end, arrow_h.y_end = ax1[0], ay1[0]
        arrow_v.x_start, arrow_v.y_start = ax2[0], ay2[0] - scale * float(vy[0])
        arrow_v.x_end, arrow_v.y_end = ax2[0], ay2[0]
        r_a, h_a, t_a = readouts["range_air"], readouts["height_air"], readouts["time_air"]
        readout_range.text = _readout_text("Range", r_a, "m", guess_for(pred_range, state))
        readout_height.text = _readout_text("Peak height", h_a, "m", guess_for(pred_height, state))
        readout_time.text = _readout_text("Flight time", t_a, "s", guess_for(pred_time, state))
        readout_table.text = _table(readouts)
        status.text = ok("Path updated.")

    def reveal():
        """Reveal the path only after the learner has entered a prediction."""
        vals = [pred_range.value, pred_height.value, pred_time.value]
        if any(v is None for v in vals):
            prediction_msg.text = error("Enter all three predictions before revealing the path.")
            state["revealed"] = False
            return
        for name, v in zip(("range", "peak height", "flight time"), vals):
            if not math.isfinite(float(v)) or float(v) < 0:
                prediction_msg.text = error(f"Prediction for {name} must be a non-negative number.")
                state["revealed"] = False
                return
        if predict_select.value in ("up", "down", "same"):
            try:
                s, a, h = engine.check_input(speed.value, angle.value, height.value)
                k = validate_drag_k(drag_slider.value)
                truth = predict_direction(s, a, h, k)
                exact = all(predict_select.value == truth[q] for q in ("range", "height", "time"))
                msg = ("Your choice matches the model." if exact else
                       f"Model: range {truth['range']}, height {truth['height']}, time {truth['time']}.")
                prediction_msg.text = ok(msg)
            except (ValueError, RuntimeError) as exc:
                prediction_msg.text = error(str(exc))
                return
        else:
            prediction_msg.text = ok("Predictions recorded. Path revealed.")
        state["revealed"] = True
        refresh()

    def reveal_action():
        """Button handler: takes no arguments."""
        reveal()

    def on_slider_change(attr, old, new):
        """Property callback: exact (attr, old, new) signature."""
        refresh()

    for w in (speed, angle, height, time_step, drag_slider):
        w.on_change("value", on_slider_change)
    reveal_btn.on_click(reveal_action)

    intro = Div(text=f"<p>{INTRO}</p>", width=CONTROL_WIDTH)
    controls = column(intro, pred_range, pred_height, pred_time, predict_select, reveal_btn, prediction_msg,
                      speed, angle, height, time_step, drag_slider, status, width=CONTROL_WIDTH + 20)
    readouts_row = row(readout_range, readout_height, readout_time, sizing_mode="stretch_width")
    main = column(fig, section_label("Air drag"), gap_fig, section_label("Readouts"), readouts_row,
                  readout_table, sizing_mode="stretch_width",
                  styles={"min-width": "0", "padding-right": "24px"})
    layout = row(controls, main, sizing_mode="stretch_width",
                 styles={"padding": "0 24px", "box-sizing": "border-box"})

    refresh()
    actions = {"reveal": reveal_action, "refresh": refresh, "predict": reveal_action}
    return layout, actions
