from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
import logging

logger = logging.getLogger(__name__)


class SchedulerManager:
    """Manage background task scheduling"""
    
    def __init__(self):
        self.scheduler = None
        self.is_running = False
    
    def start(self, cron_expression: str, job_func, *args, **kwargs):
        """Start the scheduler with a cron job"""
        if self.is_running:
            logger.warning("Scheduler already running")
            return
        
        self.scheduler = BackgroundScheduler()
        
        parts = cron_expression.split()
        if len(parts) == 5:
            minute, hour, day, month, day_of_week = parts
            trigger = CronTrigger(
                minute=minute,
                hour=hour,
                day=day,
                month=month,
                day_of_week=day_of_week
            )
        else:
            trigger = CronTrigger(minute='*/15')
        
        self.scheduler.add_job(job_func, trigger, args=args, kwargs=kwargs)
        self.scheduler.start()
        self.is_running = True
        logger.info(f"Scheduler started with cron: {cron_expression}")
    
    def stop(self):
        """Stop the scheduler"""
        if self.scheduler and self.is_running:
            self.scheduler.shutdown()
            self.is_running = False
            logger.info("Scheduler stopped")