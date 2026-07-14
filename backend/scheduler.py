from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from database import SessionLocal
from pricing_engine import run_pricing_cycle, get_settings

scheduler = BackgroundScheduler()

FREQUENCY_TRIGGERS = {
    "hourly": CronTrigger(minute=0),
    "daily": CronTrigger(hour=0, minute=0),
    "weekly": CronTrigger(day_of_week="sun", hour=0, minute=0),
    "monthly": CronTrigger(day=1, hour=0, minute=0),
}


def scheduled_job():
    print("Running scheduled pricing cycle...")
    results = run_pricing_cycle()
    print(f"Scheduled run complete. {len(results)} products updated.")


def start_scheduler():
    db = SessionLocal()
    settings = get_settings(db)
    frequency = settings.review_frequency
    db.close()

    trigger = FREQUENCY_TRIGGERS.get(frequency, FREQUENCY_TRIGGERS["daily"])

    # remove existing job if any, then add fresh one based on current setting
    if scheduler.get_job("pricing_job"):
        scheduler.remove_job("pricing_job")

    scheduler.add_job(scheduled_job, trigger, id="pricing_job")

    if not scheduler.running:
        scheduler.start()

    print(f"Scheduler started with frequency: {frequency}")


def reschedule(new_frequency: str):
    trigger = FREQUENCY_TRIGGERS.get(new_frequency, FREQUENCY_TRIGGERS["daily"])
    if scheduler.get_job("pricing_job"):
        scheduler.remove_job("pricing_job")
    scheduler.add_job(scheduled_job, trigger, id="pricing_job")
    print(f"Scheduler rescheduled to: {new_frequency}")