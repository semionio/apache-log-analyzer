import re
import os
from datetime import datetime
from typing import List, Dict, Any
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Common Log Format regex
COMMON_LOG_PATTERN = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ \[(?P<time>[^\]]+)\] "(?P<method>\S+) (?P<url>\S+) (?P<protocol>\S+)" (?P<status>\d+) (?P<bytes>\S+)$'
)

# Combined Log Format includes referer and user-agent
COMBINED_LOG_PATTERN = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ \[(?P<time>[^\]]+)\] "(?P<method>\S+) (?P<url>\S+) (?P<protocol>\S+)" (?P<status>\d+) (?P<bytes>\S+) "(?P<referer>[^"]*)" "(?P<user_agent>[^"]*)"$'
)


def parse_apache_log_line(line: str) -> Dict[str, Any]:
    """Parse a single line of Apache log"""
    try:
        match = COMBINED_LOG_PATTERN.match(line)
        if not match:
            match = COMMON_LOG_PATTERN.match(line)
        
        if not match:
            logger.warning(f"Failed to parse line: {line[:100]}...")
            return None
        
        data = match.groupdict()
        
        time_str = data['time']
        time_str_clean = re.sub(r'\s+[+-]\d{4}$', '', time_str)
        try:
            timestamp = datetime.strptime(time_str_clean, '%d/%b/%Y:%H:%M:%S')
        except ValueError:
            try:
                timestamp = datetime.strptime(time_str, '%d/%b/%Y:%H:%M:%S %z')
            except ValueError:
                logger.warning(f"Failed to parse timestamp: {time_str}")
                timestamp = datetime.now()
        
        return {
            'ip_address': data.get('ip'),
            'remote_logname': '-',
            'remote_user': '-',
            'timestamp': timestamp,
            'request_method': data.get('method'),
            'request_url': data.get('url'),
            'request_protocol': data.get('protocol'),
            'status_code': int(data.get('status', 0)),
            'bytes_sent': int(data.get('bytes', 0)) if data.get('bytes', '0').isdigit() else 0,
            'referer': data.get('referer', '-'),
            'user_agent': data.get('user_agent', '-')
        }
    except Exception as e:
        logger.error(f"Error parsing line: {e}")
        return None


def get_log_files(log_directory: str, mask: str) -> List[str]:
    """Get list of log files matching the mask"""
    import glob
    pattern = os.path.join(log_directory, mask)
    files = glob.glob(pattern)
    logger.info(f"Found {len(files)} log files matching pattern {pattern}")
    return files


def parse_log_file(file_path: str) -> List[Dict[str, Any]]:
    """Parse an entire log file and return list of parsed entries"""
    entries = []
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                entry = parse_apache_log_line(line)
                if entry:
                    entries.append(entry)
                if line_num % 10000 == 0:
                    logger.info(f"Processed {line_num} lines from {file_path}")
    except Exception as e:
        logger.error(f"Error reading file {file_path}: {e}")
    return entries