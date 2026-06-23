# MinIO Storage API

A Flask-based REST API for MinIO object storage with document/file management and json-server integration.

## Features

- **MinIO Object Storage**: Upload, download, copy, move, and delete objects
- **Document Management**: CRUD operations for documents with cascade delete
- **File Management**: Synchronized storage between `db.json` and MinIO
- **Presigned URLs**: Generate temporary download URLs
- **Bucket Management**: Create, rename, clear, and delete buckets
- **Multiple Upload Methods**: Multipart, direct memory upload, raw bytes

## Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────┐
│   Flask App     │────▶│  json-server     │────▶│  db.json    │
│   (Port 5066)   │     │  (Port 3000)     │     │  (metadata) │
└────────┬────────┘     └──────────────────┘     └─────────────┘
         │
         │
         ▼
    ┌──────────────────┐
    │   MinIO Server   │
    │  (Port 9000)     │
    │  (file content)  │
    └──────────────────┘
```

## Prerequisites

- Python 3.10+
- MinIO server running
- json-server installed globally (`npm install -g json-server`)

## Installation

### 1. Clone and Setup

```bash
cd py_minio

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# or
source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

Create/update `.env` file:

```env
# MinIO Configuration
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_SECURE=false

# Flask Configuration
FLASK_HOST=0.0.0.0
FLASK_PORT=5066
FLASK_DEBUG=True
```

### 3. Start json-server

```bash
# In a separate terminal
json-server --watch database/db.json --port 3000
```

### 4. Start Flask App

```bash
# In another terminal
python app.py
```

The API will be available at `http://localhost:5066`

## API Endpoints

### Health Check

```http
GET /health
```

### Documents (`/api/documents`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/documents` | List all documents |
| GET | `/api/documents/:id` | Get document with files + presigned URLs |
| POST | `/api/documents` | Create document |
| PUT | `/api/documents/:id` | Update document |
| DELETE | `/api/documents/:id` | Cascade delete (files from MinIO + db) |
| GET | `/api/documents/:id/files` | Get document's files |

**Create Document Example:**
```bash
curl -X POST http://localhost:5066/api/documents \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Project Alpha",
    "description": "Test document",
    "document_type": "project"
  }'
```

### Files (`/api/files`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/files` | List all files |
| GET | `/api/files?document_id=:id` | Filter by document |
| GET | `/api/files/:id` | Get file + presigned download URL |
| POST | `/api/files` | Upload file + create record |
| PUT | `/api/files/:id` | Update file metadata |
| DELETE | `/api/files/:id` | Delete from MinIO + database |
| POST | `/api/files/:id/upload` | Replace file content |
| GET | `/api/files/:id/download` | Get presigned download URL |

**Upload File Example:**
```bash
curl -X POST http://localhost:5066/api/files \
  -F "file=@/path/to/file.pdf" \
  -F "name=My Document" \
  -F "documentId=1" \
  -F "bucket=uploads" \
  -F "contentType=application/pdf"
```

### Bucket Management (`/buckets`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/buckets` | List all buckets |
| POST | `/buckets` | Create bucket |
| POST | `/buckets/rename` | Rename bucket |
| DELETE | `/buckets/:name/clear` | Clear all objects |
| DELETE | `/buckets/:name` | Delete bucket |
| DELETE | `/buckets/:name?force=true` | Force delete bucket |

### Object Operations (`/objects`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/objects/:bucket/upload` | Upload file (multipart) |
| POST | `/objects/:bucket/upload-direct` | Upload file (memory) |
| POST | `/objects/:bucket/upload-bytes` | Upload raw bytes |
| GET | `/objects/:bucket/:object/download` | Download object |
| GET | `/objects/:bucket/:object/view` | View object inline |
| GET | `/objects/:bucket/:object/presigned-url` | Get presigned URL |
| GET | `/objects/:bucket/list` | List objects |
| POST | `/objects/copy` | Copy object |
| POST | `/objects/move` | Move object |
| DELETE | `/objects/:bucket/:object` | Delete object |
| PUT | `/objects/:bucket/:object/overwrite` | Overwrite object |
| PUT | `/objects/:bucket/:object/append` | Append to object |

