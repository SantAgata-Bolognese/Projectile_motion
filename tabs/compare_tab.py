"""Compare tab: two launch-angle paths, per-throw planets, a results table and a range sweep."""
import math

from bokeh.layouts import column, row
from bokeh.models import Button, ColumnDataSource, DataTable, Div, NumberFormatter, Select, Slider, StringFormatter, TableColumn
from bokeh.plotting import figure

from engine.compare_metrics import compare_table
from module_theme import CONTROL_WIDTH, MAIN_HEIGHT, DIAGNOSTIC_HEIGHT, status_div, ok, error, section_label

TAB = {"id": "compare", "title": "Compare", "order": 2}

INTRO = ("Choose a planet for each throw next to its angle. Compare the two paths, "
         "their range, maximum height and flight time, and the range sweep under each gravity.")

PLANETS = ["Earth", "Moon", "Mars"]


def compare_tab_layout(engine, storage):
    """Build the Compare tab. Returns (layout, actions)."""
    angle_1 = Slider(start=0, end=90, value=30, step=0.5, title="First angle (°)", width=CONTROL_WIDTH)
    planet_a = Select(title="Planet, throw A", options=PLANETS, value="Earth", width=CONTROL_WIDTH)
    angle_2 = Slider(start=0, end=90, value=60, step=0.5, title="Second angle (°)", width=CONTROL_WIDTH)
    planet_b = Select(title="Planet, throw B", options=PLANETS, value="Moon", width=CONTROL_WIDTH)
    complement = Button(label="Set second angle to 90° minus first", button_type="default", width=CONTROL_WIDTH)
    speed_c = Slider(start=1, end=30, value=20, step=0.5, title="Shared launch speed (m/s)", width=CONTROL_WIDTH)
    height_c = Slider(start=0, end=20, value=0, step=0.5, title="Shared starting height (m)", width=CONTROL_WIDTH)

    status = status_div()
    comp_msg = Div(text="", sizing_mode="stretch_width")
    range_text = Div(text="", sizing_mode="stretch_width")

    p1_src = ColumnDataSource(data={"x": [], "y": []})
    p2_src = ColumnDataSource(data={"x": [], "y": []})
    sweep_a_src = ColumnDataSource(data={"x": [], "y": []})
    sweep_b_src = ColumnDataSource(data={"x": [], "y": []})
    table_src = ColumnDataSource(data={"throw": [], "planet": [], "g": [], "angle": [],
                                       "range": [], "max_height": [], "flight_time": []})

    fig = figure(height=MAIN_HEIGHT, sizing_mode="stretch_width", title="Two launch-angle paths",
                 x_axis_label="horizontal distance (m)", y_axis_label="height (m)")
    fig.line("x", "y", source=p1_src, line_width=2, legend_label="throw A path")
    fig.line("x", "y", source=p2_src, line_width=2, line_dash="dashed", legend_label="throw B path")
    fig.legend.location = "top_right"

    sweep = figure(height=DIAGNOSTIC_HEIGHT, sizing_mode="stretch_width", title="Range against launch angle",
                   x_axis_label="launch angle (°)", y_axis_label="range (m)")
    sweep.line("x", "y", source=sweep_a_src, line_width=2, legend_label="sweep, throw A gravity")
    sweep.line("x", "y", source=sweep_b_src, line_width=2, line_dash="dashed", legend_label="sweep, throw B gravity")
    sweep.legend.location = "top_right"

    columns = [
        TableColumn(field="throw", title="Throw", formatter=StringFormatter()),
        TableColumn(field="planet", title="Planet", formatter=StringFormatter()),
        TableColumn(field="g", title="g (m/s²)", formatter=NumberFormatter(format="0.000")),
        TableColumn(field="angle", title="Angle (°)", formatter=NumberFormatter(format="0.000")),
        TableColumn(field="range", title="Range (m)", formatter=NumberFormatter(format="0.000")),
        TableColumn(field="max_height", title="Max height (m)", formatter=NumberFormatter(format="0.000")),
        TableColumn(field="flight_time", title="Flight time (s)", formatter=NumberFormatter(format="0.000")),
    ]
    results_table = DataTable(source=table_src, columns=columns, height=160, sizing_mode="stretch_width",
                              index_position=None, min_width=0, width_policy="max")

    def _sync_range_labels(R1, R2):
        """Show the range of each angle in the text under the plot."""
        range_text.text = (f"<b>Range at angle 1:</b> {R1:.3f} m &nbsp; "
                           f"<b>Range at angle 2:</b> {R2:.3f} m")

    def refresh():
        """Recompute both paths, the sweeps, the table and the complementary check."""
        try:
            s, a1, h = engine.check_input(speed_c.value, angle_1.value, height_c.value)
            _, a2, _ = engine.check_input(speed_c.value, angle_2.value, height_c.value)
            g_a = engine.planet_gravity(planet_a.value)
            g_b = engine.planet_gravity(planet_b.value)
        except ValueError as exc:
            status.text = error(str(exc))
            return
        _, x1, y1 = engine.trajectory(s, a1, h, g=g_a)
        _, x2, y2 = engine.trajectory(s, a2, h, g=g_b)
        p1_src.data = {"x": x1.tolist(), "y": y1.tolist()}
        p2_src.data = {"x": x2.tolist(), "y": y2.tolist()}
        R1 = engine.range_m(s, a1, h, g=g_a)
        R2 = engine.range_m(s, a2, h, g=g_b)
        _sync_range_labels(R1, R2)
        # Throw A's sweep is updated first, then throw B's, so each source is tied to its own gravity.
        angles, ranges_a = engine.range_sweep(s, h, g=g_a)
        sweep_a_src.data = {"x": angles.tolist(), "y": ranges_a.tolist()}
        _, ranges_b = engine.range_sweep(s, h, g=g_b)
        sweep_b_src.data = {"x": angles.tolist(), "y": ranges_b.tolist()}

        rows, ratio = compare_table(s, h, a1, planet_a.value, a2, planet_b.value)
        table_src.data = {
            "throw": ["A", "B", "Ratio B/A"],
            "planet": [rows[0]["planet"], rows[1]["planet"], "-"],
            "g": [rows[0]["g"], rows[1]["g"], float("nan")],
            "angle": [rows[0]["angle"], rows[1]["angle"], float("nan")],
            "range": [rows[0]["range"], rows[1]["range"], ratio["range"] if ratio["range"] is not None else float("nan")],
            "max_height": [rows[0]["max_height"], rows[1]["max_height"],
                           ratio["max_height"] if ratio["max_height"] is not None else float("nan")],
            "flight_time": [rows[0]["flight_time"], rows[1]["flight_time"],
                            ratio["flight_time"] if ratio["flight_time"] is not None else float("nan")],
        }

        if h > 0 and abs(a1 + a2 - 90.0) < 1e-9 and abs(R1 - R2) > 1e-6 * max(R1, R2, 1.0):
            comp_msg.text = error("Complementary angles give different ranges here, because the start is raised.")
        elif abs(a1 + a2 - 90.0) < 1e-9 and h == 0 and planet_a.value == planet_b.value:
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
    planet_a.on_change("value", lambda attr, old, new: refresh())
    planet_b.on_change("value", lambda attr, old, new: refresh())
    complement.on_click(lambda: complement_action())

    intro = Div(text=f"<p>{INTRO}</p>", width=CONTROL_WIDTH)
    controls = column(intro, planet_a, angle_1, planet_b, angle_2, complement, speed_c, height_c, status,
                      width=CONTROL_WIDTH + 20)
    main = column(fig, range_text, comp_msg, section_label("Results"), results_table,
                  section_label("Diagnostic"), sweep,
                  sizing_mode="stretch_width", min_width=0, margin=(0, 0, 0, 0))
    # Equal left and right margins with no fixed total width, so the content is centred in any window.
    layout = row(controls, main, sizing_mode="stretch_width", min_width=0,
                 styles={"padding": "0 24px", "box-sizing": "border-box", "margin": "0 auto", "width": "100%"})

    refresh()
    actions = {"complement": complement_action, "refresh": refresh}
    return layout, actions
