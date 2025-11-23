# Mini WeTransfer Clone

A file upload application that allows users to upload files directly to AWS S3 using presigned URLs.

## Architecture

1. **Frontend**: User selects a file
2. **Backend**: Generates a presigned S3 URL (valid for 60 seconds)
3. **Frontend**: Uploads file directly to S3 using the presigned URL

## Setup Instructions

### Prerequisites

- Python 3.7+
- AWS Account with S3 bucket access
- pip (Python package manager)

### Backend Setup

1. Navigate to the backend directory:
```bash
cd backend
```

2. Create a virtual environment (recommended):
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables (optional - defaults are in code):
```bash
# Copy .env.example to .env and update with your credentials
cp ../.env.example ../.env
```

5. Run the Flask server:
```bash
python app.py
```

The backend will run on `http://localhost:5000`

### Frontend Setup

1. Open `frontend/index.html` in a web browser, or

2. Use a local server (recommended):
```bash
# Using Python
cd frontend
python3 -m http.server 8000

# Or using Node.js (if you have it)
npx http-server -p 8000
```

3. Open `http://localhost:8000` in your browser

### AWS S3 CORS Configuration (IMPORTANT!)

**You must configure CORS on your S3 bucket** to allow direct browser uploads. Without this, you'll get 403 Forbidden errors.

1. Go to AWS S3 Console → Your bucket (`project-file-sharer`)
2. Click on the **Permissions** tab
3. Scroll down to **Cross-origin resource sharing (CORS)**
4. Click **Edit** and paste this configuration:

```json
[
    {
        "AllowedHeaders": [
            "*"
        ],
        "AllowedMethods": [
            "PUT",
            "POST",
            "GET",
            "HEAD"
        ],
        "AllowedOrigins": [
            "*"
        ],
        "ExposeHeaders": [
            "ETag"
        ],
        "MaxAgeSeconds": 3000
    }
]
```

**For production**, replace `"AllowedOrigins": ["*"]` with your specific domain:
```json
"AllowedOrigins": [
    "http://localhost:8000",
    "https://yourdomain.com"
]
```

5. Click **Save changes**

### AWS IAM Permissions (REQUIRED!)

**Your AWS IAM user needs permission to upload AND download files from S3.** Without this, you'll get `AccessDenied` errors.

#### Steps to Add IAM Permissions:

