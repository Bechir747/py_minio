import logging
from flask import Blueprint, request, jsonify

from database.repository.document_repository import DocumentRepository
from database.repository.file_repository import FileRepository
from database.services.minio_file_service import minio_file_service
from utils import error_response, success_response

logger = logging.getLogger(__name__)

document_bp = Blueprint('documents', __name__, url_prefix='/api/documents')
document_repo = DocumentRepository()
file_repo = FileRepository()


# region DOCUMENT CRUD

@document_bp.route("", methods=["GET"])
def list_documents():
    """
    List all documents
    """
    try:
        documents = document_repo.get_all()
        return success_response({"documents": [d.to_dict() for d in documents]})
    except Exception as e:
        logger.exception("Failed to list documents")
        return error_response(str(e), 500)


@document_bp.route("/<document_id>", methods=["GET"])
def get_document(document_id):
    """
    Get a single document by ID with its associated files
    """
    try:
        document = document_repo.get_by_id(document_id)
        
        if not document:
            return error_response("Document not found", 404)
        
        # Get associated files
        files = file_repo.get_by_document(document_id)
        
        # Add presigned URLs to files
        files_data = []
        for file in files:
            file_dict = file.to_dict()
            if file.bucket and file.object_name:
                file_dict['downloadUrl'] = minio_file_service.get_presigned_url(
                    file.bucket,
                    file.object_name
                )
            files_data.append(file_dict)
        
        document_data = document.to_dict()
        document_data['files'] = files_data
        
        return success_response({"document": document_data})
    except Exception as e:
        logger.exception(f"Failed to get document {document_id}")
        return error_response(str(e), 500)


@document_bp.route("", methods=["POST"])
def create_document():
    """
    Create a new document
    
    Body:
        name: Document name (required)
        path: Document path (optional)
        document_type: Type of document (optional)
        size: Size in bytes (optional)
        page_count: Number of pages (optional)
    """
    try:
        data = request.get_json(silent=True) or {}
        
        if not data.get('name'):
            return error_response("name is required", 400)
        
        from database.model.document import Document
        new_doc = Document(
            name=data.get('name'),
            path=data.get('path'),
            document_type=data.get('document_type'),
            size=data.get('size'),
            page_count=data.get('page_count')
        )
        
        created_doc = document_repo.create(new_doc)
        
        return success_response({
            "message": "Document created successfully",
            "document": created_doc.to_dict()
        }, 201)
    except Exception as e:
        logger.exception("Failed to create document")
        return error_response(str(e), 500)


@document_bp.route("/<document_id>", methods=["PUT", "PATCH"])
def update_document(document_id):
    """
    Update document metadata
    
    Body:
        name: Document name (optional)
        path: Document path (optional)
        document_type: Type of document (optional)
        size: Size in bytes (optional)
        page_count: Number of pages (optional)
    """
    try:
        data = request.get_json(silent=True) or {}
        
        # Check if document exists
        existing = document_repo.get_by_id(document_id)
        if not existing:
            return error_response("Document not found", 404)
        
        updated_doc = document_repo.update(document_id, data)
        
        return success_response({
            "message": "Document updated successfully",
            "document": updated_doc.to_dict()
        })
    except Exception as e:
        logger.exception(f"Failed to update document {document_id}")
        return error_response(str(e), 500)


@document_bp.route("/<document_id>", methods=["DELETE"])
def delete_document(document_id):
    """
    Delete a document and all associated files (cascade delete)
    
    This will:
    1. Get all files associated with this document
    2. Delete each file from MinIO storage
    3. Delete each file record from database
    4. Delete the document record
    """
    try:
        # Check if document exists
        document = document_repo.get_by_id(document_id)
        if not document:
            return error_response("Document not found", 404)
        
        # Get all associated files
        files = file_repo.get_by_document(document_id)
        
        # Delete each file from MinIO and database
        for file in files:
            try:
                # Delete from MinIO first
                if file.bucket and file.object_name:
                    minio_file_service.delete_file(file.bucket, file.object_name)
                
                # Delete from database
                file_repo.delete(file.id)
            except Exception as e:
                logger.error(f"Failed to delete file {file.id}: {e}")
                # Continue with other files even if one fails
        
        # Delete the document record
        document_repo.delete(document_id)
        
        return success_response({
            "message": "Document and all associated files deleted successfully"
        })
    except Exception as e:
        logger.exception(f"Failed to delete document {document_id}")
        return error_response(str(e), 500)

# endregion


# region DOCUMENT FILE MANAGEMENT

@document_bp.route("/<document_id>/files", methods=["GET"])
def get_document_files(document_id):
    """
    Get all files associated with a document
    """
    try:
        # Check if document exists
        document = document_repo.get_by_id(document_id)
        if not document:
            return error_response("Document not found", 404)
        
        # Get files
        files = file_repo.get_by_document(document_id)
        
        # Add presigned URLs
        files_data = []
        for file in files:
            file_dict = file.to_dict()
            if file.bucket and file.object_name:
                file_dict['downloadUrl'] = minio_file_service.get_presigned_url(
                    file.bucket,
                    file.object_name
                )
            files_data.append(file_dict)
        
        return success_response({"files": files_data})
    except Exception as e:
        logger.exception(f"Failed to get files for document {document_id}")
        return error_response(str(e), 500)

# endregion
