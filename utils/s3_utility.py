import boto3
from botocore.exceptions import ClientError
from botocore.client import Config
import os
from fastapi import HTTPException
from dotenv import load_dotenv
from urllib.parse import urlparse

# Load environment variables
load_dotenv()

class S3Utility:
    def __init__(self):
        self.s3_client = boto3.client(
            's3',
            region_name=os.getenv("AWS_REGION"),  # Match your bucket region
            config=Config(signature_version='s3v4')
        )
        self.bucket_name = os.getenv("S3_BUCKET_NAME")

    async def upload_file(self, file_content: bytes, file_name: str, folder: str) -> str:
        """
        Upload a file to S3 bucket
        Args:
            file_content: Bytes content of the file
            file_name: Name of the file to be stored
            folder: S3 folder path
        Returns:
            dict: Response with file URL and status

        """
        try:
            s3_key = f"{folder}/{file_name}"
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=s3_key,
                Body=file_content
            )
            file_url = f"https://{self.bucket_name}.s3.amazonaws.com/{s3_key}"
            print(file_url)
            return file_url
        except ClientError as e:
            raise HTTPException(status_code=500, detail=f"Failed to upload file to S3: {str(e)}")
        
    async def upload_file_by_url(self, file_content: bytes, url: str) -> str:
        """
        Upload a file to S3 bucket
        Args:
            file_content: Bytes content of the file
            file_name: Name of the file to be stored
        Returns:
            dict: Response with file URL and status

        """
        try:
            key = get_s3_key_from_url(url)
            print(f"Uploading file to S3 with key: {key}")
            s3_key = f"{key}"
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=s3_key,
                Body=file_content
            )
            file_url = f"https://{self.bucket_name}.s3.amazonaws.com/{s3_key}"
            print(file_url)
            return file_url
        except ClientError as e:
            raise HTTPException(status_code=500, detail=f"Failed to upload file to S3: {str(e)}")

    async def get_data_from_s3_by_url(self, url: str) -> bytes:
        """
        Retrieve data from S3 bucket by url
        Args:
            url: S3 object url
        Returns:
            bytes: Data retrieved from S3
        """
        try:
            key = get_s3_key_from_url(url)
            response = self.s3_client.get_object(Bucket=self.bucket_name, Key=key)
            return response['Body'].read()
        except ClientError as e:
            if e.response['Error']['Code'] == 'NoSuchKey':
                raise HTTPException(status_code=404, detail="File not found in S3")
            raise HTTPException(status_code=500, detail=f"Failed to retrieve file from S3: {str(e)}")
    
    async def get_file(self, file_name: str, folder: str) -> bytes:
        """
        Retrieve a file from S3 bucket
        Args:
            file_name: Name of the file to retrieve
            folder: S3 folder path 
        Returns:
            bytes: File content
        """
        try:
            s3_key = f"{folder}/{file_name}"
            response = self.s3_client.get_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            return response['Body'].read()
        except ClientError as e:
            if e.response['Error']['Code'] == 'NoSuchKey':
                raise HTTPException(status_code=404, detail="File not found in S3")
            raise HTTPException(status_code=500, detail=f"Failed to retrieve file from S3: {str(e)}")

    async def generate_presigned_url(self, file_url: str, expiration: int = 604800) -> str:
        try:
            s3_key = get_s3_key_from_url(file_url)
            presigned_url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={
                    'Bucket': self.bucket_name,
                    'Key': s3_key
                },
                ExpiresIn=expiration
            )
            return presigned_url
        except ClientError as e:
            if e.response['Error']['Code'] == 'NoSuchKey':
                raise HTTPException(status_code=404, detail="File not found in S3")
            raise HTTPException(status_code=500, detail=f"Failed to generate presigned URL: {str(e)}")

    async def delete_file(self, file_name: str, folder: str) -> dict:
        """
        Delete a file from S3 bucket
        Args:
            file_name: Name of the file to delete
            folder: S3 folder path 
        Returns:
            dict: Response with deletion status
        """
        try:
            s3_key = f"{folder}/{file_name}"
            self.s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            return {"status": "success", "message": f"File {file_name} deleted successfully"}
        except ClientError as e:
            if e.response['Error']['Code'] == 'NoSuchKey':
                raise HTTPException(status_code=404, detail="File not found in S3")
            raise HTTPException(status_code=500, detail=f"Failed to delete file from S3: {str(e)}")

def get_s3_key_from_url(url: str) -> str:
    """
    Extract the S3 object key (path in the bucket) from the S3 URL.
    
    Assumes the URL is of the form:
    https://<bucket-name>.s3.amazonaws.com/<key>
    or
    https://s3.<region>.amazonaws.com/<bucket-name>/<key>
    """
    parsed_url = urlparse(url)
    
    # Remove the leading slash from the path
    path = parsed_url.path.lstrip('/')
    
    # Some URLs have bucket in domain, others in path, handle basic case:
    # If bucket is in domain (like bucket.s3.amazonaws.com), path is the key
    # If bucket is in path (like s3.amazonaws.com/bucket/key), first path segment is bucket
    
    # Extract bucket from hostname if possible
    host_parts = parsed_url.netloc.split('.')
    
    if len(host_parts) >= 4 and host_parts[1] == 's3':
        # URL format: bucket.s3.amazonaws.com/key
        # So path is just key
        return path
    else:
        # URL format: s3.amazonaws.com/bucket/key
        # So first part of path is bucket, rest is key
        path_parts = path.split('/', 1)
        if len(path_parts) == 2:
            return path_parts[1]
        else:
            # no key found
            return ''