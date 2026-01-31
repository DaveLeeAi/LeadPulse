from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from datetime import datetime, timedelta
import json
import os

from app.db import (
    init_db, create_business, get_business, get_business_by_slug,
    update_business, create_lead, get_leads, get_lead, update_lead,
    create_followup, get_followups, get_all_businesses
)
from app.scraper import scrape_business
from app.extract import extract_business_data
from app.receptionist import chat as receptionist_chat
from app.ghl import build_ghl_payload, push_to_ghl

app = FastAPI(title="LeadPulse MVP")

os.makedirs("static", exist_ok=True)
os.makedirs("templates", exist_ok=True)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

init_db()

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    businesses = get_all_businesses()
    return templates.TemplateResponse("home.html", {"request": request, "businesses": businesses})

@app.post("/api/analyze")
async def analyze_url(url: str = Form(...), create_kb: bool = Form(True)):
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url
    
    scrape_result = scrape_business(url)
    
    if not scrape_result.get('can_scrape'):
        business_id = create_business(url, 'unknown')
        update_business(business_id, {
            'business_name': None,
            'kb_text': None,
            'raw_pages_json': json.dumps([])
        })
        return JSONResponse({
            "success": False,
            "error": scrape_result.get('error', 'Could not scrape website'),
            "business_id": business_id,
            "manual_mode": True
        })
    
    business_id = create_business(url, scrape_result.get('platform_detected'))
    
    if create_kb:
        extracted = extract_business_data(scrape_result)
        update_business(business_id, extracted)
    
    return JSONResponse({
        "success": True,
        "business_id": business_id,
        "platform": scrape_result.get('platform_detected'),
        "pages_scraped": len(scrape_result.get('pages', []))
    })

@app.get("/business/{business_id}", response_class=HTMLResponse)
async def business_console(request: Request, business_id: str):
    business = get_business(business_id)
    if not business:
        raise HTTPException(status_code=404, detail="Business not found")
    
    leads = get_leads(business_id)
    
    for key in ['services_json', 'prices_json', 'promotions_json', 'faq_json', 'raw_pages_json']:
        if business.get(key) and isinstance(business[key], str):
            try:
                business[key] = json.loads(business[key])
            except:
                pass
    
    return templates.TemplateResponse("console.html", {
        "request": request,
        "business": business,
        "leads": leads
    })

@app.post("/api/business/{business_id}/save")
async def save_business(business_id: str, request: Request):
    data = await request.json()
    
    allowed_fields = [
        'business_name', 'industry', 'phone', 'email', 'address',
        'hours_text', 'services_json', 'prices_json', 'promotions_json',
        'faq_json', 'kb_text', 'persona_name', 'currency'
    ]
    
    update_data = {k: v for k, v in data.items() if k in allowed_fields}
    update_business(business_id, update_data)
    
    return JSONResponse({"success": True})

@app.post("/api/business/{business_id}/generate-demo")
async def generate_demo(business_id: str):
    business = get_business(business_id)
    if not business:
        raise HTTPException(status_code=404, detail="Business not found")
    
    return JSONResponse({
        "success": True,
        "demo_url": f"/demo/{business['demo_slug']}"
    })

@app.get("/demo/{slug}", response_class=HTMLResponse)
async def demo_site(request: Request, slug: str):
    business = get_business_by_slug(slug)
    if not business:
        raise HTTPException(status_code=404, detail="Demo not found")
    
    for key in ['services_json', 'prices_json', 'promotions_json']:
        if business.get(key) and isinstance(business[key], str):
            try:
                business[key] = json.loads(business[key])
            except:
                pass
    
    return templates.TemplateResponse("demo.html", {
        "request": request,
        "business": business
    })

@app.post("/api/leads/sms")
async def create_sms_lead(
    business_id: str = Form(...),
    phone: str = Form(...),
    message: str = Form(None),
    name: str = Form(None)
):
    business = get_business(business_id)
    if not business:
        raise HTTPException(status_code=404, detail="Business not found")
    
    lead_data = {
        'name': name,
        'phone': phone,
        'message': message,
        'channel': 'sms'
    }
    
    ghl_payload = build_ghl_payload(lead_data, business)
    lead_id = create_lead(business_id, 'sms', name, phone, None, message, None, ghl_payload)
    
    return JSONResponse({
        "success": True,
        "lead_id": lead_id,
        "ghl_payload": ghl_payload,
        "message": "Lead created. Ready to push to GHL."
    })

