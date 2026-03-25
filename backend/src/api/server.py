import uuid
import logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from dotenv import load_dotenv
load_dotenv(override=True)


# Initialize the Telemetry
from backend.src.api.telemetry import setup_telemetry
setup_telemetry()

# import workflow
from backend.src.graph.workflow import graph as compliance_graph

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('api-server')

# Create fastapi application
app = FastAPI(title="Brand Guardian AI API", description= 'API for auditing video content', version='1.0.0')

# Define data models
class AuditRequest(BaseModel):
    video_url: str

class ComplianceIssue(BaseModel):
    category: str
    severity: str
    description: str

class AuditResponse(BaseModel):
    session_id: str
    video_id: str
    status: str
    final_report: str
    compliance_results: List[ComplianceIssue]
    
    
# Define main endpoint
@app.post('/audit', response_model=AuditResponse)
async def audit_video(request: AuditRequest):
    
    session_id = str(uuid.uuid4())
    video_id_short = f"vid_{session_id[:8]}"
    logger.info(f"Recieved the Audit Request: {request.video_url}")
    
    # Graph Inputs
    initial_input = {
                        'video_url': request.video_url,
                        'video_id': video_id_short,
                        'compliance_results': [],
                        'errors': []
                    }
    
    try:
        final_state = compliance_graph.invoke(initial_input)
        return AuditResponse(
            session_id=session_id,
            video_id=final_state.get('video_id'),
            status = final_state.get('final_status', 'UNKNOWN'),
            final_report = final_state.get('final_report', "No report Generated!"),
            compliance_results = final_state.get('compliance_results', [])
        )
    
    except Exception as e:
        logger.error(f"Audit Failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Workflow Execution Failed: {str(e)}"
        )
        
    

# Health Check Endpoint
@app.get("/health")
def health_check():
    return {'status': 'healthy', 'service': 'brand-guardian-ai'}
    