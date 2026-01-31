import sqlite3
import uuid
import json
from datetime import datetime
from pathlib import Path

DB_PATH = Path("data/leadpulse.db")

def get_db():
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS businesses (
            id TEXT PRIMARY KEY,
            source_url TEXT NOT NULL,
            platform_detected TEXT,
            created_at TEXT NOT NULL,
            business_name TEXT,
            industry TEXT,
            services_json TEXT,
            prices_json TEXT,
            hours_text TEXT,
            promotions_json TEXT,
            faq_json TEXT,
            phone TEXT,
            email TEXT,
            address TEXT,
            about_url TEXT,
            services_url TEXT,
            pricing_url TEXT,
            faq_url TEXT,
            contact_url TEXT,
            kb_text TEXT,
            raw_pages_json TEXT,
            demo_slug TEXT UNIQUE,
            persona_name TEXT DEFAULT 'AI Assistant',
            currency TEXT DEFAULT 'USD'
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS leads (
            id TEXT PRIMARY KEY,
            business_id TEXT NOT NULL,
            channel TEXT NOT NULL,
            name TEXT,
            phone TEXT,
            email TEXT,
            message TEXT,
            page_url TEXT,
            created_at TEXT NOT NULL,
            status TEXT DEFAULT 'new',
            last_reply_at TEXT,
            tags_json TEXT,
            ghl_payload_json TEXT,
            notes TEXT,
            FOREIGN KEY (business_id) REFERENCES businesses(id)
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS followups (
            id TEXT PRIMARY KEY,
            lead_id TEXT NOT NULL,
            step INTEGER NOT NULL,
            scheduled_at TEXT NOT NULL,
            sent_at TEXT,
            message_text TEXT NOT NULL,
            mode TEXT DEFAULT 'simulated',
            FOREIGN KEY (lead_id) REFERENCES leads(id)
        )
    """)
    
    conn.commit()
    conn.close()

def create_business(source_url: str, platform: str = None) -> str:
    conn = get_db()
    cursor = conn.cursor()
    business_id = str(uuid.uuid4())
    demo_slug = str(uuid.uuid4())[:8]
    created_at = datetime.utcnow().isoformat()
    
    cursor.execute("""
        INSERT INTO businesses (id, source_url, platform_detected, created_at, demo_slug)
        VALUES (?, ?, ?, ?, ?)
    """, (business_id, source_url, platform, created_at, demo_slug))
    
    conn.commit()
    conn.close()
    return business_id

def get_business(business_id: str) -> dict:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM businesses WHERE id = ?", (business_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

def get_business_by_slug(slug: str) -> dict:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM businesses WHERE demo_slug = ?", (slug,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

def update_business(business_id: str, data: dict):
    conn = get_db()
    cursor = conn.cursor()
    
    fields = []
    values = []
    for key, value in data.items():
        if key != 'id':
            fields.append(f"{key} = ?")
            if isinstance(value, (dict, list)):
                values.append(json.dumps(value))
            else:
                values.append(value)
    
    values.append(business_id)
    query = f"UPDATE businesses SET {', '.join(fields)} WHERE id = ?"
    cursor.execute(query, values)
    conn.commit()
    conn.close()

def create_lead(business_id: str, channel: str, name: str = None, phone: str = None, 
                email: str = None, message: str = None, page_url: str = None,
                ghl_payload: dict = None) -> str:
    conn = get_db()
    cursor = conn.cursor()
    lead_id = str(uuid.uuid4())
    created_at = datetime.utcnow().isoformat()
    
    cursor.execute("""
        INSERT INTO leads (id, business_id, channel, name, phone, email, message, 
                          page_url, created_at, ghl_payload_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (lead_id, business_id, channel, name, phone, email, message, 
          page_url, created_at, json.dumps(ghl_payload) if ghl_payload else None))
    
    conn.commit()
    conn.close()
    return lead_id

def get_leads(business_id: str) -> list:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM leads WHERE business_id = ? ORDER BY created_at DESC", (business_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_lead(lead_id: str) -> dict:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM leads WHERE id = ?", (lead_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

def update_lead(lead_id: str, data: dict):
    conn = get_db()
    cursor = conn.cursor()
    
    fields = []
    values = []
    for key, value in data.items():
        if key != 'id':
            fields.append(f"{key} = ?")
            if isinstance(value, (dict, list)):
                values.append(json.dumps(value))
            else:
                values.append(value)
    
    values.append(lead_id)
    query = f"UPDATE leads SET {', '.join(fields)} WHERE id = ?"
    cursor.execute(query, values)
    conn.commit()
    conn.close()

def create_followup(lead_id: str, step: int, scheduled_at: str, message_text: str) -> str:
    conn = get_db()
    cursor = conn.cursor()
    followup_id = str(uuid.uuid4())
    
    cursor.execute("""
        INSERT INTO followups (id, lead_id, step, scheduled_at, message_text)
        VALUES (?, ?, ?, ?, ?)
    """, (followup_id, lead_id, step, scheduled_at, message_text))
    
    conn.commit()
    conn.close()
    return followup_id

def get_followups(lead_id: str) -> list:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM followups WHERE lead_id = ? ORDER BY step", (lead_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_all_businesses() -> list:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM businesses ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]
