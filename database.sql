CREATE DATABASE apache_logs;

\c apache_logs;

CREATE TABLE IF NOT EXISTS apache_logs (
    id SERIAL PRIMARY KEY,
    ip_address VARCHAR(45) NOT NULL,
    remote_logname VARCHAR(100),
    remote_user VARCHAR(100),
    timestamp TIMESTAMP NOT NULL,
    request_method VARCHAR(10),
    request_url TEXT NOT NULL,
    request_protocol VARCHAR(20),
    status_code INTEGER,
    bytes_sent BIGINT,
    referer TEXT,
    user_agent TEXT,
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_ip_address ON apache_logs(ip_address);
CREATE INDEX idx_timestamp ON apache_logs(timestamp);
CREATE INDEX idx_status_code ON apache_logs(status_code);