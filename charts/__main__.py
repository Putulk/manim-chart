import argparse
import subprocess
import sys
import os
import uuid
import json

CHARTS = {
    "bar": ("bar_chart.py", "BarChartScene"),
    "line": ("line_chart.py", "LineChartScene"),
    "pie": ("pie_chart.py", "PieChartScene"),
    "gauge": ("gauge_chart.py", "GaugeChartScene"),
}

def main():
    parser = argparse.ArgumentParser(description="Render dynamic Manim charts.")
    parser.add_argument("chart", choices=CHARTS.keys(), help="Type of chart to render.")
    parser.add_argument("--data", nargs="+", type=float, help="Data values for the chart.")
    parser.add_argument("--labels", nargs="+", type=str, help="Labels for the chart.")
    parser.add_argument("--output", type=str, default="chart.mp4", help="Output video file name.")
    parser.add_argument("--datafile", type=str, help="Path to temp data file.")
    parser.add_argument("--animation", type=str, choices=["grow", "highlight"], default="grow", help="Bar chart animation style.")
    parser.add_argument("--colors", nargs="+", type=str, help="Colors for the chart (hex or color names).")
    parser.add_argument("--thickness", type=float, help="Line thickness for the line chart.")
    parser.add_argument("--curve", action="store_true", help="Draw a smooth (curved) line for the line chart.")
    parser.add_argument("--area", action="store_true", help="Fill the area under the line for the line chart.")
    parser.add_argument("--show-axes", action="store_true", help="Show x and y axis lines for the line chart.")
    # Gauge chart specific
    parser.add_argument("--gauge-value", type=float, help="Value to point to on the gauge chart.")
    parser.add_argument("--gauge-ranges", type=str, help="JSON string for gauge ranges.")
    parser.add_argument("--gauge-radius", type=float, help="Radius of the gauge arc.")
    parser.add_argument("--gauge-arc-width", type=float, help="Arc width (stroke width) of the gauge arc.")
    parser.add_argument("--gauge-start", type=float, help="Start angle of the gauge arc (degrees). Default 180.")
    parser.add_argument("--gauge-end", type=float, help="End angle of the gauge arc (degrees). Default 0.")
    args = parser.parse_args()

    chart_file, scene_name = CHARTS[args.chart]

    # Validate required arguments for each chart type
    if args.chart in ["bar", "line", "pie"]:
        if args.data is None or args.labels is None:
            parser.error("--data and --labels are required for bar, line, and pie charts.")
    if args.chart == "gauge":
        if args.gauge_value is None or args.gauge_ranges is None:
            parser.error("--gauge-value and --gauge-ranges are required for gauge chart.")

    # Use a unique temp file for each request
    if args.datafile:
        temp_data_path = args.datafile
    else:
        temp_data_path = os.path.join(os.path.dirname(__file__), f"temp_chart_data_{uuid.uuid4().hex}.json")

    # Prepare chart data
    chart_json = {}
    if args.chart in ["bar", "line", "pie"]:
        chart_json["data"] = args.data
        chart_json["labels"] = args.labels
        if args.colors:
            chart_json["colors"] = args.colors
        if args.thickness is not None:
            chart_json["thickness"] = args.thickness
        if args.curve:
            chart_json["curve"] = True
        if args.area:
            chart_json["area"] = True
        if args.show_axes:
            chart_json["show_axes"] = True
        if args.chart == "bar":
            chart_json["animation"] = args.animation
    elif args.chart == "gauge":
        chart_json["gauge_value"] = args.gauge_value
        try:
            chart_json["gauge_ranges"] = json.loads(args.gauge_ranges)
        except Exception:
            parser.error("--gauge-ranges must be a valid JSON string.")
        if args.gauge_radius is not None:
            chart_json["radius"] = args.gauge_radius
        if args.gauge_arc_width is not None:
            chart_json["arc_width"] = args.gauge_arc_width
        if args.gauge_start is not None:
            chart_json["gauge_start"] = args.gauge_start
        if args.gauge_end is not None:
            chart_json["gauge_end"] = args.gauge_end

    with open(temp_data_path, "w") as f:
        json.dump(chart_json, f)

    # Call manim to render the scene, passing the temp file path and animation style as env variables
    cmd = [
        sys.executable, "-m", "manim", chart_file, scene_name,
        "-o", args.output,
    ]
    if os.path.exists("../manim.cfg"):
        cmd.extend(["--config_file", "../manim.cfg"])
    env = os.environ.copy()
    env["CHART_DATA_FILE"] = temp_data_path
    if args.chart == "bar":
        env["BAR_ANIMATION_STYLE"] = args.animation
    subprocess.run(cmd, cwd=os.path.dirname(__file__), env=env)

    # Clean up temp file
    if os.path.exists(temp_data_path):
        os.remove(temp_data_path)

if __name__ == "__main__":
    main() 


    import pandas as pd
from botocore.exceptions import NoCredentialsError

from utils.animation import CollectiveRisingAnimation, CollectiveRisingAnimationBW
from utils.date_time import date_time
from manim import config
from config import parent_dir
import logging
import time
import boto3
import requests

