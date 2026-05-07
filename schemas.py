from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum
from uuid import UUID

class GatingStatus(str, Enum):
    yes = 'yes'
    no = 'no'
    no_notes_needed = 'no_notes_needed'

# --- Book Schemas ---
class BookCreate(BaseModel):
    title: str = Field(..., description="Mandatory book title")
    notes_on_outline_before: str = Field(..., description="Required before generating outline")

class OutlineReview(BaseModel):
    notes_on_outline_after: Optional[str] = None
    status_outline_notes: GatingStatus

class BookResponse(BaseModel):
    id: UUID
    title: str
    outline: Optional[str] = None
    status_outline_notes: GatingStatus
    book_output_status: str
    
    class Config:
        from_attributes = True # FastAPI/Pydantic V2 ke liye

# --- Chapter Schemas ---
class ChapterReview(BaseModel):
    chapter_notes: Optional[str] = None
    chapter_notes_status: GatingStatus

class ChapterResponse(BaseModel):
    id: UUID
    book_id: UUID
    chapter_number: int
    content: Optional[str]
    chapter_summaries: Optional[str]
    chapter_notes_status: GatingStatus

    class Config:
        from_attributes = True