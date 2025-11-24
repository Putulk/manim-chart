from manim import *
from manim import color
import os
import json
import numpy as np

def parse_color(c):
    if isinstance(c, str):
        if c.startswith("#"):
            return color(c)
        try:
            return globals()[c.upper()]
        except Exception:
            return color(c)
    return c

class LineChartScene(Scene):
    def construct(self):
        # Read data file path from environment variable
        data_path = os.environ.get("CHART_DATA_FILE")
        if not data_path:
            data_path = os.path.join(os.path.dirname(__file__), "temp_chart_data.json")
        if os.path.exists(data_path):
            with open(data_path) as f:
                chart_data = json.load(f)
            data = chart_data.get("data", [2, 4, 1, 5, 3, 6])
            labels = chart_data.get("labels", ["A", "B", "C", "D", "E", "F"])
            user_colors = chart_data.get("colors")
            thickness = chart_data.get("thickness", 4)
            curve = chart_data.get("curve", False)
            area = chart_data.get("area", False)
            show_axes = chart_data.get("show_axes", True)
            if area:
                show_axes = False
        else:
            data = [2, 4, 1, 5, 3, 6]
            labels = ["A", "B", "C", "D", "E", "F"]
            user_colors = None
            thickness = 4
            curve = False
            area = False
            show_axes = True
            if area:
                show_axes = False
        max_value = max(data) + 10
        n_points = len(data)
        x_max = n_points  # Add a buffer to the x-axis

        # Colors
        default_color = BLUE
        if user_colors and len(user_colors) > 0:
            line_color = parse_color(user_colors[0])
        else:
            line_color = default_color

        # Axes
        axes_color = WHITE if show_axes else BLACK
        axes = Axes(
            x_range=[0, x_max, 1],
            y_range=[0, max_value + 1, 1],
            axis_config={"color": axes_color},
            x_length=6,
            y_length=4
        ).to_edge(DOWN)

        # Optionally show x and y axis lines
        if show_axes:
            # Overlay a custom y-axis line at x=0
            y_axis_start = axes.coords_to_point(0, 0)
            y_axis_end = axes.coords_to_point(0, max_value + 1)
            custom_y_axis = Line(y_axis_start, y_axis_end, color=WHITE, stroke_width=4)
            self.add(custom_y_axis)

        # Improved y-axis ticks and labels
        n_y_ticks = 5
        data_max = max(data)
        y_tick_values = np.linspace(0, data_max, n_y_ticks + 1)
        y_labels = VGroup()
        for y in y_tick_values:
            y_point = axes.coords_to_point(0, y)
            tick = Line(y_point + LEFT * 0.1, y_point + RIGHT * 0.1, color=WHITE)
            self.add(tick)
            label = Text(str(int(y)), font_size=20, color=WHITE).next_to(y_point, LEFT, buff=0.15)
            y_labels.add(label)
        self.add(y_labels)

        # Points
        points = [axes.coords_to_point(i, y) for i, y in enumerate(data)]
        dots = VGroup(*[Dot(p, color=line_color) for p in points])

        # Area fill under the line
        if area:
            baseline_y = 0  # y=0 in axes coordinates
            if curve and len(points) > 2:
                # Get the smooth curve points from the line
                temp_line = VMobject()
                temp_line.set_points_smoothly(points)
                curve_points = [temp_line.point_from_proportion(alpha) for alpha in np.linspace(0, 1, 50)]
                area_points = [axes.coords_to_point(0, baseline_y)] + curve_points + [axes.coords_to_point(n_points-1, baseline_y)]
            else:
                area_points = [axes.coords_to_point(0, baseline_y)] + points + [axes.coords_to_point(n_points-1, baseline_y)]
            area_shape = Polygon(*area_points, fill_color=line_color, fill_opacity=0.6, stroke_width=0)
            self.play(FadeIn(area_shape), run_time=0.7)

        # Line
        line = VMobject(color=line_color, stroke_width=thickness)
        if curve and len(points) > 2:
            line.set_points_smoothly(points)
        else:
            line.set_points_as_corners(points)

        # X-axis labels
        x_labels = VGroup(*[
            Text(str(label), font_size=24).next_to(axes.coords_to_point(i, 0), DOWN)
            for i, label in enumerate(labels)
        ])

        self.play(Create(axes))
        self.play(Create(line), FadeIn(dots))
        self.play(FadeIn(x_labels))
        self.wait(2) 