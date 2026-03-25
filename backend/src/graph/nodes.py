import json
import os
import logging
import re
from typing import Any, Dict, List
from langchain_openai import AzureChatOpenAI, AzureOpenAIEmbeddings
from langchain_community.vectorstores import AzureSearch
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import SystemMessage, HumanMessage
from backend.src.graph.state import VideoAuditState, ComplianceIssue
from backend.src.services.video_indexer import VideoIndexerService
from dotenv import load_dotenv

load_dotenv(override=True)

# Configure Logger
logger = logging.getLogger('brand-guardian')
logging.basicConfig(level=logging.INFO)


#  NODE 1: INDEXER

def index_video_node(state: VideoAuditState) -> Dict[str, Any]:
    """
    Downloads the youtube video from url
    Uploads the video to Azure Video Indexer
    Extracts the insights
    """
    
    video_url = state.get('video_url')
    video_id_input = state.get("video_id", "video_demo")
    
    logger.info(f"----[Node: Indexer] Processing: {video_url}")
    
    local_file_name = "temp_audit_video.mp4"
    
    try:
        
        vi_service = VideoIndexerService()
        
        # Step 1: Download video
        if "youtube.com" in video_url or "youtu.be" in video_url:
            local_file_path = vi_service.download_youtube_video(video_url, output_path = local_file_name)
        else:
            raise ValueError("Please provide a valid YouTube URL.")
        
        # Step 2: Upload to Azure Video Indexer and extract insights
        azure_video_id = vi_service.upload_video(local_file_path, video_name = video_id_input)
        logger.info(f"Upload Successful. Azure ID: {azure_video_id}")
        
        # Cleanup local file
        if os.path.exists(local_file_path):
            os.remove(local_file_path)
            
        # Wait for processing and get insights
        raw_insights = vi_service.wait_for_processing(azure_video_id)
        
        # Extract
        clean_data = vi_service.extract_data(raw_insights)
        logger.info("----[Node: Indexer] Extraction Successful.----")
        return clean_data
    
    except Exception as e:
        logger.error(f"Error in Indexer Node: {str(e)}")
        return {
            "errors": [str(e)],
            "final_status": "FAIL",
            "transcript": "",
            "ocr_text": [],
        }
    
    
# Node 2: COMPLIANCE AUDITOR
def audit_content_node(state: VideoAuditState) -> Dict[str, Any]:
    
    """
    Performs Retrieval Augmented Generation to audit the content - brand video
    """
    
    logger.info("----[Node: Auditor] Querying Knowledge base & LLM. ----")
    transcript = state.get("transcript", "")
    
    if not transcript:
        logger.warning("No transcript available for auditing.")
        return {
            "final_status": "FAIL",
            "final_report": "No transcript available for auditing."
        }
        
    # Initialize Azure OpenAI Client
    llm = AzureChatOpenAI(
                            azure_deployment = os.getenv('AZURE_OPENAI_DEPLOYMENT'),
                            openai_api_version = os.getenv('AZURE_OPENAI_API_VERSION'),
                            temperature = 0,
                        )
    
    embeddings = AzureOpenAIEmbeddings(
                            azure_deployment = os.getenv('AZURE_OPENAI_EMBEDDING_DEPLOYMENT'),
                            openai_api_version = os.getenv('AZURE_OPENAI_API_VERSION'),
                        )
    
    vector_store = AzureSearch(
                            azure_search_endpoint = os.getenv('AZURE_SEARCH_ENDPOINT'),
                            azure_search_key = os.getenv('AZURE_SEARCH_API_KEY'),
                            index_name = os.getenv("AZURE_SEARCH_INDEX_NAME"),
                            embedding_function = embeddings.embed_query,
                        )
    
    # RAG
    ocr_text = state.get("ocr_text", [])
    query_text = f"{transcript}\n\n{'\n'.join(ocr_text)}"
    docs = vector_store.similarity_search(query_text, k=3)
    retrieved_rules = "\n\n".join([doc.page_content for doc in docs])
    system_prompt = f"""You are a compliance auditor for brand content.
                        Your task is to analyze the provided video transcript and OCR text, and identify any potential compliance issues based on the following brand guidelines and rules: {retrieved_rules}
                        Please provide a final report summarizing any compliance issues found, categorized by severity (CRITICAL or WARNING), along with a final PASS/FAIL status for the video.
                        
                        INSTRUCTIONS:
                        1. Analyze the transcript and OCR text in detail against the provided rules.
                        2. Identify any violations of the rules.
                        3. Return strictly json in the following format:
                         {{
                             "compliance_results": [
                                 {{
                                     "category": "Claim Validation",",
                                     "severity": "CRITICAL",
                                        "description": "Explanation of the violation.",
                                 }}
                             ],
                             "status": "FAIL"
                             "final_report": "A detailed markdown report summarizing the compliance issues and final status."
                         }}
                         
                         If no violations are found, set 'status' to 'PASS' and 'compliance_results' to [].
                        
                        """
                        
    user_message = f"""
                    VIDEO_METADATA: {state.get('video_metadata', {})}
                    TRANSCRIPT: {transcript}
                    ON-SCREEN-TEXT: {ocr_text}
    
                    """
                        
    try:
        response = llm.invoke([
                            SystemMessage(content=system_prompt),
                            HumanMessage(content=user_message)
                        ])
        content = response.content
        
        if "```" in content:
            match = re.search(r'```(?:json)?\n?(.*?)```', content, re.DOTALL)
            if match:
                content = match.group(1).strip()

        audit_data = json.loads(content)
        
        return {
            "compliance_results": audit_data.get("compliance_results", []),
            "final_status": audit_data.get("status", "FAIL"),
            "final_report": audit_data.get("final_report", "No report generated."),
        }
    except Exception as e:
        logger.error(f"System Error in Auditor Node: {str(e)}")
        logging.error(f"Raw LLM Response: {response.content if 'response' in locals() else 'None'}")
        return {
            "errors": [str(e)],
            "final_status": "FAIL",
            "final_report": "Error occurred during auditing."
        }