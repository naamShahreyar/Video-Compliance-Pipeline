import uuid
import json
import logging
from pprint import pprint
from dotenv import load_dotenv
load_dotenv(override=True)

from backend.src.graph.workflow import graph

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("brand-guardian-runner")

def run_cli_simulation():
    
    
    session_id = str(uuid.uuid4())
    logger.info(f"Starting Audit Session: {session_id}")
    
    # Initial State
    initial_inputs = {
                        "video_url": 'https://youtu.be/fvyBCesuxMM',
                        'video_id': f"vid_{session_id[:8]}",
                        'compliance_results': [],
                        'errors': [] 
                    }
    
    print("\n---------------- Initializing WOrkflow ----------------------")
    print(f"Input Payload: {json.dumps(initial_inputs, indent=4)}")
    
    try:
        final_state = graph.invoke(initial_inputs)
        
        print("\n ===== Compliance Audit Report ====")
        print(f"Video ID: {final_state.get('video_id')}")
        print(f"Status: {final_state.get('final_status')}")
        print("\n [VIOLATIONS DETECTED]")
        results = final_state.get('compliance_results', [])
        if results:
            for issue in results:
                print(f"- [{issue.get('category')}] | [{issue.get('severity')}] | [{issue.get('description')}]")
        else:
            print(" No Violations Detected...")
            
        print("\n [FINAL SUMMARY]")
        print(final_state.get('final_report'))
        
    except Exception as e:
        logger.error(f"Workflow Execution Failed: {str(e)}")
        raise e
    
    
    
if __name__ == "__main__":
    run_cli_simulation()