1. Go to **AWS IAM Console**: https://console.aws.amazon.com/iam/
2. Click **Users** in the left sidebar
3. Find and click on your user: `akhil`
4. Click the **Permissions** tab
5. Click **Add permissions** → **Create inline policy** (or edit existing policy)
6. Click the **JSON** tab and paste this policy:

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "s3:PutObject",
                "s3:PutObjectAcl",
                "s3:GetObject"
            ],
            "Resource": "arn:aws:s3:::project-file-sharer/temp/*"
        }
    ]
}
```

**Important:** 
- You need both `s3:PutObject` (for uploads) and `s3:GetObject` (for downloads)!
- Files are now stored in the `temp/` folder (changed from `files/`) to work with the lifecycle rule
- If you already created an IAM policy with `files/*`, update it to use `temp/*` instead

**For the entire bucket** (if you want to allow uploads/downloads to any path):

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "s3:PutObject",
                "s3:PutObjectAcl",
                "s3:GetObject"
            ],
            "Resource": "arn:aws:s3:::project-file-sharer/*"
        }
    ]
}
```

7. Click **Next**, give it a name like `S3UploadPolicy`, then click **Create policy**

#### Alternative: Using Bucket Policy

You can also add a bucket policy directly on the S3 bucket:

1. Go to **S3 Console** → Your bucket (`project-file-sharer`)
2. Click **Permissions** tab
3. Scroll to **Bucket policy**
4. Click **Edit** and add:

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Sid": "AllowPutObject",
            "Effect": "Allow",
            "Principal": {
                "AWS": "arn:aws:iam::049679603926:user/akhil"
            },
            "Action": "s3:PutObject",
            "Resource": "arn:aws:s3:::project-file-sharer/temp/*"
        }
    ]
}
```

**Note:** Replace `049679603926` with your actual AWS account ID if different.

### Required IAM Permissions Summary

Your AWS credentials need these permissions:
- `s3:PutObject` - **REQUIRED** - To generate presigned URLs and allow uploads
- `s3:GetObject` - **REQUIRED** - To generate presigned download URLs and allow downloads
- `s3:PutObjectAcl` - Recommended - For object ACL control

### S3 Lifecycle Rule (Auto-Delete After 1 Day)

**Files uploaded to the `temp/` folder are automatically deleted after 1 day** to prevent storage costs from accumulating.

#### Option 1: AWS Console (Easiest)

1. Go to **AWS S3 Console**: https://s3.console.aws.amazon.com/
2. Click on your bucket: `project-file-sharer`
3. Click the **Management** tab
4. Scroll down to **Lifecycle rules**
5. Click **Create lifecycle rule**
6. Configure the rule:
   - **Rule name**: `DeleteTempFilesAfter1Day`
   - **Rule scope**: Choose **Limit the scope of this rule using one or more filters**
   - **Prefix**: Enter `temp/`
   - Click **Next**
7. Under **Lifecycle rule actions**, check **Expire current versions of objects**
   - **Expire objects**: `1` day(s) after creation
   - Click **Next**
8. Review and click **Create rule**

#### Option 2: AWS CLI

```bash
aws s3api put-bucket-lifecycle-configuration \
  --bucket project-file-sharer \
  --lifecycle-configuration file://s3-lifecycle-rule.json
```

#### Option 3: Python Script

Use the provided Python script:

```bash
cd backend
python3 setup_lifecycle_rule.py
```

#### Option 4: Terraform

Use the provided `s3-lifecycle-terraform.tf` file:

```bash
terraform init
terraform plan
terraform apply
```

**Note:** 
- The lifecycle rule will automatically delete any object in the `temp/` folder that is older than 1 day
- This happens automatically in the background - you don't need to do anything else!
- The deletion happens based on object creation date, not last access date

## API Endpoints

### `POST /api/get-upload-url`

Generates a presigned URL for direct S3 upload.

**Request Body:**
```json
{
  "filename": "cat.png",
  "contentType": "image/png"
}
```

**Response:**
```json
{
  "uploadUrl": "https://s3.amazonaws.com/...",
  "s3Key": "temp/uuid-filename.png",
  "originalFilename": "cat.png",
  "expiresIn": 60
}
```

### `GET /health`

Health check endpoint.

## Features

- ✅ Direct S3 upload using presigned URLs
- ✅ Drag and drop file upload
- ✅ Upload progress tracking
- ✅ File size display
- ✅ Modern, responsive UI
- ✅ Error handling
- ✅ Unique file naming (UUID-based)

## Security Notes

⚠️ **Important**: The AWS credentials are currently hardcoded in the backend. For production:

1. Use environment variables (`.env` file)
2. Never commit `.env` to version control
3. Consider using AWS IAM roles instead of access keys
4. Implement proper authentication/authorization
5. Add rate limiting
6. Validate file types and sizes on the backend

## File Structure

```
.
├── backend/
│   ├── app.py              # Flask backend server
│   └── requirements.txt    # Python dependencies
├── frontend/
│   ├── index.html         # Main HTML file
│   ├── styles.css         # Styling
│   └── script.js          # Frontend logic
├── .env.example           # Environment variables template
├── .gitignore            # Git ignore rules
├── s3-lifecycle-rule.json # S3 lifecycle rule configuration (for AWS CLI)
├── s3-lifecycle-terraform.tf # Terraform configuration for lifecycle rule
└── README.md             # This file
```

## Troubleshooting

### 403 Forbidden Error

If you get a **403 Forbidden** error when uploading:

1. **Check S3 CORS Configuration**: The most common cause. Make sure you've configured CORS on your S3 bucket (see above).
2. **Check AWS Credentials**: Verify your AWS Access Key ID and Secret Access Key are correct.
3. **Check IAM Permissions**: Ensure your AWS user/role has `s3:PutObject` permission on the bucket.
4. **Check Bucket Name**: Verify the bucket name `project-file-sharer` exists and is in the correct region (`us-east-1`).

### CORS Errors

- **Backend CORS**: Make sure the backend is running and CORS is enabled (already configured)
- **S3 CORS**: Configure CORS on your S3 bucket (see AWS S3 CORS Configuration above)

### Other Issues

- **Upload fails**: Check AWS credentials and S3 bucket permissions
- **Connection refused**: Verify backend is running on port 5000
- **Network errors**: Check browser console for detailed error messages

