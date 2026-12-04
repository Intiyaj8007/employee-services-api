import logging

logging.basicConfig(
    filename="audit.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

def log_activity(action, employee_email):
    logging.info(
        f"Action: {action} | Employee: {employee_email}"
    )