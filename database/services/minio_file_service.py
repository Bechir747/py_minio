import logging
import uuid
from typing import Optional, Tuple
from werkzeug.utils import secure_filename

from minio_client import minio_client

logger = logging.getLogger(__name__)


class MinIOFileService:
    """Service for MinIO file operations"""
    
    DEFAULT_BUCKET = "uploads"
    
    def generate_object_name(self, filename: str) -> str:
        """Generate unique object name preserving extension"""
        ext = secure_filename(filename).split('.')[-1] if '.' in filename else ''
        if ext:
            return f"{uuid.uuid4().hex}.{ext}"
        return uuid.uuid4().hex
    
    def upload_file(
        self,
        file_data: bytes,
        bucket: Optional[str] = None,
        object_name: Optional[str] = None,
        content_type: str = "application/octet-stream"
    ) -> Tuple[str, str, int]:
        """
        Upload file to MinIO
        
        Args:
            file_data: File bytes
            bucket: Target bucket (default: uploads)
            object_name: Object name (auto-generated if not provided)
            content_type: MIME type
            
        Returns:
            Tuple of (bucket, object_name, size)
        """
        bucket = bucket or self.DEFAULT_BUCKET
        object_name = object_name or self.generate_object_name("file")
        
        minio_client.upload_bytes(
            bucket=bucket,
            object_name=object_name,
            data=file_data,
            content_type=content_type
        )
        
        return bucket, object_name, len(file_data)
    
    def delete_file(self, bucket: str, object_name: str) -> bool:
        """
        Delete file from MinIO
        
        Args:
            bucket: Bucket name
            object_name: Object name
            
        Returns:
            True if successful
        """
        try:
            minio_client.delete_file(bucket, object_name)
            return True
        except Exception as e:
            logger.error(f"Failed to delete file from MinIO: {e}")
            raise
    
    def get_presigned_url(
        self,
        bucket: str,
        object_name: str,
        expires: int = 3600
    ) -> str:
        """
        Generate presigned URL for file download
        
        Args:
            bucket: Bucket name
            object_name: Object name
            expires: URL expiration in seconds (default: 1 hour)
            
        Returns:
            Presigned URL string
        """
        return minio_client.get_presigned_url(bucket, object_name, expires)
    
    def file_exists(self, bucket: str, object_name: str) -> bool:
        """Check if file exists in MinIO"""
        try:
            objects = minio_client.list_objects(bucket, prefix=object_name)
            return object_name in objects
        except Exception:
            return False


# Singleton instance
minio_file_service = MinIOFileService()
