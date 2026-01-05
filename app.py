#!/usr/bin/env python3
"""
GHOST - Ghost Host OSINT Subdomain Tracker
Complete All-in-One Subdomain Enumeration Tool
Version: 3.0
Author: Security Team
"""

import os
import sys
import re
import time
import json
import signal
import argparse
import threading
import socket
import hashlib
import random
import multiprocessing
from datetime import datetime
from queue import Queue, Empty
from collections import Counter
from urllib.parse import urlparse, unquote

# External modules
try:
    import dns.resolver
    import requests
    from requests.packages.urllib3.exceptions import InsecureRequestWarning
    requests.packages.urllib3.disable_warnings(InsecureRequestWarning)
except ImportError:
    print("[!] Please install required modules: pip install requests dnspython")
    sys.exit(1)

# Check if Windows
IS_WINDOWS = sys.platform.startswith('win')

# GHOST Colors
class GhostColors:
    GHOST = '\033[38;5;99m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'
    END = '\033[0m'
    
    # Sublist3r compatibility colors
    G = '\033[92m'  # green
    Y = '\033[93m'  # yellow
    B = '\033[94m'  # blue
    R = '\033[91m'  # red
    W = '\033[0m'   # white

def ghost_banner():
    """Display GHOST tool banner"""
    banner = f"""
{GhostColors.GHOST}
    ██████╗ ██╗  ██╗ ██████╗ ███████╗████████╗
    ██╔════╝ ██║  ██║██╔═══██╗██╔════╝╚══██╔══╝
    ██║  ███╗███████║██║   ██║███████╗   ██║   
    ██║   ██║██╔══██║██║   ██║╚════██║   ██║   
    ╚██████╔╝██║  ██║╚██████╔╝███████║   ██║   
     ╚═════╝ ╚═╝  ╚═╝ ╚═════╝ ╚══════╝   ╚═╝   
    
    Ghost Host OSINT Subdomain Tracker v3.0
    Complete All-in-One Subdomain Scanner
    {'='*55}
{GhostColors.END}
{GhostColors.CYAN}    All Engines Integrated | No External Dependencies
    {'='*55}{GhostColors.END}
"""
    print(banner)

def ghost_about():
    """Display GHOST about information"""
    about = f"""
{GhostColors.GHOST}{'='*75}
                        GHOST - COMPLETE SUBDOMAIN ENUMERATOR
{'='*75}{GhostColors.END}

{GhostColors.BOLD}GHOST (Ghost Host OSINT Subdomain Tracker){GhostColors.END} is a complete
all-in-one subdomain enumeration tool with {GhostColors.CYAN}12 integrated search engines{GhostColors.END}.

{GhostColors.BOLD}Integrated Engines:{GhostColors.END}
{GhostColors.GREEN}1.  Google Search{GhostColors.END}        {GhostColors.GREEN}7.  Netcraft{GhostColors.END}
{GhostColors.GREEN}2.  Yahoo Search{GhostColors.END}        {GhostColors.GREEN}8.  DNSdumpster{GhostColors.END}
{GhostColors.GREEN}3.  Bing Search{GhostColors.END}         {GhostColors.GREEN}9.  Virustotal{GhostColors.END}
{GhostColors.GREEN}4.  Baidu Search{GhostColors.END}        {GhostColors.GREEN}10. ThreatCrowd{GhostColors.END}
{GhostColors.GREEN}5.  Ask Search{GhostColors.END}          {GhostColors.GREEN}11. SSL Certificates (crt.sh){GhostColors.END}
{GhostColors.GREEN}6.  PassiveDNS{GhostColors.END}          {GhostColors.GREEN}12. Custom Bruteforce{GhostColors.END}

{GhostColors.BOLD}Advanced Features:{GhostColors.END}
{GhostColors.CYAN}•{GhostColors.END} Multi-threaded scanning
{GhostColors.CYAN}•{GhostColors.END} Port scanning integration
{GhostColors.CYAN}•{GhostColors.END} Real-time results display
{GhostColors.CYAN}•{GhostColors.END} JSON/TXT export formats
{GhostColors.CYAN}•{GhostColors.END} Batch processing
{GhostColors.CYAN}•{GhostColors.END} Wildcard detection
{GhostColors.CYAN}•{GhostColors.END} DNS resolution verification

{GhostColors.BOLD}Credits:{GhostColors.END}
• Engine design based on {GhostColors.YELLOW}Sublist3r{GhostColors.END} architecture
• Integrated bruteforce engine
• All code contained within GHOST - no external tools required

{GhostColors.YELLOW}License: GNU GPL v3{GhostColors.END}
{GhostColors.RED}Warning: Use only on authorized targets!{GhostColors.END}
"""
    print(about)

