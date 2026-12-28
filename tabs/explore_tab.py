"""Explore tab: one trajectory with readouts, markers, arrows and dots."""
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
    Slider,
)
from bokeh.plotting import figure

from module_theme import CONTROL_WIDTH, MAIN_HEIGHT, status_div, ok, error, section_label

TAB = {"id": "explore", "title": "Explore", "order": 1}

INTRO = ("Predict the range, peak height and flight time first, then set speed, angle "
         "and height and check the path against your guess.")


def _parse_pred(text):
    """Return a float from a prediction box, or None when empty."""
    text = (text or "").strip()
    if not text:
        return None
    return float(text)


def explore_tab_layout(engine, storage):
    """Build the Explore tab. Returns (layout, actions)."""
    pred_range = NumericInput(title="Your prediction: range (m)", value=None, width=CONTROL_WIDTH)
    pred_height = NumericInput(title="Your prediction: peak height (m)", value=None, width=CONTROL_WIDTH)
    pred_time = NumericInput(title="Your prediction: flight time (s)", value=None, width=CONTROL_WIDTH)

    speed = Slider(start=1, end=30, value=20, step=0.5, title="Launch speed (m/s)", width=CONTROL_WIDTH)
    angle = Slider(start=0, end=90, value=45, step=0.5, title="Launch angle (°)", width=CONTROL_WIDTH)
    height = Slider(start=0, end=20, value=0, step=0.5, title="Starting height (m)", width=CONTROL_WIDTH)
    time_step = Slider(start=0.1, end=1.0, value=0.5, step=0.05, title="Dot time step (s)", width=CONTROL_WIDTH)
    reveal_btn = Button(label="Reveal path and readouts", button_type="primary", width=CONTROL_WIDTH)

    status = status_div()
    prediction_msg = Div(text="", width=CONTROL_WIDTH)

    path_src = ColumnDataSource(data={"x": [], "y": []})
    launch_src = ColumnDataSource(data={"x": [], "y": []})
    apex_src = ColumnDataSource(data={"x": [], "y": []})
    land_src = ColumnDataSource(data={"x": [], "y": []})
    dots_src = ColumnDataSource(data={"x": [], "y": []})

    fig = figure(height=MAIN_HEIGHT, sizing_mode="stretch_width",
                 title="Trajectory", x_axis_label="horizontal distance (m)",
                 y_axis_label="height (m)")
    fig.line("x", "y", source=path_src, line_width=2, legend_label="path")
    fig.scatter("x", "y", source=launch_src, size=10, color="green", legend_label="launch")
    fig.scatter("x", "y", source=apex_src, size=10, color="orange", marker="diamond", legend_label="highest point")
    fig.scatter("x", "y", source=land_src, size=10, color="red", marker="square", legend_label="landing")
    fig.scatter("x", "y", source=dots_src, size=5, color="gray", legend_label="equal time steps")
    fig.legend.location = "top_right"
    fig.legend.click_policy = "hide"
    arrow_h = Arrow(end=OpenHead(size=8), x_start=0, y_start=0, x_end=0, y_end=0, line_color="blue", line_width=2)
    arrow_v = Arrow(end=OpenHead(size=8), x_start=0, y_start=0, x_end=0, y_end=0, line_color="purple", line_width=2)
    fig.add_layout(arrow_h)
    fig.add_layout(arrow_v)

    readout_range = Div(text="", width=CONTROL_WIDTH)
    readout_height = Div(text="", width=CONTROL_WIDTH)
    readout_time = Div(text="", width=CONTROL_WIDTH)

    state = {"revealed": False}

    def _readout_text(label, value, unit, guess):
        txt = f"<b>{label}:</b> {value:.3f} {unit}"
        if guess is not None:
            diff = abs(guess - value)
            rel = diff / abs(value) if value else diff
            verdict = "close" if rel <= 0.1 else "off"
            txt += f" (your guess {guess:g}, {verdict})"
        return txt

    def refresh():
        """Recompute the path, markers, arrows, dots and readouts."""
        try:
            s, a, h, dt = engine.check_input(speed.value, angle.value, height.value, time_step.value)
        except ValueError as exc:
            status.text = error(str(exc))
            return
        T = engine.flight_time(s, a, h)
        R = engine.range_m(s, a, h)
        H = engine.peak_height(s, a, h)
        t, x, y = engine.trajectory(s, a, h)
        path_src.data = {"x": x.tolist(), "y": y.tolist()}
        launch_src.data = {"x": [0.0], "y": [h]}
        ta = engine.apex_time(s, a)
        ax = s * math.cos(math.radians(a)) * ta
        ay = h + s * math.sin(math.radians(a)) * ta - 0.5 * engine.G * ta * ta
        apex_src.data = {"x": [ax], "y": [ay]}
        land_src.data = {"x": [R], "y": [0.0]}
        dt_t, dx, dy = engine.equal_time_dots(s, a, h, dt)
        dots_src.data = {"x": dx.tolist(), "y": dy.tolist()}
        # Velocity arrows at three sample times, horizontal and vertical parts.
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
        arrows_src_data = {"x0": ax_x, "y0": ax_y, "x1": ax1, "y1": ay1, "x2": ax_x, "y2": ax_y, "x3": ax2, "y3": ay2}
        arrows_state["data"] = arrows_src_data
        readout_range.text = _readout_text("Range", R, "m", guess_for(pred_range, state))
        readout_height.text = _readout_text("Peak height", H, "m", guess_for(pred_height, state))
        readout_time.text = _readout_text("Flight time", T, "s", guess_for(pred_time, state))
        status.text = ok("Path updated.")

    arrows_state = {"data": {"x0": [], "y0": [], "x1": [], "y1": [], "x2": [], "y2": [], "x3": [], "y3": []}}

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
        prediction_msg.text = ok("Predictions recorded. Path revealed.")
        state["revealed"] = True
        refresh()

    def guess_for(widget, st):
        """Return the learner's guess once the path is revealed, else None."""
        if not st["revealed"] or widget.value is None:
            return None
        return _parse_pred(str(widget.value))

    def reveal_action():
        """Button handler: takes no arguments."""
        reveal()

    def on_slider_change(attr, old, new):
        """Property callback: exact (attr, old, new) signature."""
        refresh()

    for w in (speed, angle, height, time_step):
        w.on_change("value", on_slider_change)
    reveal_btn.on_click(reveal_action)

    intro = Div(text=f"<p>{INTRO}</p>", width=CONTROL_WIDTH)
    controls = column(intro, pred_range, pred_height, pred_time, reveal_btn, prediction_msg,
                      speed, angle, height, time_step, status, width=CONTROL_WIDTH + 20)
    readouts = row(readout_range, readout_height, readout_time, sizing_mode="stretch_width")
    # The plot and readouts share one stretching column; the controls keep a fixed width.
    main = column(fig, section_label("Readouts"), readouts,
                  sizing_mode="stretch_width", styles={"min-width": "0", "padding-right": "24px"})
    layout = row(controls, main, sizing_mode="stretch_width", styles={"padding": "0 24px", "box-sizing": "border-box"})

    refresh()
    actions = {"reveal": reveal_action, "refresh": refresh}
    return layout, actions
