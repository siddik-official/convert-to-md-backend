"""
Document to Markdown conversion logic.
Supports PDF, DOCX, DOC, and TXT files.
"""
import io
import re
from pathlib import Path
from typing import Tuple

try:
    from markitdown import MarkItDown  # type: ignore
except ImportError:
    MarkItDown = None

from docx import Document  # type: ignore
from docx.text.run import Run  # type: ignore


def convert_to_markdown(file_bytes: bytes, filename: str) -> str:
    """
    Convert a document to Markdown format.
    
    Args:
        file_bytes: Raw file bytes
        filename: Original filename (used to determine file type)
    
    Returns:
        Markdown-formatted string
        
    Raises:
        ValueError: If file type is unsupported
        Exception: If conversion fails
    """
    file_ext = Path(filename).suffix.lower()
    
    if file_ext == '.txt':
        return _convert_txt(file_bytes)
    elif file_ext in ['.docx', '.doc']:
        return _convert_docx(file_bytes, filename)
    elif file_ext == '.pdf':
        return _convert_pdf(file_bytes, filename)
    else:
        raise ValueError(f"Unsupported file type: {file_ext}")


def _convert_txt(file_bytes: bytes) -> str:
    """Convert plain text file to Markdown."""
    try:
        text = file_bytes.decode('utf-8')
    except UnicodeDecodeError:
        # Try with latin-1 as fallback
        text = file_bytes.decode('latin-1')
    
    # Simple conversion: preserve line breaks
    return text.strip()


def _convert_docx(file_bytes: bytes, filename: str) -> str:
    """
    Convert DOCX file to Markdown, preserving highlights and formatting.
    """
    # First try using MarkItDown if available
    if MarkItDown:
        try:
            md = MarkItDown()
            # Save bytes to a temporary file-like object
            file_obj = io.BytesIO(file_bytes)
            file_obj.name = filename
            result = md.convert_stream(file_obj)
            markdown = result.text_content
            
            # Post-process to enhance highlighting
            markdown = _enhance_docx_highlights(file_bytes, markdown)
            return markdown
        except Exception as e:
            print(f"MarkItDown conversion failed, using fallback: {e}")
    
    # Fallback: manual conversion with python-docx
    return _convert_docx_manual(file_bytes)


def _enhance_docx_highlights(file_bytes: bytes, base_markdown: str) -> str:
    """
    Enhance markdown by detecting highlighted/emphasized text in DOCX.
    """
    try:
        doc = Document(io.BytesIO(file_bytes))
        
        # Build a map of highlighted text
        highlights = []
        for paragraph in doc.paragraphs:
            for run in paragraph.runs:
                if run.bold or run.italic or _has_highlight(run):
                    text = run.text.strip()
                    if text:
                        highlights.append(text)
        
        # Replace highlighted text in markdown with ==text== format
        for highlight in highlights:
            if len(highlight) > 2:  # Only highlight meaningful text
                # Escape special regex characters
                escaped = re.escape(highlight)
                # Only highlight if not already bolded or in code blocks
                pattern = f'(?<!\\*\\*)(?<!`)({escaped})(?!\\*\\*)(?!`)'
                base_markdown = re.sub(pattern, r'==\1==', base_markdown, count=1)
        
        return base_markdown
    except Exception as e:
        print(f"Could not enhance highlights: {e}")
        return base_markdown


def _has_highlight(run: Run) -> bool:
    """Check if a DOCX run has highlighting applied."""
    try:
        return run.font.highlight_color is not None
    except:
        return False


def _convert_docx_manual(file_bytes: bytes) -> str:
    """
    Manual DOCX to Markdown conversion using python-docx.
    """
    doc = Document(io.BytesIO(file_bytes))
    markdown_lines = []
    
    for paragraph in doc.paragraphs:
        style = paragraph.style.name.lower()
        text = paragraph.text.strip()
        
        if not text:
            markdown_lines.append("")
            continue
        
        # Handle headings
        if 'heading 1' in style:
            markdown_lines.append(f"# {text}")
        elif 'heading 2' in style:
            markdown_lines.append(f"## {text}")
        elif 'heading 3' in style:
            markdown_lines.append(f"### {text}")
        elif 'heading 4' in style:
            markdown_lines.append(f"#### {text}")
        elif 'heading' in style:
            markdown_lines.append(f"##### {text}")
        else:
            # Handle inline formatting
            formatted_text = _format_runs(paragraph.runs)
            markdown_lines.append(formatted_text)
    
    # Handle tables
    for table in doc.tables:
        markdown_lines.append("")
        markdown_lines.extend(_convert_table(table))
        markdown_lines.append("")
    
    return "\n".join(markdown_lines)


def _format_runs(runs) -> str:
    """Convert DOCX runs to Markdown with formatting."""
    result = []
    
    for run in runs:
        text = run.text
        if not text:
            continue
        
        # Check for highlighting or emphasis
        is_highlighted = _has_highlight(run)
        is_bold = run.bold
        is_italic = run.italic
        
        if is_highlighted:
            text = f"=={text}=="
        elif is_bold and is_italic:
            text = f"***{text}***"
        elif is_bold:
            text = f"**{text}**"
        elif is_italic:
            text = f"*{text}*"
        
        result.append(text)
    
    return "".join(result)


def _convert_table(table) -> list:
    """Convert a DOCX table to Markdown table format."""
    if not table.rows:
        return []
    
    markdown_table = []
    
    # Header row
    header_cells = [cell.text.strip() for cell in table.rows[0].cells]
    markdown_table.append("| " + " | ".join(header_cells) + " |")
    markdown_table.append("| " + " | ".join(["---"] * len(header_cells)) + " |")
    
    # Data rows
    for row in table.rows[1:]:
        cells = [cell.text.strip() for cell in row.cells]
        markdown_table.append("| " + " | ".join(cells) + " |")
    
    return markdown_table


def _convert_pdf(file_bytes: bytes, filename: str) -> str:
    """
    Convert PDF file to Markdown.
    """
    if not MarkItDown:
        raise ValueError("MarkItDown library required for PDF conversion. Install with: pip install markitdown")
    
    try:
        md = MarkItDown()
        # Save bytes to a temporary file-like object
        file_obj = io.BytesIO(file_bytes)
        file_obj.name = filename
        result = md.convert_stream(file_obj)
        markdown = result.text_content
        
        # Post-process: try to detect bold/emphasized text as highlights
        # This is a heuristic - actual PDF highlight extraction is complex
        markdown = _enhance_pdf_formatting(markdown)
        
        return markdown
    except Exception as e:
        raise Exception(f"PDF conversion failed: {str(e)}")


def _enhance_pdf_formatting(markdown: str) -> str:
    """
    Enhance PDF-derived markdown by attempting to preserve emphasis.
    This is a heuristic approach since PDF structure is complex.
    """
    # Look for patterns that might indicate emphasis (all caps, repeated punctuation)
    # and convert to highlighted text
    
    # Convert ALL CAPS words (3+ letters) to highlighted
    markdown = re.sub(r'\b([A-Z]{3,})\b', r'==\1==', markdown)
    
    return markdown
