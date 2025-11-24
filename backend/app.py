from flask import Flask, request, jsonify
from flask_cors import CORS
import boto3
from botocore.exceptions import ClientError
import os
import uuid
from datetime import datetime

app = Flask(__name__)
# Enable CORS with more permissive settings
CORS(app, resources={
    r"/api/*": {
        "origins": "*",
        "methods": ["GET", "POST", "PUT", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization"]
    }
})

# AWS Configuration (must be provided via environment variables)
AWS_ACCESS_KEY_ID = os.getenv('AWS_ACCESS_KEY_ID')
AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY')
AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')
S3_BUCKET_NAME = os.getenv('S3_BUCKET_NAME', 'project-file-sharer')
S3_KEY_PREFIX = os.getenv('S3_KEY_PREFIX', 'temp/')

if not AWS_ACCESS_KEY_ID or not AWS_SECRET_ACCESS_KEY:
    raise RuntimeError(
        "Missing AWS credentials. Please set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY "
        "via environment variables or a .env file."
    )

# Initialize S3 client
s3_client = boto3.client(
    's3',
    aws_access_key_id=AWS_ACCESS_KEY_ID,
    aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
    region_name=AWS_REGION
)


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy'}), 200


@app.route('/api/get-upload-url', methods=['POST', 'OPTIONS'])
def get_upload_url():
    # Handle CORS preflight
    if request.method == 'OPTIONS':
        response = jsonify({})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
        response.headers.add('Access-Control-Allow-Methods', 'POST, OPTIONS')
        return response
    """
    Generate a presigned URL for direct S3 upload
    Expected JSON body: {"filename": "cat.png", "contentType": "image/png"}
    """
    try:
        data = request.get_json()
        
        if not data or 'filename' not in data:
            return jsonify({'error': 'Filename is required'}), 400
        
        filename = data['filename']
        content_type = data.get('contentType', 'application/octet-stream')
        
        # Generate a unique file name to avoid conflicts
        file_extension = os.path.splitext(filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        s3_key = f"{S3_KEY_PREFIX}{unique_filename}"
        
        # Generate presigned URL (valid for 60 seconds)
        try:
            presigned_url = s3_client.generate_presigned_url(
                'put_object',
                Params={
                    'Bucket': S3_BUCKET_NAME,
                    'Key': s3_key,
                    'ContentType': content_type
                },
                ExpiresIn=60  # 60 seconds
            )
            
            print(f"Generated presigned URL for {s3_key}")  # Debug log
            
            return jsonify({
                'uploadUrl': presigned_url,
                's3Key': s3_key,
                'originalFilename': filename,
                'contentType': content_type,  # Include so frontend can match it
                'expiresIn': 60
            }), 200
            
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            error_message = str(e)
            print(f"AWS S3 Error: {error_code} - {error_message}")  # Debug log
            return jsonify({
                'error': f'AWS S3 error: {error_code} - {error_message}',
                'details': str(e)
            }), 500
            
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500


@app.route('/api/get-download-url', methods=['POST', 'OPTIONS'])
def get_download_url():
    # Handle CORS preflight
    if request.method == 'OPTIONS':
        response = jsonify({})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
        response.headers.add('Access-Control-Allow-Methods', 'POST, OPTIONS')
        return response
    """
    Generate a presigned URL for downloading a file from S3
    Expected JSON body: {"s3Key": "files/uuid-filename.png"}
    Optional: {"s3Key": "...", "expiresIn": 3600} (default: 1 hour)
    """
    try:
        data = request.get_json()
        
        if not data or 's3Key' not in data:
            return jsonify({'error': 's3Key is required'}), 400
        
        s3_key = data['s3Key']
        expires_in = data.get('expiresIn', 3600)  # Default: 1 hour
        
        # Validate expires_in (max 7 days = 604800 seconds)
        if expires_in > 604800:
            expires_in = 604800
        if expires_in < 1:
            expires_in = 3600
        
        # Generate presigned download URL
        try:
            presigned_url = s3_client.generate_presigned_url(
                'get_object',
                Params={
                    'Bucket': S3_BUCKET_NAME,
                    'Key': s3_key
                },
                ExpiresIn=expires_in
            )
            
            print(f"Generated download URL for {s3_key} (expires in {expires_in}s)")  # Debug log
            
            return jsonify({
                'downloadUrl': presigned_url,
                's3Key': s3_key,
                'expiresIn': expires_in
            }), 200
            
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            error_message = str(e)
            print(f"AWS S3 Error: {error_code} - {error_message}")  # Debug log
            return jsonify({
                'error': f'AWS S3 error: {error_code} - {error_message}',
                'details': str(e)
            }), 500
            
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

