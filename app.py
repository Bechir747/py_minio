from flask import Flask, request
from flask_cors import CORS
from werkzeug.exceptions import RequestEntityTooLarge
import logging

from config import Config
from utils import (
    error_response,
    success_response
)

from controllers.buckets_controller import buckets_bp
from controllers.object_upload_controller import upload_bp
from controllers.object_download_controller import download_bp
from controllers.object_copy_move_controller import copy_move_bp
from controllers.object_deletion_controller import deletion_bp
from controllers.presigned_urls_controller import presigned_bp
from database.controller.document_controller import document_bp
from database.controller.file_controller import file_bp
#region Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

#region Initialize Flask app
app = Flask(__name__)

app.config['MAX_CONTENT_LENGTH'] = Config.MAX_FILE_SIZE
CORS(app)  # Enable CORS if needed


#region Register blueprints
app.register_blueprint(buckets_bp)
app.register_blueprint(upload_bp)
app.register_blueprint(download_bp)
app.register_blueprint(copy_move_bp)
app.register_blueprint(deletion_bp)
app.register_blueprint(presigned_bp)
app.register_blueprint(document_bp)
app.register_blueprint(file_bp)






#region Error handlers
@app.errorhandler(RequestEntityTooLarge)
def handle_file_too_large(e):
    logger.warning(f"File too large: {request.content_length} bytes")
    return error_response(
        f'File too large. Maximum size: {Config.MAX_FILE_SIZE / (1024*1024):.0f}MB',
        413
    )
@app.errorhandler(404)
def handle_not_found(e):
    logger.warning(f"Resource not found: {request.path}")
    return error_response('Resource not found', 404)

@app.errorhandler(500)
def handle_server_error(e):
    logger.error(f"Internal server error: {str(e)}")
    return error_response('Internal server error', 500)





#region Routes
@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return success_response({'status': 'healthy'})


# Main entry point
if __name__ == '__main__':
    logger.info(f"Starting Flask server on {Config.HOST}:{Config.PORT}")
    app.run(
        host=Config.HOST,
        port=Config.PORT,
        debug=Config.DEBUG
    )