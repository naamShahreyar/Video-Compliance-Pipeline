from langgraph.graph import StateGraph, END
from backend.src.graph.state import VideoAuditState
from backend.src.graph.nodes import index_video_node, audit_content_node



def create_graph():
    workflow = StateGraph(VideoAuditState)
    
    # Add nodes to the graph
    workflow.add_node("indexer", index_video_node)
    workflow.add_node("auditor", audit_content_node)
    
    # Define entry point
    workflow.set_entry_point("indexer")
    
    # Define edges
    workflow.add_edge("indexer", "auditor")
    workflow.add_edge("auditor", END)
    
    # Compile
    graph = workflow.compile()
    return graph

graph = create_graph()