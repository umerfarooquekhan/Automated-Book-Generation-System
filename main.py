from fastapi import FastAPI, HTTPException
from database import get_db
import schemas
from ai_agent import generate_book_outline, generate_chapter, summarize_chapter
from fastapi.responses import FileResponse
from docx import Document
import os

app = FastAPI(title="Automated Book Generation System")
db = get_db()

@app.post("/api/v1/book/start", response_model=schemas.BookResponse)
def start_book_and_outline(book_input: schemas.BookCreate):
    """Takes input and generates the initial outline."""
    # Logic: Only generate outlines if notes_on_outline_before exists
    if not book_input.notes_on_outline_before:
         raise HTTPException(status_code=400, detail="notes_on_outline_before is mandatory")
         
    outline_content = generate_book_outline(book_input.title, book_input.notes_on_outline_before)
    
    data = {
        "title": book_input.title,
        "notes_on_outline_before": book_input.notes_on_outline_before,
        "outline": outline_content,
        "status_outline_notes": "no", # Paused, waiting for editor review
        "book_output_status": "drafting_outline"
    }
    
    response = db.table("books").insert(data).execute()
    return response.data[0]

@app.post("/api/v1/book/{book_id}/outline-review")
def review_outline(book_id: str, review: schemas.OutlineReview):
    """Editor reviews outline. Can trigger regeneration if status is 'yes'."""
    update_data = {
        "status_outline_notes": review.status_outline_notes,
        "notes_on_outline_after": review.notes_on_outline_after
    }
    
    # Logic: After outline check status_outline_notes. yes: wait for notes (regenerate). no_notes_needed: proceed.
    if review.status_outline_notes == schemas.GatingStatus.yes and review.notes_on_outline_after:
        book_res = db.table("books").select("*").eq("id", book_id).execute()
        book = book_res.data[0]
        
        # Regenerate outline with new notes
        combined_notes = f"Initial: {book['notes_on_outline_before']}. Editor Revision Notes: {review.notes_on_outline_after}"
        new_outline = generate_book_outline(book['title'], combined_notes)
        update_data["outline"] = new_outline
        
    res = db.table("books").update(update_data).eq("id", book_id).execute()
    return res.data[0]

@app.post("/api/v1/book/{book_id}/generate-chapter/{chapter_number}")
def generate_next_chapter(book_id: str, chapter_number: int, editor_notes: str = ""):
    """Generates a chapter using summaries of all previous chapters as context."""
    book_res = db.table("books").select("*").eq("id", book_id).execute()
    book = book_res.data[0]
    
    if book['status_outline_notes'] != schemas.GatingStatus.no_notes_needed:
        raise HTTPException(status_code=400, detail="Outline must be approved (no_notes_needed) first.")
        
    # Fetch all previous summaries for Context Chaining
    prev_chapters_res = db.table("chapters").select("chapter_summaries").eq("book_id", book_id).lt("chapter_number", chapter_number).order("chapter_number").execute()
    summaries = "\n".join([c['chapter_summaries'] for c in prev_chapters_res.data if c['chapter_summaries']])
    
    # Generate Chapter Content & its Summary
    content = generate_chapter(book['title'], book['outline'], chapter_number, summaries, editor_notes)
    summary = summarize_chapter(content)
    
    chapter_data = {
        "book_id": book_id,
        "chapter_number": chapter_number,
        "content": content,
        "chapter_notes": editor_notes,
        "chapter_summaries": summary,
        "chapter_notes_status": "no" # Editor needs to review this newly generated chapter
    }
    
    res = db.table("chapters").insert(chapter_data).execute()
    return res.data[0]


@app.post("/api/v1/book/{book_id}/compile")
def compile_book(book_id: str):
    """Compiles all approved chapters into a final Word document."""
    # 1. Fetch Book Info
    book_res = db.table("books").select("*").eq("id", book_id).execute()
    if not book_res.data:
        raise HTTPException(status_code=404, detail="Book not found")
    book = book_res.data[0]
    
    # 2. Fetch All Chapters
    chapters_res = db.table("chapters").select("*").eq("book_id", book_id).order("chapter_number").execute()
    chapters = chapters_res.data
    
    if not chapters:
        raise HTTPException(status_code=400, detail="No chapters found to compile")

    # 3. Document Compilation Logic [cite: 43]
    doc = Document()
    doc.add_heading(book['title'], 0) # Main Title
    
    for chap in chapters:
        doc.add_heading(f"Chapter {chap['chapter_number']}", level=1)
        # Assuming chapter content is generated properly
        content = chap.get('content', '')
        if content:
             doc.add_paragraph(content)
        doc.add_page_break()
        
    # 4. Save File
    filename = f"{book['title'].replace(' ', '_')}_Final_Draft.docx"
    doc.save(filename)
    
    # 5. Update Status in Supabase [cite: 42]
    db.table("books").update({"book_output_status": "compiled", "final_review_notes_status": "no_notes_needed"}).eq("id", book_id).execute()
    
    # 6. Trigger Notification 
    # In a real app, this would use smtplib or requests to MS Teams webhook. For trial, a print/log is usually sufficient.
    print(f"WEBHOOK NOTIFICATION: Final draft is compiled for '{book['title']}'. Document is ready! [cite: 52]")

    # 7. Return the File to download
    return FileResponse(path=filename, filename=filename, media_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')