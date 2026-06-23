import os
import uuid
from pathlib import Path
from werkzeug.utils import secure_filename
from flask import jsonify
from PIL import Image as PILImage


def get_file_extension(filename: str) -> str:
    """Get file extension in lowercase"""
    return Path(filename).suffix.lower()

def generate_unique_filename(original_filename: str) -> str:
    """Generate unique filename while preserving extension"""
    ext = get_file_extension(original_filename)
    unique_id = uuid.uuid4().hex[:12]
    safe_name = secure_filename(Path(original_filename).stem)
    return f"{safe_name}_{unique_id}{ext}"

def validate_file_extension(filename: str, allowed_extensions: set) -> bool:
    """Check if file extension is allowed"""
    ext = get_file_extension(filename)
    return ext in allowed_extensions


def error_response(message: str, status_code: int = 400):
    """Standardized error response"""
    return jsonify({'error': message, 'success': False}), status_code

def success_response(data: dict, status_code: int = 200):
    """Standardized success response"""
    return jsonify({**data, 'success': True}), status_code

def generate_name(file_path: str) -> str:
    """Generate a unique name based on file extension"""
    ext = os.path.splitext(file_path)[1]
    return f"{uuid.uuid4().hex}{ext}"


def extract_metadata(image_path: str) -> tuple[int, int, str, int]:
    """Extract width, height, format, and file size from an image."""
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")
    size = os.path.getsize(image_path)
    with PILImage.open(image_path) as img:
        width, height = img.size
        image_format = img.format or "UNKNOWN"
    return width, height, image_format, size
