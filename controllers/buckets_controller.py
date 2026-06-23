import logging
from flask import Blueprint, request, jsonify

from minio_client import minio_client
from utils import error_response

logger = logging.getLogger(__name__)

buckets_bp = Blueprint('buckets', __name__, url_prefix='/buckets')



# region BUCKET LISTING

@buckets_bp.route("", methods=["GET"])
def list_buckets():
    """List all buckets"""
    try:
        buckets = minio_client.list_buckets()
        return jsonify({
            "success": True,
            "buckets": buckets
        }), 200

    except Exception as e:
        logger.exception("Failed to list buckets")
        return error_response(str(e), 500)

# endregion

# region BUCKET CREATION

@buckets_bp.route("", methods=["POST"])
def create_bucket():
    """Create a new bucket"""
    data = request.get_json(silent=True) or {}
    bucket = data.get("bucket")

    if not bucket:
        return error_response("Bucket name is required", 400)

    try:
        minio_client.create_bucket(bucket, exist_ok=True)
        return jsonify({
            "success": True,
            "message": f"Bucket '{bucket}' created"
        }), 201

    except ValueError as e:
        return error_response(str(e), 409)

    except Exception as e:
        logger.exception("Failed to create bucket")
        return error_response(str(e), 500)

# endregion

# region BUCKET MODIFICATION

@buckets_bp.route("/rename", methods=["POST"])
def rename_bucket():
    """Rename a bucket (copy all objects to new bucket, then delete old)"""
    data = request.get_json(silent=True) or {}
    old_name = data.get("old_name")
    new_name = data.get("new_name")

    if not old_name or not new_name:
        return error_response("old_name and new_name are required", 400)

    try:
        minio_client.rename_bucket(old_name, new_name)
        return jsonify({
            "success": True,
            "message": f"Bucket '{old_name}' renamed to '{new_name}'"
        }), 200

    except ValueError as e:
        return error_response(str(e), 400)

    except Exception as e:
        logger.exception("Failed to rename bucket")
        return error_response(str(e), 500)


@buckets_bp.route("/<bucket>/clear", methods=["DELETE"])
def clear_bucket(bucket):
    """Clear all objects from a bucket (keeps the bucket)"""
    try:
        minio_client.clear_bucket(bucket)

        return jsonify({
            "success": True,
            "message": f"Bucket '{bucket}' cleared"
        }), 200

    except ValueError as e:
        return error_response(str(e), 404)

    except Exception as e:
        logger.exception("Failed to clear bucket")
        return error_response(str(e), 500)

# endregion

# region BUCKET DELETION

@buckets_bp.route("/<bucket>", methods=["DELETE"])
def delete_bucket(bucket):
    """Delete a bucket (optionally with force to delete all objects first)"""
    force = request.args.get("force", "false").lower() == "true"

    try:
        minio_client.remove_bucket(bucket, force=force)
        return jsonify({
            "success": True,
            "message": f"Bucket '{bucket}' removed"
        }), 200

    except ValueError as e:
        return error_response(str(e), 404)

    except Exception as e:
        logger.exception("Failed to delete bucket")
        return error_response(str(e), 500)

# endregion