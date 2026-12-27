import re
from app.models.schemas import ExactMatch, SemanticMatch

SKILL_DICTIONARY = [
    {"canonical": "Python", "aliases": ["python", "python3", "py"]},
    {"canonical": "TypeScript", "aliases": ["typescript", "ts"]},
    {"canonical": "JavaScript", "aliases": ["javascript", "js", "es6", "ecmascript"]},
    {"canonical": "React", "aliases": ["react", "react.js", "reactjs"]},
    {"canonical": "Next.js", "aliases": ["next.js", "nextjs"]},
    {"canonical": "FastAPI", "aliases": ["fastapi", "fast api"]},
    {"canonical": "Node.js", "aliases": ["node.js", "nodejs", "express", "express.js"]},
    {"canonical": "PostgreSQL", "aliases": ["postgresql", "postgres", "psql"]},
    {"canonical": "pgvector", "aliases": ["pgvector", "vector database", "vector db", "pinecone", "faiss"]},
    {"canonical": "Docker", "aliases": ["docker", "containerization", "containers", "docker compose"]},
    {"canonical": "Kubernetes", "aliases": ["kubernetes", "k8s"]},
    {"canonical": "PyTorch", "aliases": ["pytorch", "torch"]},
    {"canonical": "LangGraph", "aliases": ["langgraph", "langchain", "agentic workflow", "llm agents"]},
    {"canonical": "REST APIs", "aliases": ["rest api", "rest apis", "restful services", "restful apis", "rest"]},
    {"canonical": "GraphQL", "aliases": ["graphql"]},
    {"canonical": "Redis", "aliases": ["redis", "in-memory cache", "caching"]},
    {"canonical": "AWS", "aliases": ["aws", "amazon web services", "ec2", "s3", "lambda"]},
    {"canonical": "CI/CD", "aliases": ["ci/cd", "github actions", "jenkins", "gitlab ci"]},
    {"canonical": "Tailwind CSS", "aliases": ["tailwind", "tailwind css", "tailwindcss"]},
    {"canonical": "SQL", "aliases": ["sql", "sql queries", "relational database"]},
    {"canonical": "Git", "aliases": ["git", "github", "version control"]},
    {"canonical": "Machine Learning", "aliases": ["machine learning", "ml", "scikit-learn", "sklearn"]},
    {"canonical": "Deep Learning", "aliases": ["deep learning", "neural networks", "cnn", "transformers"]},
    {"canonical": "Pydantic", "aliases": ["pydantic", "pydantic v2", "schema validation"]},
    {"canonical": "Testing", "aliases": ["pytest", "jest", "vitest", "unit tests", "playwright", "cypress"]},
    {"canonical": "Accessibility", "aliases": ["accessibility", "a11y", "wcag", "aria"]},
    {"canonical": "Performance Optimization", "aliases": ["core web vitals", "lighthouse", "web performance", "latency optimization"]},
    {"canonical": "System Design", "aliases": ["system design", "distributed systems", "microservices"]},
]

SEMANTIC_BRIDGES = {
    "PostgreSQL": ["postgres", "psql", "relational database"],
    "REST APIs": ["restful services", "fastapi", "express.js", "http endpoints"],
    "pgvector": ["faiss", "pinecone", "vector embeddings", "cosine similarity"],
    "LangGraph": ["langchain", "multi-agent", "stateful llm"],
    "Kubernetes": ["docker", "docker compose", "containerization"],
    "CI/CD": ["github actions", "automated pipelines"],
    "Deep Learning": ["pytorch", "transformers", "neural networks"],
    "Testing": ["pytest", "jest", "unit tests"],
    "Accessibility": ["aria", "wcag", "screen reader"],
    "Performance Optimization": ["core web vitals", "lighthouse", "bundle splitting"],
}


def contains_term(text_lower: str, term: str) -> bool:
    escaped = re.escape(term.lower())
    return bool(re.search(rf"(^|[^a-z0-9+#.]){escaped}([^a-z0-9+#.]|$)", text_lower, re.IGNORECASE))


def match_skills(resume_text: str, jd_text: str) -> dict:
    r_lower = resume_text.lower()
    j_lower = jd_text.lower()

    jd_skills = []
    for skill in SKILL_DICTIONARY:
        matched_alias = next((a for a in skill["aliases"] if contains_term(j_lower, a)), None)
        if matched_alias:
            jd_skills.append({"canonical": skill["canonical"], "jd_term": matched_alias, "aliases": skill["aliases"]})

    exact_matches, semantic_matches, missing_skills = [], [], []

    for item in jd_skills:
        canon, jd_term = item["canonical"], item["jd_term"]
        if contains_term(r_lower, canon) or contains_term(r_lower, jd_term):
            exact_matches.append(
                ExactMatch(canonical=canon, matched_in_resume=canon if contains_term(r_lower, canon) else jd_term)
            )
        else:
            alias_hit = next((a for a in item["aliases"] if contains_term(r_lower, a)), None)
            bridge_hit = next((b for b in SEMANTIC_BRIDGES.get(canon, []) if contains_term(r_lower, b)), None)
            if alias_hit:
                semantic_matches.append(
                    SemanticMatch(canonical=canon, resume_term=alias_hit, reason=f'Alias: "{alias_hit}" -> "{canon}"')
                )
            elif bridge_hit:
                semantic_matches.append(
                    SemanticMatch(canonical=canon, resume_term=bridge_hit, reason=f'Adjacent: "{bridge_hit}" -> "{canon}"')
                )
            else:
                missing_skills.append(canon)

    total = len(jd_skills)
    exact_pct = round((len(exact_matches) / total) * 100) if total else 0
    semantic_pct = min(100, round(((len(exact_matches) + len(semantic_matches) * 0.78) / total) * 100)) if total else 0

    return {
        "total_jd_skills": total,
        "exact_matches": exact_matches,
        "semantic_matches": semantic_matches,
        "missing_skills": missing_skills,
        "exact_pct": exact_pct,
        "semantic_pct": semantic_pct,
    }