from manim import *
from manim import color
import os
import json

def parse_color(c):
    if isinstance(c, str):
        if c.startswith("#"):
            return color(c)
        try:
            return globals()[c.upper()]
        except Exception:
            return color(c)
    return c

class PieChartScene(Scene):
    def construct(self):
        # Read data file path from environment variable
        data_path = os.environ.get("CHART_DATA_FILE")
        if not data_path:
            data_path = os.path.join(os.path.dirname(__file__), "temp_chart_data.json")
        if os.path.exists(data_path):
            with open(data_path) as f:
                chart_data = json.load(f)
            data = chart_data.get("data", [30, 20, 25, 25])
            labels = chart_data.get("labels", ["A", "B", "C", "D"])
            user_colors = chart_data.get("colors")
        else:
            data = [30, 20, 25, 25]
            labels = ["A", "B", "C", "D"]
            user_colors = None
        total = sum(data)
        default_colors = [BLUE, GREEN, RED, YELLOW, ORANGE, PURPLE, TEAL, GOLD, MAROON, PINK]
        if user_colors:
            colors = [parse_color(c) for c in user_colors] * ((len(data) // len(user_colors)) + 1)
        else:
            colors = default_colors * ((len(data) // len(default_colors)) + 1)

        # Pie chart parameters
        radius = 2
        start_angle = 0
        slices = VGroup()
        label_mobs = VGroup()

        # Draw a full circle first
        full_circle = AnnularSector(
            inner_radius=0,
            outer_radius=radius,
            angle=360 * DEGREES,
            start_angle=0,
            fill_color=GREY_E,
            fill_opacity=0.7,
            stroke_color=WHITE
        )
        self.play(Create(full_circle), run_time=0.7)
        self.wait(0.3)

        wedges = []
        for i, (value, label, color_) in enumerate(zip(data, labels, colors)):
            angle = 360 * value / total
            wedge = AnnularSector(
                inner_radius=0,
                outer_radius=radius,
                angle=angle * DEGREES,
                start_angle=start_angle * DEGREES,
                fill_color=color_,
                fill_opacity=0.8,
                stroke_color=WHITE
            )
            slices.add(wedge)
            wedges.append(wedge)
            # Label position: middle of the arc
            mid_angle = start_angle + angle / 2
            label_pos = radius * 0.7 * np.array([
                np.cos(mid_angle * DEGREES),
                np.sin(mid_angle * DEGREES),
                0
            ])
            label_mob = Text(str(label), font_size=20, color=BLACK).move_to(label_pos)
            label_mobs.add(label_mob)
            start_angle += angle

        # Animate transforming the full circle into the pie chart
        self.play(Transform(full_circle, slices), run_time=1.2)
        self.wait(0.2)
        # Animate labels
        for label_mob in label_mobs:
            self.play(FadeIn(label_mob), run_time=0.3)
        self.wait(2) 