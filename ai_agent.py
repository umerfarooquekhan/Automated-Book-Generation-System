import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
load_dotenv()

# Initialize Gemini Model
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    google_api_key=os.environ.get("GEMINI_API_KEY"),
    temperature=0.7
)

def generate_book_outline(title: str, notes: str) -> str:
    """Stage 1: Generates outline based on title and notes."""
    prompt = PromptTemplate(
        input_variables=["title", "notes"],
        template="You are an expert book author. Generate a detailed chapter-by-chapter outline for a book titled '{title}'.\nConsider these mandatory notes: {notes}\nOutput the outline clearly."
    )
    chain = prompt | llm
    response = chain.invoke({"title": title, "notes": notes})
    return response.content

def generate_chapter(title: str, outline: str, chapter_num: int, previous_summaries: str, editor_notes: str = "") -> str:
    """Stage 2: Generates a chapter using past context and editor notes."""
    template = """You are writing a book titled '{title}'.
    Here is the full approved outline: {outline}
    
    Context from previous chapters (Summaries):
    {previous_summaries}
    
    Editor Notes for THIS specific chapter (if any): {editor_notes}
    
    Write the full, engaging content for Chapter {chapter_num}. Ensure it logically follows the previous summaries and aligns with the outline.
    """
    prompt = PromptTemplate(
        input_variables=["title", "outline", "previous_summaries", "editor_notes", "chapter_num"],
        template=template
    )
    chain = prompt | llm
    response = chain.invoke({
        "title": title, 
        "outline": outline, 
        "previous_summaries": previous_summaries, 
        "editor_notes": editor_notes, 
        "chapter_num": chapter_num
    })
    return response.content

def summarize_chapter(chapter_content: str) -> str:
    """Generates a summary of the chapter to be used as context for the next chapter."""
    prompt = PromptTemplate(
        input_variables=["chapter_content"],
        template="Summarize the following chapter content in 3-4 sentences. This will be used as context for the AI to write the NEXT chapter:\n\n{chapter_content}"
    )
    chain = prompt | llm
    response = chain.invoke({"chapter_content": chapter_content})
    return response.content