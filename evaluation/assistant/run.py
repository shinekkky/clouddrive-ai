"""Assistant evaluation runner — reproducible, uses the real retrieval + answer path.

Retrieval recall and refusal/citation metrics are auto-computed; answer accuracy
is LLM-judged (never string matching). Results are versioned.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.ids import new_id
from backend.models.assistant import AssistantConversation
from backend.models.file import File, FileChunk
from backend.services import answer_service, embedding_service, llm_service
from evaluation.assistant.dataset import DATASET_VERSION, iter_cases
from evaluation.assistant.metrics import (
    citation_coverage,
    citation_precision,
    refusal_rates,
    retrieval_recall_at_k,
)
from retrieval.pipeline import SearchChunk, SearchDoc, retrieve


def _resolve_files(db: Session, user_id: str) -> dict[str, File]:
    files = db.scalars(select(File).where(File.user_id == user_id)).all()
    return {f.name: f for f in files}


def _retrieval_ranked(db: Session, user_id: str, query: str, embed) -> list[str]:
    files = list(db.scalars(select(File).where(File.user_id == user_id)).all())
    chunks_by_file: dict[str, list[FileChunk]] = {}
    for c in db.scalars(select(FileChunk).where(FileChunk.file_id.in_([f.id for f in files]))).all():
        chunks_by_file.setdefault(c.file_id, []).append(c)
    docs = [
        SearchDoc(
            file_id=f.id, name=f.name,
            chunks=[SearchChunk(chunk_index=c.chunk_index, text=c.text, embedding=c.embedding) for c in chunks_by_file.get(f.id, [])],
        )
        for f in files
    ]
    result = retrieve(query, docs, "rrf", embed=embed, top_k=10)
    return [h.file_id for h in result.hits]


def judge_accuracy(llm, query: str, expected: str, actual: str) -> dict:
    if not actual:
        return {"correct": False, "reason": "empty answer"}
    prompt = (
        f"问题：{query}\n参考答案：{expected}\n模型回答：{actual}\n\n"
        "模型回答是否在事实上与参考答案一致（允许表述不同，但事实要点不能错、不能编造）？"
    )
    try:
        result = llm.generate_json(
            [{"role": "user", "content": prompt}],
            system='只输出 JSON：{"correct": true/false, "reason": 简短理由}',
            max_tokens=300,
        )
        return {"correct": bool(result.get("correct")), "reason": str(result.get("reason", ""))}
    except Exception as exc:  # noqa: BLE001
        return {"correct": None, "reason": f"judge failed: {exc}"}


def run(db: Session, user_id: str, judge: bool = True) -> dict:
    embed = embedding_service.get_provider()
    llm = llm_service.get_llm() if judge else None
    files = _resolve_files(db, user_id)
    cases = iter_cases()

    results = []
    per_scenario: dict[str, dict] = {}
    should_refuse: list[bool] = []
    did_refuse: list[bool] = []
    ranked_records: list[tuple[list[str], list[str]]] = []
    cited_records: list[tuple[list[str], list[str]]] = []

    for case in cases:
        relevant_ids = [files[f].id for f in case.relevant_file_ids if f in files]
        ranked = _retrieval_ranked(db, user_id, case.query, embed)
        recall5 = retrieval_recall_at_k(ranked, relevant_ids, 5)
        ranked_records.append((ranked, relevant_ids))

        conv = AssistantConversation(id=new_id("eval_"), user_id=user_id, title="eval")
        db.add(conv)
        db.commit()
        ans = answer_service.answer(db, user_id, conv.id, case.query, None)
        # answer_service.answer doesn't know file_ids scope; it retrieves over all user files.

        cited_names = [c["file_name"] for c in ans.get("citations", [])]
        cited_files = [c["file_id"] for c in ans.get("citations", [])]
        cited_records.append((cited_files, relevant_ids))

        is_refusal = ans.get("status") == "refused"
        should_refuse.append(case.allow_refusal)
        did_refuse.append(is_refusal)

        accuracy = None
        if not is_refusal and case.expected_answer and llm is not None:
            accuracy = judge_accuracy(llm, case.query, case.expected_answer, ans.get("content") or "")

        row = {
            "case_id": case.case_id,
            "query": case.query,
            "scenario": case.scenario_type,
            "status": ans.get("status"),
            "recall@5": round(recall5, 3),
            "citations": cited_names,
            "expected_citations": case.expected_citations,
            "correct": accuracy["correct"] if accuracy else None,
            "allow_refusal": case.allow_refusal,
        }
        results.append(row)
        sc = per_scenario.setdefault(case.scenario_type, {"n": 0, "answered": 0, "correct_refuse": 0, "recall_sum": 0.0, "correct": 0, "judged": 0})
        sc["n"] += 1
        sc["recall_sum"] += recall5
        if is_refusal:
            if case.allow_refusal:
                sc["correct_refuse"] += 1
        else:
            sc["answered"] += 1
            if accuracy and accuracy["correct"] is True:
                sc["correct"] += 1
                sc["judged"] += 1
            elif accuracy:
                sc["judged"] += 1

    # Aggregate metrics.
    recalls = [r for r, _ in ranked_records]
    rels = [r for _, r in ranked_records]
    recall5_avg = sum(retrieval_recall_at_k(r, rel, 5) for r, rel in ranked_records) / len(ranked_records) if ranked_records else 0.0

    cited_precisions = [citation_precision(c, rel) for c, rel in cited_records if c]
    cited_coverages = [citation_coverage(c, rel) for c, rel in cited_records]
    cp = sum(cited_precisions) / len(cited_precisions) if cited_precisions else 0.0
    cc = sum(cited_coverages) / len(cited_coverages) if cited_coverages else 0.0

    ref_rates = refusal_rates(should_refuse, did_refuse)

    judged = [r for r in results if r["correct"] is not None]
    accuracy_rate = sum(1 for r in judged if r["correct"] is True) / len(judged) if judged else None

    failure_cases = [
        r for r in results
        if (r["allow_refusal"] and r["status"] != "refused") or (not r["allow_refusal"] and r["status"] == "refused") or r["recall@5"] == 0.0
    ]

    return {
        "dataset_version": DATASET_VERSION,
        "model": llm.model if llm else None,
        "executed_at": datetime.now(timezone.utc).isoformat(),
        "total_cases": len(results),
        "metrics": {
            "retrieval_recall@5": round(recall5_avg, 4),
            "correct_refusal_rate": ref_rates["correct_refusal_rate"],
            "false_refusal_rate": ref_rates["false_refusal_rate"],
            "citation_precision": round(cp, 4),
            "citation_coverage": round(cc, 4),
            "answer_accuracy": round(accuracy_rate, 4) if accuracy_rate is not None else None,
            "answer_accuracy_note": "LLM-judged" if accuracy_rate is not None else "needs human review (no LLM judge)",
        },
        "per_scenario": {
            k: {
                "n": v["n"],
                "answered": v["answered"],
                "avg_recall@5": round(v["recall_sum"] / v["n"], 4),
                "answer_accuracy": round(v["correct"] / v["judged"], 4) if v["judged"] else None,
            }
            for k, v in per_scenario.items()
        },
        "failure_cases": failure_cases,
        "results": results,
    }
