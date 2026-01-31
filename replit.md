# LeadPulse MVP

## Overview
LeadPulse MVP is a lightweight web scraping and lead capture application for solopreneurs. It turns any business website into a lead generation machine by scraping public pages, extracting structured business info, and providing lead capture endpoints.

## Current State
- Fully functional MVP with all core features implemented
- Server running on port 5000

## Project Architecture
```
/app
  __init__.py       # Module init
  main.py           # FastAPI application and routes
  db.py             # SQLite database models and operations
  scraper.py        # Web scraping module (HTTP only, respects robots.txt)
  extract.py        # Business data extraction (heuristic + optional LLM)
  receptionist.py   # AI receptionist chat logic (RAG-lite)
  ghl.py            # GoHighLevel CRM integration stub
/templates
  home.html         # Homepage with URL input form
  console.html      # Business management console
  demo.html         # Public demo site with calculator
  docs.html         # API documentation
/static
  style.css         # Main stylesheet
  demo.css          # Demo page styles
/data
  leadpulse.db      # SQLite database (auto-created)
```

## Key Features
1. **Website Scraping**: HTTP-only, respects robots.txt, max 20 pages, depth 2
2. **Platform Detection**: Shopify, WordPress, Wix, Squarespace
3. **Knowledge Base**: Structured facts extracted from scraped content
4. **Lead Capture**: SMS, Email, Chat endpoints with GHL payloads
5. **AI Receptionist**: RAG-style chat grounded in KB data
6. **Demo Site**: Missed call calculator, response time impact
7. **Follow-Up Simulator**: 48-hour human-tone sequence

## Tech Stack
- Python 3.11
- FastAPI + Uvicorn
- SQLite (file-based)
- Jinja2 templates
- Vanilla HTML/CSS/JS frontend
- Optional: OpenAI API for LLM features

## Environment Variables
- `OPENAI_API_KEY` (optional): Enables LLM extraction and AI receptionist
- `GHL_API_KEY` (optional): GoHighLevel API key
- `GHL_LOCATION_ID` (optional): GoHighLevel location ID

## Running the App
```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 5000
```

## API Endpoints
- `POST /api/analyze` - Analyze business URL
- `POST /api/leads/sms` - Create SMS lead
- `POST /api/leads/chat` - Create chat lead
- `POST /api/leads/email` - Create email lead
- `POST /api/ghl/push/{lead_id}` - Push lead to GHL
- `POST /api/receptionist/chat` - AI receptionist chat
- `POST /api/leads/{lead_id}/simulate-followup` - Simulate follow-up sequence
- `GET /api/leads/{lead_id}/followups` - Get follow-up timeline

## Recent Changes
- January 31, 2026: Initial MVP implementation complete
  - Created all backend modules
  - Built HTML templates with responsive design
  - Implemented missed call calculator
  - Added AI receptionist with keyword-based retrieval
  - GHL integration stub ready for credentials

## User Preferences
- No preferences recorded yet