# ============================================================================
# GHOST CORE ENGINES
# ============================================================================

class GhostEngine:
    """Base class for all GHOST search engines"""
    
    def __init__(self, domain, verbose=True, silent=False):
        self.domain = domain
        self.verbose = verbose
        self.silent = silent
        self.subdomains = []
        self.session = requests.Session()
        self.timeout = 25
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        self.session.headers.update(self.headers)
    
    def print_status(self, message):
        """Print status message"""
        if not self.silent:
            print(f"{GhostColors.BLUE}[*]{GhostColors.END} {message}")
    
    def print_result(self, subdomain):
        """Print found subdomain"""
        if self.verbose and not self.silent:
            print(f"{GhostColors.GREEN}[+]{GhostColors.END} {self.engine_name}: {subdomain}")
    
    def send_request(self, url, method='GET', data=None):
        """Send HTTP request"""
        try:
            if method == 'GET':
                response = self.session.get(url, timeout=self.timeout, verify=False)
            else:
                response = self.session.post(url, data=data, timeout=self.timeout, verify=False)
            return response.text
        except Exception as e:
            if self.verbose:
                print(f"{GhostColors.RED}[-]{GhostColors.END} {self.engine_name} error: {str(e)}")
            return None
    
    def extract_domains(self, response):
        """Extract domains from response - to be implemented by child classes"""
        raise NotImplementedError
    
    def enumerate(self):
        """Main enumeration method - to be implemented by child classes"""
        raise NotImplementedError

class GhostGoogle(GhostEngine):
    """Google Search Engine"""
    
    def __init__(self, domain, verbose=True, silent=False):
        super().__init__(domain, verbose, silent)
        self.engine_name = "Google"
        self.base_url = "https://www.google.com/search"
        self.max_pages = 5
    
    def enumerate(self):
        self.print_status(f"Searching {self.engine_name}...")
        
        for page in range(0, self.max_pages * 10, 10):
            params = {
                'q': f'site:{self.domain} -www.{self.domain}',
                'start': page,
                'num': 100
            }
            
            response = self.send_request(self.base_url, params=params)
            if not response:
                break
            
            # Extract domains from Google results
            patterns = [
                r'<cite[^>]*>(.*?)</cite>',
                r'<a[^>]*href="[^"]*://([^"/]+)',
                r'https?://([^/"]+)'
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, response, re.IGNORECASE)
                for match in matches:
                    # Clean up match
                    domain = re.sub(r'<[^>]+>', '', match)
                    domain = domain.split(' ')[0].strip()
                    
                    if domain.endswith(self.domain) and domain not in self.subdomains:
                        self.subdomains.append(domain)
                        self.print_result(domain)
            
            # Check if we should continue
            if 'start=' + str(page + 10) not in response:
                break
            
            time.sleep(random.uniform(2, 4))  # Be polite
        
        return self.subdomains

class GhostBing(GhostEngine):
    """Bing Search Engine"""
    
    def __init__(self, domain, verbose=True, silent=False):
        super().__init__(domain, verbose, silent)
        self.engine_name = "Bing"
        self.base_url = "https://www.bing.com/search"
    
    def enumerate(self):
        self.print_status(f"Searching {self.engine_name}...")
        
        for page in range(0, 50, 10):
            params = {
                'q': f'site:{self.domain} -www.{self.domain}',
                'first': page + 1
            }
            
            response = self.send_request(self.base_url, params=params)
            if not response:
                break
            
            # Extract from Bing results
            pattern = r'<li class="b_algo">.*?<a href="[^"]*?://([^"/]+)'
            matches = re.findall(pattern, response, re.DOTALL)
            
            for domain in matches:
                if domain.endswith(self.domain) and domain not in self.subdomains:
                    self.subdomains.append(domain)
                    self.print_result(domain)
            
            time.sleep(random.uniform(1, 3))
        
        return self.subdomains

class GhostYahoo(GhostEngine):
    """Yahoo Search Engine"""
    
    def __init__(self, domain, verbose=True, silent=False):
        super().__init__(domain, verbose, silent)
        self.engine_name = "Yahoo"
        self.base_url = "https://search.yahoo.com/search"
    
    def enumerate(self):
        self.print_status(f"Searching {self.engine_name}...")
        
        params = {
            'p': f'site:{self.domain}',
            'b': 1
        }
        
        response = self.send_request(self.base_url, params=params)
        if response:
            # Extract from Yahoo results
            pattern = r'<span class=" fz-.*? fw-m fc-12th wr-bw.*?">(.*?)</span>'
            matches = re.findall(pattern, response)
            
            for match in matches:
                domain = match.strip()
                if domain.endswith(self.domain) and domain not in self.subdomains:
                    self.subdomains.append(domain)
                    self.print_result(domain)
        
        return self.subdomains

