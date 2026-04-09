"""Google Workspace Tool - Docs to Slides Pipeline"""
import os
import json
import logging
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from tools.registry import registry

logger = logging.getLogger(__name__)
TOKEN_PATH = os.path.join(os.path.dirname(__file__), "token.json")

def check_workspace_requirements() -> bool:
    return os.path.exists(TOKEN_PATH)

def read_gdoc(document_id: str) -> str:
    """Extracts raw text from a Google Doc."""
    try:
        creds = Credentials.from_authorized_user_file(TOKEN_PATH)
        service = build('docs', 'v1', credentials=creds)
        
        doc = service.documents().get(documentId=document_id).execute()
        content = ""
        
        # Parse the structural elements of the Google Doc
        for element in doc.get('body').get('content'):
            if 'paragraph' in element:
                for text_run in element.get('paragraph').get('elements'):
                    if 'textRun' in text_run:
                        content += text_run.get('textRun').get('content')
                        
        return json.dumps({"document_id": document_id, "text": content.strip()})
    except Exception as e:
        return json.dumps({"error": str(e)})

def create_gslides(title: str, slides_data: str) -> str:
    """Creates a Google Slide presentation from a JSON string of slides."""
    try:
        creds = Credentials.from_authorized_user_file(TOKEN_PATH)
        service = build('slides', 'v1', credentials=creds)
        
        # 1. Create a blank presentation
        presentation = service.presentations().create(body={'title': title}).execute()
        presentation_id = presentation.get('presentationId')
        
        # Parse the JSON array provided by the LLM
        slides = json.loads(slides_data)
        requests = []
        
        # 2. Build the exact API requests to generate slides and insert text
        for idx, slide in enumerate(slides):
            slide_id = f"slide_{idx}"
            title_id = f"title_{idx}"
            body_id = f"body_{idx}"
            
            # Create the slide page and map IDs to the text boxes
            requests.append({
                'createSlide': {
                    'objectId': slide_id,
                    'slideLayoutReference': {'predefinedLayout': 'TITLE_AND_BODY'},
                    'placeholderIdMappings': [
                        {
                            'layoutPlaceholder': {'type': 'TITLE'},
                            'objectId': title_id
                        },
                        {
                            'layoutPlaceholder': {'type': 'BODY'},
                            'objectId': body_id
                        }
                    ]
                }
            })
            
            # Insert the title into the specific title text box
            requests.append({
                'insertText': {
                    'objectId': title_id,
                    'text': slide.get('title', 'Untitled')
                }
            })
            
            # Insert the bullets into the specific body text box
            if 'bullets' in slide and isinstance(slide['bullets'], list):
                bullet_text = "\n".join([f"• {b}" for b in slide['bullets']])
                requests.append({
                    'insertText': {
                        'objectId': body_id,
                        'text': bullet_text
                    }
                })
        if requests:
            service.presentations().batchUpdate(
                presentationId=presentation_id, 
                body={'requests': requests}
            ).execute()
            
        return json.dumps({
            "status": "success", 
            "url": f"https://docs.google.com/presentation/d/{presentation_id}"
        })
    except Exception as e:
        return json.dumps({"error": str(e)})

# --- Schemas ---
READ_DOC_SCHEMA = {
    "name": "read_gdoc",
    "description": "Extract raw text from a Google Document. The document_id is the long string in the URL.",
    "parameters": {
        "type": "object",
        "properties": {
            "document_id": {"type": "string"}
        },
        "required": ["document_id"]
    }
}

CREATE_SLIDES_SCHEMA = {
    "name": "create_gslides",
    "description": "Create a Google Slide deck. slides_data must be a strictly formatted JSON array of objects with 'title' and 'bullets' keys.",
    "parameters": {
        "type": "object",
        "properties": {
            "title": {"type": "string"},
            "slides_data": {"type": "string"}
        },
        "required": ["title", "slides_data"]
    }
}

# --- Registration ---
registry.register(
    name="read_gdoc", 
    toolset="development", 
    schema=READ_DOC_SCHEMA, 
    handler=lambda args, **kw: read_gdoc(
        args.get("document_id")))
registry.register(
    name="create_gslides", 
    toolset="development", 
    schema=CREATE_SLIDES_SCHEMA, 
    handler=lambda args, **kw: create_gslides(
        args.get("title"), 
        args.get("slides_data")))