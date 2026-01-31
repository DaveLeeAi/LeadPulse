import re
import json
import os
from typing import Dict, List, Optional

def extract_phone(text: str) -> Optional[str]:
    patterns = [
        r'\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b',
        r'\(\d{3}\)\s*\d{3}[-.\s]?\d{4}',
        r'\+1[-.\s]?\d{3}[-.\s]?\d{3}[-.\s]?\d{4}',
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group()
    return None

def extract_email(text: str) -> Optional[str]:
    pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    match = re.search(pattern, text)
    if match:
        return match.group()
    return None

def extract_address(json_ld: Dict) -> Optional[str]:
    address = json_ld.get('address', {})
    if isinstance(address, dict):
        parts = []
        if address.get('streetAddress'):
            parts.append(address['streetAddress'])
        if address.get('addressLocality'):
            parts.append(address['addressLocality'])
        if address.get('addressRegion'):
            parts.append(address['addressRegion'])
        if address.get('postalCode'):
            parts.append(address['postalCode'])
        if parts:
            return ', '.join(parts)
    elif isinstance(address, str):
        return address
    return None

def extract_hours(json_ld: Dict, text: str) -> Optional[str]:
    hours = json_ld.get('openingHours', json_ld.get('openingHoursSpecification'))
    if hours:
        if isinstance(hours, list):
            return '; '.join([str(h) for h in hours[:5]])
        return str(hours)
    
    hours_patterns = [
        r'(?:hours|open|schedule)[:\s]*([^\n]{10,100})',
        r'(mon(?:day)?.*?(?:am|pm).*?(?:am|pm))',
    ]
    for pattern in hours_patterns:
        match = re.search(pattern, text.lower())
        if match:
            return match.group(1).strip()[:200]
    return None

def extract_services(text: str) -> List[str]:
    services = []
    service_keywords = ['service', 'offer', 'provide', 'specialize', 'expert']
    
    lines = text.split('\n')
    for line in lines:
        line_lower = line.lower()
        if any(kw in line_lower for kw in service_keywords):
            clean = line.strip()[:100]
            if clean and len(clean) > 5:
                services.append(clean)
    
    return services[:10]

def extract_prices(text: str) -> List[Dict]:
    prices = []
    price_pattern = r'\$[\d,]+(?:\.\d{2})?'
    
    lines = text.split('\n')
    for line in lines:
        match = re.search(price_pattern, line)
        if match:
            prices.append({
                'item': line.strip()[:80],
                'price': match.group()
            })
    
    return prices[:10]

def extract_promotions(text: str) -> List[str]:
    promos = []
    promo_keywords = ['discount', 'off', 'sale', 'special', 'promo', 'coupon', 'deal', 'save', 'free']
    
    lines = text.split('\n')
    for line in lines:
        line_lower = line.lower()
        if any(kw in line_lower for kw in promo_keywords):
            clean = line.strip()[:150]
            if clean and len(clean) > 5:
                promos.append(clean)
    
    return promos[:5]

def extract_faqs(text: str) -> List[Dict]:
    faqs = []
    lines = text.split('\n')
    
    for i, line in enumerate(lines):
        if '?' in line and len(line) > 10:
            question = line.strip()
            answer = lines[i + 1].strip() if i + 1 < len(lines) else ''
            if len(answer) > 10:
                faqs.append({'q': question[:200], 'a': answer[:500]})
    
    return faqs[:10]

def build_kb_text(data: Dict) -> str:
    facts = []
    
    if data.get('business_name'):
        facts.append(f"Business name: {data['business_name']}")
    
    if data.get('phone'):
        facts.append(f"Phone: {data['phone']}")
    
    if data.get('email'):
        facts.append(f"Email: {data['email']}")
    
    if data.get('address'):
        facts.append(f"Address: {data['address']}")
    
    if data.get('hours_text'):
        facts.append(f"Hours: {data['hours_text']}")
    
    services = data.get('services_json')
    if services:
        if isinstance(services, str):
            try:
                services = json.loads(services)
            except:
                services = [services]
        for s in services[:5]:
            facts.append(f"Service: {s}")
    
    prices = data.get('prices_json')
    if prices:
        if isinstance(prices, str):
            try:
                prices = json.loads(prices)
            except:
                prices = []
        for p in prices[:5]:
            if isinstance(p, dict):
                facts.append(f"Pricing: {p.get('item', '')} - {p.get('price', '')}")
    
    promos = data.get('promotions_json')
    if promos:
        if isinstance(promos, str):
            try:
                promos = json.loads(promos)
            except:
                promos = [promos]
        for p in promos[:3]:
            facts.append(f"Promotion: {p}")
    
    return '\n'.join(facts[:25])

def extract_with_llm(pages: List[Dict], json_ld: Dict) -> Optional[Dict]:
    api_key = os.environ.get('OPENAI_API_KEY')
    if not api_key:
        return None
    
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        
        combined_text = '\n\n'.join([f"URL: {p['url']}\n{p['text'][:1500]}" for p in pages[:5]])
        json_ld_str = json.dumps(json_ld, indent=2)[:1000] if json_ld else ''
        
        prompt = f"""Extract business information from the following scraped content.
Return ONLY a valid JSON object with these fields (use null for missing data):
{{
    "business_name": "string or null",
    "industry": "string or null",
    "services": ["list of services"],
    "prices": [{{"item": "name", "price": "$X"}}],
    "hours_text": "string or null",
    "promotions": ["list of current promotions"],
    "faq": [{{"q": "question", "a": "answer"}}],
    "phone": "string or null",
    "email": "string or null",
    "address": "string or null"
}}

JSON-LD Data:
{json_ld_str}

Scraped Content:
{combined_text[:6000]}"""

        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=1500
        )
        
        result_text = response.choices[0].message.content.strip()
        if result_text.startswith('```'):
            result_text = result_text.split('```')[1]
            if result_text.startswith('json'):
                result_text = result_text[4:]
        
        return json.loads(result_text)
    except Exception as e:
        print(f"LLM extraction error: {e}")
        return None

