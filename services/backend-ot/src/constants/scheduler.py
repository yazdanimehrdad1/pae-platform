"""Fixed values of the scheduler (scheduler/engine.py) and the ids of its jobs."""

# Longest wait between two attempts to start the scheduler while Redis is unreachable.
SCHEDULER_START_RETRY_MAX_DELAY_SECONDS = 60.0

# Job ids of the reports module (reports/jobs.py): generates queued reports.
SCHEDULER_JOB_ID_REPORT_WORKER = "report_worker"
# Turns due report schedules into queued reports and prunes each schedule's old reports.
SCHEDULER_JOB_ID_REPORT_SCHEDULE_DISPATCH = "report_schedule_dispatch"
# Deletes audit events older than AUDIT_EVENTS_RETENTION_DAYS (constants/audit.py).
SCHEDULER_JOB_ID_AUDIT_EVENTS_PRUNE = "audit_events_prune"
