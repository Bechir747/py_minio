import logging
from flask import Blueprint, request, jsonify, send_file

from config import Config
from minio_client import minio_client
from utils import error_response

logger = logging.getLogger(__name__)

download_bp = Blueprint('download', __name__, url_prefix='/objects')


# region OBJECT DOWNLOAD

@download_bp.route("/<bucket>/<path:object_name>/download", methods=["GET"])
def download_file(bucket, object_name):
    """Download an object as a file"""
    try:
        # Get the file from MinIO
        file_data = minio_client.get_file(bucket, object_name)
        
        # Extract filename from object_name
        filename = object_name.split('/')[-1]
        
        return send_file(
            file_data,
            as_attachment=True,
            download_name=filename,
            mimetype='application/octet-stream'
        )

    except Exception as e:
        logger.exception("Failed to download file")
        return error_response(str(e), 500)


@download_bp.route("/<bucket>/<path:object_name>/view", methods=["GET"])
def view_file(bucket, object_name):
    """View/stream an object (inline display) with auto-detection for images"""
    try:
        # Get the file from MinIO
        file_data = minio_client.get_file(bucket, object_name)
        
        # Extract filename from object_name
        filename = object_name.split('/')[-1]
        
        # Auto-detect MIME type from file extension
        mimetype = request.args.get('mimetype')
        
        if not mimetype:
            # MIME type mapping for common file types
            mime_map = Config.MIME_MAP
            
            # Get file extension
            file_lower = filename.lower()
            mimetype = 'application/octet-stream'  # Default
            
            for ext, mime in mime_map.items():
                if file_lower.endswith(ext):
                    mimetype = mime
                    break
        
        return send_file(
            file_data,
            as_attachment=False,
            download_name=filename,
            mimetype=mimetype
        )

    except Exception as e:
        logger.exception("Failed to view file")
        return error_response(str(e), 500)

# endregion

# region OBJECT LISTING

@download_bp.route("/<bucket>/list", methods=["GET"])
def list_objects(bucket):
    """List all objects in a bucket with optional prefix filter"""
    prefix = request.args.get('prefix', '')

    try:
        objects = minio_client.list_objects(bucket, prefix)
        
        return jsonify({
            "success": True,
            "bucket": bucket,
            "prefix": prefix,
            "count": len(objects),
            "objects": objects
        }), 200

    except Exception as e:
        logger.exception("Failed to list objects")
        return error_response(str(e), 500)

# endregion

# region OBJECT INFO

@download_bp.route("/<bucket>/<path:object_name>/info", methods=["GET"])
def get_object_info(bucket, object_name):
    """Get object metadata/info"""
    try:
        # Get the file to check if it exists and get size
        file_data = minio_client.get_file(bucket, object_name)
        size = len(file_data.getvalue())
        
        return jsonify({
            "success": True,
            "bucket": bucket,
            "object_name": object_name,
            "size_bytes": size,
            "exists": True
        }), 200

    except Exception as e:
        logger.exception("Failed to get object info")
        return error_response(str(e), 404)

# endregion