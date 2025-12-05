import boto3
import asyncio
from botocore.exceptions import ClientError
from polyscribe_backend.config.settings import settings
import logging
from functools import partial

logger = logging.getLogger(__name__)

class StorageClient:
    def __init__(self):
        self.s3 = boto3.client(
            's3',
            endpoint_url=settings.S3_ENDPOINT_URL,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY.get_secret_value()
        )

    async def upload_file_async(self, file_obj, object_name: str) -> str:
        """
        Non-blocking upload for FastAPI.
        Runs the synchronous boto3 upload in a separate thread.
        """
        loop = asyncio.get_event_loop()
        try:
            # Run upload_fileobj in a thread pool
            await loop.run_in_executor(
                None, 
                partial(self.s3.upload_fileobj, file_obj, settings.S3_BUCKET_NAME, object_name)
            )
            return object_name
        except ClientError as e:
            logger.error(f"S3 Upload Error: {e}")
            raise e

    def download_file(self, object_name: str, dest_path: str):
        """Worker uses this (Synchronous is fine for Celery)."""
        try:
            self.s3.download_file(settings.S3_BUCKET_NAME, object_name, dest_path)
        except ClientError as e:
            logger.error(f"S3 Download Error: {e}")
            raise e
            
    def check_health(self) -> bool:
        """Deep health check."""
        try:
            self.s3.head_bucket(Bucket=settings.S3_BUCKET_NAME)
            return True
        except:
            return False
        
    def generate_presigned_upload(self, object_name: str, expiration=3600) -> dict:
        """
        Generates a secure URL that allows the client to upload directly to S3.
        """
        try:
            response = self.s3.generate_presigned_post(
                Bucket=settings.S3_BUCKET_NAME,
                Key=object_name,
                Fields=None,
                Conditions=[
                    ["content-length-range", 0, settings.MAX_FILE_SIZE_MB * 1024 * 1024],
                    # ["eq", "$Content-Type", "application/pdf"] # strict checking
                ],
                ExpiresIn=expiration
            )
            return response
        except ClientError as e:
            logger.error(f"Error generating presigned URL: {e}")
            return None