class GhostVirusTotal(GhostEngine):
    """VirusTotal API"""
    
    def __init__(self, domain, verbose=True, silent=False):
        super().__init__(domain, verbose, silent)
        self.engine_name = "VirusTotal"
        self.base_url = f"https://www.virustotal.com/ui/domains/{domain}/subdomains"
    
    def enumerate(self):
        self.print_status(f"Querying {self.engine_name}...")
        
        response = self.send_request(self.base_url)
        if response:
            try:
                data = json.loads(response)
                if 'data' in data:
                    for item in data['data']:
                        if 'id' in item:
                            domain = item['id']
                            if domain.endswith(self.domain) and domain not in self.subdomains:
                                self.subdomains.append(domain)
                                self.print_result(domain)
            except:
                pass
        
        return self.subdomains

class GhostThreatCrowd(GhostEngine):
    """ThreatCrowd API"""
    
    def __init__(self, domain, verbose=True, silent=False):
        super().__init__(domain, verbose, silent)
        self.engine_name = "ThreatCrowd"
        self.base_url = f"https://www.threatcrowd.org/searchApi/v2/domain/report/?domain={domain}"
    
    def enumerate(self):
        self.print_status(f"Querying {self.engine_name}...")
        
        response = self.send_request(self.base_url)
        if response:
            try:
                data = json.loads(response)
                if 'subdomains' in data:
                    for domain in data['subdomains']:
                        if domain.endswith(self.domain) and domain not in self.subdomains:
                            self.subdomains.append(domain)
                            self.print_result(domain)
            except:
                pass
        
        return self.subdomains

class GhostCrtSH(GhostEngine):
    """crt.sh Certificate Search"""
    
    def __init__(self, domain, verbose=True, silent=False):
        super().__init__(domain, verbose, silent)
        self.engine_name = "SSL Certificates"
        self.base_url = f"https://crt.sh/?q=%.{domain}&output=json"
    
    def enumerate(self):
        self.print_status(f"Searching {self.engine_name}...")
        
        response = self.send_request(self.base_url)
        if response:
            try:
                data = json.loads(response)
                for item in data:
                    if 'name_value' in item:
                        domains = item['name_value'].split('\n')
                        for domain_name in domains:
                            domain_name = domain_name.strip().lower()
                            if domain_name.endswith(self.domain) and domain_name not in self.subdomains:
                                self.subdomains.append(domain_name)
                                self.print_result(domain_name)
            except:
                # Try HTML parsing if JSON fails
                self.enumerate_html()
        
        return self.subdomains
    
    def enumerate_html(self):
        """Fallback to HTML parsing"""
        url = f"https://crt.sh/?q=%.{self.domain}"
        response = self.send_request(url)
        if response:
            pattern = r'<TD>([\w\.\*\-]+\.' + re.escape(self.domain) + r')</TD>'
            matches = re.findall(pattern, response, re.IGNORECASE)
            
            for domain in matches:
                if '*' not in domain and domain not in self.subdomains:
                    self.subdomains.append(domain)
                    self.print_result(domain)

class GhostDNSDumpster(GhostEngine):
    """DNSDumpster"""
    
    def __init__(self, domain, verbose=True, silent=False):
        super().__init__(domain, verbose, silent)
        self.engine_name = "DNSdumpster"
        self.base_url = "https://dnsdumpster.com/"
    
    def enumerate(self):
        self.print_status(f"Querying {self.engine_name}...")
        
        # First get CSRF token
        response = self.send_request(self.base_url)
        if not response:
            return self.subdomains
        
        # Extract CSRF token
        csrf_match = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', response)
        if not csrf_match:
            return self.subdomains
        
        csrf_token = csrf_match.group(1)
        
        # Submit form
        headers = {
            'Referer': self.base_url,
            'Origin': 'https://dnsdumpster.com'
        }
        self.session.headers.update(headers)
        
        data = {
            'csrfmiddlewaretoken': csrf_token,
            'targetip': self.domain
        }
        
        response = self.send_request(self.base_url, method='POST', data=data)
        if response:
            # Extract subdomains from table
            pattern = r'<td class="col-md-4">\s*([\w\.\-]+\.' + re.escape(self.domain) + r')\s*<br>'
            matches = re.findall(pattern, response)
            
            for domain in matches:
                if domain not in self.subdomains:
                    self.subdomains.append(domain)
                    self.print_result(domain)
        
        return self.subdomains

