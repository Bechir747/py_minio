import logging
from flask import Blueprint, request, jsonify

from minio_client import minio_client
from utils import error_response

logger = logging.getLogger(__name__)

deletion_bp = Blueprint('deletion', __name__, url_prefix='/objects')


# region SINGLE OBJECT DELETION

@deletion_bp.route("/<bucket>/<path:object_name>", methods=["DELETE"])
def delete_file(bucket, object_name):
    """Delete a single object from a bucket"""
    try:
        minio_client.delete_file(bucket, object_name)

        return jsonify({
            "success": True,
            "message": "Object deleted successfully",
            "bucket": bucket,
            "object_name": object_name
        }), 200

    except RuntimeError as e:
        return error_response(str(e), 500)

    except Exception as e:
        logger.exception("Failed to delete file")
        return error_response(str(e), 500)

# endregion

# region BULK DELETION

@deletion_bp.route("/<bucket>/delete-multiple", methods=["POST"])
def delete_multiple_files(bucket):
    """Delete multiple objects from a bucket"""
    data = request.get_json(silent=True) or {}
    object_names = data.get("object_names", [])

    if not object_names or not isinstance(object_names, list):
        return error_response("object_names must be a non-empty list", 400)

    deleted = []
    failed = []

    for object_name in object_names:
        try:
            minio_client.delete_file(bucket, object_name)
            deleted.append(object_name)
        except Exception as e:
            logger.error(f"Failed to delete {object_name}: {e}")
            failed.append({
                "object_name": object_name,
                "error": str(e)
            })

    return jsonify({
        "success": len(failed) == 0,
        "message": f"Deleted {len(deleted)} objects, {len(failed)} failed",
        "bucket": bucket,
        "deleted_count": len(deleted),
        "failed_count": len(failed),
        "deleted": deleted,
        "failed": failed
    }), 200 if len(failed) == 0 else 207  # 207 Multi-Status

# endregion

# region PREFIX DELETION

@deletion_bp.route("/<bucket>/clear-prefix", methods=["DELETE"])
def clear_prefix(bucket):
    """Delete all objects under a specific prefix (DANGEROUS)"""
    prefix = request.args.get('prefix')

    if not prefix:
        return error_response("prefix query parameter is required", 400)

    # Safety check - require confirmation for root prefix
    if prefix == "" or prefix == "/":
        confirm = request.args.get('confirm', 'false').lower() == 'true'
        if not confirm:
            return error_response(
                "Clearing root prefix requires confirm=true parameter",
                400
            )

    try:
        minio_client.clear_prefix(bucket, prefix)

        return jsonify({
            "success": True,
            "message": f"All objects under prefix '{prefix}' deleted",
            "bucket": bucket,
            "prefix": prefix
        }), 200

    except RuntimeError as e:
        return error_response(str(e), 500)

    except Exception as e:
        logger.exception("Failed to clear prefix")
        return error_response(str(e), 500)

# endregion