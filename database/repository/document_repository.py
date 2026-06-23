# document_Repository.py
from typing import Optional
import requests

from config import Config
from database.model.document import Document


class DocumentRepository:
    def __init__(self):
        self.base_url = Config.DATABASE_URL
    
    def _request(self, method, endpoint, data=None):
        url = f"{self.base_url}/{endpoint}"
        response = requests.request(method, url, json=data, headers={'Content-Type': 'application/json'})
        return response.json()
    
    # CRUD Repository
    def get_by_id(self, document_id: str) -> Optional[Document]:
        result = self._request('GET', f'documents/{document_id}')
        return Document.from_dict(result) if result else None
    
    def create(self, document: Document) -> Document:
        document_data = document.to_dict()
        if document_data.get('id'):
            del document_data['id']
        
        result = self._request('POST', 'documents', document_data)
        return Document.from_dict(result)
    
    def update(self, document_id: str, document_data: dict) -> Document:
        result = self._request('PATCH', f'documents/{document_id}', document_data)
        return Document.from_dict(result)
    
    def delete(self, document_id: str) -> bool:
        self._request('DELETE', f'documents/{document_id}')
        return True
    
    def get_all(self) -> list[Document]:
        result = self._request('GET', 'documents')
        return [Document.from_dict(item) for item in result]