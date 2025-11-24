from fastapi import FastAPI, Form
from fastapi.responses import FileResponse
import subprocess
import uuid
import os
import json

app = FastAPI()

@app.post("/render_chart/")
async def render_chart(
    chart: str = Form(...),
    data: str = Form(...),  # JSON string, e.g. "[1,2,3]"
    labels: str = Form(...),  # JSON string, e.g. '["A","B","C"]'
):
    # Parse data
    data_list = json.loads(data)
    labels_list = json.loads(labels)
    output_file = f"chart_{uuid.uuid4().hex}.mp4"

    # Call your CLI logic
    cmd = [
        "python", "-m", "charts", chart,
        "--data", *map(str, data_list),
        "--labels", *labels_list,
        "--output", output_file
    ]
    subprocess.run(cmd, cwd="charts", timeout=120)

    # Return the file
    file_path = os.path.join("charts", output_file)
    return FileResponse(file_path, filename=output_file) 