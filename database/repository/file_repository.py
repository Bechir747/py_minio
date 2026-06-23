# file_Repository.py
from typing import Optional, List
import requests

from config import Config
from database.model.file import File


class FileRepository:
    def __init__(self):
        self.base_url = Config.DATABASE_URL

    def _request(self, method, endpoint, data=None):
        url = f"{self.base_url}/{endpoint}"
        response = requests.request(method, url, json=data, headers={'Content-Type': 'application/json'})
        return response.json()

    # CRUD Repository
    def create(self, file: File) -> File:
        file_data = file.to_dict()
        if file_data.get('id'):
            del file_data['id']

        result = self._request('POST', 'files', file_data)
        return File.from_dict(result)

    def get_by_id(self, file_id: str) -> Optional[File]:
        result = self._request('GET', f'files/{file_id}')
        return File.from_dict(result) if result else None

    def get_all(self) -> List[File]:
        result = self._request('GET', 'files')
        return [File.from_dict(item) for item in result]

    def get_by_document(self, document_id: str) -> List[File]:
        """Get all files for a document"""
        result = self._request('GET', f'files?document_id={document_id}')
        return [File.from_dict(item) for item in result]

    def get_by_model(self, model_id: str) -> List[File]:
        result = self._request('GET', f'files?model_id={model_id}')
        return [File.from_dict(item) for item in result]

    def get_by_document_and_order(self, document_id: str, file_order: int) -> Optional[File]:
        result = self._request('GET', f'files?document_id={document_id}&file_order={file_order}')
        return File.from_dict(result[0]) if result else None

    def update(self, file_id: str, file_data: dict) -> File:
        result = self._request('PATCH', f'files/{file_id}', file_data)
        return File.from_dict(result)

    def delete(self, file_id: str) -> bool:
        self._request('DELETE', f'files/{file_id}')
        return True