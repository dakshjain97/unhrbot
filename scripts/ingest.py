"""
CLI script to ingest PDF documents for one or all clients.

Usage:
    python scripts/ingest.py --client client_a
    python scripts/ingest.py --all
"""
import sys
import argparse
from pathlib import Path

# Allow imports from project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.ingestion import ingest_client
from app.clients import load_clients
from app.config import settings


def main():
    parser = argparse.ArgumentParser(description="Ingest HR PDFs into ChromaDB")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--client", help="Client ID to ingest (e.g. client_a)")
    group.add_argument("--all", action="store_true", help="Ingest all clients")
    args = parser.parse_args()

    clients_to_ingest = []
    if args.all:
        clients_to_ingest = list(load_clients().keys())
    else:
        clients_to_ingest = [args.client]

    for client_id in clients_to_ingest:
        print(f"\nIngesting documents for: {client_id}")
        try:
            result = ingest_client(client_id, verbose=True)
            print(
                f"  Done — {result['files_processed']} file(s), "
                f"{result['total_chunks']} chunks stored."
            )
        except (FileNotFoundError, ValueError) as e:
            print(f"  Error: {e}")

    print(f"\nChromaDB stored at: {settings.chroma_db_dir}")


if __name__ == "__main__":
    main()
