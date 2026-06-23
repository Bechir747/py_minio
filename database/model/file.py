from dataclasses import asdict, dataclass, field
from typing import Optional


@dataclass
class File:
    id: Optional[int] = None
    document_id: Optional[int] = None
    name: Optional[str] = None
    location: Optional[str] = None  # Legacy field, keep for compatibility
    type: Optional[str] = None
    size: Optional[int] = None
    width: Optional[int] = None
    height: Optional[int] = None
    model_id: Optional[int] = None
    annotated: bool = False
    annotated_by: Optional[str] = None
    file_order: int = 0
    # MinIO fields
    bucket: Optional[str] = None
    object_name: Optional[str] = None
    content_type: Optional[str] = None

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        return cls(**data)