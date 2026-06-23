import logging
from flask import Blueprint, request, jsonify
from werkzeug.utils import secure_filename

from database.repository.file_repository import FileRepository
from database.services.minio_file_service import minio_file_service
from utils import error_response, success_response

logger = logging.getLogger(__name__)

file_bp = Blueprint('files', __name__, url_prefix='/api/files')
file_repo = FileRepository()


# region FILE CRUD

@file_bp.route("", methods=["GET"])
def list_files():
    """
    List all files with optional filtering
    
    Query Params:
        document_id: Filter by document ID (optional)
    """
    try:
        document_id = request.args.get('document_id')
        
        if document_id:
            files = file_repo.get_by_document(document_id)
        else:
            files = file_repo.get_all()
        
        return success_response({"files": [f.to_dict() for f in files]})
    except Exception as e:
        logger.exception("Failed to list files")
        return error_response(str(e), 500)


@file_bp.route("/<file_id>", methods=["GET"])
def get_file(file_id):
    """
    Get a single file by ID with presigned download URL
    """
    try:
        file_record = file_repo.get_by_id(file_id)
        
        if not file_record:
            return error_response("File not found", 404)
        
        # Generate presigned URL if MinIO info exists
        download_url = None
        if file_record.bucket and file_record.object_name:
            download_url = minio_file_service.get_presigned_url(
                file_record.bucket,
                file_record.object_name
            )
        
        file_data = file_record.to_dict()
        file_data['downloadUrl'] = download_url
        
        return success_response({"file": file_data})
    except Exception as e:
        logger.exception(f"Failed to get file {file_id}")
        return error_response(str(e), 500)


@file_bp.route("", methods=["POST"])
def create_file():
    """
    Create a new file record with file upload
    
    Form Data:
        file: File to upload (required)
        name: File name (optional, defaults to original filename)
        documentId: Associated document ID (optional)
        bucket: Target bucket (default: uploads)
        contentType: MIME type (optional, auto-detected)
    """
    try:
        if 'file' not in request.files:
            return error_response("No file provided", 400)
        
        file = request.files['file']
        if file.filename == '':
            return error_response("No file selected", 400)
        
        # Get form data
        name = request.form.get('name', secure_filename(file.filename))
        document_id = request.form.get('documentId')
        bucket = request.form.get('bucket')
        content_type = request.form.get('contentType') or file.content_type or 'application/octet-stream'
        
        # Read file data
        file_data = file.read()
        
        # Upload to MinIO
        bucket, object_name, size = minio_file_service.upload_file(
            file_data=file_data,
            bucket=bucket,
            content_type=content_type
        )
        
        # Create file record in database
        from database.model.file import File
        new_file = File(
            name=name,
            document_id=int(document_id) if document_id else None,
            bucket=bucket,
            object_name=object_name,
            content_type=content_type,
            size=size
        )
        
        created_file = file_repo.create(new_file)
        
        return success_response({
            "message": "File uploaded and record created successfully",
            "file": created_file.to_dict()
        }, 201)
    except Exception as e:
        logger.exception("Failed to create file")
        return error_response(str(e), 500)


@file_bp.route("/<file_id>", methods=["PUT", "PATCH"])
def update_file(file_id):
    """
    Update file metadata
    
    Body:
        name: File name (optional)
        documentId: Associated document ID (optional)
        annotated: Mark as annotated (optional)
        annotatedBy: User who annotated (optional)
    """
    try:
        data = request.get_json(silent=True) or {}
        
        # Check if file exists
        existing = file_repo.get_by_id(file_id)
        if not existing:
            return error_response("File not found", 404)
        
        # Update allowed fields
        update_data = {}
        if 'name' in data:
            update_data['name'] = data['name']
        if 'documentId' in data:
            update_data['document_id'] = data['documentId']
        if 'annotated' in data:
            update_data['annotated'] = data['annotated']
        if 'annotatedBy' in data:
            update_data['annotated_by'] = data['annotatedBy']
        if 'fileOrder' in data:
            update_data['file_order'] = data['fileOrder']
        
        updated_file = file_repo.update(file_id, update_data)
        
        return success_response({
            "message": "File updated successfully",
            "file": updated_file.to_dict()
        })
    except Exception as e:
        logger.exception(f"Failed to update file {file_id}")
        return error_response(str(e), 500)


@file_bp.route("/<file_id>", methods=["DELETE"])
def delete_file(file_id):
    """
    Delete a file - removes from MinIO first, then database
    """
    try:
        # Get file record first
        file_record = file_repo.get_by_id(file_id)
        
        if not file_record:
            return error_response("File not found", 404)
        
        # Delete from MinIO first (if MinIO info exists)
        if file_record.bucket and file_record.object_name:
            minio_file_service.delete_file(file_record.bucket, file_record.object_name)
        
        # Delete from database
        file_repo.delete(file_id)
        
        return success_response({"message": "File deleted successfully"})
    except Exception as e:
        logger.exception(f"Failed to delete file {file_id}")
        return error_response(str(e), 500)

# endregion


# region FILE UPLOAD OPERATIONS

@file_bp.route("/<file_id>/upload", methods=["POST", "PUT"])
def upload_file_content(file_id):
    """
    Upload/replace file content for an existing file record
    
    Form Data:
        file: File to upload (required)
        bucket: Target bucket (optional, uses existing if not provided)
    """
    try:
        # Get existing file record
        file_record = file_repo.get_by_id(file_id)
        
        if not file_record:
            return error_response("File not found", 404)
        
        if 'file' not in request.files:
            return error_response("No file provided", 400)
        
        file = request.files['file']
        if file.filename == '':
            return error_response("No file selected", 400)
        
        # Read file data
        file_data = file.read()
        content_type = file.content_type or file_record.content_type or 'application/octet-stream'
        
        # Use existing bucket and object_name, or generate new ones
        bucket = file_record.bucket or request.form.get('bucket')
        object_name = file_record.object_name
        
        # Upload to MinIO (overwrites if object_name exists)
        bucket, object_name, size = minio_file_service.upload_file(
            file_data=file_data,
            bucket=bucket,
            object_name=object_name,
            content_type=content_type
        )
        
        # Update file record
        update_data = {
            'bucket': bucket,
            'object_name': object_name,
            'content_type': content_type,
            'size': size
        }
        
        updated_file = file_repo.update(file_id, update_data)
        
        return success_response({
            "message": "File content updated successfully",
            "file": updated_file.to_dict()
        })
    except Exception as e:
        logger.exception(f"Failed to upload file content for {file_id}")
        return error_response(str(e), 500)

# endregion


# region FILE DOWNLOAD

@file_bp.route("/<file_id>/download", methods=["GET"])
def download_file(file_id):
    """
    Get presigned download URL for a file
    """
    try:
        file_record = file_repo.get_by_id(file_id)
        
        if not file_record:
            return error_response("File not found", 404)
        
        if not file_record.bucket or not file_record.object_name:
            return error_response("File has no storage location", 400)
        
        # Generate presigned URL
        download_url = minio_file_service.get_presigned_url(
            file_record.bucket,
            file_record.object_name
        )
        
        return success_response({
            "downloadUrl": download_url,
            "file": file_record.to_dict()
        })
    except Exception as e:
        logger.exception(f"Failed to get download URL for {file_id}")
        return error_response(str(e), 500)

# endregion
