# LeadPulse MVP

A lightweight web scraping and lead capture application for solopreneurs. Turn any business website into a lead generation machine.

## Features

- **Website Scraping**: Automatically extract business information from any website
- **Platform Detection**: Identifies Shopify, WordPress, Wix, Squarespace sites
- **Knowledge Base**: Creates a structured knowledge base from scraped content
- **AI Receptionist**: RAG-style chatbot grounded in scraped data (LLM optional)
- **Lead Capture**: SMS, Email, and Chat lead endpoints
- **GHL Integration**: Ready to push leads to GoHighLevel CRM
- **Missed Call Calculator**: Shows potential lost revenue from missed calls
- **48-Hour Follow-Up Simulator**: Demonstrates human-like follow-up sequences

## Quick Start

### 1. Run the Application

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 5000 --reload
```

### 2. Open in Browser

Navigate to `http://localhost:5000`

### 3. Test the App

1. Enter a business website URL
2. Click "Analyze Website"
3. View/edit extracted information
4. Generate a demo site
5. Create test leads
6. Test the AI receptionist

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | No | Enables LLM extraction and AI receptionist |
| `GHL_API_KEY` | No | GoHighLevel API key for CRM integration |
| `GHL_LOCATION_ID` | No | GoHighLevel location/sub-account ID |

## API Endpoints

### Analyze Website
```bash
curl -X POST "http://localhost:5000/api/analyze" \
  -F "url=https://example.com" \
  -F "create_kb=true"
```

### Create SMS Lead
```bash
curl -X POST "http://localhost:5000/api/leads/sms" \
  -F "business_id=YOUR_BUSINESS_ID" \
  -F "phone=555-123-4567" \
  -F "message=I need a quote" \
  -F "name=John Doe"
```

### Create Chat Lead
```bash
curl -X POST "http://localhost:5000/api/leads/chat" \
  -F "business_id=YOUR_BUSINESS_ID" \
  -F "name=Jane Smith" \
  -F "email=jane@example.com" \
  -F "message=What are your hours?"
```

### Create Email Lead
```bash
curl -X POST "http://localhost:5000/api/leads/email" \
  -F "business_id=YOUR_BUSINESS_ID" \
  -F "email=customer@example.com" \
  -F "subject=Service Inquiry" \
  -F "body=I'm interested in your services"
```

### Push to GHL
```bash
curl -X POST "http://localhost:5000/api/ghl/push/LEAD_ID"
```

### AI Receptionist Chat
```bash
curl -X POST "http://localhost:5000/api/receptionist/chat" \
  -F "business_id=YOUR_BUSINESS_ID" \
  -F "user_message=What are your prices?"
```

### Simulate Follow-Up
```bash
curl -X POST "http://localhost:5000/api/leads/LEAD_ID/simulate-followup"
```

### Get Follow-Up Timeline
```bash
curl "http://localhost:5000/api/leads/LEAD_ID/followups"
```

## Project Structure

```
/app
  main.py         # FastAPI application and routes
  db.py           # SQLite database models and operations
  scraper.py      # Web scraping module
  extract.py      # Business data extraction
  receptionist.py # AI receptionist chat logic
  ghl.py          # GoHighLevel integration
/templates
  home.html       # Homepage with URL input
  console.html    # Business management console
  demo.html       # Public demo site for business
  docs.html       # API documentation
/static
  style.css       # Main stylesheet
  demo.css        # Demo page styles
/data
  leadpulse.db    # SQLite database (auto-created)
```

## UI Pages

- `/` - Home: Enter business URL to analyze
- `/business/{id}` - Console: Manage business info, leads, test features
- `/demo/{slug}` - Demo site: Public page with calculator and chat
- `/docs-api` - API documentation with curl examples

## How It Works

### Scraping
1. Fetches homepage, respects robots.txt
2. Detects platform (Shopify, WordPress, etc.)
3. Tries sitemap.xml for page discovery
4. Falls back to crawling internal links
5. Scores pages by keywords (about, services, pricing, etc.)
6. Extracts text with trafilatura
7. Parses JSON-LD for structured data

### Extraction
- With OPENAI_API_KEY: Uses GPT for intelligent extraction
- Without: Uses regex patterns and heuristics

### AI Receptionist
- Retrieves relevant snippets via keyword matching
- With OPENAI_API_KEY: Generates contextual responses
- Without: Returns templated answers from snippets
- Never invents information not in the knowledge base

### Lead Capture
- Creates lead records with channel tracking
- Builds GHL-ready payloads with auto-tagged services
- Mock push unless GHL credentials configured

## Constraints

- HTTP scraping only (no headless browsers)
- Max 1 request/second, 20 pages, depth 2
- If blocked, shows manual entry mode
- No external paid APIs required to run
