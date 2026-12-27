import { useState } from "react";
import { Upload, ArrowLeft, ArrowRight, Copy, Check } from "lucide-react";
import { analyzeResume, type AnalysisResponse } from "./api";

const DEFAULT_JD = `We are looking for an AI/ML Engineer to build production LLM pipelines.
Requirements:
- Strong Python, PyTorch, and Deep Learning fundamentals
- Hands-on experience with LangGraph and Pydantic schema validation
- Backend API development with FastAPI and REST APIs
- Vector search using PostgreSQL and pgvector
- Deployment with Docker, Kubernetes, and CI/CD (GitHub Actions)
- Automated testing with pytest`;

export default function App() {
  const [step, setStep] = useState<1 | 2>(1);
  const [inputTab, setInputTab] = useState<"upload" | "paste">("upload");
  const [file, setFile] = useState<File | null>(null);
  const [resumeText, setResumeText] = useState("");
  const [jdText, setJdText] = useState(DEFAULT_JD);
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  const [result, setResult] = useState<AnalysisResponse | null>(null);
  const [viewMode, setViewMode] = useState<"ats" | "pii">("ats");
  const [rightTab, setRightTab] = useState<"keywords" | "redflags" | "rewrites">("keywords");
  const [metrics, setMetrics] = useState<Record<string, string>>({});
  const [copiedId, setCopiedId] = useState<string | null>(null);

  async function handleAnalyze() {
    setError("");
    if (!file && !resumeText.trim()) {
      setError("Upload a PDF/DOCX/TXT resume or paste text first.");
      return;
    }
    if (!jdText.trim()) {
      setError("Paste a target job description.");
      return;
    }
    setLoading(true);
    setStatus("Starting pipeline...");
    try {
      const data = await analyzeResume(jdText, inputTab === "upload" ? file : null, resumeText, setStatus);
      setResult(data);
      setStep(2);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to analyze resume.");
    } finally {
      setLoading(false);
      setStatus("");
    }
  }

  function handleCopy(id: string, template: string) {
    const val = (metrics[id] || "").trim() || "[X%]";
    navigator.clipboard.writeText(template.replace("{metric}", val));
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 1500);
  }

  return (
    <div className="min-h-screen flex flex-col bg-slate-50 text-slate-900">
      <header className="bg-white border-b border-slate-200">
        <div className="max-w-6xl mx-auto px-5 h-14 flex items-center justify-between">
          <button onClick={() => setStep(1)} className="flex items-center gap-2 font-semibold text-sm">
            <span className="w-6 h-6 rounded-md bg-slate-900 text-white flex items-center justify-center text-xs font-bold">
              R
            </span>
            ResumeXRay
          </button>
          <span className="text-xs text-slate-500">FastAPI + LangGraph</span>
        </div>
      </header>

      {step === 1 ? (
        <main className="flex-1 w-full max-w-2xl mx-auto px-4 py-12">
          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
            <div className="px-8 pt-7 pb-6 border-b border-slate-200">
              <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">Free ATS Resume Checker</h1>
              <p className="mt-2 text-sm text-slate-600 leading-relaxed">
                See exactly what an ATS parser extracts, check keyword alignment against a job description, and spot hidden layout breaks.
              </p>
            </div>

            <div className="px-8 py-6 space-y-6">
              <div>
                <div className="flex justify-between text-xs font-medium text-slate-600 mb-2">
                  <span>Step 1 of 2</span>
                  <span className="text-slate-400">Upload or paste resume</span>
                </div>
                <div className="h-2 rounded-full bg-slate-100 overflow-hidden">
                  <div className="h-full w-1/2 rounded-full bg-gradient-to-r from-blue-600 to-teal-500" />
                </div>
              </div>

              <div>
                <div className="grid grid-cols-2 border-b border-slate-200 text-sm font-medium mb-4">
                  <button
                    onClick={() => setInputTab("upload")}
                    className={`pb-2.5 border-b-2 transition ${inputTab === "upload" ? "border-slate-900 text-slate-900" : "border-transparent text-slate-500"}`}
                  >
                    Upload your resume
                  </button>
                  <button
                    onClick={() => setInputTab("paste")}
                    className={`pb-2.5 border-b-2 transition ${inputTab === "paste" ? "border-slate-900 text-slate-900" : "border-transparent text-slate-500"}`}
                  >
                    Paste your resume
                  </button>
                </div>

                {inputTab === "upload" ? (
                  <div className="rounded-xl border border-dashed border-slate-300 hover:border-blue-500 bg-slate-50/50 p-6 text-center transition">
                    <p className="text-xs text-slate-500 mb-3">Accepted formats: PDF, DOCX, TXT, MD</p>
                    <label className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg text-sm font-medium text-blue-600 bg-white border border-blue-500 hover:bg-blue-50 cursor-pointer transition">
                      <Upload className="w-4 h-4" />
                      {file ? file.name : "Upload file"}
                      <input
                        type="file"
                        accept=".pdf,.docx,.txt,.md"
                        className="hidden"
                        onChange={(e) => setFile(e.target.files?.[0] || null)}
                      />
                    </label>
                  </div>
                ) : (
                  <textarea
                    rows={6}
                    value={resumeText}
                    onChange={(e) => setResumeText(e.target.value)}
                    placeholder="Paste your resume text here..."
                    className="w-full rounded-lg border border-slate-300 p-3 text-xs font-mono focus:outline-none focus:border-blue-600"
                  />
                )}
              </div>

              <div>
                <label className="block text-sm font-semibold mb-1.5">Target job description</label>
                <textarea
                  rows={4}
                  value={jdText}
                  onChange={(e) => setJdText(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 p-3 text-xs focus:outline-none focus:border-blue-600"
                />
              </div>

              {error && <p className="text-xs text-rose-600 font-medium">{error}</p>}
              {status && <p className="text-xs text-blue-600 font-mono">{status}</p>}

              <button
                onClick={handleAnalyze}
                disabled={loading}
                className="inline-flex items-center gap-2 px-6 py-2.5 rounded-lg text-sm font-semibold bg-slate-900 hover:bg-slate-800 disabled:opacity-50 text-white transition"
              >
                {loading ? "Analyzing..." : "Analyze resume"}
                <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        </main>
      ) : result && (
        <main className="flex-1 w-full max-w-6xl mx-auto px-4 py-6 space-y-5">
          <div className="flex items-center justify-between flex-wrap gap-3">
            <button onClick={() => setStep(1)} className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-600 hover:text-slate-900">
              <ArrowLeft className="w-3.5 h-3.5" /> Check another resume
            </button>
            <span className="text-xs font-mono text-slate-500">{result.filename} · {result.num_pages}p</span>
          </div>

          <section className="bg-white rounded-xl border border-slate-200 p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="flex items-center gap-4">
              <div className="w-16 h-16 rounded-xl bg-slate-50 border border-slate-200 flex flex-col items-center justify-center">
                <span className="text-2xl font-bold leading-none">{result.overall_score}</span>
                <span className="text-[10px] font-mono text-slate-400 mt-1">/100</span>
              </div>
              <div>
                <h2 className="text-base font-bold">{result.filename}</h2>
                <p className="text-xs text-slate-500">Step 2 of 2 — Deterministic keywords, semantic match & ATS layout</p>
              </div>
            </div>
            <div className="grid grid-cols-3 gap-6 text-xs md:min-w-[300px]">
              <div>
                <div className="flex justify-between mb-1"><span className="text-slate-500">Exact</span><span className="font-semibold">{result.exact_pct}%</span></div>
                <div className="h-1.5 bg-slate-100 rounded-full overflow-hidden"><div className="h-full bg-emerald-600" style={{ width: `${result.exact_pct}%` }} /></div>
              </div>
              <div>
                <div className="flex justify-between mb-1"><span className="text-slate-500">Semantic</span><span className="font-semibold">{result.semantic_pct}%</span></div>
                <div className="h-1.5 bg-slate-100 rounded-full overflow-hidden"><div className="h-full bg-blue-600" style={{ width: `${result.semantic_pct}%` }} /></div>
              </div>
              <div>
                <div className="flex justify-between mb-1"><span className="text-slate-500">Layout</span><span className="font-semibold">{result.layout_score}%</span></div>
                <div className="h-1.5 bg-slate-100 rounded-full overflow-hidden"><div className="h-full bg-amber-500" style={{ width: `${result.layout_score}%` }} /></div>
              </div>
            </div>
          </section>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
            <section className="lg:col-span-7 bg-white rounded-xl border border-slate-200 overflow-hidden">
              <div className="px-4 py-3 border-b border-slate-200 flex items-center justify-between">
                <h3 className="text-sm font-semibold">ATS X-Ray Stream</h3>
                <div className="inline-flex rounded-lg bg-slate-100 p-0.5 text-xs">
                  <button onClick={() => setViewMode("ats")} className={`px-2.5 py-1 rounded-md ${viewMode === "ats" ? "bg-white font-medium shadow-sm" : "text-slate-500"}`}>
                    ATS Stream
                  </button>
                  <button onClick={() => setViewMode("pii")} className={`px-2.5 py-1 rounded-md ${viewMode === "pii" ? "bg-white font-medium shadow-sm" : "text-slate-500"}`}>
                    PII Safe ({result.pii.total})
                  </button>
                </div>
              </div>
              <div className="bg-slate-900 text-slate-200 p-4 font-mono text-xs min-h-[460px] max-h-[640px] overflow-y-auto space-y-1">
                {viewMode === "ats" ? (
                  result.ats_lines.map((ln, i) => (
                    <div
                      key={i}
                      className={`px-2 py-0.5 rounded-r ${
                        ln.type === "collision"
                          ? "bg-amber-500/15 border-l-2 border-amber-400"
                          : ln.type === "injection"
                          ? "bg-rose-500/15 border-l-2 border-rose-400"
                          : ""
                      }`}
                    >
                      <span className="text-slate-500 mr-3 select-none">{String(i + 1).padStart(2, "0")}</span>
                      <span>{ln.text}</span>
                      {ln.note && <div className="text-[10px] text-amber-300 mt-0.5">[{ln.type.toUpperCase()}] {ln.note}</div>}
                    </div>
                  ))
                ) : (
                  <pre className="whitespace-pre-wrap">{result.redacted_text}</pre>
                )}
              </div>
            </section>

            <section className="lg:col-span-5 bg-white rounded-xl border border-slate-200 overflow-hidden">
              <div className="grid grid-cols-3 border-b border-slate-200 text-xs font-medium bg-slate-50/60">
                {(["keywords", "redflags", "rewrites"] as const).map((t) => (
                  <button
                    key={t}
                    onClick={() => setRightTab(t)}
                    className={`py-3 border-b-2 capitalize transition ${rightTab === t ? "border-slate-900 text-slate-900 bg-white" : "border-transparent text-slate-500"}`}
                  >
                    {t === "redflags" ? `Red Flags (${result.layout_flags.length})` : t}
                  </button>
                ))}
              </div>

              <div className="p-4 space-y-4 text-xs max-h-[640px] overflow-y-auto">
                {rightTab === "keywords" && (
                  <>
                    <div>
                      <div className="font-semibold mb-2">Exact matches ({result.exact_matches.length})</div>
                      <div className="flex flex-wrap gap-1.5">
                        {result.exact_matches.map((m) => (
                          <span key={m.canonical} className="px-2 py-1 rounded bg-emerald-50 text-emerald-800 border border-emerald-200">{m.canonical}</span>
                        ))}
                      </div>
                    </div>
                    <div>
                      <div className="font-semibold mb-2">Semantic bridges ({result.semantic_matches.length})</div>
                      <div className="space-y-1">
                        {result.semantic_matches.map((m) => (
                          <div key={m.canonical} className="px-2.5 py-1.5 rounded bg-blue-50 text-blue-900 border border-blue-200 font-mono">
                            {m.resume_term} -&gt; {m.canonical}
                          </div>
                        ))}
                      </div>
                    </div>
                    <div>
                      <div className="font-semibold mb-2">Missing ({result.missing_skills.length})</div>
                      <div className="flex flex-wrap gap-1.5">
                        {result.missing_skills.map((s) => (
                          <span key={s} className="px-2 py-1 rounded bg-rose-50 text-rose-800 border border-rose-200">{s}</span>
                        ))}
                      </div>
                    </div>
                  </>
                )}

                {rightTab === "redflags" && (
                  result.layout_flags.length ? result.layout_flags.map((f) => (
                    <div key={f.id} className="p-3 rounded-lg border border-slate-200">
                      <div className="flex justify-between font-semibold">
                        <span>{f.title}</span>
                        <span className="text-rose-600 font-mono">-{f.penalty} pts</span>
                      </div>
                      <p className="text-slate-600 mt-1 leading-relaxed">{f.detail}</p>
                    </div>
                  )) : <p className="text-slate-500">No layout issues detected.</p>
                )}

                {rightTab === "rewrites" && result.rewrites.map((rw) => {
                  const val = metrics[rw.id] || "";
                  return (
                    <div key={rw.id} className="p-3 rounded-lg border border-slate-200 space-y-2">
                      <div className="flex justify-between items-center">
                        <span className="font-mono text-[11px] text-slate-500">{rw.jd_tag}</span>
                        <button
                          onClick={() => handleCopy(rw.id, rw.template)}
                          className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-slate-900 text-white text-[11px]"
                        >
                          {copiedId === rw.id ? <Check className="w-3 h-3" /> : <Copy className="w-3 h-3" />}
                          {copiedId === rw.id ? "Copied" : "Copy"}
                        </button>
                      </div>
                      <div className="bg-rose-50/60 text-slate-600 px-2 py-1 rounded">- {rw.original}</div>
                      <div className="bg-emerald-50/60 text-slate-900 px-2 py-1 rounded">
                        + {rw.template.replace("{metric}", val.trim() || "[X%]")}
                      </div>
                      <input
                        type="text"
                        value={val}
                        onChange={(e) => setMetrics({ ...metrics, [rw.id]: e.target.value })}
                        placeholder={`Fill [X%] (${rw.placeholder})`}
                        className="w-full rounded border border-slate-200 px-2 py-1 text-xs"
                      />
                    </div>
                  );
                })}
              </div>
            </section>
          </div>
        </main>
      )}
    </div>
  );
}