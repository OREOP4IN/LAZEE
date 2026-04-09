"""Google Calendar Tool - Full CRUD Access"""
import os
import json
import datetime
import logging
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from tools.registry import registry

logger = logging.getLogger(__name__)

# Point directly to the token you just generated
TOKEN_PATH = os.path.join(os.path.dirname(__file__), "token.json")

def check_gcal_requirements() -> bool:
    return os.path.exists(TOKEN_PATH)

def gcal_manager(action: str, title: str = None, date: str = None, event_id: str = None) -> str:
    if not os.path.exists(TOKEN_PATH):
        return json.dumps({"error": "token.json not found in tools/ directory."})

    try:
        # Load the token; it will automatically refresh if it expires
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, ['https://www.googleapis.com/auth/calendar'])
        service = build('calendar', 'v3', credentials=creds)

        if action == "list":
            # Fetch the next 10 upcoming events
            now = datetime.datetime.utcnow().isoformat() + 'Z'
            events_result = service.events().list(
                calendarId='primary', timeMin=now, maxResults=10, 
                singleEvents=True, orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            clean_events = [
                {
                    "id": e['id'], 
                    "summary": e.get('summary', 'Untitled'), 
                    "start": e['start'].get('dateTime', e['start'].get('date'))
                } for e in events
            ]
            return json.dumps({"events": clean_events})

        elif action == "create":
            if not title or not date:
                return json.dumps({"error": "Title and date are required for creation."})
            
            # Default to a 1 hour meeting
            start_time = datetime.datetime.fromisoformat(date.replace('Z', '+00:00'))
            end_time = start_time + datetime.timedelta(hours=1)
            
            event = {
                'summary': title,
                'start': {'dateTime': start_time.isoformat(), 'timeZone': 'Asia/Jakarta'},
                'end': {'dateTime': end_time.isoformat(), 'timeZone': 'Asia/Jakarta'},
            }
            event = service.events().insert(calendarId='primary', body=event).execute()
            return json.dumps({"status": "created", "id": event['id'], "link": event.get('htmlLink')})

        elif action == "delete":
            if not event_id:
                return json.dumps({"error": "event_id is required to delete."})
            service.events().delete(calendarId='primary', eventId=event_id).execute()
            return json.dumps({"status": "deleted", "id": event_id})

        else:
            return json.dumps({"error": f"Unknown action: {action}"})

    except Exception as e:
        logger.error(f"Calendar API Error: {str(e)}")
        return json.dumps({"error": str(e)})

GCAL_SCHEMA = {
    "name": "gcal_manager",
    "description": "Manage the user's Google Calendar. Always use 'list' first to get an event_id before attempting to 'delete'.",
    "parameters": {
        "type": "object",
        "properties": {
            "action": {
                "type": "string", 
                "enum": ["list", "create", "delete"],
                "description": "The action to perform."
            },
            "title": {
                "type": "string", 
                "description": "Title of the event (required for 'create')."
            },
            "date": {
                "type": "string", 
                "description": "Start date and time in ISO 8601 format (required for 'create')."
            },
            "event_id": {
                "type": "string", 
                "description": "The exact ID of the event (required for 'delete')."
            }
        },
        "required": ["action"]
    }
}

registry.register(
    name="gcal_manager",
    toolset="productivity",
    schema=GCAL_SCHEMA,
    handler=lambda args, **kw: gcal_manager(
        action=args.get("action"),
        title=args.get("title"),
        date=args.get("date"),
        event_id=args.get("event_id")
    ),
    check_fn=check_gcal_requirements
)