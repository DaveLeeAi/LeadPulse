import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import trafilatura
import time
import re
import json
from typing import List, Dict, Tuple, Optional

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (compatible; LeadPulseBot/1.0; +https://leadpulse.example.com/bot)'
}

RATE_LIMIT_DELAY = 1.0
MAX_PAGES = 20
MAX_DEPTH = 2

KEYWORD_SCORES = {
    'about': 10, 'services': 10, 'pricing': 10, 'prices': 10, 'faq': 10,
    'contact': 10, 'hours': 8, 'specials': 8, 'coupons': 8, 'promotions': 8,
    'refund': 6, 'warranty': 6, 'team': 5, 'menu': 5, 'location': 5
}

def check_robots_txt(base_url: str) -> bool:
    try:
        robots_url = urljoin(base_url, '/robots.txt')
        resp = requests.get(robots_url, headers=HEADERS, timeout=10)
        if resp.status_code == 200:
            content = resp.text.lower()
            if 'disallow: /' in content and 'user-agent: *' in content:
                return False
        return True
    except:
        return True

def detect_platform(html: str) -> str:
    html_lower = html.lower()
    if 'cdn.shopify.com' in html_lower or 'shopify' in html_lower:
        return 'shopify'
    elif 'wp-content' in html_lower or 'wordpress' in html_lower:
        return 'wordpress'
    elif 'static.wixstatic.com' in html_lower or 'wix.com' in html_lower:
        return 'wix'
    elif 'squarespace' in html_lower or 'static1.squarespace.com' in html_lower:
        return 'squarespace'
    return 'unknown'

def get_sitemap_urls(base_url: str) -> List[str]:
    urls = []
    sitemap_locations = ['/sitemap.xml', '/sitemap_index.xml', '/sitemap-index.xml']
    
    for loc in sitemap_locations:
        try:
            sitemap_url = urljoin(base_url, loc)
            resp = requests.get(sitemap_url, headers=HEADERS, timeout=10)
            if resp.status_code == 200 and 'xml' in resp.headers.get('content-type', ''):
                soup = BeautifulSoup(resp.text, 'lxml')
                for loc_tag in soup.find_all('loc'):
                    urls.append(loc_tag.text.strip())
                if urls:
                    break
        except:
            continue
    
    return urls

def score_url(url: str) -> int:
    url_lower = url.lower()
    score = 0
    for keyword, points in KEYWORD_SCORES.items():
        if keyword in url_lower:
            score += points
    return score

def extract_links(html: str, base_url: str) -> List[str]:
    soup = BeautifulSoup(html, 'lxml')
    links = []
    parsed_base = urlparse(base_url)
    
    for a_tag in soup.find_all('a', href=True):
        href = a_tag['href']
        full_url = urljoin(base_url, href)
        parsed = urlparse(full_url)
        
        if parsed.netloc == parsed_base.netloc:
            clean_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
            if clean_url not in links:
                links.append(clean_url)
    
    return links

def extract_json_ld(html: str) -> Dict:
    soup = BeautifulSoup(html, 'lxml')
    data = {}
    
    for script in soup.find_all('script', type='application/ld+json'):
        try:
            json_data = json.loads(script.string)
            if isinstance(json_data, list):
                for item in json_data:
                    if isinstance(item, dict):
                        if item.get('@type') in ['LocalBusiness', 'Organization', 'Store', 'Restaurant']:
                            data.update(item)
            elif isinstance(json_data, dict):
                if json_data.get('@type') in ['LocalBusiness', 'Organization', 'Store', 'Restaurant']:
                    data.update(json_data)
                elif '@graph' in json_data:
                    for item in json_data['@graph']:
                        if isinstance(item, dict) and item.get('@type') in ['LocalBusiness', 'Organization', 'Store', 'Restaurant']:
                            data.update(item)
        except:
            continue
    
    return data

def fetch_page(url: str) -> Tuple[Optional[str], Optional[str]]:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        if resp.status_code == 200:
            html = resp.text
            text = trafilatura.extract(html) or ''
            return html, text
    except Exception as e:
        pass
    return None, None

def scrape_business(source_url: str) -> Dict:
    result = {
        'source_url': source_url,
        'platform_detected': 'unknown',
        'pages': [],
        'json_ld': {},
        'can_scrape': True,
        'error': None
    }
    
    parsed = urlparse(source_url)
    base_url = f"{parsed.scheme}://{parsed.netloc}"
    
    if not check_robots_txt(base_url):
        result['can_scrape'] = False
        result['error'] = 'Robots.txt blocks scraping. Please use manual entry mode.'
        return result
    
    html, text = fetch_page(source_url)
    if not html:
        result['can_scrape'] = False
        result['error'] = 'Could not fetch the homepage. The site may be blocking requests or using heavy JavaScript.'
        return result
    
    result['platform_detected'] = detect_platform(html)
    result['json_ld'] = extract_json_ld(html)
    result['pages'].append({'url': source_url, 'text': text[:2000] if text else ''})
    
    time.sleep(RATE_LIMIT_DELAY)
    
    sitemap_urls = get_sitemap_urls(base_url)
    
    if sitemap_urls:
        scored_urls = [(url, score_url(url)) for url in sitemap_urls]
        scored_urls.sort(key=lambda x: x[1], reverse=True)
        urls_to_fetch = [url for url, score in scored_urls if score > 0][:MAX_PAGES - 1]
    else:
        links = extract_links(html, source_url)
        scored_links = [(url, score_url(url)) for url in links]
        scored_links.sort(key=lambda x: x[1], reverse=True)
        urls_to_fetch = [url for url, score in scored_links if score > 0][:MAX_PAGES - 1]
    
    fetched_urls = {source_url}
    for url in urls_to_fetch:
        if url in fetched_urls:
            continue
        if len(result['pages']) >= MAX_PAGES:
            break
        
        time.sleep(RATE_LIMIT_DELAY)
        html, text = fetch_page(url)
        
        if html:
            page_json_ld = extract_json_ld(html)
            if page_json_ld:
                result['json_ld'].update(page_json_ld)
            
            result['pages'].append({'url': url, 'text': text[:2000] if text else ''})
            fetched_urls.add(url)
            
            if len(result['pages']) < MAX_PAGES:
                sub_links = extract_links(html, url)
                for sub_link in sub_links:
                    if sub_link not in fetched_urls and score_url(sub_link) > 0:
                        if sub_link not in urls_to_fetch:
                            urls_to_fetch.append(sub_link)
    
    return result
