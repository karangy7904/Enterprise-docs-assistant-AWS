"""
Comprehensive Retrieval and Groundedness Evaluation Script.
Measures Recall@K, Mean Reciprocal Rank (MRR), and retrieval latency against labelled benchmarks.
"""
import json
import time
import argparse
from pathlib import Path
from app.pipeline.opensearch_store import search
from app import config

def evaluate(session_id="enterprise-corpus", k=6):
    cases_file = Path("evaluation/questions.json")
    if not cases_file.exists():
        raise FileNotFoundError(f"Missing {cases_file}")
    
    cases = json.loads(cases_file.read_text(encoding="utf-8"))
    judged = [c for c in cases if c.get("relevant_chunk_ids")]
    unanswerable = [c for c in cases if not c.get("relevant_chunk_ids")]

    print(f"--- Enterprise Retrieval Evaluation (Session: '{session_id}', Top-K: {k}) ---")
    print(f"Total Questions: {len(cases)} (Judged Answerable: {len(judged)}, Unanswerable: {len(unanswerable)})")

    recalls = []
    reciprocal_ranks = []
    latencies = []
    detailed_results = []

    for c in judged:
        t0 = time.time()
        hits = search(c["question"], k=k, session_id=session_id)
        latency_ms = round((time.time() - t0) * 1000, 2)
        latencies.append(latency_ms)

        retrieved_ids = [h["chunk_id"] for h in hits]
        rel_set = set(c["relevant_chunk_ids"])
        retrieved_set = set(retrieved_ids)

        hits_matched = list(rel_set & retrieved_set)
        recall = len(hits_matched) / len(rel_set) if rel_set else 0.0
        recalls.append(recall)

        # Calculate reciprocal rank (rank of the FIRST relevant item found)
        ranks = [idx + 1 for idx, cid in enumerate(retrieved_ids) if cid in rel_set]
        mrr_val = (1.0 / min(ranks)) if ranks else 0.0
        reciprocal_ranks.append(mrr_val)

        detailed_results.append({
            "id": c.get("id"),
            "question": c["question"],
            "category": c.get("category"),
            "relevant_chunk_ids": c["relevant_chunk_ids"],
            "retrieved_chunk_ids": retrieved_ids,
            "recall": round(recall, 3),
            "reciprocal_rank": round(mrr_val, 3),
            "first_match_rank": min(ranks) if ranks else None,
            "latency_ms": latency_ms,
            "top_score": round(float(hits[0]["score"]), 4) if hits else 0.0
        })

    avg_recall = sum(recalls) / len(recalls) if recalls else 0.0
    avg_mrr = sum(reciprocal_ranks) / len(reciprocal_ranks) if reciprocal_ranks else 0.0
    avg_latency = sum(latencies) / len(latencies) if latencies else 0.0

    summary = {
        "benchmark_dataset": "evaluation/questions.json",
        "session_id": session_id,
        "k": k,
        "total_cases": len(cases),
        "judged_answerable_cases": len(judged),
        "unanswerable_fallback_cases": len(unanswerable),
        "recall_at_k": round(avg_recall, 4),
        "mean_reciprocal_rank_mrr": round(avg_mrr, 4),
        "avg_retrieval_latency_ms": round(avg_latency, 2),
        "detailed_results": detailed_results
    }

    out_file = Path("evaluation/retrieval_metrics.json")
    out_file.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nEvaluation Results saved to {out_file}:")
    print(f"  Recall@{k}: {avg_recall:.4f} ({avg_recall*100:.1f}%)")
    print(f"  MRR:        {avg_mrr:.4f}")
    print(f"  Avg Latency:{avg_latency:.2f} ms")
    return summary

def main():
    parser = argparse.ArgumentParser(description="Run RAG retrieval benchmark evaluation")
    parser.add_argument("--session-id", default="enterprise-corpus", help="Session ID filter")
    parser.add_argument("-k", type=int, default=6, help="Top-K passages to retrieve")
    args = parser.parse_args()
    evaluate(session_id=args.session_id, k=args.k)

if __name__ == "__main__":
    main()
