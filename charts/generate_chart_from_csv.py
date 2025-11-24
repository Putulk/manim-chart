import json
import pandas as pd
import boto3
import os
import sys
import subprocess
import logging
from io import StringIO

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def read_config():
    """Read the chart configuration from JSON file"""
    try:
        with open('/home/ubuntu/chart_config.json', 'r') as f:
            config = json.load(f)
        logger.info("Configuration loaded successfully")
        return config
    except Exception as e:
        logger.error(f"Error reading config: {e}")
        raise

def download_csv_from_s3(s3_path, bucket_name):
    """Download CSV file from S3"""
    try:
        s3_client = boto3.client('s3')
        
        # Remove s3:// prefix if present
        if s3_path.startswith('s3://'):
            s3_path = s3_path.replace(f's3://{bucket_name}/', '')
        
        logger.info(f"Downloading CSV from s3://{bucket_name}/{s3_path}")
        
        # Get the object from S3
        response = s3_client.get_object(Bucket=bucket_name, Key=s3_path)
        csv_content = response['Body'].read().decode('utf-8')
        
        # Read CSV into pandas DataFrame
        df = pd.read_csv(StringIO(csv_content))
        logger.info(f"CSV loaded successfully. Shape: {df.shape}")
        logger.info(f"Columns: {list(df.columns)}")
        
        return df
    except Exception as e:
        logger.error(f"Error downloading CSV from S3: {e}")
        raise

def process_csv_data(df, config):
    """Process CSV data according to configuration"""
    try:
        user_id_col = config['user_id_column']
        label_col = config['label_column']
        data_col = config['data_column']
        user_id = config['user_id']
        
        # Filter data for specific user if user_id_column is provided
        if user_id_col in df.columns and user_id:
            df_filtered = df[df[user_id_col] == user_id]
            logger.info(f"Filtered data for user {user_id}. Rows: {len(df_filtered)}")
        else:
            df_filtered = df
            logger.info("No user filtering applied")
        
        if df_filtered.empty:
            raise ValueError(f"No data found for user {user_id}")
        
        # Extract labels and data
        if label_col not in df_filtered.columns:
            raise ValueError(f"Label column '{label_col}' not found in CSV")
        if data_col not in df_filtered.columns:
            raise ValueError(f"Data column '{data_col}' not found in CSV")
        
        labels = df_filtered[label_col].astype(str).tolist()
        data = pd.to_numeric(df_filtered[data_col], errors='coerce').fillna(0).tolist()
        
        logger.info(f"Processed data - Labels: {len(labels)}, Data points: {len(data)}")
        logger.info(f"Labels: {labels}")
        logger.info(f"Data: {data}")
        
        return labels, data
    except Exception as e:
        logger.error(f"Error processing CSV data: {e}")
        raise

def prepare_chart_arguments(config, labels, data):
    """Prepare command line arguments for chart generation"""
    chart_type = config['chart_type']
    args = [
        'python3', '/home/ubuntu/__main__.py',
        chart_type,
        '--data'] + [str(d) for d in data] + [
        '--labels'] + labels + [
        '--output', f'/home/ubuntu/{config["user_id"]}_{chart_type}_chart.mp4'
    ]
    
    # Add chart-specific parameters
    if config.get('color'):
        args.extend(['--colors', config['color']])
    
    if chart_type == 'line':
        if config.get('line_width'):
            args.extend(['--thickness', str(config['line_width'])])
        if config.get('curve_line', False):
            args.append('--curve')
        if config.get('area_fill', False):
            args.append('--area')
        args.append('--show-axes')
    
    elif chart_type == 'bar':
        animation_style = config.get('animation_style', 'grow')
        args.extend(['--animation', animation_style])
    
    elif chart_type == 'gauge':
        # For gauge charts, we need to handle differently
        # Assuming first data point is the gauge value
        gauge_value = data[0] if data else 0
        
        # Create gauge ranges based on data range
        min_val = min(data) if data else 0
        max_val = max(data) if data else 100
        
        gauge_ranges = [
            {"label": "LOW", "start": 180, "end": 120, "color": "green", "tick": f"{min_val}-{min_val + (max_val-min_val)/3:.0f}"},
            {"label": "NORMAL", "start": 120, "end": 60, "color": "yellow", "tick": f"{min_val + (max_val-min_val)/3:.0f}-{min_val + 2*(max_val-min_val)/3:.0f}"},
            {"label": "HIGH", "start": 60, "end": 0, "color": "red", "tick": f"{min_val + 2*(max_val-min_val)/3:.0f}-{max_val}"}
        ]
        
        args = [
            'python3', '/home/ubuntu/__main__.py',
            'gauge',
            '--gauge-value', str(gauge_value),
            '--gauge-ranges', json.dumps(gauge_ranges),
            '--output', f'/home/ubuntu/{config["user_id"]}_gauge_chart.mp4'
        ]
        
        if config.get('radius'):
            args.extend(['--gauge-radius', str(config['radius'])])
        if config.get('arc'):
            args.extend(['--gauge-arc-width', str(config['arc'])])
    
    logger.info(f"Chart generation command: {' '.join(args)}")
    return args

