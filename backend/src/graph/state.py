import operator
from typing import Annotated, List, Dict, Optional, Any, TypedDict

# Define schema for a single compliance result

class ComplianceIssue(TypedDict):
    category: str
    description: str # A detailed description of the compliance issue
    severity: str # CRITICAL | WARNING
    timestamp: Optional[str]
    
    
# Define the global graph state
class VideoAuditState(TypedDict):
    
    # input parameters
    video_url: str
    video_id: str
    
    # ingestion and extraction data
    local_file_path: Optional[str]
    video_metadata: Dict[str, Any] # e.g {'duration': 120, 'resolution': '1080p'}
    transcript: Optional[str] # Fully extracted speech-to-text transcript of the video
    ocr_text: List[str] # Fully extracted OCR text from the video frames
    
    # Analysis output
    compliance_results: Annotated[List[ComplianceIssue], operator.add]
    
    # Final deliverables:
    final_status: str # PASS | FAIL
    final_report: str # Markdown formatted report summarizing the compliance issues and final status
    
    # system observability
    # errors: API timeout, system level errors
    errors: Annotated[List[str], operator.add]
    