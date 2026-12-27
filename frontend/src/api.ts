export interface ParsedLine {
  text: string;
  type: "normal" | "header" | "collision" | "graphic" | "injection";
  flag_id?: string | null;
  note?: string | null;
}

export interface LayoutFlag {
  id: string;
  severity: "critical" | "warning";
  title: string;
  detail: string;
  penalty: number;
}

export interface AnalysisResponse {
  id: string;
  filename: string;
  overall_score: number;
  exact_pct: number;
  semantic_pct: number;
  layout_score: number;
  total_jd_skills: number;
  exact_matches: { canonical: string; matched_in_resume: string }[];
  semantic_matches: { canonical: string; resume_term: string; reason: string }[];
  missing_skills: string[];
  layout_flags: LayoutFlag[];
  ats_lines: ParsedLine[];
  redacted_text: string;
  pii: { email_count: number; phone_count: number; address_count: number; total: number };
  injection_found: boolean;
  rewrites: { id: string; original: string; template: string; placeholder: string; jd_tag: string }[];
  num_pages: number;
}

const API_BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export async function analyzeResume(
  jd: string,
  file: File | null,
  resumeText: string,
  onProgress: (msg: string) => void
): Promise<AnalysisResponse> {
  const form = new FormData();
  form.append("job_description", jd);
  if (file) form.append("resume_file", file);
  else form.append("resume_text", resumeText);

  const res = await fetch(`${API_BASE}/api/v1/analyze/stream`, {
    method: "POST",
    body: form,
  });

  if (!res.ok || !res.body) {
    throw new Error(`API error (${res.status}). Make sure uvicorn is running.`);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let finalData: AnalysisResponse | null = null;

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const events = buffer.split("\n\n");
    buffer = events.pop() || "";

    for (const evt of events) {
      if (!evt.startsWith("data: ")) continue;
      const payload = JSON.parse(evt.slice(6));
      if (payload.event === "progress") onProgress(payload.message);
      if (payload.event === "complete") finalData = payload.data;
    }
  }

  if (!finalData) throw new Error("No analysis returned from backend.");
  return finalData;
}