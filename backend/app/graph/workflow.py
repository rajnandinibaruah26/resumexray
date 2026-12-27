import json
import uuid
from typing import TypedDict

from app.config import settings
from app.models.schemas import AnalysisResponse, BulletRewrite
from app.services.guardrails import detect_prompt_injection, redact_pii
from app.services.matcher import match_skills
from app.services.parser import parse_plain_text, parse_uploaded_file


class AnalyzerState(TypedDict, total=False):
    analysis_id: str
    filename: str
    file_bytes: bytes | None
    resume_text: str
    job_description: str
    parsed_lines: list
    layout_flags: list
    num_pages: int
    redacted_text: str
    pii: dict
    injection_found: bool
    match_result: dict
    rewrites: list[BulletRewrite]
    final_response: AnalysisResponse


def _fallback_rewrites(redacted_text: str) -> list[BulletRewrite]:
    lines = [ln.strip() for ln in redacted_text.splitlines() if ln.strip()]
    bullets = [ln.lstrip("-•* ").strip() for ln in lines if ln.startswith(("-", "•", "*")) or len(ln) > 55][:3]
    if not bullets:
        return [
            BulletRewrite(
                id="rw-1",
                original="Add bullet points describing your projects or experience.",
                template="Engineered core feature aligned with target role requirements, improving key metric by {metric}.",
                placeholder="e.g. 30%",
                jd_tag="Impact / Metrics",
            )
        ]
    return [
        BulletRewrite(
            id=f"rw-{i+1}",
            original=b,
            template=f"Engineered and delivered {b.rstrip('.')}, achieving {{metric}} measurable improvement aligned with target JD requirements.",
            placeholder="e.g. 35% faster latency",
            jd_tag="Impact / Metrics",
        )
        for i, b in enumerate(bullets)
    ]


def _gemini_rewrites(redacted_text: str, jd: str) -> list[BulletRewrite]:
    if not settings.gemini_api_key:
        return _fallback_rewrites(redacted_text)
    try:
        from google import genai

        client = genai.Client(api_key=settings.gemini_api_key)
        prompt = (
            "You are a technical resume critic. Pick up to 3 weak bullets from the PII-redacted resume below "
            "and rewrite each to align with the job description. NEVER invent numbers—always use {metric} "
            "where a real metric belongs. Return ONLY a JSON array of objects with keys: "
            "id, original, template, placeholder, jd_tag.\n\n"
            f"JOB DESCRIPTION:\n{jd[:2000]}\n\nRESUME:\n{redacted_text[:4000]}"
        )
        resp = client.models.generate_content(model=settings.gemini_model, contents=prompt)
        raw = (resp.text or "").strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        parsed = json.loads(raw)
        return [BulletRewrite.model_validate(item) for item in parsed[:3]]
    except Exception:
        return _fallback_rewrites(redacted_text)


def node_parse(state: AnalyzerState) -> AnalyzerState:
    if state.get("file_bytes") is not None:
        res = parse_uploaded_file(state["filename"], state["file_bytes"])
    else:
        res = parse_plain_text(state.get("resume_text", ""))
    return {
        "resume_text": res.raw_text,
        "parsed_lines": res.ats_lines,
        "layout_flags": res.layout_flags,
        "num_pages": res.num_pages,
    }


def node_guardrails(state: AnalyzerState) -> AnalyzerState:
    redacted, pii = redact_pii(state["resume_text"])
    injection = detect_prompt_injection(state["resume_text"])
    return {"redacted_text": redacted, "pii": pii, "injection_found": injection}


def node_match(state: AnalyzerState) -> AnalyzerState:
    return {"match_result": match_skills(state["resume_text"], state["job_description"])}


def node_critic(state: AnalyzerState) -> AnalyzerState:
    return {"rewrites": _gemini_rewrites(state["redacted_text"], state["job_description"])}


def node_format(state: AnalyzerState) -> AnalyzerState:
    m = state["match_result"]
    flags = state["layout_flags"]
    layout_score = max(35, 100 - sum(f.penalty for f in flags))
    overall = (
        round(m["exact_pct"] * 0.45 + m["semantic_pct"] * 0.30 + layout_score * 0.25)
        if m["total_jd_skills"] > 0
        else round(layout_score * 0.5 + 30)
    )
    response = AnalysisResponse(
        id=state["analysis_id"],
        filename=state["filename"],
        overall_score=min(100, max(0, overall)),
        exact_pct=m["exact_pct"],
        semantic_pct=m["semantic_pct"],
        layout_score=layout_score,
        total_jd_skills=m["total_jd_skills"],
        exact_matches=m["exact_matches"],
        semantic_matches=m["semantic_matches"],
        missing_skills=m["missing_skills"],
        layout_flags=flags,
        ats_lines=state["parsed_lines"],
        redacted_text=state["redacted_text"],
        pii=state["pii"],
        injection_found=state["injection_found"],
        rewrites=state["rewrites"],
        num_pages=state["num_pages"],
    )
    return {"final_response": response}


def run_pipeline(filename: str, job_description: str, file_bytes: bytes | None = None, resume_text: str = "") -> AnalysisResponse:
    state: AnalyzerState = {
        "analysis_id": str(uuid.uuid4()),
        "filename": filename,
        "file_bytes": file_bytes,
        "resume_text": resume_text,
        "job_description": job_description,
    }
    try:
        from langgraph.graph import END, START, StateGraph

        builder = StateGraph(AnalyzerState)
        builder.add_node("parse", node_parse)
        builder.add_node("guardrails", node_guardrails)
        builder.add_node("match", node_match)
        builder.add_node("critic", node_critic)
        builder.add_node("format", node_format)
        builder.add_edge(START, "parse")
        builder.add_edge("parse", "guardrails")
        builder.add_edge("guardrails", "match")
        builder.add_edge("match", "critic")
        builder.add_edge("critic", "format")
        builder.add_edge("format", END)
        return builder.compile().invoke(state)["final_response"]
    except ImportError:
        for fn in (node_parse, node_guardrails, node_match, node_critic, node_format):
            state.update(fn(state))
        return state["final_response"]


def stream_pipeline(filename: str, job_description: str, file_bytes: bytes | None = None, resume_text: str = ""):
    state: AnalyzerState = {
        "analysis_id": str(uuid.uuid4()),
        "filename": filename,
        "file_bytes": file_bytes,
        "resume_text": resume_text,
        "job_description": job_description,
    }
    steps = [
        ("parse", "Parsing document layout...", node_parse),
        ("guardrails", "Redacting PII & scanning guardrails...", node_guardrails),
        ("match", "Matching JD keywords & semantic skills...", node_match),
        ("critic", "Generating evidence-locked rewrites...", node_critic),
        ("format", "Validating structured JSON output...", node_format),
    ]
    for step_id, message, fn in steps:
        yield {"event": "progress", "step": step_id, "message": message}
        state.update(fn(state))
    yield {"event": "complete", "data": state["final_response"].model_dump()}