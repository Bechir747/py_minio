from dataclasses import asdict, dataclass
from typing import Optional


@dataclass
class Document:
    id: Optional[int] = None
    name: Optional[str] = None
    path: Optional[str] = None
    document_type: Optional[str] = None
    size: Optional[int] = None
    page_count: Optional[int] = None
    
    def to_dict(self):
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data):
        return cls(**data)