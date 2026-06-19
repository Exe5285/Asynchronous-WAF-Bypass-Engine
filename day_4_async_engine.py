import asyncio
import time
import sys
import csv
from bs4 import BeautifulSoup
from urllib.parse import urlparse
from curl_cffi.requests import AsyncSession

TARGET_FILE = 'targets.txt'
OUTPUT_FILE = 'high_intent_jobs.csv'

async def fetch_and_extract_jobs(session, url, results_list, search_intent):
    """Fetches job board pages with flexible, aggressive HTML parsing."""
    try:
        response = await session.get(url, impersonate="chrome120", timeout=15)
        
        if response.status_code == 200:
            html = response.text
            soup = BeautifulSoup(html, 'html.parser')
            
            # Grab all list items
            listings = soup.find_all('li')
            
            records_found = 0
            for item in listings:
                # AGGRESSIVE PARSING: Ignore specific HTML tags. 
                # Just find anything where the class contains 'title' or 'company'
                title_tag = item.find(class_=lambda x: x and 'title' in str(x).lower())
                company_tag = item.find(class_=lambda x: x and 'company' in str(x).lower())
                
                # Hunt specifically for the actual job link
                link_tag = item.find('a', href=lambda x: x and '/remote-jobs/' in str(x))
                
                if title_tag and company_tag and link_tag:
                    title = title_tag.text.strip()
                    company = company_tag.text.strip()
                    raw_link = link_tag['href']
                    
                    base_url = urlparse(url)
                    link = f"{base_url.scheme}://{base_url.netloc}{raw_link}"
                        
                    # Filter for our specific high-value targets
                    keywords = ['python', 'data', 'scrape', 'scraping', 'automation', 'backend', 'engineer', 'developer']
                    if any(keyword in title.lower() for keyword in keywords):
                        # Prevent duplicates
                        if not any(r['Job Title'] == title and r['Company'] == company for r in results_list):
                            results_list.append({
                                'Intent Category': search_intent,
                                'Company': company,
                                'Job Title': title,
                                'Application Link': link
                            })
                            records_found += 1
            
            print(f"[+] INTENT [{search_intent}]: Extracted {records_found} active leads from {url}")
        else:
            print(f"[-] {response.status_code} ERROR on {url}")
    except Exception as e:
        print(f"[!] Target skip on {url} - {e}")

async def main():
    print("Launching Ghost Engine: Aggressive Heuristic Extraction...\n")
    start_time = time.time()
    master_leads = []

    try:
        with open(TARGET_FILE, 'r') as f:
            lines = [line.strip() for line in f if line.strip() and ',' in line]
    except FileNotFoundError:
        print(f"Error: Missing {TARGET_FILE}.")
        return

    async with AsyncSession() as session:
        tasks = []
        for line in lines:
            url, intent = [part.strip() for part in line.split(',', 1)]
            task = asyncio.ensure_future(fetch_and_extract_jobs(session, url, master_leads, intent))
            tasks.append(task)
        
        await asyncio.gather(*tasks)

    if master_leads:
        keys = master_leads[0].keys()
        with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            writer.writerows(master_leads)
        print(f"\n[+] PIPELINE COMPLETE: Exported {len(master_leads)} premium leads to {OUTPUT_FILE}")
    else:
        print("\n[-] PIPELINE COMPLETE: No leads extracted. CSV not generated.")

    print(f"Execution finished in {time.time() - start_time:.2f} seconds.")

if __name__ == '__main__':
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())