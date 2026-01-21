import json
import PyPDF2
from pathlib import Path
from typing import Union
from docx import Document


def extract_text_from_pdf(file_path: Union[str, Path]) -> str:
    """Extract text from PDF file with better handling"""
    text = ""
    try:
        with open(file_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            num_pages = len(reader.pages)
            if num_pages == 0:
                raise ValueError("PDF file is empty")
            
            for page_num, page in enumerate(reader.pages):
                try:
                    page_text = page.extract_text()
                    if page_text:
                        text += f"\n--- Page {page_num + 1} ---\n"
                        text += page_text
                except Exception as e:
                    # Log page extraction error but continue
                    pass
            
            if not text.strip():
                raise ValueError("Could not extract text from PDF. The PDF might be image-based or corrupted.")
                
    except Exception as e:
        raise ValueError(f"Error reading PDF: {str(e)}")
    return text.strip()


def extract_text_from_docx(file_path: Union[str, Path]) -> str:
    """Extract text from DOCX file"""
    text = ""
    try:
        doc = Document(file_path)
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    text += cell.text + " "
    except Exception as e:
        raise ValueError(f"Error reading DOCX: {str(e)}")
    return text.strip()


def extract_resume_text(file_path: Union[str, Path]) -> str:
    """Extract text from resume (PDF or DOCX)"""
    file_path = Path(file_path)
    
    if file_path.suffix.lower() == '.pdf':
        return extract_text_from_pdf(file_path)
    elif file_path.suffix.lower() in ['.docx', '.doc']:
        return extract_text_from_docx(file_path)
    else:
        raise ValueError("Unsupported file format. Use PDF or DOCX.")


def parse_json_response(response_text: str) -> dict:
    """Safely parse JSON from model response with better error handling"""
    try:
        # Try direct parsing first
        return json.loads(response_text)
    except json.JSONDecodeError:
        # Try extracting JSON from markdown code blocks
        if "```json" in response_text:
            json_start = response_text.find("```json") + 7
            json_end = response_text.find("```", json_start)
            if json_end > json_start:
                json_str = response_text[json_start:json_end].strip()
                return json.loads(json_str)
        
        if "```" in response_text:
            json_start = response_text.find("```") + 3
            json_end = response_text.find("```", json_start)
            if json_end > json_start:
                json_str = response_text[json_start:json_end].strip()
                return json.loads(json_str)
        
        # Try to find and parse JSON object
        if "{" in response_text:
            json_start = response_text.find("{")
            # Try different end positions
            for end_char in ["}"]:
                json_end = response_text.rfind(end_char)
                if json_end > json_start:
                    json_str = response_text[json_start:json_end + 1]
                    try:
                        return json.loads(json_str)
                    except json.JSONDecodeError:
                        continue
        
        raise ValueError(f"Could not parse JSON from response: {response_text[:300]}")


def clean_text(text: str) -> str:
    """Clean and normalize text"""
    # Remove extra whitespace
    text = " ".join(text.split())
    # Remove common artifacts
    text = text.replace("\x00", "")
    return text.strip()
