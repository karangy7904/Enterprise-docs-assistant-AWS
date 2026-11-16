import json
from app.agent.graph import ask

tests = [
    {
        "id": "TC-01",
        "category": "Direct Fact",
        "question": "What is the maximum continuous VPN session duration under Policy Version 1.4?"
    },
    {
        "id": "TC-02",
        "category": "Paraphrase",
        "question": "How long can a worker stay connected to the internal network remotely before being disconnected according to the 2024 security guidelines?"
    },
    {
        "id": "TC-03",
        "category": "Conflicting / Version-Sensitive Evidence",
        "question": "What is the mandatory password expiration period for employee accounts across company policies?"
    },
    {
        "id": "TC-04",
        "category": "Operational Troubleshooting",
        "question": "My API requests are returning HTTP 429 errors. How should client applications handle this?"
    },
    {
        "id": "TC-05",
        "category": "Unsupported / Out-of-Scope Fallback",
        "question": "What is the corporate pet policy and are emotional support animals allowed in company cafeterias?"
    }
]

results = []
for t in tests:
    res = ask(t["question"], session_id="enterprise-corpus")
    entry = {
        "id": t["id"],
        "category": t["category"],
        "question": t["question"],
        "status": res.get("status"),
        "answer": res.get("answer"),
        "citations": [{"chunk_id": c["chunk_id"], "title": c["title"], "excerpt": c.get("excerpt", "")} for c in res.get("citations", [])]
    }
    results.append(entry)
    print(f"=== {t['id']}: {t['category']} ===")
    print("Q:", t["question"])
    print("Status:", res.get("status"))
    print("Answer:\n", res.get("answer"))
    print("Citations:", [c["chunk_id"] for c in res.get("citations", [])])
    print("-" * 50)

with open("evaluation/demo_results.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2)

print("\nSaved evaluation/demo_results.json successfully!")
