import logging
from flask import Blueprint, request, jsonify
from werkzeug.utils import secure_filename

from minio_client import minio_client
from utils import error_response

logger = logging.getLogger(__name__)

upload_bp = Blueprint('upload', __name__, url_prefix='/objects')



# region FILE UPLOAD

@upload_bp.route("/<bucket>/upload", methods=["POST"])
def upload_file(bucket):
    """Upload a file to a bucket"""
    if 'file' not in request.files:
        return error_response("No file provided", 400)

    file = request.files['file']
    if file.filename == '':
        return error_response("No file selected", 400)

    try:
        # Get optional custom object name
        object_name = request.form.get('object_name')
        content_type = request.form.get('content_type')

        # Save file temporarily
        filename = secure_filename(file.filename)
        temp_path = f"/tmp/{filename}"
        file.save(temp_path)

        # Upload to MinIO
        uploaded_name = minio_client.upload_file(
            bucket=bucket,
            file_path=temp_path,
            object_name=object_name,
            content_type=content_type
        )

        # Clean up temp file
        import os
        os.remove(temp_path)

        return jsonify({
            "success": True,
            "message": "File uploaded successfully",
            "object_name": uploaded_name,
            "bucket": bucket
        }), 201

    except Exception as e:
        logger.exception("Failed to upload file")
        return error_response(str(e), 500)


#region DIRECT MEMORY UPLOAD (optimized for images and small files)
@upload_bp.route("/<bucket>/upload-direct", methods=["POST"])
def upload_file_direct(bucket):
    """
    Upload a file directly to MinIO without temporary disk storage.
    Optimized for images (.png, .jpg, .jpeg, .gif, .webp, .svg) and other files.
    """
    if 'file' not in request.files:
        return error_response("No file provided", 400)

    file = request.files['file']
    if file.filename == '':
        return error_response("No file selected", 400)

    try:
        # Get optional custom object name
        object_name = request.form.get('object_name')
        
        # If no object name provided, generate one
        if not object_name:
            import uuid
            import os
            ext = os.path.splitext(secure_filename(file.filename))[1]
            object_name = f"{uuid.uuid4().hex}{ext}"
        else:
            object_name = secure_filename(object_name)

        # Auto-detect content type based on file extension if not provided
        content_type = request.form.get('content_type')
        if not content_type:
            content_type = file.content_type or 'application/octet-stream'
            
            # Override with specific MIME types for common images
            if object_name.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg')):
                mime_map = {
                    '.png': 'image/png',
                    '.jpg': 'image/jpeg',
                    '.jpeg': 'image/jpeg',
                    '.gif': 'image/gif',
                    '.webp': 'image/webp',
                    '.svg': 'image/svg+xml'
                }
                for ext, mime in mime_map.items():
                    if object_name.lower().endswith(ext):
                        content_type = mime
                        break

        # Read file data directly from memory
        file_data = file.read()
        
        # Upload directly to MinIO
        minio_client.upload_bytes(
            bucket=bucket,
            object_name=object_name,
            data=file_data,
            content_type=content_type
        )

        return jsonify({
            "success": True,
            "message": "File uploaded directly to MinIO",
            "object_name": object_name,
            "bucket": bucket,
            "size_bytes": len(file_data),
            "content_type": content_type
        }), 201

    except Exception as e:
        logger.exception("Failed to upload file directly")
        return error_response(str(e), 500)

# endregion

# region BYTES UPLOAD

@upload_bp.route("/<bucket>/upload-bytes", methods=["POST"])
def upload_bytes(bucket):
    """Upload raw bytes to a bucket"""
    data = request.get_json(silent=True) or {}
    object_name = data.get("object_name")
    content = data.get("content")
    content_type = data.get("content_type", "application/octet-stream")

    if not object_name:
        return error_response("object_name is required", 400)

    if not content:
        return error_response("content is required", 400)

    try:
        # Convert content to bytes if it's a string
        if isinstance(content, str):
            content_bytes = content.encode('utf-8')
        else:
            content_bytes = content

        minio_client.upload_bytes(
            bucket=bucket,
            object_name=object_name,
            data=content_bytes,
            content_type=content_type
        )

        return jsonify({
            "success": True,
            "message": "Bytes uploaded successfully",
            "object_name": object_name,
            "bucket": bucket
        }), 201

    except Exception as e:
        logger.exception("Failed to upload bytes")
        return error_response(str(e), 500)

# endregion

# region OBJECT MODIFICATION

@upload_bp.route("/<bucket>/<path:object_name>/overwrite", methods=["PUT"])
def overwrite_file(bucket, object_name):
    """Overwrite an existing object"""
    data = request.get_json(silent=True) or {}
    content = data.get("content")
    content_type = data.get("content_type", "application/octet-stream")

    if not content:
        return error_response("content is required", 400)

    try:
        # Convert content to bytes if it's a string
        if isinstance(content, str):
            content_bytes = content.encode('utf-8')
        else:
            content_bytes = content

        minio_client.overwrite_file(
            bucket=bucket,
            object_name=object_name,
            data=content_bytes,
            content_type=content_type
        )

        return jsonify({
            "success": True,
            "message": "Object overwritten successfully",
            "object_name": object_name,
            "bucket": bucket
        }), 200

    except Exception as e:
        logger.exception("Failed to overwrite file")
        return error_response(str(e), 500)


@upload_bp.route("/<bucket>/<path:object_name>/append", methods=["PUT"])
def append_bytes(bucket, object_name):
    """Append bytes to an existing object (WARNING: inefficient for large files)"""
    data = request.get_json(silent=True) or {}
    content = data.get("content")
    content_type = data.get("content_type", "application/octet-stream")

    if not content:
        return error_response("content is required", 400)

    try:
        # Convert content to bytes if it's a string
        if isinstance(content, str):
            content_bytes = content.encode('utf-8')
        else:
            content_bytes = content

        minio_client.append_bytes(
            bucket=bucket,
            object_name=object_name,
            data=content_bytes,
            content_type=content_type
        )

        return jsonify({
            "success": True,
            "message": "Content appended successfully",
            "object_name": object_name,
            "bucket": bucket
        }), 200

    except Exception as e:
        logger.exception("Failed to append bytes")
        return error_response(str(e), 500)

# endregion