import os
import json
import re
from typing import List, Dict, Optional

def simple_keyword_search(query: str, kb_text: str, raw_pages: List[Dict]) -> List[Dict]:
    query_words = set(query.lower().split())
    results = []
    
    if kb_text:
        for line in kb_text.split('\n'):
            line_lower = line.lower()
            score = sum(1 for word in query_words if word in line_lower)
            if score > 0:
                results.append({'source': 'kb', 'text': line, 'score': score})
    
    for page in raw_pages:
        text = page.get('text_snippet', '')
        url = page.get('url', '')
        text_lower = text.lower()
        
        sentences = re.split(r'[.!?]', text)
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 10:
                continue
            sentence_lower = sentence.lower()
            score = sum(1 for word in query_words if word in sentence_lower)
            if score > 0:
                results.append({'source': url, 'text': sentence[:300], 'score': score})
    
    results.sort(key=lambda x: x['score'], reverse=True)
    return results[:5]

def generate_response_heuristic(query: str, snippets: List[Dict], business_name: str = None) -> str:
    if not snippets:
        business_ref = f" {business_name}" if business_name else " the business"
        return f"I don't have that information available. I'd suggest calling{business_ref} directly to get accurate details."
    
    response_parts = []
    sources_used = set()
    
    for snippet in snippets[:3]:
        response_parts.append(snippet['text'])
        if snippet['source'] != 'kb':
            sources_used.add(snippet['source'])
    
    response = "Based on the available information:\n\n" + "\n".join(f"• {part}" for part in response_parts)
    
    if sources_used:
        response += f"\n\n(Source: {list(sources_used)[0]})"
    
    return response

def generate_response_llm(query: str, snippets: List[Dict], business_name: str = None) -> str:
    api_key = os.environ.get('OPENAI_API_KEY')
    if not api_key:
        return generate_response_heuristic(query, snippets, business_name)
    
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        
        context = "\n".join([f"[{s['source']}]: {s['text']}" for s in snippets])
        
        system_prompt = f"""You are an AI receptionist for {business_name or 'a business'}. 
Answer the customer's question ONLY using the provided information snippets.
- If the information is not in the snippets, say you don't know and suggest calling the business.
- Never invent prices, hours, or other specific details.
- Be friendly and helpful.
- Cite which source you used briefly."""

        user_prompt = f"""Available information:
{context}

Customer question: {query}

Provide a helpful response based ONLY on the above information."""

        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.3,
            max_tokens=300
        )
        
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"LLM chat error: {e}")
        return generate_response_heuristic(query, snippets, business_name)

def chat(query: str, kb_text: str, raw_pages_json: str, business_name: str = None) -> Dict:
    raw_pages = []
    if raw_pages_json:
        try:
            raw_pages = json.loads(raw_pages_json) if isinstance(raw_pages_json, str) else raw_pages_json
        except:
            pass
    
    snippets = simple_keyword_search(query, kb_text or '', raw_pages)
    
    api_key = os.environ.get('OPENAI_API_KEY')
    if api_key:
        response = generate_response_llm(query, snippets, business_name)
    else:
        response = generate_response_heuristic(query, snippets, business_name)
    
    return {
        'response': response,
        'snippets_used': len(snippets),
        'mode': 'llm' if api_key else 'heuristic'
    }
