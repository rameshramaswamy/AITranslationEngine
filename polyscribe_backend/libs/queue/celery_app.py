from celery import Celery
from kombu import Queue, Exchange
from polyscribe_backend.config.settings import settings


# Define the Dead Letter Exchange
dlx = Exchange('dlx', type='direct')
dead_letter_queue = Queue('dead_letter', dlx, routing_key='dead_letter')

celery_app = Celery(
    "polyscribe_worker",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["polyscribe_backend.apps.worker.tasks"]
)

# Enterprise Configuration
celery_app.conf.update(
    # Routing
    task_default_queue='default',
    task_queues=(
        Queue('default', Exchange('default'), routing_key='default',
              # Bind to DLX: If failed/rejected, go here
              queue_arguments={
                  'x-dead-letter-exchange': 'dlx',
                  'x-dead-letter-routing-key': 'dead_letter'
              }),
        dead_letter_queue
    ),
    
    # Serialization (Security)
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    
    # Resilience & Performance
    task_acks_late=True,             # Retry if worker crashes mid-task
    worker_prefetch_multiplier=1,    # Prevent hoarding tasks (since they are long-running)
    task_time_limit=3600,            # Kill task after 1 hour (prevent hung processes)
    broker_connection_retry_on_startup=True
)