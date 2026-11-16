"""Basic retrieval evaluation. Populate relevant_chunk_ids after manually judging the indexed corpus."""
import json
from pathlib import Path
from app.pipeline.opensearch_store import search

def main():
    cases=json.loads(Path("evaluation/questions.json").read_text())
    judged=[x for x in cases if x.get("relevant_chunk_ids")]
    if not judged:
        print("No relevance labels yet. Add relevant_chunk_ids to evaluation/questions.json after reviewing retrieved passages.")
        for c in cases:
            hits=search(c["question"])
            print("\\nQ:",c["question"])
            for i,h in enumerate(hits,1): print(i,h["chunk_id"],round(float(h["score"]),3),h["metadata"].get("title"))
        return
    recalls=[]; reciprocal=[]
    for c in judged:
        got=[x["chunk_id"] for x in search(c["question"])]
        rel=set(c["relevant_chunk_ids"]); recalls.append(len(set(got)&rel)/len(rel))
        ranks=[i+1 for i,x in enumerate(got) if x in rel]; reciprocal.append(1/min(ranks) if ranks else 0)
    print({"labelled_questions":len(judged),"recall_at_k":sum(recalls)/len(recalls),"mrr":sum(reciprocal)/len(reciprocal)})
if __name__=="__main__": main()
