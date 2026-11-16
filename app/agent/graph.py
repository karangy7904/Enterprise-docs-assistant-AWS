from typing import TypedDict
from langgraph.graph import StateGraph, END
from langchain_aws import ChatBedrockConverse
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from app import config
from app.pipeline.opensearch_store import search

class RAGState(TypedDict, total=False):
    question: str
    session_id: str
    evidence: list[dict]
    answer: str
    status: str
    citations: list[dict]
    conflict_note: str

llm = ChatBedrockConverse(model=config.CHAT_MODEL, region_name=config.AWS_REGION, temperature=0)
prompt = ChatPromptTemplate.from_messages([
("system", "You are an enterprise documentation assistant. Use ONLY the supplied evidence. If the evidence does not support an answer, say you cannot find it. Do not use outside knowledge. Compare versions, dates, environments and numeric values. If sources materially disagree, explicitly explain the disagreement and do not silently choose one. Cite each factual paragraph using exact chunk IDs in square brackets, e.g. [abc-1]. Keep the answer concise.\n\nEVIDENCE:\n{context}"),
("human", "Question: {question}")])
chain = prompt | llm | StrOutputParser()

def retrieve(s):
    session_id = s.get("session_id")
    return {"evidence": search(s["question"], session_id=session_id)}

def assess(s):
    ev = s.get("evidence", [])
    if not ev or max(float(x.get("score", 0)) for x in ev) < config.MIN_SCORE:
        return {"status": "not_found"}
    return {"status": "candidate"}

def route(s):
    return "generate" if s.get("status") == "candidate" else "fallback"

def generate(s):
    ev = s["evidence"]
    context = "\n\n".join(f"[{x['chunk_id']}] Source: {x['metadata'].get('title')} | URL: {x['metadata'].get('source_url')} | Page: {x['metadata'].get('page')} | Version: {x['metadata'].get('version')}\n{x['text']}" for x in ev)
    answer = chain.invoke({"context": context, "question": s["question"]})
    citations = []
    for x in ev:
        if f"[{x['chunk_id']}]" in answer:
            citations.append({
                "chunk_id": x["chunk_id"],
                "title": x["metadata"].get("title"),
                "source_url": x["metadata"].get("source_url"),
                "page": x["metadata"].get("page"),
                "excerpt": x["text"][:500],
                "raw_s3_uri": x["metadata"].get("raw_s3_uri")
            })
    if not citations:
        return {
            "answer": "I found potentially relevant passages, but could not verify a citation-backed answer. Please refine the question or add a more authoritative source.",
            "citations": [],
            "status": "not_found"
        }
    return {"answer": answer, "citations": citations, "status": "answered"}

def fallback(s):
    if s.get("session_id") and s.get("session_id") != "default":
        msg = "I couldn't find sufficient evidence in the documents uploaded for this session. Please upload a document or provide an authorized source URL in the tabs above to begin."
    else:
        msg = "I couldn't find sufficient evidence in the indexed documents to answer that. Try adding the relevant manual/FAQ or clarifying the product version, account type or environment."
    return {"answer": msg, "citations": [], "status": "not_found"}

b = StateGraph(RAGState)
b.add_node("retrieve", retrieve)
b.add_node("assess", assess)
b.add_node("generate", generate)
b.add_node("fallback", fallback)
b.set_entry_point("retrieve")
b.add_edge("retrieve", "assess")
b.add_conditional_edges("assess", route, {"generate": "generate", "fallback": "fallback"})
b.add_edge("generate", END)
b.add_edge("fallback", END)
rag_app = b.compile()

def ask(question: str, session_id: str = None):
    if not question.strip():
        raise ValueError("Question cannot be empty")
    return rag_app.invoke({"question": question, "session_id": session_id})
