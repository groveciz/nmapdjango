from django.shortcuts import render
from django.http import HttpResponse
import openpyxl
from hello.dnsitem import dnsitem
from hello.ipscript import nmapthis
import requests
import bs4
import re
from concurrent.futures import ThreadPoolExecutor, as_completed

# Create your views here.

# Known default page title patterns (case-insensitive matching)
DEFAULT_PAGE_PATTERNS = [
    # Apache defaults
    "apache2 ubuntu default page",
    "apache2 debian default page",
    "test page for the apache",
    "it works!",
    
    # Nginx defaults
    "welcome to nginx",
    
    # IIS defaults
    "iis windows server",
    "internet information services",
    "iis7",
    "iis8",
    "iis10",
    
    # Generic hosting/placeholder pages
    "web server's default page",
    "index of /",
    "directory listing",
    "welcome to",
    "congratulations",
    "under construction",
    "coming soon",
    "site under maintenance",
    "maintenance mode",
    "parked domain",
    "this domain",
    "domain for sale",
    "website coming soon",
    "new website",
    "placeholder",
    "default web site page",
    "default page",
    
    # Hosting provider defaults
    "plesk",
    "cpanel",
    "webmin",
    "directadmin",
    
    # Generic empty/test pages
    "test page",
    "example domain",
]


def statusChecker(url):
    """Check HTTP status of a URL."""
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 6.1; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/47.0.2526.111 Safari/537.36'}
    try:
        resp = requests.get(url, headers=headers, allow_redirects=False, timeout=15, verify=True)
        print(url + "," + str(resp.status_code))
        return str(resp.status_code)
    except Exception as e:
        print(url + ',' + '"exception', str(e) + '"')
        return str(e)


def defaultChecker(url):
    """Check if a URL shows a default/placeholder page using pattern matching."""
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 6.1; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/47.0.2526.111 Safari/537.36'}
    try:
        resp = requests.get(url, headers=headers, timeout=5, verify=False)
        soup = bs4.BeautifulSoup(resp.text, 'html.parser')
        title = soup.title
        
        # No title or empty title = likely default page
        if title is None:
            return "True"
        
        title_text = title.string if title.string else ""
        title_text = title_text.strip().lower()
        
        if not title_text:
            return "True"
        
        # Check against known default page patterns
        for pattern in DEFAULT_PAGE_PATTERNS:
            if pattern in title_text:
                return "True"
        
        return "False"
    except Exception:
        return None



def check_http_url(row, domain, port_value):
    """
    Check HTTP/HTTPS status for a given row.
    Returns: (row, protocol, url, status, default_check)
    """
    results = []
    
    # Check HTTP (port 80)
    if port_value and "80 - http" in port_value:
        url = "http://" + str(domain)
        if "*" not in url:
            status = statusChecker(url)
            default_check = defaultChecker(url) if status == "200" else "False"
            results.append((row, "http", url, status, default_check))
    
    # Check HTTPS (port 443)
    if port_value and "443 - http" in port_value:
        url = "https://" + str(domain)
        if "*" not in url:
            status = statusChecker(url)
            default_check = defaultChecker(url) if status == "200" else "False"
            results.append((row, "https", url, status, default_check))
    
    return results


def normalize_error_message(value, is_https=False):
    """Normalize error messages for cleaner output."""
    if not value:
        return value
    
    if 'ConnectionResetError' in value or 'RemoteDisconnected' in value or 'Failed to establish' in value or 'internal error' in value:
        return 'Connection Reset'
    if 'key too weak' in value or 'self signed' in value:
        return 'invalid certificate'
    if 'expired' in value:
        return 'expired certificate'
    if 'timeout' in value:
        return 'timeout'
    if 'match' in value:
        try:
            l = value.split("match")
            extracted = re.findall("(?<=')[^']+(?=')", l[1])
            if extracted:
                return "different certificate: " + extracted[0]
        except:
            pass
    if 'local' in value:
        return "manuel bakılması lazım"
    
    return value


