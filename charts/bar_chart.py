from manim import *
from manim import color
import os
import json

class BarChartScene(Scene):
    def construct(self):
        # Read data file path from environment variable
        data_path = os.environ.get("CHART_DATA_FILE")
        animation_style = os.environ.get("BAR_ANIMATION_STYLE", "grow")  # 'grow' or 'highlight'
        if not data_path:
            data_path = os.path.join(os.path.dirname(__file__), "temp_chart_data.json")
        if os.path.exists(data_path):
            with open(data_path) as f:
                chart_data = json.load(f)
            data = chart_data.get("data", [5, 3, 7, 2, 4])
            labels = chart_data.get("labels", ["A", "B", "C", "D", "E"])
            user_colors = chart_data.get("colors")
        else:
            data = [5, 3, 7, 2, 4]
            labels = ["A", "B", "C", "D", "E"]
            user_colors = None
        n_bars = len(data)
        max_value = max(data)
        bar_width = 0.8
        bar_gap = 0.4
        total_width = n_bars * bar_width + (n_bars - 1) * bar_gap
        default_colors = [BLUE, GREEN, RED, YELLOW, ORANGE, PURPLE, TEAL, GOLD, MAROON, PINK]
        if user_colors:
            def parse_color(c):
                if isinstance(c, str):
                    if c.startswith("#"):
                        return color(c)
                    try:
                        return globals()[c.upper()]
                    except Exception:
                        return color(c)
                return c
            colors = [parse_color(c) for c in user_colors] * ((n_bars // len(user_colors)) + 1)
        else:
            colors = default_colors * ((n_bars // len(default_colors)) + 1)

        bars = VGroup()
        bar_labels = VGroup()
        value_labels = VGroup()
        baseline_y = -1.5  # All bars start from this y-level

        # Draw axes
        x_axis = Line(
            start=LEFT * (total_width / 2 + 0.5) + UP * baseline_y,
            end=RIGHT * (total_width / 2 + 0.5) + UP * baseline_y,
            color=WHITE
        )
        y_axis = Line(
            start=LEFT * (total_width / 2) + UP * (baseline_y - 0.5),
            end=LEFT * (total_width / 2) + UP * (baseline_y + 3.2),
            color=WHITE
        )
        self.add(x_axis, y_axis)

        # Add y-axis ticks and labels
        n_y_ticks = 5
        for i in range(n_y_ticks + 1):
            y_val = max_value * i / n_y_ticks
            y_pos = baseline_y + 3 * (y_val / max_value) if max_value != 0 else baseline_y
            tick = Line(
                start=LEFT * (total_width / 2 + 0.1) + UP * y_pos,
                end=LEFT * (total_width / 2) + UP * y_pos,
                color=WHITE
            )
            self.add(tick)
            y_label = Text(str(int(y_val)), font_size=14, color=WHITE).next_to(tick, LEFT, buff=0.1)
            self.add(y_label)

        # Add x-axis labels (category labels)
        for i, label in enumerate(labels):
            x_pos = -total_width / 2 + (bar_width / 2) + i * (bar_width + bar_gap)
            x_label = Text(str(label), font_size=15, color=WHITE).next_to(RIGHT * x_pos + UP * baseline_y, DOWN, buff=0.15)
            self.add(x_label)

        for i, (value, label, color) in enumerate(zip(data, labels, colors)):
            height = 3 * (value / max_value) if max_value != 0 else 0.1
            bar = Rectangle(
                width=bar_width, height=height,
                fill_color=color, fill_opacity=0.8,
                stroke_color=WHITE
            )
            x_pos = -total_width / 2 + (bar_width / 2) + i * (bar_width + bar_gap)
            # Set initial height to 0.01 for animation, and position bottom at baseline
            bar.set_height(0.01)
            bar.move_to(RIGHT * x_pos + UP * (baseline_y + 0.01 / 2))
            bars.add(bar)
            # Add label below each bar (data label, not axis label)
            bar_label = Text(str(label), font_size=15, color=BLACK).next_to(bar, DOWN, buff=0.15)
            bar_labels.add(bar_label)
            # Add value above each bar
            value_label = Text(str(value), font_size=15, color=BLACK).next_to(bar, UP, buff=0.15)
            value_labels.add(value_label)

        # Animation style: 'grow' or 'highlight'
        if animation_style == "grow":
            for bar, value in zip(bars, data):
                final_height = 3 * (value / max_value) if max_value != 0 else 0.1
                self.play(
                    bar.animate.set_height(final_height).move_to(
                        bar.get_center() + UP * ((final_height - bar.height) / 2)
                    ),
                    run_time=0.4
                )
            for bar_label, value_label in zip(bar_labels, value_labels):
                self.play(FadeIn(bar_label), FadeIn(value_label), run_time=0.3)
        elif animation_style == "highlight":
            # Grow all bars at once
            animations = []
            for bar, value in zip(bars, data):
                final_height = 3 * (value / max_value) if max_value != 0 else 0.1
                animations.append(
                    bar.animate.set_height(final_height).move_to(
                        bar.get_center() + UP * ((final_height - bar.height) / 2)
                    )
                )
            self.play(*animations, run_time=1.5)
            for bar_label, value_label in zip(bar_labels, value_labels):
                self.play(FadeIn(bar_label), FadeIn(value_label), run_time=0.3)
            # Highlight each bar one by one
            for bar in bars:
                bar_color = bar.fill_color
                highlight = SurroundingRectangle(bar, color=bar_color, buff=0.05)
                self.play(Create(highlight), bar.animate.set_fill(bar_color, opacity=1.0), run_time=0.3)
                self.wait(0.3)
                self.play(FadeOut(highlight), bar.animate.set_fill(bar_color, opacity=0.8), run_time=0.2)
        else:
            # Default to grow if unknown style
            for bar, value in zip(bars, data):
                final_height = 3 * (value / max_value) if max_value != 0 else 0.1
                self.play(
                    bar.animate.set_height(final_height).move_to(
                        bar.get_center() + UP * ((final_height - bar.height) / 2)
                    ),
                    run_time=0.4
                )
            for bar_label, value_label in zip(bar_labels, value_labels):
                self.play(FadeIn(bar_label), FadeIn(value_label), run_time=0.3)
        self.wait(2) 