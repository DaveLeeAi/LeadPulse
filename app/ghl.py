import os
import json
import requests
from typing import Dict, Optional
import re

SERVICE_KEYWORDS = {
    'plumbing': ['pipe', 'plumb', 'drain', 'leak', 'water', 'faucet', 'toilet'],
    'hvac': ['ac', 'air conditioning', 'heating', 'furnace', 'hvac', 'cool'],
    'electrical': ['electric', 'wiring', 'outlet', 'circuit', 'power'],
    'landscaping': ['lawn', 'garden', 'landscape', 'tree', 'yard', 'mow'],
    'cleaning': ['clean', 'maid', 'housekeeping', 'janitorial'],
    'roofing': ['roof', 'shingle', 'gutter'],
    'auto': ['car', 'auto', 'vehicle', 'repair', 'oil change', 'brake'],
    'dental': ['teeth', 'dental', 'dentist', 'cleaning', 'crown'],
    'medical': ['doctor', 'health', 'medical', 'appointment', 'checkup'],
}

def guess_service_from_message(message: str) -> Optional[str]:
    if not message:
        return None
    message_lower = message.lower()
    for service, keywords in SERVICE_KEYWORDS.items():
        if any(kw in message_lower for kw in keywords):
            return service
    return None

def build_ghl_payload(lead: Dict, business: Dict) -> Dict:
    service = guess_service_from_message(lead.get('message', ''))
    
    payload = {
        "contact": {
            "firstName": lead.get('name', '').split()[0] if lead.get('name') else None,
            "lastName": ' '.join(lead.get('name', '').split()[1:]) if lead.get('name') else None,
            "email": lead.get('email'),
            "phone": lead.get('phone'),
            "source": f"LeadPulse - {lead.get('channel', 'web').upper()}",
        },
        "tags": [
            f"channel:{lead.get('channel', 'unknown')}",
            "source:leadpulse",
        ],
        "customFields": {
            "original_message": lead.get('message', '')[:500],
            "page_url": lead.get('page_url', ''),
            "business_name": business.get('business_name', ''),
        }
    }
    
    if service:
        payload["tags"].append(f"service:{service}")
        payload["customFields"]["service_requested"] = service
    
    return payload

def push_to_ghl(lead: Dict, payload: Dict) -> Dict:
    api_key = os.environ.get('GHL_API_KEY')
    location_id = os.environ.get('GHL_LOCATION_ID')
    
    if not api_key or not location_id:
        return {
            "success": True,
            "mode": "mock",
            "message": "Mock push success - GHL credentials not configured",
            "payload": payload
        }
    
    try:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Version": "2021-07-28"
        }
        
        ghl_contact = {
            "firstName": payload["contact"].get("firstName"),
            "lastName": payload["contact"].get("lastName"),
            "email": payload["contact"].get("email"),
            "phone": payload["contact"].get("phone"),
            "source": payload["contact"].get("source"),
            "tags": payload.get("tags", []),
            "customField": payload.get("customFields", {})
        }
        
        ghl_contact = {k: v for k, v in ghl_contact.items() if v}
        
        response = requests.post(
            f"https://services.leadconnectorhq.com/contacts/",
            headers=headers,
            json=ghl_contact,
            params={"locationId": location_id},
            timeout=30
        )
        
        if response.status_code in [200, 201]:
            return {
                "success": True,
                "mode": "live",
                "message": "Successfully pushed to GoHighLevel",
                "ghl_response": response.json()
            }
        else:
            return {
                "success": False,
                "mode": "live",
                "message": f"GHL API error: {response.status_code}",
                "error": response.text
            }
    except Exception as e:
        return {
            "success": False,
            "mode": "live",
            "message": f"Error pushing to GHL: {str(e)}",
            "error": str(e)
        }