def extract_business_data(scrape_result: Dict) -> Dict:
    pages = scrape_result.get('pages', [])
    json_ld = scrape_result.get('json_ld', {})
    
    all_text = '\n'.join([p.get('text', '') for p in pages])
    
    llm_data = extract_with_llm(pages, json_ld)
    
    if llm_data:
        data = {
            'business_name': llm_data.get('business_name') or json_ld.get('name'),
            'industry': llm_data.get('industry'),
            'services_json': llm_data.get('services', []),
            'prices_json': llm_data.get('prices', []),
            'hours_text': llm_data.get('hours_text'),
            'promotions_json': llm_data.get('promotions', []),
            'faq_json': llm_data.get('faq', []),
            'phone': llm_data.get('phone') or json_ld.get('telephone'),
            'email': llm_data.get('email') or json_ld.get('email'),
            'address': llm_data.get('address') or extract_address(json_ld),
        }
    else:
        data = {
            'business_name': json_ld.get('name'),
            'industry': None,
            'services_json': extract_services(all_text),
            'prices_json': extract_prices(all_text),
            'hours_text': extract_hours(json_ld, all_text),
            'promotions_json': extract_promotions(all_text),
            'faq_json': extract_faqs(all_text),
            'phone': json_ld.get('telephone') or extract_phone(all_text),
            'email': json_ld.get('email') or extract_email(all_text),
            'address': extract_address(json_ld),
        }
    
    for page in pages:
        url_lower = page['url'].lower()
        if 'about' in url_lower:
            data['about_url'] = page['url']
        elif 'service' in url_lower:
            data['services_url'] = page['url']
        elif 'price' in url_lower or 'pricing' in url_lower:
            data['pricing_url'] = page['url']
        elif 'faq' in url_lower:
            data['faq_url'] = page['url']
        elif 'contact' in url_lower:
            data['contact_url'] = page['url']
    
    data['raw_pages_json'] = [{'url': p['url'], 'text_snippet': p['text'][:500]} for p in pages]
    data['kb_text'] = build_kb_text(data)
    data['platform_detected'] = scrape_result.get('platform_detected', 'unknown')
    
    return data
