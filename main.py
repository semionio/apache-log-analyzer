from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, Integer, String, DateTime, BigInteger, Text, func
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List, Dict, Any
import os
import configparser
import logging
from contextlib import contextmanager

from log_parser import get_log_files, parse_log_file
from scheduler import SchedulerManager

# Load config
config = configparser.ConfigParser()
config.read('config.ini')

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database setup
DATABASE_URL = f"postgresql://{config['database']['user']}:{config['database']['password']}@{config['database']['host']}:{config['database']['port']}/{config['database']['database']}"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Database Model
class ApacheLog(Base):
    __tablename__ = "apache_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    ip_address = Column(String(45), nullable=False)
    remote_logname = Column(String(100))
    remote_user = Column(String(100))
    timestamp = Column(DateTime, nullable=False)
    request_method = Column(String(10))
    request_url = Column(Text, nullable=False)
    request_protocol = Column(String(20))
    status_code = Column(Integer)
    bytes_sent = Column(BigInteger)
    referer = Column(Text)
    user_agent = Column(Text)
    processed_at = Column(DateTime, default=datetime.now)

# Create tables
Base.metadata.create_all(bind=engine)

# FastAPI app
app = FastAPI(title="Apache Log Analyzer API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Pydantic models
class LogEntryResponse(BaseModel):
    id: int
    ip_address: str
    timestamp: datetime
    request_method: str
    request_url: str
    status_code: int
    bytes_sent: int
    referer: str
    user_agent: str
    
    class Config:
        from_attributes = True

class ParseRequest(BaseModel):
    force: bool = False

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@contextmanager
def get_db_context():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

scheduler_manager = SchedulerManager()

@app.on_event("startup")
async def startup_event():
    log_dir = config['paths']['log_directory']
    log_mask = config['paths']['log_mask']
    cron_expr = config['scheduler']['cron_expression']
    scheduler_manager.start(cron_expr, parse_and_store_logs_cron, log_dir, log_mask)
    logger.info("Scheduler started")

@app.on_event("shutdown")
async def shutdown_event():
    scheduler_manager.stop()

def parse_and_store_logs_cron(log_dir: str, log_mask: str):
    import asyncio
    asyncio.run(parse_and_store_logs())

async def parse_and_store_logs():
    log_dir = config['paths']['log_directory']
    log_mask = config['paths']['log_mask']
    
    logger.info("Starting log parsing...")
    files = get_log_files(log_dir, log_mask)
    
    total_entries = 0
    with get_db_context() as db:
        for file_path in files:
            entries = parse_log_file(file_path)
            for entry in entries:
                db_entry = ApacheLog(**entry)
                db.add(db_entry)
                total_entries += 1
            db.commit()
            logger.info(f"Stored {len(entries)} entries from {file_path}")
    
    logger.info(f"Parsing complete. Total entries stored: {total_entries}")
    return {"success": True, "entries_stored": total_entries}

@app.get("/", response_class=HTMLResponse)
async def root():
    with open("static/index.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@app.post("/api/parse")
async def parse_logs(request: ParseRequest, background_tasks: BackgroundTasks):
    if request.force:
        background_tasks.add_task(parse_and_store_logs)
        return {"success": True, "message": "Log parsing started in background"}
    else:
        result = await parse_and_store_logs()
        return result

@app.get("/api/logs")
async def get_logs(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    ip_address: Optional[str] = None,
    status_code: Optional[int] = None,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    query = db.query(ApacheLog)
    
    if start_date:
        query = query.filter(ApacheLog.timestamp >= start_date)
    if end_date:
        query = query.filter(ApacheLog.timestamp <= end_date)
    if ip_address:
        query = query.filter(ApacheLog.ip_address == ip_address)
    if status_code:
        query = query.filter(ApacheLog.status_code == status_code)
    
    total = query.count()
    logs = query.order_by(ApacheLog.timestamp.desc()).offset(offset).limit(limit).all()
    
    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "logs": [LogEntryResponse.model_validate(log).model_dump() for log in logs]
    }

@app.get("/api/logs/grouped/ip")
async def get_grouped_by_ip(db: Session = Depends(get_db)):
    results = db.query(
        ApacheLog.ip_address,
        func.count(ApacheLog.id).label('count'),
        func.min(ApacheLog.timestamp).label('first_seen'),
        func.max(ApacheLog.timestamp).label('last_seen')
    ).group_by(ApacheLog.ip_address).all()
    
    return [
        {
            "ip_address": r[0],
            "count": r[1],
            "first_seen": r[2],
            "last_seen": r[3]
        }
        for r in results
    ]

@app.get("/api/logs/grouped/date")
async def get_grouped_by_date(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db)
):
    query = db.query(
        func.date(ApacheLog.timestamp).label('date'),
        func.count(ApacheLog.id).label('count')
    )
    
    if start_date:
        query = query.filter(ApacheLog.timestamp >= start_date)
    if end_date:
        query = query.filter(ApacheLog.timestamp <= end_date)
    
    results = query.group_by(func.date(ApacheLog.timestamp)).order_by(func.date(ApacheLog.timestamp)).all()
    
    return [{"date": str(r[0]), "count": r[1]} for r in results]

@app.get("/api/logs/export/json")
async def export_logs_json(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    ip_address: Optional[str] = None,
    limit: int = 10000,
    db: Session = Depends(get_db)
):
    query = db.query(ApacheLog)
    
    if start_date:
        query = query.filter(ApacheLog.timestamp >= start_date)
    if end_date:
        query = query.filter(ApacheLog.timestamp <= end_date)
    if ip_address:
        query = query.filter(ApacheLog.ip_address == ip_address)
    
    logs = query.order_by(ApacheLog.timestamp.desc()).limit(limit).all()
    
    return [LogEntryResponse.model_validate(log).model_dump() for log in logs]

@app.get("/api/urls")
async def get_urls(db: Session = Depends(get_db)):
    results = db.query(ApacheLog.request_url, func.count(ApacheLog.id).label('count'))\
        .group_by(ApacheLog.request_url)\
        .order_by(func.count(ApacheLog.id).desc())\
        .limit(100)\
        .all()
    
    return [{"url": r[0], "count": r[1]} for r in results]

@app.get("/api/stats")
async def get_stats(db: Session = Depends(get_db)):
    total_count = db.query(func.count(ApacheLog.id)).scalar()
    unique_ips = db.query(func.count(func.distinct(ApacheLog.ip_address))).scalar()
    avg_bytes = db.query(func.avg(ApacheLog.bytes_sent)).scalar()
    
    status_distribution = db.query(
        ApacheLog.status_code, func.count(ApacheLog.id)
    ).group_by(ApacheLog.status_code).all()
    
    return {
        "total_requests": total_count or 0,
        "unique_ips": unique_ips or 0,
        "average_bytes_sent": float(avg_bytes) if avg_bytes else 0,
        "status_distribution": {str(r[0]): r[1] for r in status_distribution}
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=config['api']['host'],
        port=int(config['api']['port']),
        reload=True
    )