def index(request):
    if "GET" == request.method:
        return render(request, 'hello/index.html', {})
    else:
        objarray = []
        columnarr = []
        columnarrnew = []
        tobedeleted = []
        
        dnslistesi = request.FILES["excel_file"]
        wb = openpyxl.load_workbook(dnslistesi)
        ws = wb.active
        sheets = wb.sheetnames
        worksheet = wb[sheets[0]]
        
        # Collect unique IPs from column B
        for cell in worksheet['B']:
            columnarr.append(cell.value)
        for i in columnarr:
            if i not in columnarrnew:
                columnarrnew.append(i)
        
        objarray = [dnsitem(str(i)) for i in columnarrnew]
        length = len(objarray)
        
        # ============================================
        # PHASE 1: PARALLEL NMAP SCANNING
        # ============================================
        print(f"Starting parallel Nmap scan for {length} unique IPs...")
        
        NMAP_WORKERS = 10  # Adjust based on your system
        
        with ThreadPoolExecutor(max_workers=NMAP_WORKERS) as executor:
            future_to_obj = {executor.submit(nmapthis, obj.ip): obj for obj in objarray}
            
            for future in as_completed(future_to_obj):
                obj = future_to_obj[future]
                try:
                    obj.port = future.result()
                    print(f"Scanned {obj.ip}: {obj.port}")
                except Exception as e:
                    print(f"Error scanning {obj.ip}: {e}")
                    obj.port = "scan_error"
        
        print("Nmap scanning complete.")
        
        # Write port results to Excel (column C)
        for cell in ws['B']:
            for i in range(length):
                if cell.value == objarray[i].ip:
                    ws.cell(row=cell.row, column=3).value = objarray[i].port
        
        # ============================================
        # PHASE 2: PARALLEL HTTP/HTTPS CHECKING
        # ============================================
        print("Starting parallel HTTP/HTTPS checks...")
        
        HTTP_WORKERS = 20  # Adjust based on your needs
        
        # Collect all URLs to check
        urls_to_check = []
        for cell in ws['C']:
            if cell.value:
                domain = ws.cell(row=cell.row, column=1).value
                urls_to_check.append((cell.row, domain, cell.value))
        
        # Store results: {row: {'http_status': ..., 'https_status': ..., 'http_default': ..., 'https_default': ...}}
        http_results = {}
        
        with ThreadPoolExecutor(max_workers=HTTP_WORKERS) as executor:
            futures = [executor.submit(check_http_url, row, domain, port_value) 
                       for row, domain, port_value in urls_to_check]
            
            for future in as_completed(futures):
                try:
                    results = future.result()
                    for row, protocol, url, status, default_check in results:
                        if row not in http_results:
                            http_results[row] = {}
                        
                        if protocol == "http":
                            http_results[row]['http_status'] = status
                            http_results[row]['http_default'] = default_check
                        elif protocol == "https":
                            http_results[row]['https_status'] = status
                            http_results[row]['https_default'] = default_check
                except Exception as e:
                    print(f"Error in HTTP check: {e}")
        
        print("HTTP/HTTPS checks complete.")
        
        # Write HTTP results to Excel
        for row, data in http_results.items():
            http_status = data.get('http_status')
            https_status = data.get('https_status')
            http_default = data.get('http_default')
            https_default = data.get('https_default')
            
            # Determine protocol tag
            if http_status and https_status:
                protocol_tag = None  # Both exist
            elif http_status:
                protocol_tag = "http-only"
            elif https_status:
                protocol_tag = "https-only"
            else:
                protocol_tag = None
            
            # Handle default page detection
            if http_status == "200" and http_default == "True":
                http_status = "default-page"
            if https_status == "200" and https_default == "True":
                https_status = "default-page"
            
            # Write to cells
            if http_status:
                ws.cell(row=row, column=4).value = http_status
            if protocol_tag:
                ws.cell(row=row, column=5).value = protocol_tag if protocol_tag == "http-only" else https_status
            if https_status:
                ws.cell(row=row, column=5).value = https_status
            if http_default:
                ws.cell(row=row, column=6).value = http_default
            if https_default:
                ws.cell(row=row, column=7).value = https_default
        
        # ============================================
        # PHASE 3: CLEANUP - Delete rows without results
        # ============================================
        for cell in ws['D']:
            if cell.value is None and ws.cell(row=cell.row, column=5).value is None:
                tobedeleted.append(cell.row)
        
        tobedeleted.sort(reverse=True)
        for i in tobedeleted:
            ws.delete_rows(i, 1)
        print(f"Deleted {len(tobedeleted)} empty rows.")
        
        # ============================================
        # PHASE 4: NORMALIZE ERROR MESSAGES
        # ============================================
        for cell in ws['E']:
            if cell.value:
                cell.value = normalize_error_message(cell.value, is_https=True)
        
        for cell in ws['D']:
            if cell.value:
                cell.value = normalize_error_message(cell.value, is_https=False)
        
        # ============================================
        # PHASE 5: ADD HEADERS AND SAVE
        # ============================================
        ws.insert_rows(idx=1)
        ws.cell(row=1, column=1).value = "Full DNS Name"
        ws.cell(row=1, column=2).value = "IP"
        ws.cell(row=1, column=3).value = "Portlar"
        ws.cell(row=1, column=4).value = "http"
        ws.cell(row=1, column=5).value = "https"
        ws.cell(row=1, column=6).value = "http_default"
        ws.cell(row=1, column=7).value = "https_default"
        
        wb.save('deneme.xlsx')
        
        print(f"Processing complete. Unique IPs: {len(columnarrnew)}, Total rows: {len(columnarr)}")
        
        excel_data = list()
        return render(request, 'hello/index.html', {"excel_data": excel_data})
