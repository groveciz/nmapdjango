# Nmap Django Scanner

A Django-based web application for automated network scanning and web service analysis. Upload an Excel file with domains/IPs and get comprehensive port scanning and HTTP/HTTPS status reports.

## Features

- **Parallel Nmap Scanning**: Scans multiple IPs simultaneously using ThreadPoolExecutor
- **HTTP/HTTPS Status Checking**: Parallel web service availability checks
- **SSL Certificate Analysis**: Detects expired, self-signed, and mismatched certificates
- **Default Page Detection**: Pattern-based detection of placeholder/default pages (nginx, Apache, IIS, etc.)
- **Excel Integration**: Upload Excel, get enriched Excel output

## Requirements

- Python 3.8+
- Nmap installed on your system
- Django 4.2+

## Installation

1. Clone the repository:
```bash
git clone https://github.com/YOUR_USERNAME/nmapdjango.git
cd nmapdjango
```

2. Create virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install django openpyxl requests beautifulsoup4 python-nmap
```

4. Set environment variable (optional, for production):
```bash
export DJANGO_SECRET_KEY='your-secure-secret-key-here'
```

5. Run the server:
```bash
python manage.py runserver
```

## Input Format

Excel file with two columns:
| Column A | Column B |
|----------|----------|
| Domain   | IP Address |

Example:
| Domain | IP |
|--------|-----|
| example.com | 93.184.216.34 |
| test.org | 192.0.2.1 |

## Output

The application adds the following columns to your Excel:
- **Column C**: Open Ports (e.g., "80 - http Apache, 443 - https")
- **Column D**: HTTP Status
- **Column E**: HTTPS Status
- **Column F**: HTTP Default Page Check
- **Column G**: HTTPS Default Page Check

## Configuration

You can tune parallel worker counts in `hello/views.py`:

```python
NMAP_WORKERS = 10   # Parallel Nmap scans
HTTP_WORKERS = 20   # Parallel HTTP requests
```

## Running Tests

```bash
python manage.py test hello -v 2
```

## License

MIT License
