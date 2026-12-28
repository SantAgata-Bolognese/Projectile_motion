"""Compare tab: two launch-angle paths, a range sweep, and a shared speed and height."""
import math

from bokeh.layouts import column, row
from bokeh.models import Button, ColumnDataSource, Div, Label, Slider
from bokeh.plotting import figure

from module_theme import CONTROL_WIDTH, MAIN_HEIGHT, DIAGNOSTIC_HEIGHT, status_div, ok, error, section_label

TAB = {"id": "compare", "title": "Compare", "order": 2}

INTRO = ("Choose two launch angles with one shared speed and height. Compare the two paths, "
         "their ranges, and where complementary angles stop matching.")


def compare_tab_layout(engine, storage):
    """Build the Compare tab. Returns (layout, actions)."""
    angle_1 = Slider(start=0, end=90, value=30, step=0.5, title="First angle (°)", width=CONTROL_WIDTH)
    angle_2 = Slider(start=0, end=90, value=60, step=0.5, title="Second angle (°)", width=CONTROL_WIDTH)
    complement = Button(label="Set second angle to 90° minus first", button_type="default", width=CONTROL_WIDTH)
    speed_c = Slider(start=1, end=30, value=20, step=0.5, title="Shared launch speed (m/s)", width=CONTROL_WIDTH)
    height_c = Slider(start=0, end=20, value=0, step=0.5, title="Shared starting height (m)", width=CONTROL_WIDTH)

    status = status_div()
    comp_msg = Div(text="", sizing_mode="stretch_width")
    range_text = Div(text="", sizing_mode="stretch_width")

    p1_src = ColumnDataSource(data={"x": [], "y": []})
    p2_src = ColumnDataSource(data={"x": [], "y": []})
    sweep_src = ColumnDataSource(data={"x": [], "y": []})
    best_src = ColumnDataSource(data={"x": [], "y": []})

    fig = figure(height=MAIN_HEIGHT, sizing_mode="stretch_width", title="Two launch-angle paths",
                 x_axis_label="horizontal distance (m)", y_axis_label="height (m)")
    fig.line("x", "y", source=p1_src, line_width=2, legend_label="angle 1 (solid)")
    fig.line("x", "y", source=p2_src, line_width=2, line_dash="dashed", legend_label="angle 2 (dashed)")
    fig.legend.location = "top_right"

    sweep = figure(height=DIAGNOSTIC_HEIGHT, sizing_mode="stretch_width", title="Range against launch angle",
                   x_axis_label="launch angle (°)", y_axis_label="range (m)")
    sweep.line("x", "y", source=sweep_src, line_width=2)
    sweep.scatter("x", "y", source=best_src, size=10, color="red", marker="diamond", legend_label="best angle")
    sweep.legend.location = "top_right"

    def _sync_range_labels(R1, R2):
        """Show the range of each angle in the text under the plot."""
        range_text.text = (f"<b>Range at angle 1:</b> {R1:.3f} m &nbsp; "
                           f"<b>Range at angle 2:</b> {R2:.3f} m")

    def refresh():
        """Recompute both paths, the sweep and the complementary check."""
        try:
            s, a1, h = engine.check_input(speed_c.value, angle_1.value, height_c.value)
            _, a2, _ = engine.check_input(speed_c.value, angle_2.value, height_c.value)
        except ValueError as exc:
            status.text = error(str(exc))
            return
        _, x1, y1 = engine.trajectory(s, a1, h)
        _, x2, y2 = engine.trajectory(s, a2, h)
        p1_src.data = {"x": x1.tolist(), "y": y1.tolist()}
        p2_src.data = {"x": x2.tolist(), "y": y2.tolist()}
        R1 = engine.range_m(s, a1, h)
        R2 = engine.range_m(s, a2, h)
        _sync_range_labels(R1, R2)
        angles, ranges = engine.range_sweep(s, h)
        sweep_src.data = {"x": angles.tolist(), "y": ranges.tolist()}
        ba = engine.best_angle(s, h)
        best_r = engine.range_m(s, ba, h)
        best_src.data = {"x": [ba], "y": [best_r]}
        if h > 0 and abs(a1 + a2 - 90.0) < 1e-9 and abs(R1 - R2) > 1e-6 * max(R1, R2, 1.0):
            comp_msg.text = error("Complementary angles give different ranges here, because the start is raised.")
        elif abs(a1 + a2 - 90.0) < 1e-9 and h == 0:
            comp_msg.text = ok("Complementary angles give equal ranges from ground level.")
        else:
            comp_msg.text = ""
        status.text = ok("Comparison updated.")

    def complement_action():
        """Set the second angle to 90 degrees minus the first."""
        try:
            a1 = float(angle_1.value)
        except (TypeError, ValueError):
            status.text = error("First angle must be a number.")
            return
        target = 90.0 - a1
        if not 0.0 <= target <= 90.0:
            status.text = error("First angle must be between 0 and 90 degrees.")
            return
        angle_2.value = target
        refresh()

    for w in (angle_1, angle_2, speed_c, height_c):
        w.on_change("value", lambda attr, old, new: refresh())
    complement.on_click(lambda: complement_action())

    intro = Div(text=f"<p>{INTRO}</p>", width=CONTROL_WIDTH)
    controls = column(intro, angle_1, angle_2, complement, speed_c, height_c, status,
                      width=CONTROL_WIDTH + 20)
    main = column(fig, range_text, comp_msg, section_label("Diagnostic"), sweep,
                  sizing_mode="stretch_width", styles={"min-width": "0", "padding-right": "24px"})
    layout = row(controls, main, sizing_mode="stretch_width",
                 styles={"padding": "0 24px", "box-sizing": "border-box"})

    refresh()
    actions = {"complement": complement_action, "refresh": refresh}
    return layout, actions