@app.post("/api/leads/chat")
async def create_chat_lead(
    business_id: str = Form(...),
    name: str = Form(...),
    email: str = Form(None),
    phone: str = Form(None),
    message: str = Form(...),
    page_url: str = Form(None)
):
    business = get_business(business_id)
    if not business:
        raise HTTPException(status_code=404, detail="Business not found")
    
    lead_data = {
        'name': name,
        'email': email,
        'phone': phone,
        'message': message,
        'page_url': page_url,
        'channel': 'chat'
    }
    
    ghl_payload = build_ghl_payload(lead_data, business)
    lead_id = create_lead(business_id, 'chat', name, phone, email, message, page_url, ghl_payload)
    
    return JSONResponse({
        "success": True,
        "lead_id": lead_id,
        "ghl_payload": ghl_payload,
        "message": "Lead created. Ready to push to GHL."
    })

@app.post("/api/leads/email")
async def create_email_lead(
    business_id: str = Form(...),
    email: str = Form(...),
    subject: str = Form(None),
    body: str = Form(...),
    name: str = Form(None)
):
    business = get_business(business_id)
    if not business:
        raise HTTPException(status_code=404, detail="Business not found")
    
    message = f"Subject: {subject}\n\n{body}" if subject else body
    
    lead_data = {
        'name': name,
        'email': email,
        'message': message,
        'channel': 'email'
    }
    
    ghl_payload = build_ghl_payload(lead_data, business)
    lead_id = create_lead(business_id, 'email', name, None, email, message, None, ghl_payload)
    
    return JSONResponse({
        "success": True,
        "lead_id": lead_id,
        "ghl_payload": ghl_payload,
        "message": "Lead created. Ready to push to GHL."
    })

@app.post("/api/ghl/push/{lead_id}")
async def ghl_push(lead_id: str):
    lead = get_lead(lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    business = get_business(lead['business_id'])
    
    payload = json.loads(lead['ghl_payload_json']) if lead.get('ghl_payload_json') else build_ghl_payload(lead, business)
    
    result = push_to_ghl(lead, payload)
    
    return JSONResponse(result)

@app.post("/api/receptionist/chat")
async def receptionist_endpoint(
    business_id: str = Form(...),
    user_message: str = Form(...)
):
    business = get_business(business_id)
    if not business:
        raise HTTPException(status_code=404, detail="Business not found")
    
    result = receptionist_chat(
        user_message,
        business.get('kb_text', ''),
        business.get('raw_pages_json', '[]'),
        business.get('business_name')
    )
    
    return JSONResponse(result)

@app.post("/api/leads/{lead_id}/simulate-followup")
async def simulate_followup(lead_id: str):
    lead = get_lead(lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    business = get_business(lead['business_id'])
    business_name = business.get('business_name', 'our team')
    customer_name = lead.get('name', 'there').split()[0] if lead.get('name') else 'there'
    
    now = datetime.utcnow()
    
    step1_msg = f"Hi {customer_name}! Thanks for reaching out to {business_name}. I wanted to follow up personally - is there anything specific you'd like to know about our services?"
    create_followup(lead_id, 1, now.isoformat(), step1_msg)
    
    step2_time = now + timedelta(hours=48)
    step2_msg = f"Hi {customer_name}, just checking in! I know things get busy. If you have any questions about what we offer or how we can help, I'm here. No pressure at all - just want to make sure you have all the info you need."
    create_followup(lead_id, 2, step2_time.isoformat(), step2_msg)
    
    step3_time = now + timedelta(hours=96)
    step3_msg = f"Hi {customer_name}! I wanted to reach out one more time. As a thank you for your interest, we'd like to offer you a small discount on your first service. Let me know if you'd like details - happy to help whenever you're ready!"
    create_followup(lead_id, 3, step3_time.isoformat(), step3_msg)
    
    followups = get_followups(lead_id)
    
    return JSONResponse({
        "success": True,
        "followups": followups
    })

@app.get("/api/leads/{lead_id}/followups")
async def get_lead_followups(lead_id: str):
    followups = get_followups(lead_id)
    return JSONResponse({"followups": followups})

@app.get("/docs-api", response_class=HTMLResponse)
async def api_docs(request: Request):
    return templates.TemplateResponse("docs.html", {"request": request})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)
