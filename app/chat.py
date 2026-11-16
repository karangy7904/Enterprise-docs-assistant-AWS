from app.agent.graph import ask

if __name__ == "__main__":
    print("AWS RAG chat. Type exit to quit.")
    while True:
        question = input("\nYou: ").strip()
        if question.lower() in {"exit", "quit"}:
            break
        try:
            result = ask(question)
            print("\nAssistant:", result.get("answer"))
            for citation in result.get("citations", []):
                print("Source:", citation.get("title"), citation.get("source_url"), citation.get("chunk_id"))
        except Exception as exc:
            print("ERROR:", type(exc).__name__, exc)