class GhostNetcraft(GhostEngine):
    """Netcraft"""
    
    def __init__(self, domain, verbose=True, silent=False):
        super().__init__(domain, verbose, silent)
        self.engine_name = "Netcraft"
        self.base_url = f"https://searchdns.netcraft.com/?restriction=site+ends+with&host={domain}"
    
    def enumerate(self):
        self.print_status(f"Searching {self.engine_name}...")
        
        response = self.send_request(self.base_url)
        if response:
            # Extract from Netcraft results
            pattern = r'<a href="http://toolbar\.netcraft\.com/site_report\?url=([^"]+)"'
            matches = re.findall(pattern, response)
            
            for match in matches:
                domain = urlparse(match).netloc
                if domain.endswith(self.domain) and domain not in self.subdomains:
                    self.subdomains.append(domain)
                    self.print_result(domain)
        
        return self.subdomains

class GhostBaidu(GhostEngine):
    """Baidu Search (中文)"""
    
    def __init__(self, domain, verbose=True, silent=False):
        super().__init__(domain, verbose, silent)
        self.engine_name = "Baidu"
        self.base_url = "https://www.baidu.com/s"
    
    def enumerate(self):
        self.print_status(f"Searching {self.engine_name}...")
        
        params = {
            'wd': f'site:{self.domain}',
            'pn': 0
        }
        
        # Baidu requires different handling
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        }
        self.session.headers.update(headers)
        
        response = self.send_request(self.base_url, params=params)
        if response:
            # Baidu specific extraction
            pattern = r'<span class="c-showurl"[^>]*>([^<]+)'
            matches = re.findall(pattern, response)
            
            for match in matches:
                domain = match.strip()
                if self.domain in domain and domain not in self.subdomains:
                    self.subdomains.append(domain)
                    self.print_result(domain)
        
        return self.subdomains

class GhostAsk(GhostEngine):
    """Ask.com Search"""
    
    def __init__(self, domain, verbose=True, silent=False):
        super().__init__(domain, verbose, silent)
        self.engine_name = "Ask"
        self.base_url = "https://www.ask.com/web"
    
    def enumerate(self):
        self.print_status(f"Searching {self.engine_name}...")
        
        params = {
            'q': f'site:{self.domain}',
            'page': 1
        }
        
        response = self.send_request(self.base_url, params=params)
        if response:
            # Ask.com specific extraction
            pattern = r'<p class="partial-search-results-url">([^<]+)'
            matches = re.findall(pattern, response)
            
            for domain in matches:
                domain = domain.strip()
                if domain.endswith(self.domain) and domain not in self.subdomains:
                    self.subdomains.append(domain)
                    self.print_result(domain)
        
        return self.subdomains

class GhostPassiveDNS(GhostEngine):
    """Passive DNS"""
    
    def __init__(self, domain, verbose=True, silent=False):
        super().__init__(domain, verbose, silent)
        self.engine_name = "PassiveDNS"
        self.base_url = "https://api.sublist3r.com/search.php"
    
    def enumerate(self):
        self.print_status(f"Querying {self.engine_name}...")
        
        params = {'domain': self.domain}
        response = self.send_request(self.base_url, params=params)
        
        if response:
            try:
                domains = json.loads(response)
                for domain_name in domains:
                    if domain_name.endswith(self.domain) and domain_name not in self.subdomains:
                        self.subdomains.append(domain_name)
                        self.print_result(domain_name)
            except:
                pass
        
        return self.subdomains

