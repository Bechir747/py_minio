import os
import logging
from datetime import timedelta
from io import BytesIO
from typing import Optional

from minio import Minio, S3Error
from minio.commonconfig import CopySource
from dotenv import load_dotenv
from utils import generate_name
load_dotenv()

logger = logging.getLogger(__name__)


class MinIOClient:
    DEFAULT_BUCKETS = {
        "models",
        "datasets",
        "uploads",
        "output",
    }

    def __init__(self):
        self.client = Minio(
            endpoint=os.getenv("MINIO_ENDPOINT"),
            access_key=os.getenv("MINIO_ACCESS_KEY"),
            secret_key=os.getenv("MINIO_SECRET_KEY"),
            secure=os.getenv("MINIO_SECURE", "false").lower() == "true",
        )

    # region BUCKET MANAGEMENT

    def ensure_buckets(self, buckets: Optional[set] = None):
        """Create required buckets if missing (idempotent)"""
        buckets = buckets or self.DEFAULT_BUCKETS

        for bucket in buckets:
            if not self.client.bucket_exists(bucket):
                self.client.make_bucket(bucket)
                logger.info("Created bucket: %s", bucket)

    def create_bucket(self, bucket: str, exist_ok: bool = True):
        """
        Create a bucket.
        If exist_ok=True, do nothing if bucket already exists.
        """
        if self.client.bucket_exists(bucket):
            if exist_ok:
                return
            raise ValueError(f"Bucket '{bucket}' already exists")

        self.client.make_bucket(bucket)

    def is_bucket_exists(self, bucket: str) -> bool:
        """Check if a bucket exists"""
        return self.client.bucket_exists(bucket)

    def list_buckets(self):
        """List all buckets"""
        return [bucket.name for bucket in self.client.list_buckets()]

    def rename_bucket(self, old_name: str, new_name: str):
        """Rename bucket (copy all objects to new bucket, then delete old bucket)"""
        if not self.client.bucket_exists(old_name):
            raise ValueError(f"Bucket '{old_name}' does not exist")
        if self.client.bucket_exists(new_name):
            raise ValueError(f"Bucket '{new_name}' already exists")

        self.create_bucket(new_name)

        objects = self.client.list_objects(old_name, recursive=True)
        for obj in objects:
            self.client.copy_object(
                new_name,
                obj.object_name,
                CopySource(old_name, obj.object_name),
            )
            self.client.remove_object(old_name, obj.object_name)

        self.client.remove_bucket(old_name)

    def clear_bucket(self, bucket: str):
        """
        Delete all objects in a bucket but keep the bucket itself.
        """
        if not self.client.bucket_exists(bucket):
            raise ValueError(f"Bucket '{bucket}' does not exist")

        objects = self.client.list_objects(bucket, recursive=True)
        for obj in objects:
            self.client.remove_object(bucket, obj.object_name)

    def remove_bucket(self, bucket: str, force: bool = False):
        """
        Remove a bucket.

        force=False → bucket must be empty
        force=True  → deletes all objects first (DANGEROUS)
        """
        if not self.client.bucket_exists(bucket):
            raise ValueError(f"Bucket '{bucket}' does not exist")

        if force:
            self.clear_bucket(bucket)

        self.client.remove_bucket(bucket)

    # endregion


    # region OBJECT UPLOAD

    def upload_file(
        self,
        bucket: str,
        file_path: str,
        object_name: Optional[str] = None,
        content_type: Optional[str] = None,
    ) -> str:
        """Upload file from disk"""
        object_name = object_name or generate_name(file_path)

        self.client.fput_object(
            bucket,
            object_name,
            file_path,
            content_type=content_type,
        )

        return object_name

    def upload_bytes(
        self,
        bucket: str,
        object_name: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ):
        """Upload in-memory bytes"""
        self.client.put_object(
            bucket,
            object_name,
            BytesIO(data),
            length=len(data),
            content_type=content_type,
        )

    # endregion

    # region OBJECT DOWNLOAD

    def download_file(self, bucket: str, object_name: str, file_path: str):
        """Download to disk"""
        self.client.fget_object(bucket, object_name, file_path)

    def get_file(self, bucket: str, object_name: str) -> BytesIO:
        """Get object as in-memory file-like object"""
        response = self.client.get_object(bucket, object_name)
        try:
            data = response.read()
            return BytesIO(data)
        finally:
            response.close()
            response.release_conn()

    # endregion

    # region OBJECT LISTING

    def list_objects(self, bucket: str, prefix: str = "") -> list[str]:
        """
        List all object names under a prefix.
        """
        try:
            return [
                obj.object_name
                for obj in self.client.list_objects(bucket, prefix=prefix, recursive=True)
            ]
        except S3Error as e:
            raise RuntimeError(f"Failed to list objects for prefix '{prefix}': {e}")

    # endregion

    # region OBJECT MODIFICATION

    def overwrite_file(
        self,
        bucket: str,
        object_name: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ):
        """Replace existing object"""
        self.upload_bytes(bucket, object_name, data, content_type)

    def append_bytes(
        self,
        bucket: str,
        object_name: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ):
        """
        Append data (download → append → re-upload)
        WARNING: inefficient for large files
        """
        existing = self.get_file(bucket, object_name).read()
        new_data = existing + data
        self.upload_bytes(bucket, object_name, new_data, content_type)

    # endregion

    # region OBJECT COPY AND MOVE

    def copy_file(
        self,
        source_bucket: str,
        source_object: str,
        dest_bucket: str,
        dest_object: str,
    ):
        """Copy object between buckets or within same bucket"""
        try:
            self.client.copy_object(
                dest_bucket,
                dest_object,
                CopySource(source_bucket, source_object),
            )
        except S3Error as e:
            raise RuntimeError(
                f"Failed to copy object {source_object} → {dest_object}: {e}"
            )

    # endregion

    # region OBJECT DELETION

    def delete_file(self, bucket: str, object_name: str):
        """Delete a single object"""
        try:
            self.client.remove_object(bucket, object_name)
        except S3Error as e:
            raise RuntimeError(f"Failed to delete object '{object_name}': {e}")

    def clear_prefix(self, bucket: str, prefix: str):
        """
        Delete ALL objects under a prefix.
        DANGEROUS operation.
        """
        try:
            objects = self.client.list_objects(bucket, prefix=prefix, recursive=True)
            for obj in objects:
                self.client.remove_object(bucket, obj.object_name)
        except S3Error as e:
            raise RuntimeError(f"Failed to clear prefix '{prefix}': {e}")

    # endregion

    # region PRESIGNED URLS

    def get_presigned_url(
        self,
        bucket: str,
        object_name: str,
        expires_seconds: int = 3600,
    ) -> str:
        """Generate a presigned URL for temporary access to an object"""
        return self.client.presigned_get_object(
            bucket,
            object_name,
            expires=timedelta(seconds=expires_seconds),
        )

    # endregion




# Singleton (explicit usage)
minio_client = MinIOClient()