aws_s3_bucket = 'whilter-platform-prod-media'  # Replace with your S3 bucket name
aws_s3_region = 'ap-south-1'# Replace with your region (e.g., 'us-west-2')
aws_dir = 'fund-performance'
s3_client = boto3.client('s3', region_name=aws_s3_region)
# Replace with your region (e.g., 'us-west-2')

def stop_ec2_instance(instance_id):
    # Create an EC2 resource
    ec2 = boto3.client('ec2', region_name='ap-south-1')  # Adjust the region if necessary

    try:
        # Stop the EC2 instance
        response = ec2.stop_instances(InstanceIds=[instance_id])
        print(f"Stopping instance {instance_id}...")
        print(response)  # Print response to see the result
    except Exception as e:
        print(f"Error stopping the instance: {e}")



def get_instance_id():
    # Step 1: Get the token for IMDSv2
    token_url = "http://169.254.169.254/latest/api/token"
    token_response = requests.put(token_url, headers={"X-aws-ec2-metadata-token-ttl-seconds": "21600"})

    if token_response.status_code == 200:
        token = token_response.text
    else:
        print("Failed to get token")
        return None

    # Step 2: Use the token to access metadata
    metadata_url = "http://169.254.169.254/latest/meta-data/instance-id"
    headers = {"X-aws-ec2-metadata-token": token}

    metadata_response = requests.get(metadata_url, headers=headers)

    if metadata_response.status_code == 200:
        return metadata_response.text
    else:
        print("Failed to get metadata")
        return None



def upload_to_s3(file_path, s3_key):
    """Upload the file to S3 and return the public URL"""
    try:
        with open(file_path, 'rb') as data:
            s3_client.upload_fileobj(data, aws_s3_bucket, s3_key, ExtraArgs={'ContentType': 'video/mp4', })
        s3_url = f'https://{aws_s3_bucket}/{s3_key}'
        return s3_url
    except NoCredentialsError:
        logging.error("No AWS credentials found.")
        return None
    except Exception as e:
        logging.error(f"Error uploading to S3: {e}")
        return None

if __name__ == "__main__":
    # load data
    columns_to_use = ["MatrixLeadID", "customer_name", "updatedon", "currentfundvalue"]
    data = pd.read_csv("data/Batch1.csv", usecols=columns_to_use)

    # Copy data for processing
    new_data = data.copy()

    # Convert updatedon to datetime format
    new_data['updatedon'] = new_data['updatedon'].str.replace('-', '/')
    new_data['updatedon'] = pd.to_datetime(new_data['updatedon'], errors='coerce')

    # Sort data by MatrixLeadID and updatedon
    sorted_data = new_data.sort_values(by=['MatrixLeadID', 'updatedon'], ascending=[True, True]).reset_index(drop=True)

    # Format updatedon to YYYY-MM
    sorted_data['updatedon'] = sorted_data['updatedon'].dt.strftime('%Y-%m')

    # Remove rows with currentfundvalue = 0
    sorted_data = sorted_data[sorted_data['currentfundvalue'] != 0].reset_index(drop=True)

    # Remove rows with NaN values in customer_name
    sorted_data = sorted_data[~sorted_data['customer_name'].isna()]

    # List of unique MatrixLeadID values
    matrixleadid_values = sorted_data['MatrixLeadID'].unique()

    # Length of unique MatrixLeadID values
    matrix_len = len(matrixleadid_values)

    print(f"\nMatrixLeadID unique values: {matrix_len}\n")

    current_count = 0
    print(f"\nðŸ” Processing starts at : {date_time()}")

    for value in matrixleadid_values:
        current_count += 1
        print(f"\nðŸ” Processing {current_count}/{matrix_len} for MatrixLeadID: {value}")
        filtered_data = sorted_data[sorted_data['MatrixLeadID'] == value].loc[:, ['updatedon', 'currentfundvalue']]
        data_for_graph = filtered_data['currentfundvalue'].tolist()
        print(f"\nMatrixLeadID: {value} Data for graph:\n{data_for_graph}")

        # colored animation
        config.output_file = f"{parent_dir}/outputs/{value}_CLR.mp4"
        CollectiveRisingAnimation(stock_values=data_for_graph).render()
        print(f"\nâœ… Colored animation for {value} completed.\n")
        key_colored = aws_dir + "/" + f"{value}_CLR.mp4"
        upload_to_s3(config.output_file, key_colored)

        # black and white animation
        config.output_file = f"{parent_dir}/outputs/{value}_BW.mp4"
        CollectiveRisingAnimationBW(stock_values=data_for_graph).render()
        print(f"\nâœ… Black and white animation for {value} completed.\n")
        key_bw = aws_dir + "/" + f"{value}_BW.mp4"
        upload_to_s3(config.output_file, key_bw)

    print("\nðŸ‘ Animation generation complete. Check the 'outputs' folder for results.")
    print(f"\nðŸ” Processing ends at : {date_time()}")

    if __name__ == "__main__":
        pass
    instance_id = get_instance_id()
    stop_ec2_instance(instance_id)