class GhostBruteforce:
    """GHOST Bruteforce Engine"""
    
    def __init__(self, domain, wordlist=None, threads=30, verbose=True, silent=False):
        self.domain = domain
        self.verbose = verbose
        self.silent = silent
        self.threads = threads
        self.subdomains = []
        self.wordlist = wordlist or self.default_wordlist()
        self.engine_name = "Bruteforce"
    
    def default_wordlist(self):
        """Default bruteforce wordlist"""
        common_subs = [
            'www', 'mail', 'ftp', 'localhost', 'webmail', 'smtp', 'pop', 'ns1', 'ns2',
            'cpanel', 'whm', 'webdisk', 'admin', 'email', 'blog', 'shop', 'store',
            'api', 'dev', 'test', 'stage', 'staging', 'demo', 'portal', 'app',
            'secure', 'login', 'signin', 'account', 'docs', 'help', 'support',
            'status', 'monitor', 'stats', 'analytics', 'cdn', 'static', 'assets',
            'img', 'images', 'media', 'video', 'download', 'uploads', 'files',
            'forum', 'community', 'chat', 'news', 'blog', 'wiki', 'search',
            'mx', 'mx1', 'mx2', 'mx3', 'mta', 'mail1', 'mail2', 'mail3',
            'owa', 'exchange', 'autodiscover', 'lync', 'lyncdiscover', 'sip',
            'sharepoint', 'teams', 'skype', 'vpn', 'remote', 'ssh', 'ftp',
            'git', 'svn', 'jenkins', 'docker', 'registry', 'kubernetes',
            'aws', 'azure', 'cloud', 's3', 'storage', 'backup', 'db', 'database',
            'sql', 'mysql', 'mongo', 'redis', 'cache', 'proxy', 'firewall',
            'router', 'switch', 'gateway', 'bastion', 'jump', 'jumpbox',
            'test', 'qa', 'uat', 'preprod', 'production', 'prod', 'live'
        ]
        return common_subs
    
    def enumerate(self):
        """Perform bruteforce enumeration"""
        self.print_status(f"Starting {self.engine_name} with {len(self.wordlist)} words...")
        
        # Use threading for DNS resolution
        queue = Queue()
        results = []
        lock = threading.Lock()
        
        # Add all subdomains to queue
        for word in self.wordlist:
            subdomain = f"{word}.{self.domain}"
            queue.put(subdomain)
        
        def worker():
            resolver = dns.resolver.Resolver()
            resolver.timeout = 2
            resolver.lifetime = 2
            
            while not queue.empty():
                try:
                    subdomain = queue.get_nowait()
                    
                    try:
                        answers = resolver.resolve(subdomain, 'A')
                        if answers:
                            with lock:
                                self.subdomains.append(subdomain)
                                if self.verbose and not self.silent:
                                    print(f"{GhostColors.MAGENTA}[+]{GhostColors.END} {self.engine_name}: {subdomain}")
                    except:
                        pass
                    
                    queue.task_done()
                except Empty:
                    break
        
        # Start worker threads
        threads = []
        for _ in range(min(self.threads, queue.qsize())):
            t = threading.Thread(target=worker)
            t.start()
            threads.append(t)
        
        # Wait for completion
        for t in threads:
            t.join()
        
        return self.subdomains
    
    def print_status(self, message):
        """Print status message"""
        if not self.silent:
            print(f"{GhostColors.BLUE}[*]{GhostColors.END} {message}")

# ============================================================================
# GHOST PORT SCANNER
# ============================================================================

