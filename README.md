# ResumeXRay — AI Resume Analyzer & ATS X-Ray Matcher

A hybrid deterministic + LangGraph AI resume analyzer that inspects how ATS parsers read PDF/DOCX resumes, redacts PII before LLM calls, matches skills against a job description, and generates evidence-locked [X%] bullet rewrites.

- **Live Demo:** https://resumexray-psi.vercel.app
- **Backend API:** https://resumexray-fhq2.onrender.com/docs
- **Stack:** FastAPI, LangGraph, Gemini API, PyMuPDF, React, TypeScript, Tailwind CSS

## Local Setup
1. Backend: cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload
2. Frontend: cd frontend && npm install && npm run dev

**Live Demo:** https://resumexray-psi.vercel.app

> **Note:** The backend runs on Render's free tier and spins down after inactivity. The very first analysis may take ~50 seconds while the server wakes up—subsequent requests respond immediately.
