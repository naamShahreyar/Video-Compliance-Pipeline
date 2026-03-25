# Azure Telemetry integration

import os
import logging
from azure.monitor.opentelemetry import configure_azure_monitor
from dotenv import load_dotenv
load_dotenv(override=True)

# Create a dedicated logger
logger = logging.getLogger('brand-guardina-telemetry')


def setup_telemetry():
    """
    Initializes Azure Monitor OpenTelemetry
    Tracks: HTTP requests, database query, performance metrics
    It auto captures every API request
    No need to manually log each endpoint
    """
    
    # retrieve connection string
    connection_string = os.getenv('APPLICATION_INSIGHTS_CONNECTION_STRING')
    if not connection_string:
        logger.warning("No instrumentation key found. Telemetry is disabled.")
        return
    
    try:
        configure_azure_monitor(
                                connection_string=connection_string,
                                logger_name='brand_guardian_trace'
                                )
        logger.info("Azure Monitor Tracking Enabled and Connected.")
    
    except Exception as e:
        logger.error(f"Failed to Initialize Azure Monitor: {str(e)}")