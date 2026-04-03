"""
Quick smoke test for the RAG pipeline (no UI needed).

Usage:
    python tests/test_rag.py --client client_a --query "What is the leave policy?"
"""
import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.clients import get_client_name
from app.retriever import retrieve
from app.chat_engine import ask


def main():
    parser = argparse.ArgumentParser(description="Test RAG pipeline")
    parser.add_argument("--client", required=True, help="Client ID (e.g. client_a)")
    parser.add_argument("--query", required=True, help="Question to ask")
    args = parser.parse_args()

    client_name = get_client_name(args.client)
    print(f"\nClient  : {args.client} ({client_name})")
    print(f"Query   : {args.query}")

    # Step 1: Test retrieval
    print("\n--- Retrieved Chunks ---")
    chunks = retrieve(args.query, args.client)
    if not chunks:
        print("No chunks found. Did you run ingest first?")
        return
    for i, chunk in enumerate(chunks, 1):
        print(f"[{i}] source={chunk['source']}  score={chunk['score']}")
        print(f"    {chunk['text'][:120].strip()}...")

    # Step 2: Test LLM answer (no prior history)
    print("\n--- LLM Answer ---")
    result = ask(
        query=args.query,
        client_id=args.client,
        client_name=client_name,
        conversation_history=[],
    )
    print(result["answer"])
    print(f"\nSources : {result['sources']}")
    print(f"Chunks  : {result['chunks_used']}")


if __name__ == "__main__":
    main()
