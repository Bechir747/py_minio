import logging
from flask import Blueprint, request, jsonify

from minio_client import minio_client
from utils import error_response

logger = logging.getLogger(__name__)

presigned_bp = Blueprint('presigned', __name__, url_prefix='/objects')



# region PRESIGNED URL GENERATION

@presigned_bp.route("/<bucket>/<path:object_name>/presigned-url", methods=["GET"])
def get_presigned_url(bucket, object_name):
    """Generate a presigned URL for temporary access to an object"""
    # Get expiration time from query params (default: 1 hour)
    expires_seconds = request.args.get('expires', default=3600, type=int)

    # Validate expiration (min: 1 second, max: 7 days)
    if expires_seconds < 1:
        return error_response("expires must be at least 1 second", 400)
    
    if expires_seconds > 604800:  # 7 days
        return error_response("expires cannot exceed 7 days (604800 seconds)", 400)

    try:
        presigned_url = minio_client.get_presigned_url(
            bucket=bucket,
            object_name=object_name,
            expires_seconds=expires_seconds
        )

        return jsonify({
            "success": True,
            "bucket": bucket,
            "object_name": object_name,
            "presigned_url": presigned_url,
            "expires_in_seconds": expires_seconds
        }), 200

    except Exception as e:
        logger.exception("Failed to generate presigned URL")
        return error_response(str(e), 500)

# endregion

# region BATCH PRESIGNED URL GENERATION

@presigned_bp.route("/<bucket>/batch-presigned-urls", methods=["POST"])
def get_batch_presigned_urls(bucket):
    """Generate presigned URLs for multiple objects at once"""
    data = request.get_json(silent=True) or {}
    object_names = data.get("object_names", [])
    expires_seconds = data.get("expires", 3600)

    if not object_names or not isinstance(object_names, list):
        return error_response("object_names must be a non-empty list", 400)

    # Validate expiration
    if expires_seconds < 1 or expires_seconds > 604800:
        return error_response(
            "expires must be between 1 and 604800 seconds (7 days)",
            400
        )

    urls = []
    failed = []

    for object_name in object_names:
        try:
            presigned_url = minio_client.get_presigned_url(
                bucket=bucket,
                object_name=object_name,
                expires_seconds=expires_seconds
            )
            urls.append({
                "object_name": object_name,
                "presigned_url": presigned_url
            })
        except Exception as e:
            logger.error(f"Failed to generate URL for {object_name}: {e}")
            failed.append({
                "object_name": object_name,
                "error": str(e)
            })

    return jsonify({
        "success": len(failed) == 0,
        "bucket": bucket,
        "expires_in_seconds": expires_seconds,
        "urls_count": len(urls),
        "failed_count": len(failed),
        "urls": urls,
        "failed": failed
    }), 200 if len(failed) == 0 else 207  # 207 Multi-Status

# endregion