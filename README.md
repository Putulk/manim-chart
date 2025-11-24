# Manim Chart Project

This project provides a Python setup for creating animated charts using [Manim](https://www.manim.community/).

## Setup

1. **Create and activate a virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

## Usage

Add your Manim scenes for charts in the `charts/` directory (create it if it doesn't exist). Example scenes are provided below.

To render a scene, run:
```bash
manim charts/bar_chart.py BarChartScene
```

## Example

See `charts/bar_chart.py` for a sample bar chart scene. 