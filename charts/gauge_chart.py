from manim import *
import numpy as np
import os
import json

def parse_color(c):
    try:
        return globals()[c.upper()]
    except Exception:
        return c

def value_to_angle(value, min_val=70, max_val=130, start_angle=0, end_angle=180):
    value = max(min_val, min(value, max_val))
    return start_angle + (end_angle - start_angle) * (value - min_val) / (max_val - min_val)

class GaugeChartScene(Scene):
    def construct(self):
        rotation_offset = 0  # degrees, for anti-clockwise rotation
        # Read data file path from environment variable
        data_path = os.environ.get("CHART_DATA_FILE")
        if not data_path:
            data_path = os.path.join(os.path.dirname(__file__), "temp_chart_data.json")
        if os.path.exists(data_path):
            with open(data_path) as f:
                chart_data = json.load(f)
            glucose_value = chart_data.get("glucose_value")
            gauge_value = chart_data.get("gauge_value")
            gauge_ranges = chart_data.get("gauge_ranges", [
                {"label": "LOW", "start": 180, "end": 120, "color": "green", "tick": "70-90"},
                {"label": "NORMAL", "start": 120, "end": 60, "color": "yellow", "tick": "100-125"},
                {"label": "HIGH", "start": 60, "end": 0, "color": "red", "tick": ">126"},
            ])
            gauge_start = chart_data.get("gauge_start", 180)
            gauge_end = chart_data.get("gauge_end", 0)
            radius = chart_data.get("radius", 3)
            arc_width = chart_data.get("arc_width", 0.5)
        else:
            glucose_value = None
            gauge_value = 0
            gauge_ranges = [
                {"label": "LOW", "start": 180, "end": 120, "color": "green", "tick": "70-90"},
                {"label": "NORMAL", "start": 120, "end": 60, "color": "yellow", "tick": "100-125"},
                {"label": "HIGH", "start": 60, "end": 0, "color": "red", "tick": ">126"},
            ]
            gauge_start = 180
            gauge_end = 0
            radius = 3
            arc_width = 0.2

        # Determine which range the value falls into
        value = glucose_value if glucose_value is not None else (gauge_value if gauge_value is not None else 90)
        range_label = None
        for r in gauge_ranges:
            # Assume ranges are defined with decreasing start to end (e.g., 180 to 120)
            if r["start"] >= value >= r["end"] or r["start"] <= value <= r["end"]:
                range_label = r["label"]
                break
        # Animate the needle from LOW to the target value
        if glucose_value is not None:
            target_value = glucose_value
        else:
            target_value = gauge_value if gauge_value is not None else 90

        # Find the LOW range start value for animation start
        low_range = next((r for r in gauge_ranges if r["label"].upper() == "LOW"), None)
        if low_range:
            start_value = low_range["start"]
        else:
            start_value = 180  # fallback

        start_angle = value_to_angle(start_value, min_val=70, max_val=130, start_angle=gauge_start, end_angle=gauge_end) + rotation_offset
        end_angle = value_to_angle(target_value, min_val=70, max_val=130, start_angle=gauge_start, end_angle=gauge_end) + rotation_offset

        needle_length = radius * 0.9
        needle = Line(
            ORIGIN,
            needle_length * np.array([
                np.cos(start_angle * DEGREES),
                np.sin(start_angle * DEGREES),
                0
            ]),
            color=BLUE,
            stroke_width=16
        )
        self.add(needle)
        self.add(Dot(ORIGIN, color=BLUE, radius=0.15))

        # Draw colored arcs for LOW, NORMAL, HIGH ranges as gauge background
        for r in gauge_ranges:
            arc = Arc(
                start_angle=(r["start"] + rotation_offset) * DEGREES,
                angle=(r["end"] - r["start"]) * DEGREES,
                radius=radius,
                color=parse_color(r["color"]),
                stroke_width=arc_width * 60,  # scale for manim
            )
            self.add(arc)

        # Animate needle to target
        self.play(
            needle.animate.put_start_and_end_on(
                ORIGIN,
                needle_length * np.array([
                    np.cos(end_angle * DEGREES),
                    np.sin(end_angle * DEGREES),
                    0
                ])
            ),
            run_time=1.5
        )

        # Show label above the gauge arc, centered at the top
        if range_label:
            # The top of the arc is at the midpoint between gauge_start and gauge_end
            top_angle = (gauge_start + gauge_end) / 2 + rotation_offset
            label_pos = radius * 1.2 * np.array([
                np.cos(top_angle * DEGREES),
                np.sin(top_angle * DEGREES),
                0
            ])
            label = Text(range_label, font_size=32, color=WHITE).move_to(label_pos)
            self.add(label)
        self.wait(1)
