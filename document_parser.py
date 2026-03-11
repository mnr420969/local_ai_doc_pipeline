import os 
import re 
import logging 
import pdfplumber 

def clean_text(raw_text):
    """
    Sanitizes the text before handing it to the AI.
    Removes weird hidden PDF characters and excessive whitespace
    """
    if not raw_text:
        return ""
    
    # Remove all the null bytes and non printable characters
    cleaned = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\xff]', '', raw_text)

    # Condense multiple spaces or newlines into a single space/newline
    cleaned = re.sub(r'\n+', '\n', cleaned)
    cleaned = re.sub(r' +',' ', cleaned)

    return cleaned.strip()

def extract_from_pdf(filepath):
    """ Extracts the digital text page by page from a PDF."""

    extracted_text = ""
    try:
        with pdfplumber.open(filepath) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    extracted_text += text + '\n'
            return extracted_text
    except Exception as e:
        logging.error(f"Failed to read PDF {filepath} : {e}")
        return ""
    
def extract_from_text(filepath):
    """ Safely extracts text from the standard text files. """
    try:
        with open(filepath, 'r', encoding='utf-8') as file:
            return file.read()
    except Exception as e:
        logging.error(f'Failed to read TXT {filepath} : {e}')
        return ""
    
def parse_document(filepath):
    """
    The Master Router. Takes a file, determines its type, 
    extracts the text, and validates that it actually found something.
    """
    # 1. Get the file extension (eg, '.pdf')
    _, extension = os.path.splitext(filepath)
    extension = extension.lower()

    print(f"Parsing Document: {filepath} ({extension})")

    raw_text = ""

    # 2. Route to the correct extraction engine
    if extension == '.pdf':
        raw_text = extract_from_pdf(filepath)
    elif extension == '.txt':
        raw_text = extract_from_text(filepath)
    else:
        print(f"Unsupported file type: {extension}")
        logging.warning(f"Unsupported file dropped in folder: {filepath}")
        return None

    # 3. Clean the text 
    final_text = clean_text(raw_text)

    # 4. The "scanned document" Validation 
    if len(final_text) < 10:
        print("Error: No readable text found. Is this a scanned image?") 
        logging.error(f"No text extracted from {filepath}. Likely a scanned image.")
        return None
    
    print(f"Successfully extracted {len(final_text)} characters.")
    return final_text