## Database Schema

### `database/db.json`

```json
{
  "documents": [
    {
      "id": "1",
      "name": "Project Alpha",
      "description": "Test document",
      "document_type": "project",
      "path": "/projects/alpha",
      "size": 1024,
      "page_count": 10,
      "createdAt": "2024-01-01T00:00:00Z"
    }
  ],
  "files": [
    {
      "id": "1",
      "document_id": 1,
      "name": "model.pkl",
      "bucket": "models",
      "object_name": "abc123.pkl",
      "content_type": "application/octet-stream",
      "size": 2048576,
      "type": "model",
      "annotated": false,
      "file_order": 0,
      "createdAt": "2024-01-01T00:00:00Z"
    }
  ]
}
```

## Synchronization Strategy

### Create Operation
1. Upload file content to MinIO
2. Create database record with bucket and object_name

### Read Operation
1. Fetch file record from json-server
2. Generate presigned URL from MinIO

### Update Operation
1. Update database record only (MinIO object unchanged)

### Delete Operation
1. Delete object from MinIO
2. Delete database record

### Cascade Delete (Document)
1. Get all files for the document
2. For each file: delete from MinIO, then delete from database
3. Delete document record

## Testing with Postman

Import the included Postman collection:

```
MinIO Storage API.postman_collection.json
```

The collection includes:
- Document CRUD operations
- File upload/download with MinIO sync
- Bucket management
- Object operations
- Presigned URL generation

## Project Structure

```
py_minio/
├── app.py                          # Flask application entry point
├── config.py                       # Configuration settings
├── minio_client.py                 # MinIO client wrapper
├── utils.py                        # Utility functions
├── requirements.txt                # Python dependencies
├── .env                            # Environment variables
├── database/
│   ├── db.json                     # json-server database
│   ├── model/
│   │   ├── document.py             # Document dataclass
│   │   └── file.py                 # File dataclass
│   ├── repository/
│   │   ├── document_repository.py  # Document CRUD
│   │   └── file_repository.py      # File CRUD
│   ├── controller/
│   │   ├── document_controller.py  # Document API endpoints
│   │   └── file_controller.py      # File API endpoints
│   └── services/
│       └── minio_file_service.py   # MinIO business logic
└── controllers/
    ├── buckets_controller.py       # Bucket API endpoints
    ├── object_upload_controller.py # Upload endpoints
    ├── object_download_controller.py # Download endpoints
    ├── object_copy_move_controller.py # Copy/Move endpoints
    ├── object_deletion_controller.py # Delete endpoints
    └── presigned_urls_controller.py # Presigned URL endpoints
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `MINIO_ENDPOINT` | MinIO server address | `localhost:9000` |
| `MINIO_ACCESS_KEY` | MinIO access key | `minioadmin` |
| `MINIO_SECRET_KEY` | MinIO secret key | `minioadmin` |
| `MINIO_SECURE` | Use HTTPS | `false` |
| `FLASK_HOST` | Flask bind host | `0.0.0.0` |
| `FLASK_PORT` | Flask port | `5066` |
| `FLASK_DEBUG` | Debug mode | `False` |
| `DATABASE_URL` | json-server URL | `http://localhost:3000` |

## Common Issues

### json-server not running
```
Error: Failed to fetch documents
Solution: Start json-server with: json-server --watch database/db.json --port 3000
```

### MinIO connection failed
```
Error: Failed to connect to MinIO
Solution: Ensure MinIO is running at the configured endpoint
```

### File upload fails
```
Error: 413 File Too Large
Solution: Check MAX_FILE_SIZE in config.py (default: 100MB)
```

## License

MIT