def generate_chart(args):
    """Generate chart using Manim"""
    try:
        logger.info("Starting chart generation...")
        
        # Change to the directory containing chart scripts
        os.chdir('/home/ubuntu')
        
        # Run the chart generation command
        result = subprocess.run(args, capture_output=True, text=True, timeout=300)
        
        if result.returncode == 0:
            logger.info("Chart generated successfully!")
            logger.info(f"Output: {result.stdout}")
        else:
            logger.error(f"Chart generation failed with return code {result.returncode}")
            logger.error(f"Error: {result.stderr}")
            raise RuntimeError(f"Chart generation failed: {result.stderr}")
            
    except subprocess.TimeoutExpired:
        logger.error("Chart generation timed out")
        raise
    except Exception as e:
        logger.error(f"Error generating chart: {e}")
        raise

def upload_result_to_s3(config):
    """Upload generated chart video to S3"""
    try:
        s3_client = boto3.client('s3')
        
        chart_type = config['chart_type']
        user_id = config['user_id']
        bucket_name = config['s3_bucket']
        
        local_file = f'/home/ubuntu/{user_id}_{chart_type}_chart.mp4'
        s3_key = f'generated-charts/{user_id}/{chart_type}_chart_{pd.Timestamp.now().strftime("%Y%m%d_%H%M%S")}.mp4'
        
        if os.path.exists(local_file):
            logger.info(f"Uploading {local_file} to s3://{bucket_name}/{s3_key}")
            s3_client.upload_file(local_file, bucket_name, s3_key)
            
            # Update the config with the S3 path for the video
            video_url = f's3://{bucket_name}/{s3_key}'
            logger.info(f"Chart uploaded successfully to: {video_url}")
            
            # Save the result path to a file for the Java application to read
            with open('/home/ubuntu/chart_result.json', 'w') as f:
                json.dump({
                    'user_id': user_id,
                    'video_path': video_url,
                    'chart_type': chart_type,
                    'status': 'success'
                }, f)
                
        else:
            logger.error(f"Generated chart file not found: {local_file}")
            raise FileNotFoundError(f"Chart file not found: {local_file}")
            
    except Exception as e:
        logger.error(f"Error uploading result to S3: {e}")
        # Save error result
        with open('/home/ubuntu/chart_result.json', 'w') as f:
            json.dump({
                'user_id': config.get('user_id', 'unknown'),
                'video_path': None,
                'chart_type': config.get('chart_type', 'unknown'),
                'status': 'error',
                'error_message': str(e)
            }, f)
        raise

def main():
    """Main function to orchestrate chart generation from CSV"""
    try:
        logger.info("Starting CSV chart generation process...")
        
        # Read configuration
        config = read_config()
        
        # Download and read CSV from S3
        df = download_csv_from_s3(config['csv_path'], config['s3_bucket'])
        
        # Process CSV data
        labels, data = process_csv_data(df, config)
        
        # Prepare chart generation arguments
        args = prepare_chart_arguments(config, labels, data)
        
        # Generate chart
        generate_chart(args)
        
        # Upload result to S3
        upload_result_to_s3(config)
        
        logger.info("Chart generation process completed successfully!")
        
    except Exception as e:
        logger.error(f"Chart generation process failed: {e}")
        # Ensure we save the error result
        try:
            with open('/home/ubuntu/chart_result.json', 'w') as f:
                json.dump({
                    'user_id': 'unknown',
                    'video_path': None,
                    'chart_type': 'unknown',
                    'status': 'error',
                    'error_message': str(e)
                }, f)
        except:
            pass
        sys.exit(1)

if __name__ == "__main__":
    main()