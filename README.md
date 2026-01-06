# Backend - Document to Markdown Converter API

FastAPI backend service that converts documents (PDF, DOCX, DOC, TXT) to Markdown format.

## Features

- 🚀 Fast document conversion using MarkItDown
- 📝 Preserves document structure (headings, lists, tables)
- ✨ Highlights preservation from DOCX files
- 💾 In-memory caching with TTL (60 minutes)
- 🔒 File validation and size limits (20 MB)
- 📊 Health check endpoint
- 🌐 CORS support for frontend integration

## Tech Stack

- **Framework**: FastAPI
- **Server**: Uvicorn
- **Conversion**: MarkItDown, python-docx
- **Caching**: Thread-safe in-memory cache
- **Validation**: Pydantic

## Prerequisites

- Python 3.11 or higher
- pip package manager

## Installation

1. **Create a virtual environment** (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Application

### Development Mode

Start the server with auto-reload:

```bash
uvicorn app.main:app --reload --port 8000
```

Or run directly:

```bash
python -m app.main
```

The API will be available at: **http://localhost:8000**

### Production Mode

For production, use multiple workers:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

## API Documentation

Once running, access interactive API docs:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Project Structure

```
backend/
├── app/
│   ├── __init__.py        # Package initialization
│   ├── main.py            # FastAPI app and routes
│   ├── conversion.py      # Document conversion logic
│   └── cache.py           # In-memory cache implementation
└── requirements.txt       # Python dependencies
```

## API Endpoints

### POST /convert
Upload and convert a document to Markdown.

**Request**:
- Method: `POST`
- Content-Type: `multipart/form-data`
- Body: `file` (PDF, DOCX, DOC, or TXT)

**Response**:
```json
{
  "conversion_id": "uuid-string",
  "filename": "document.pdf",
  "markdown_preview": "# Sample...",
  "created_at": "2026-01-06T10:30:00.000Z"
}
```

### GET /markdown/{conversion_id}
Retrieve the full Markdown text.

**Response**:
```json
{
  "markdown": "# Full markdown content..."
}
```

### GET /download/{conversion_id}
Download the Markdown as a `.md` file.

**Response**: File download with `text/markdown` content type

### GET /health
Health check endpoint.

**Response**:
```json
{
  "status": "healthy",
  "cache_size": 5,
  "timestamp": "2026-01-06T10:30:00.000Z"
}
```

## Conversion Logic

### Supported Formats

| Format | Extension | Library | Highlights Support |
|--------|-----------|---------|-------------------|
| PDF | `.pdf` | MarkItDown | Heuristic (ALL CAPS) |
| Word | `.docx` | MarkItDown + python-docx | Yes (font highlighting) |
| Word | `.doc` | MarkItDown + python-docx | Yes (font highlighting) |
| Text | `.txt` | Native Python | No |

### Highlight Preservation

The converter attempts to preserve emphasized/highlighted text:

- **DOCX**: Detects bold, italic, and font highlighting → converts to `==text==`
- **PDF**: Uses heuristics (ALL CAPS words) → converts to `==text==`
- **TXT**: Plain text, no highlighting

### Document Structure Preservation

- Headings (H1-H6)
- Lists (ordered and unordered)
- Tables (Markdown table format)
- Paragraphs
- Inline formatting (bold, italic)

## Caching System

### How It Works

The in-memory cache stores conversion results for 60 minutes:

1. Each conversion gets a unique UUID
2. Results stored: `{conversion_id: CacheEntry}`
3. Automatic cleanup of expired entries
4. Thread-safe operations

### Cache Configuration

Edit `app/cache.py` to change TTL:

```python
cache = InMemoryCache(ttl_minutes=60)  # Change this value
```

### Cache Limitations

- Data is lost on server restart
- Not shared across multiple server instances
- Suitable for single-instance deployments

For production with multiple instances, consider:
- Redis
- Memcached
- Shared database

## Configuration

### File Limits

Edit `app/main.py` to change limits:

```python
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB
ALLOWED_EXTENSIONS = {'.pdf', '.txt', '.doc', '.docx'}
```

### CORS Settings

Configure allowed origins in `app/main.py`:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "https://yourdomain.com",
    ],
    # ...
)
```

## Error Handling

The API returns appropriate HTTP status codes:

- `400 Bad Request`: Invalid file type, size, or empty file
- `404 Not Found`: Conversion ID not found or expired
- `500 Internal Server Error`: Conversion failure

Error response format:
```json
{
  "detail": "Error message describing the issue"
}
```

## Development

### Adding New File Types

1. **Update allowed extensions** in `app/main.py`:
   ```python
   ALLOWED_EXTENSIONS = {'.pdf', '.txt', '.doc', '.docx', '.odt'}
   ```

2. **Add conversion logic** in `app/conversion.py`:
   ```python
   def convert_to_markdown(file_bytes: bytes, filename: str) -> str:
       file_ext = Path(filename).suffix.lower()
       if file_ext == '.odt':
           return _convert_odt(file_bytes)
       # ...
   ```

### Running Tests

Create a `tests/` directory and add tests:

```bash
pip install pytest pytest-asyncio httpx
pytest
```

## Troubleshooting

### MarkItDown Installation Issues

If MarkItDown fails to install:

```bash
pip install --upgrade pip
pip install markitdown --no-cache-dir
```

### PDF Conversion Errors

MarkItDown requires additional dependencies for PDF support. If PDFs fail:

```bash
pip install pdfminer.six
```

### Memory Usage

For large files or high traffic, monitor memory usage:

```bash
# Check memory usage
import psutil
process = psutil.Process()
print(f"Memory: {process.memory_info().rss / 1024 / 1024:.2f} MB")
```

Consider implementing:
- File size limits
- Cache size limits
- Request rate limiting

## Performance Optimization

### For Production

1. **Use multiple workers**:
   ```bash
   uvicorn app.main:app --workers 4
   ```

2. **Enable compression**:
   ```python
   from fastapi.middleware.gzip import GZipMiddleware
   app.add_middleware(GZipMiddleware, minimum_size=1000)
   ```

3. **Add request timeout**:
   ```bash
   uvicorn app.main:app --timeout-keep-alive 30
   ```

## Dependencies

See `requirements.txt` for complete list:

- `fastapi` - Web framework
- `uvicorn` - ASGI server
- `python-multipart` - File upload support
- `markitdown` - Document conversion
- `python-docx` - DOCX processing
- `pydantic` - Data validation

## Security Considerations

- File size validation prevents DOS attacks
- File type validation prevents malicious uploads
- In-memory cache has TTL to prevent unbounded growth
- CORS is restricted to specific origins

For production:
- Add authentication/authorization
- Implement rate limiting
- Add request logging
- Use HTTPS
- Add input sanitization

##Frontend
https://github.com/siddik-official/convert-to-md-frontend.git

## License

MIT
