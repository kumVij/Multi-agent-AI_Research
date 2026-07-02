# main.py
from orchestrator.graph import build_graph

def main():
    topic = input("Enter research topic: ")
    
    graph = build_graph()
    
    result = graph.invoke({
        "topic": topic,
        "draft_report": "",
        "reviewed_report": "",
        "final_report": "",
        "status": "start"
    })
    
    print("\n" + "="*60)
    print("FINAL REPORT")
    print("="*60)
    print(result["final_report"])

if __name__ == "__main__":
    main()