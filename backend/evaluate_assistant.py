"""Small hand-labelled document ranking check for the demonstration library."""
import json
from pathlib import Path
from .app.retrieval import Index

CASES = {
    "Outlook will not open": "KB-001",
    "My emails are stuck in Outbox": "KB-002",
    "Word says unlicensed product": "KB-003",
    "Nobody hears me in Teams": "KB-004",
    "How do I reset a forgotten password?": "KB-005",
    "Account locked after too many tries": "KB-006",
    "MFA notifications have stopped arriving": "KB-007",
    "Domain controller unavailable at login": "KB-008",
    "New AD group membership is missing": "KB-009",
    "I cannot access my shared folder": "KB-010",
    "My mapped drive is gone": "KB-011",
    "OneDrive files have red crosses": "KB-012",
    "My Wi-Fi keeps disconnecting": "KB-013",
    "No web access over Ethernet": "KB-014",
    "I am unable to connect to the VPN": "KB-015",
    "My print jobs stay queued": "KB-016",
    "Printer has a paper jam": "KB-017",
    "Installing software requires administrator privileges": "KB-018",
    "How can I troubleshoot a slow computer?": "KB-019",
    "Windows update keeps failing": "KB-020",
    "Second screen has no signal": "KB-021",
    "My laptop battery won't charge": "KB-022",
    "Is this suspicious email phishing?": "KB-023",
    "How do I escalate an unresolved ticket?": "KB-024",
}
UNRELATED = ["How do I bake banana bread?", "Who won the football match?",
             "What is the capital of Peru?", "How should I water my orchids?", "Write a poem about the sea"]


def evaluate(index,k=3):
    results = []
    for question,expected in CASES.items():
        ids = [h["id"] for h in index.search(question,k)]
        rank = ids.index(expected)+1 if expected in ids else None
        results.append(dict(question=question,expected=expected,ids=ids,rank=rank))
    n = len(results)
    hits = sum(bool(r["rank"]) for r in results)
    return {**index.status(),"k":k,"hit_rate":hits/n,"precision_at_k":hits/(k*n),
            "mrr":sum(1/r["rank"] for r in results if r["rank"])/n,
            "unrelated_matches":{q:[h["id"] for h in index.search(q,k)] for q in UNRELATED},
            "queries":results}


if __name__=="__main__":
    result = evaluate(Index())
    Path(__file__).with_name("knowledge").joinpath("evaluation.json").write_text(
        json.dumps(result,indent=2)+"\n",encoding="utf8")
    print({k:v for k,v in result.items() if k!="queries"})
    print([r for r in result["queries"] if r["rank"]!=1])