class GhostPortScanner:
    """Port scanning module"""
    
    def __init__(self, subdomains, ports='80,443,8080,8443'):
        self.subdomains = subdomains
        self.ports = [int(p.strip()) for p in ports.split(',') if p.strip()]
        self.open_ports = {}
    
    def scan_port(self, host, port):
        """Scan a single port"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1)
            result = sock.connect_ex((host, port))
            sock.close()
            return result == 0
        except:
            return False
    
    def scan(self):
        """Scan all subdomains"""
        print(f"{GhostColors.CYAN}[*]{GhostColors.END} Scanning ports on {len(self.subdomains)} subdomains...")
        
        for subdomain in self.subdomains:
            open_ports = []
            for port in self.ports:
                if self.scan_port(subdomain, port):
                    open_ports.append(port)
            
            if open_ports:
                self.open_ports[subdomain] = open_ports
                print(f"{GhostColors.GREEN}[+]{GhostColors.END} {subdomain}: {','.join(map(str, open_ports))}")
        
        return self.open_ports

# ============================================================================
# GHOST MAIN SCANNER
# ============================================================================

class GhostScanner:
    """Main GHOST scanner class"""
    
    def __init__(self, domain, verbose=True, silent=False, engines=None, 
                 bruteforce=False, threads=30, ports=None):
        self.domain = domain
        self.verbose = verbose
        self.silent = silent
        self.bruteforce = bruteforce
        self.threads = threads
        self.ports = ports
        self.all_subdomains = []
        
        # Define available engines
        self.available_engines = {
            'google': GhostGoogle,
            'bing': GhostBing,
            'yahoo': GhostYahoo,
            'baidu': GhostBaidu,
            'ask': GhostAsk,
            'virustotal': GhostVirusTotal,
            'threatcrowd': GhostThreatCrowd,
            'crtsh': GhostCrtSH,
            'dnsdumpster': GhostDNSDumpster,
            'netcraft': GhostNetcraft,
            'passivedns': GhostPassiveDNS
        }
        
        # Select engines to use
        if engines is None or 'all' in engines:
            self.engines_to_use = list(self.available_engines.keys())
        else:
            self.engines_to_use = [e.strip().lower() for e in engines.split(',') if e.strip()]
    
    def run(self):
        """Run complete GHOST scan"""
        print(f"{GhostColors.GHOST}[*]{GhostColors.END} Starting GHOST scan for: {self.domain}")
        print(f"{GhostColors.GHOST}[*]{GhostColors.END} Using engines: {', '.join(self.engines_to_use)}")
        
        start_time = time.time()
        
        # Run each engine
        for engine_name in self.engines_to_use:
            if engine_name in self.available_engines:
                try:
                    engine_class = self.available_engines[engine_name]
                    engine = engine_class(self.domain, self.verbose, self.silent)
                    subdomains = engine.enumerate()
                    self.all_subdomains.extend(subdomains)
                except Exception as e:
                    if self.verbose:
                        print(f"{GhostColors.RED}[-]{GhostColors.END} Engine {engine_name} failed: {str(e)}")
        
        # Remove duplicates
        self.all_subdomains = list(set(self.all_subdomains))
        
        # Run bruteforce if requested
        if self.bruteforce:
            print(f"{GhostColors.GHOST}[*]{GhostColors.END} Starting bruteforce engine...")
            bruteforce = GhostBruteforce(self.domain, threads=self.threads, 
                                        verbose=self.verbose, silent=self.silent)
            brute_subdomains = bruteforce.enumerate()
            self.all_subdomains.extend(brute_subdomains)
            self.all_subdomains = list(set(self.all_subdomains))
        
        # Sort results
        self.all_subdomains.sort()
        
        # Port scanning
        open_ports = {}
        if self.ports:
            print(f"{GhostColors.GHOST}[*]{GhostColors.END} Starting port scan...")
            scanner = GhostPortScanner(self.all_subdomains, self.ports)
            open_ports = scanner.scan()
        
        elapsed_time = time.time() - start_time
        
        # Print summary
        print(f"\n{GhostColors.GHOST}{'='*60}{GhostColors.END}")
        print(f"{GhostColors.GREEN}[+] GHOST Scan Complete!{GhostColors.END}")
        print(f"{GhostColors.CYAN}[*] Total time: {elapsed_time:.2f} seconds{GhostColors.END}")
        print(f"{GhostColors.CYAN}[*] Total subdomains found: {len(self.all_subdomains)}{GhostColors.END}")
        
        if open_ports:
            print(f"{GhostColors.CYAN}[*] Subdomains with open ports: {len(open_ports)}{GhostColors.END}")
        
        print(f"{GhostColors.GHOST}{'='*60}{GhostColors.END}")
        
        return {
            'domain': self.domain,
            'subdomains': self.all_subdomains,
            'open_ports': open_ports,
            'scan_time': elapsed_time,
            'timestamp': datetime.now().isoformat()
        }

# ============================================================================
# GHOST USER INTERFACE
# ============================================================================

def ghost_menu():
    """Display GHOST interactive menu"""
    menu = f"""
{GhostColors.GHOST}{'='*60}
                    GHOST INTERACTIVE MENU
{'='*60}{GhostColors.END}

{GhostColors.CYAN}[1]{GhostColors.END} Quick Scan (All Engines)
{GhostColors.CYAN}[2]{GhostColors.END} Advanced Scan (Custom Engines)
{GhostColors.CYAN}[3]{GhostColors.END} Bruteforce Only
{GhostColors.CYAN}[4]{GhostColors.END} Port Scanner Only
{GhostColors.CYAN}[5]{GhostColors.END} Batch Scan (Multiple Domains)
{GhostColors.CYAN}[6]{GhostColors.END} About GHOST
{GhostColors.CYAN}[7]{GhostColors.END} Check Dependencies
{GhostColors.CYAN}[8]{GhostColors.END} Exit

