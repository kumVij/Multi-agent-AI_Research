# cli.py
import argparse
from config.logging_config import setup_logging
from orchestrator.graph import run_workflow

setup_logging()


def main():
    parser = argparse.ArgumentParser(description="Enterprise AI Research System")
    parser.add_argument("topic", type=str, help="Topic to research")
    parser.add_argument("--user-id", type=str, default=None, help="Optional user ID")
    args = parser.parse_args()

    print(f"\nResearching: {args.topic}\n{'='*60}")
    result = run_workflow(topic=args.topic, user_id=args.user_id)

    print("\n" + "="*60)
    print("FINAL REPORT")
    print("="*60)
    print(result.get("final_report", "No report generated"))

    print("\nExecution Log:")
    for entry in result.get("execution_log", []):
        print(f"  [{entry['timestamp']}] {entry['agent']} — {entry['status']}")

    if result.get("error"):
        print(f"\nError: {result['error']}")


if __name__ == "__main__":
    main()