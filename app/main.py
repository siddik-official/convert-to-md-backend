"""
FastAPI backend for document-to-Markdown conversion.
"""
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import Response, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime
import uuid
from pathlib import Path

from app.conversion import convert_to_markdown
from app.cache import cache


app = FastAPI(
    title="Document to Markdown Converter API",
    description="Convert PDF, DOCX, DOC, and TXT files to Markdown",
    version="1.0.0"
)

# CORS configuration for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Constants
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB
ALLOWED_EXTENSIONS = {'.pdf', '.txt', '.doc', '.docx'}
PREVIEW_LENGTH = 500  # Characters for preview


# Response models
class ConvertResponse(BaseModel):
    conversion_id: str
    filename: str
    markdown_preview: str
    created_at: str


class MarkdownResponse(BaseModel):
    markdown: str


@app.get("/")
async def root():
    """Root endpoint - API information."""
    return {
        "name": "Document to Markdown Converter API",
        "version": "1.0.0",
        "endpoints": {
            "convert": "POST /convert",
            "get_markdown": "GET /markdown/{conversion_id}",
            "download": "GET /download/{conversion_id}",
            "health": "GET /health"
        }
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "cache_size": cache.size(),
        "timestamp": datetime.now().isoformat()
    }


@app.post("/convert", response_model=ConvertResponse)
async def convert_document(file: UploadFile = File(...)):
    """
    Convert an uploaded document to Markdown.
    
    Accepts: PDF, DOCX, DOC, TXT files (max 20 MB)
    Returns: Conversion ID and preview
    """
    # Validate filename
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required")
    
    # Validate file extension
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    # Read file content
    try:
        file_bytes = await file.read()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read file: {str(e)}")
    
    # Validate file size
    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size: {MAX_FILE_SIZE / 1024 / 1024:.0f} MB"
        )
    
    if len(file_bytes) == 0:
        raise HTTPException(status_code=400, detail="File is empty")
    
    # Convert to Markdown
    try:
        markdown_text = convert_to_markdown(file_bytes, file.filename)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Conversion failed: {str(e)}"
        )
    
    # Generate unique conversion ID
    conversion_id = str(uuid.uuid4())
    
    # Store in cache
    cache.set(conversion_id, file.filename, markdown_text)
    
    # Create preview
    preview = markdown_text[:PREVIEW_LENGTH]
    if len(markdown_text) > PREVIEW_LENGTH:
        preview += "..."
    
    return ConvertResponse(
        conversion_id=conversion_id,
        filename=file.filename,
        markdown_preview=preview,
        created_at=datetime.now().isoformat()
    )


@app.get("/markdown/{conversion_id}", response_model=MarkdownResponse)
async def get_markdown(conversion_id: str):
    """
    Retrieve the full Markdown text for a conversion.
    
    Args:
        conversion_id: UUID of the conversion
        
    Returns:
        Full Markdown text
    """
    entry = cache.get(conversion_id)
    
    if not entry:
        raise HTTPException(
            status_code=404,
            detail="Conversion not found or expired"
        )
    
    return MarkdownResponse(markdown=entry.markdown_text)


@app.get("/download/{conversion_id}")
async def download_markdown(conversion_id: str):
    """
    Download the Markdown as a .md file.
    
    Args:
        conversion_id: UUID of the conversion
        
    Returns:
        Markdown file download
    """
    entry = cache.get(conversion_id)
    
    if not entry:
        raise HTTPException(
            status_code=404,
            detail="Conversion not found or expired"
        )
    
    # Generate output filename
    original_stem = Path(entry.original_filename).stem
    output_filename = f"{original_stem}.md"
    
    # Return as downloadable file
    return Response(
        content=entry.markdown_text,
        media_type="text/markdown",
        headers={
            "Content-Disposition": f'attachment; filename="{output_filename}"'
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