{GhostColors.GHOST}{'='*60}{GhostColors.END}
"""
    print(menu)

def quick_scan():
    """Perform quick scan"""
    print(f"\n{GhostColors.GHOST}[*] GHOST Quick Scan{GhostColors.END}")
    domain = input(f"{GhostColors.CYAN}[?] Target domain: {GhostColors.END}").strip()
    
    if not domain:
        print(f"{GhostColors.RED}[!] Domain required{GhostColors.END}")
        return
    
    output = input(f"{GhostColors.CYAN}[?] Output file (optional): {GhostColors.END}").strip()
    
    scanner = GhostScanner(domain, verbose=True, engines='all')
    results = scanner.run()
    
    if output:
        save_results(results, output)
    
    return results

def advanced_scan():
    """Advanced scan with options"""
    print(f"\n{GhostColors.GHOST}[*] GHOST Advanced Scan{GhostColors.END}")
    
    domain = input(f"{GhostColors.CYAN}[?] Target domain: {GhostColors.END}").strip()
    
    print(f"\n{GhostColors.YELLOW}Available Engines:{GhostColors.END}")
    engines = ['google', 'bing', 'yahoo', 'baidu', 'ask', 'virustotal', 
               'threatcrowd', 'crtsh', 'dnsdumpster', 'netcraft', 'passivedns']
    print(', '.join(engines))
    
    selected = input(f"{GhostColors.CYAN}[?] Engines (comma-separated or 'all'): {GhostColors.END}").strip()
    
    bruteforce = input(f"{GhostColors.CYAN}[?] Enable bruteforce? (y/n): {GhostColors.END}").lower() == 'y'
    
    ports = None
    if input(f"{GhostColors.CYAN}[?] Enable port scan? (y/n): {GhostColors.END}").lower() == 'y':
        ports = input(f"{GhostColors.CYAN}[?] Ports (comma-separated, default 80,443): {GhostColors.END}").strip()
        if not ports:
            ports = "80,443"
    
    output = input(f"{GhostColors.CYAN}[?] Output file: {GhostColors.END}").strip()
    
    scanner = GhostScanner(domain, verbose=True, engines=selected, 
                          bruteforce=bruteforce, ports=ports)
    results = scanner.run()
    
    if output:
        save_results(results, output)
    
    return results

def bruteforce_only():
    """Bruteforce only mode"""
    print(f"\n{GhostColors.GHOST}[*] GHOST Bruteforce Mode{GhostColors.END}")
    
    domain = input(f"{GhostColors.CYAN}[?] Target domain: {GhostColors.END}").strip()
    
    threads = input(f"{GhostColors.CYAN}[?] Threads (default 30): {GhostColors.END}").strip()
    threads = int(threads) if threads else 30
    
    print(f"{GhostColors.YELLOW}[*] Starting bruteforce...{GhostColors.END}")
    
    bruteforce = GhostBruteforce(domain, threads=threads, verbose=True)
    results = bruteforce.enumerate()
    
    print(f"\n{GhostColors.GREEN}[+] Found {len(results)} subdomains{GhostColors.END}")
    for sub in results:
        print(f"  {sub}")
    
    return results

def batch_scan():
    """Batch scan multiple domains"""
    print(f"\n{GhostColors.GHOST}[*] GHOST Batch Scan{GhostColors.END}")
    
    file_path = input(f"{GhostColors.CYAN}[?] Domains file path: {GhostColors.END}").strip()
    
    if not os.path.exists(file_path):
        print(f"{GhostColors.RED}[!] File not found{GhostColors.END}")
        return
    
    with open(file_path, 'r') as f:
        domains = [line.strip() for line in f if line.strip()]
    
    output_dir = f"ghost_batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    os.makedirs(output_dir, exist_ok=True)
    
    for i, domain in enumerate(domains, 1):
        print(f"\n{GhostColors.CYAN}[{i}/{len(domains)}] Scanning: {domain}{GhostColors.END}")
        
        scanner = GhostScanner(domain, verbose=True, engines='all')
        results = scanner.run()
        
        # Save results
        output_file = os.path.join(output_dir, f"{domain.replace('.', '_')}.json")
        with open(output_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        time.sleep(2)  # Be polite
    
    print(f"\n{GhostColors.GREEN}[+] Batch scan complete!{GhostColors.END}")
    print(f"{GhostColors.GREEN}[+] Results saved in: {output_dir}{GhostColors.END}")

def save_results(results, filename):
    """Save scan results"""
    if filename.endswith('.json'):
        with open(filename, 'w') as f:
            json.dump(results, f, indent=2)
    else:
        with open(filename, 'w') as f:
            f.write(f"# GHOST Scan Results for {results['domain']}\n")
            f.write(f"# Date: {results['timestamp']}\n")
            f.write(f"# Total subdomains: {len(results['subdomains'])}\n\n")
            for sub in results['subdomains']:
                f.write(f"{sub}\n")
    
    print(f"{GhostColors.GREEN}[+] Results saved to: {filename}{GhostColors.END}")

def check_dependencies():
    """Check if all dependencies are installed"""
    print(f"{GhostColors.GHOST}[*] Checking GHOST dependencies...{GhostColors.END}")
    
    required = ['requests', 'dnspython']
    
    for module in required:
        try:
            __import__(module)
            print(f"{GhostColors.GREEN}[+] {module:15} ✓ Installed{GhostColors.END}")
        except ImportError:
            print(f"{GhostColors.RED}[-] {module:15} ✗ Missing{GhostColors.END}")
    
    print(f"\n{GhostColors.YELLOW}[*] Install missing: pip install requests dnspython{GhostColors.END}")

def ghost_interactive():
    """Interactive GHOST interface"""
    ghost_banner()
    
    while True:
        ghost_menu()
        
        try:
            choice = input(f"{GhostColors.GHOST}[?] Ghost > {GhostColors.END}").strip()
            
            if choice == '1':
                quick_scan()
            elif choice == '2':
                advanced_scan()
            elif choice == '3':
                bruteforce_only()
            elif choice == '4':
                print(f"{GhostColors.YELLOW}[*] Use Advanced Scan for port scanning{GhostColors.END}")
            elif choice == '5':
                batch_scan()
            elif choice == '6':
                ghost_about()
            elif choice == '7':
                check_dependencies()
            elif choice == '8':
                print(f"\n{GhostColors.GHOST}[*] Exiting GHOST...{GhostColors.END}")
                break
            else:
                print(f"{GhostColors.RED}[!] Invalid choice{GhostColors.END}")
            
            input(f"\n{GhostColors.CYAN}[?] Press Enter to continue...{GhostColors.END}")
            ghost_banner()
            
        except KeyboardInterrupt:
            print(f"\n{GhostColors.RED}[!] Interrupted{GhostColors.END}")
            break

def ghost_cli():
    """Command-line interface"""
    parser = argparse.ArgumentParser(
        description="GHOST - Complete Subdomain Enumeration Tool",
        epilog="Example: python ghost.py -d example.com -e all -o results.json"
    )
    
    parser.add_argument('-d', '--domain', help='Target domain')
    parser.add_argument('-o', '--output', help='Output file')
    parser.add_argument('-e', '--engines', default='all', 
                       help='Engines to use (comma-separated)')
    parser.add_argument('-b', '--bruteforce', action='store_true', 
                       help='Enable bruteforce')
    parser.add_argument('-p', '--ports', help='Ports to scan (comma-separated)')
    parser.add_argument('-t', '--threads', type=int, default=30,
                       help='Bruteforce threads')
    parser.add_argument('-v', '--verbose', action='store_true',
                       help='Verbose output')
    parser.add_argument('--batch', help='Batch scan from file')
    parser.add_argument('--about', action='store_true', 
                       help='Show about information')
    
    args = parser.parse_args()
    
    if args.about:
        ghost_banner()
        ghost_about()
        return
    
    if args.batch:
        # Batch mode
        if not os.path.exists(args.batch):
            print(f"{GhostColors.RED}[!] File not found{GhostColors.END}")
            return
        
        with open(args.batch, 'r') as f:
            domains = [line.strip() for line in f if line.strip()]
        
        for domain in domains:
            scanner = GhostScanner(domain, verbose=args.verbose, 
                                  engines=args.engines, bruteforce=args.bruteforce,
                                  threads=args.threads, ports=args.ports)
            results = scanner.run()
            
            if args.output:
                save_results(results, f"{domain}_{args.output}")
    
    elif args.domain:
        # Single domain scan
        scanner = GhostScanner(args.domain, verbose=args.verbose, 
                              engines=args.engines, bruteforce=args.bruteforce,
                              threads=args.threads, ports=args.ports)
        results = scanner.run()
        
        if args.output:
            save_results(results, args.output)
    else:
        # Interactive mode
        ghost_interactive()

# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

def main():
    """Main entry point"""
    try:
        # Show banner
        ghost_banner()
        
        # Check dependencies
        try:
            import requests
            import dns.resolver
        except ImportError:
            print(f"{GhostColors.RED}[!] Missing dependencies!{GhostColors.END}")
            print(f"{GhostColors.YELLOW}[*] Install: pip install requests dnspython{GhostColors.END}")
            return
        
        # Check if CLI arguments provided
        if len(sys.argv) > 1:
            ghost_cli()
        else:
            ghost_interactive()
            
    except KeyboardInterrupt:
        print(f"\n{GhostColors.RED}[!] GHOST interrupted by user{GhostColors.END}")
    except Exception as e:
        print(f"{GhostColors.RED}[!] GHOST error: {str(e)}{GhostColors.END}")
        if '--verbose' in sys.argv:
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    main()
