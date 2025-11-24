#!/usr/bin/env python3
"""
Script to set up S3 Lifecycle Rule for automatic deletion of temp/ files after 1 day.
Run this once to configure the lifecycle rule on your S3 bucket.
"""

import boto3
from botocore.exceptions import ClientError
import os

# AWS Configuration
AWS_ACCESS_KEY_ID = os.getenv('AWS_ACCESS_KEY_ID')
AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY')
AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')
S3_BUCKET_NAME = os.getenv('S3_BUCKET_NAME', 'project-file-sharer')

if not AWS_ACCESS_KEY_ID or not AWS_SECRET_ACCESS_KEY:
    raise RuntimeError(
        "Missing AWS credentials. Please set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY "
        "before running this script."
    )

# Initialize S3 client
s3_client = boto3.client(
    's3',
    aws_access_key_id=AWS_ACCESS_KEY_ID,
    aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
    region_name=AWS_REGION
)


def setup_lifecycle_rule():
    """Set up lifecycle rule to delete objects in temp/ folder after 1 day"""
    
    lifecycle_configuration = {
        'Rules': [
            {
                'ID': 'DeleteTempFilesAfter1Day',
                'Status': 'Enabled',
                'Filter': {
                    'Prefix': 'temp/'
                },
                'Expiration': {
                    'Days': 1
                }
            }
        ]
    }
    
    try:
        # Get existing lifecycle configuration
        try:
            existing_config = s3_client.get_bucket_lifecycle_configuration(Bucket=S3_BUCKET_NAME)
            existing_rules = existing_config.get('Rules', [])
            
            # Remove any rule with same ID to avoid duplicates
            filtered_rules = [
                rule for rule in existing_rules
                if rule.get('ID') != 'DeleteTempFilesAfter1Day' and rule.get('Id') != 'DeleteTempFilesAfter1Day'
            ]
            removed_count = len(existing_rules) - len(filtered_rules)
            if removed_count > 0:
                print(f"🧹 Removed {removed_count} existing rule(s) with ID 'DeleteTempFilesAfter1Day'")
            
            # Merge with existing rules
            lifecycle_configuration['Rules'].extend(filtered_rules)
            print(f"📋 Found {len(filtered_rules)} existing rule(s), will merge with new rule...")
            
        except ClientError as e:
            if e.response['Error']['Code'] != 'NoSuchLifecycleConfiguration':
                raise
            print("📋 No existing lifecycle rules found, creating new configuration...")
        
        # Apply lifecycle configuration
        s3_client.put_bucket_lifecycle_configuration(
            Bucket=S3_BUCKET_NAME,
            LifecycleConfiguration=lifecycle_configuration
        )
        
        print("✅ Successfully configured S3 Lifecycle Rule!")
        print(f"   Bucket: {S3_BUCKET_NAME}")
        print(f"   Rule: DeleteTempFilesAfter1Day")
        print(f"   Action: Delete objects in 'temp/' folder after 1 day")
        print("\n💡 Files uploaded to temp/ will be automatically deleted after 24 hours.")
        
    except ClientError as e:
        error_code = e.response.get('Error', {}).get('Code', 'Unknown')
        error_message = str(e)
        print(f"❌ Error setting up lifecycle rule: {error_code}")
        print(f"   {error_message}")
        print("\n💡 Make sure your IAM user has 's3:PutLifecycleConfiguration' permission.")
        return False
    
    return True


if __name__ == '__main__':
    print("🚀 Setting up S3 Lifecycle Rule...")
    print(f"   Bucket: {S3_BUCKET_NAME}\n")
    
    success = setup_lifecycle_rule()
    
    if success:
        print("\n✨ Done! Your lifecycle rule is now active.")
    else:
        print("\n⚠️  Setup failed. Please check the error messages above.")

