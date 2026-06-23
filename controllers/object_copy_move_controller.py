import logging
from flask import Blueprint, request, jsonify

from minio_client import minio_client
from utils import error_response

logger = logging.getLogger(__name__)

copy_move_bp = Blueprint('copy_move', __name__, url_prefix='/objects')


# region OBJECT COPY

@copy_move_bp.route("/copy", methods=["POST"])
def copy_file():
    """Copy an object within same bucket or to different bucket"""
    data = request.get_json(silent=True) or {}
    
    source_bucket = data.get("source_bucket")
    source_object = data.get("source_object")
    dest_bucket = data.get("dest_bucket")
    dest_object = data.get("dest_object")

    # Validate required fields
    if not all([source_bucket, source_object, dest_bucket, dest_object]):
        return error_response(
            "source_bucket, source_object, dest_bucket, and dest_object are required",
            400
        )

    try:
        minio_client.copy_file(
            source_bucket=source_bucket,
            source_object=source_object,
            dest_bucket=dest_bucket,
            dest_object=dest_object
        )

        return jsonify({
            "success": True,
            "message": "Object copied successfully",
            "source": {
                "bucket": source_bucket,
                "object": source_object
            },
            "destination": {
                "bucket": dest_bucket,
                "object": dest_object
            }
        }), 200

    except RuntimeError as e:
        return error_response(str(e), 500)

    except Exception as e:
        logger.exception("Failed to copy file")
        return error_response(str(e), 500)

# endregion

# region OBJECT MOVE

@copy_move_bp.route("/move", methods=["POST"])
def move_file():
    """Move an object (copy then delete source)"""
    data = request.get_json(silent=True) or {}
    
    source_bucket = data.get("source_bucket")
    source_object = data.get("source_object")
    dest_bucket = data.get("dest_bucket")
    dest_object = data.get("dest_object")

    # Validate required fields
    if not all([source_bucket, source_object, dest_bucket, dest_object]):
        return error_response(
            "source_bucket, source_object, dest_bucket, and dest_object are required",
            400
        )

    try:
        # Copy the file
        minio_client.copy_file(
            source_bucket=source_bucket,
            source_object=source_object,
            dest_bucket=dest_bucket,
            dest_object=dest_object
        )

        # Delete the source
        minio_client.delete_file(
            bucket=source_bucket,
            object_name=source_object
        )

        return jsonify({
            "success": True,
            "message": "Object moved successfully",
            "source": {
                "bucket": source_bucket,
                "object": source_object
            },
            "destination": {
                "bucket": dest_bucket,
                "object": dest_object
            }
        }), 200

    except RuntimeError as e:
        return error_response(str(e), 500)

    except Exception as e:
        logger.exception("Failed to move file")
        return error_response(str(e), 500)

# endregion

# region OBJECT RENAME

@copy_move_bp.route("/<bucket>/rename", methods=["POST"])
def rename_file(bucket):
    """Rename an object within the same bucket"""
    data = request.get_json(silent=True) or {}
    
    old_name = data.get("old_name")
    new_name = data.get("new_name")

    if not old_name or not new_name:
        return error_response("old_name and new_name are required", 400)

    try:
        # Copy to new name
        minio_client.copy_file(
            source_bucket=bucket,
            source_object=old_name,
            dest_bucket=bucket,
            dest_object=new_name
        )

        # Delete old name
        minio_client.delete_file(
            bucket=bucket,
            object_name=old_name
        )

        return jsonify({
            "success": True,
            "message": f"Object renamed from '{old_name}' to '{new_name}'",
            "bucket": bucket,
            "old_name": old_name,
            "new_name": new_name
        }), 200

    except RuntimeError as e:
        return error_response(str(e), 500)

    except Exception as e:
        logger.exception("Failed to rename file")
        return error_response(str(e), 500)

# endregion