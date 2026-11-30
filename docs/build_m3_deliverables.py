"""Build Milestone 3 Final Project Report (9 Chapters + Prompt Sheets) and 16:9 Presentation Slides PDF."""

from __future__ import annotations

import base64
import html
import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CHROME_EXE = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
EDGE_EXE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

PROTO_URL = "https://assessmate-pe-b65-48-ievwpkiytzlhkjngeyagn9.streamlit.app/"
REPO_URL = "https://github.com/jayantkriplani0-crypto/AssessMate-PE-B65-48"
REEL_URL = "https://drive.google.com/file/d/12TF8VMWENLZ4jR9CT6AiHK__72HW8tvJ/view?usp=sharing"


def esc(val: Any) -> str:
    return html.escape(str(val), quote=True)


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def parse_prompt_md(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    m = re.search(r"## System Prompt\s*\n(.*?)\n## User Prompt Template\s*\n(.*)\Z", text, flags=re.DOTALL)
    sys_p = m.group(1).strip() if m else ""
    usr_p = m.group(2).strip() if m else text.strip()
    meta: dict[str, str] = {"system": sys_p, "user": usr_p, "raw": text}
    for line in text.splitlines():
        kv = re.match(r"^- \*\*(.+?):\*\*\s*(.+)$", line.strip())
        if kv:
            meta[kv.group(1).strip()] = kv.group(2).strip()
    return meta


def data_uri(path: Path) -> str:
    mime = "image/svg+xml" if path.suffix.lower() == ".svg" else "image/png"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def render_pdf(html_str: str, out_paths: list[Path]) -> None:
    browser = CHROME_EXE if CHROME_EXE.exists() else EDGE_EXE
    tmp_html = ROOT / "docs" / f"_tmp_{out_paths[0].stem}.html"
    tmp_html.write_text(html_str, encoding="utf-8")
    try:
        with tempfile.TemporaryDirectory() as prof:
            subprocess.run(
                [
                    str(browser),
                    "--headless=new",
                    "--disable-gpu",
                    f"--user-data-dir={prof}",
                    "--no-pdf-header-footer",
                    f"--print-to-pdf={out_paths[0]}",
                    tmp_html.as_uri(),
                ],
                check=True,
            )
        pdf_bytes = out_paths[0].read_bytes()
        for extra in out_paths[1:]:
            extra.parent.mkdir(parents=True, exist_ok=True)
            extra.write_bytes(pdf_bytes)
    finally:
        tmp_html.unlink(missing_ok=True)


def prompt_sheet_block(pid: str, title: str, step: str, md_path: Path, vars_desc: str, sample_in: str, sample_out: str) -> str:
    d = parse_prompt_md(md_path)
    return f"""
    <div class="card-block">
      <h4 class="prompt-title">Final Prompt Sheet — {esc(pid)}: {esc(title)}</h4>
      <table>
        <tr><th style="width:24%;">Attribute</th><th>Specification</th></tr>
        <tr><td><strong>Prompt ID &amp; Name</strong></td><td>{esc(pid)} — {esc(title)}</td></tr>
        <tr><td><strong>Workflow Step</strong></td><td>{esc(step)}</td></tr>
        <tr><td><strong>Purpose</strong></td><td>{esc(d.get('Purpose', ''))}</td></tr>
        <tr><td><strong>Tool &amp; Model</strong></td><td>{esc(d.get('Tool and Model', 'Gemini Flash-Lite (gemini-flash-lite-latest / gemini-3.5-flash-lite)'))}</td></tr>
        <tr><td><strong>Parameters / Settings</strong></td><td>{esc(d.get('Settings', 'default'))}</td></tr>
        <tr><td><strong>Few-Shot Examples</strong></td><td>{esc(d.get('Number of Examples Included', '0'))}</td></tr>
        <tr><td><strong>Output Schema Format</strong></td><td>Strict machine-readable JSON (enforced via <code>responseMimeType="application/json"</code>)</td></tr>
        <tr><td><strong>Template Variables</strong></td><td>{esc(vars_desc)}</td></tr>
      </table>
      <p><strong>System Prompt (Verbatim):</strong></p>
      <pre>{esc(d['system'])}</pre>
      <p><strong>User Prompt Template (Verbatim):</strong></p>
      <pre>{esc(d['user'])}</pre>
      <p><strong>Representative Sample Run (Real Test 1 Input &amp; Actual Model Output):</strong></p>
      <pre>INPUT:\n{esc(sample_in)}\n\nACTUAL OUTPUT:\n{esc(sample_out)}</pre>
    </div>
    """


def build_final_report() -> str:
    test_results: list[dict[str, Any]] = load_json(ROOT / "test-data" / "test_results.json")
    v1_eval = load_json(ROOT / "test-data" / "v1_baseline_eval.json")
    v2_eval = load_json(ROOT / "test-data" / "v2_eval.json")
    v3_eval = load_json(ROOT / "test-data" / "v3_eval.json")

    t_map = {r["test_no"]: r for r in test_results}
    t1_fr = t_map[1]["full_response"]
    t10_fr = t_map[10]["full_response"]
    t13_fr = t_map[13]["full_response"]

    p1_in = "Topic: Binary Search Trees: deletion and inorder traversal | Bloom: Apply | Type: Short Answer | 2 x 5 Marks | RAG Chunk: CS-DSA-01"
    p1_out = json.dumps(t1_fr["p1_output"], indent=2)
    p2_in = "Questions JSON (Q1, Q2 from P1) | Bloom: Apply | Target Marks: 5 | RAG Chunk: CS-DSA-01"
    p2_out = json.dumps(t1_fr["p2_output"], indent=2)[:1500]
    p3_in = "Combined Package JSON (Q1, Q2 + Model Answers + Rubrics) | Target Bloom: Apply | Marks: 5"
    p3_out = json.dumps(t1_fr["p3_output"], indent=2)[:1500]

    ps1 = prompt_sheet_block(
        "P1",
        "Exam Question Generator",
        "Step 1 of 3 (post Module 1 Input Validation & TF-IDF RAG Retrieval)",
        ROOT / "prompts" / "final" / "P1_question_generator.md",
        "{syllabus_excerpt}, {topic}, {learning_outcome}, {bloom_level}, {difficulty}, {question_type}, {num_questions}, {marks_per_question}, {constraints}",
        p1_in,
        p1_out,
    )
    ps2 = prompt_sheet_block(
        "P2",
        "Answer Key & Exact-Sum Marking Scheme Generator",
        "Step 2 of 3",
        ROOT / "prompts" / "final" / "P2_answer_key_rubric.md",
        "{syllabus_excerpt}, {bloom_level}, {marks_per_question}, {questions_json}",
        p2_in,
        p2_out,
    )
    ps3 = prompt_sheet_block(
        "P3",
        "Independent Quality Check Reviewer & Revision Engine",
        "Step 3 of 3 (Independent moderation critic)",
        ROOT / "prompts" / "final" / "P3_quality_reviewer.md",
        "{syllabus_excerpt}, {topic}, {bloom_level}, {difficulty}, {marks_per_question}, {package_json}",
        p3_in,
        p3_out,
    )

    d1 = data_uri(ROOT / "docs" / "diagrams" / "01_prompt_workflow.svg")
    d2 = data_uri(ROOT / "docs" / "diagrams" / "02_task_decomposition.svg")
    d3 = data_uri(ROOT / "docs" / "diagrams" / "03_io_flow.svg")
    d4 = data_uri(ROOT / "docs" / "diagrams" / "04_system_architecture.svg")
    d5 = data_uri(ROOT / "docs" / "diagrams" / "05_rag_pipeline.svg")

    sc1 = data_uri(ROOT / "docs" / "screenshots" / "test1_normal.png")
    sc10 = data_uri(ROOT / "docs" / "screenshots" / "test10_edge_revise.png")
    sc11 = data_uri(ROOT / "docs" / "screenshots" / "test11_invalid_reject.png")
    sc_repo = data_uri(ROOT / "docs" / "screenshots" / "repo_structure.png")

    test_rows = "\n".join(
        f"<tr><td>{r['test_no']}</td><td>{esc(r['input_short'])}</td><td>{esc(r['type'])}</td>"
        f"<td>{esc(r['expected_output'])}</td><td>{esc(r['actual_output_short'])}</td>"
        f"<td class='{'pass' if r['pass_fail']=='Pass' else 'fail'}'>{esc(r['pass_fail'])}</td></tr>"
        for r in test_results
    )

    v1_p1 = parse_prompt_md(ROOT / "prompts" / "v1" / "P1_baseline_generation.md")
    v1_p2 = parse_prompt_md(ROOT / "prompts" / "v1" / "P2_baseline_reviewer.md")
    v2_p1 = parse_prompt_md(ROOT / "prompts" / "v2" / "P1_question_generator.md")
    v2_p2 = parse_prompt_md(ROOT / "prompts" / "v2" / "P2_answer_key_rubric.md")
    v2_p3 = parse_prompt_md(ROOT / "prompts" / "v2" / "P3_quality_reviewer.md")
    v3_p1 = parse_prompt_md(ROOT / "prompts" / "v3" / "P1_question_generator.md")
    v3_p2 = parse_prompt_md(ROOT / "prompts" / "v3" / "P2_answer_key_rubric.md")
    v3_p3 = parse_prompt_md(ROOT / "prompts" / "v3" / "P3_quality_reviewer.md")

    s2_json = sum(1 for r in v2_eval if r["valid_json"])
    s2_marks = sum(1 for r in v2_eval if r["marks_match"])
    s2_bloom = sum(1 for r in v2_eval if r["bloom_ok"])
    s3_json = sum(1 for r in v3_eval if r["valid_json"])
    s3_marks = sum(1 for r in v3_eval if r["marks_match"])
    s3_bloom = sum(1 for r in v3_eval if r["bloom_ok"])

    css = """
    @page { size: A4; margin: 14mm 14mm 14mm 14mm; }
    * { box-sizing: border-box; }
    body { font-family: "Segoe UI", Arial, sans-serif; color: #1e293b; font-size: 9.6pt; line-height: 1.42; margin: 0; }
    .title-page { text-align: center; padding: 24px 18px; border: 2px solid #1e3a8a; border-radius: 10px; min-height: 256mm; display: flex; flex-direction: column; justify-content: space-between; }
    .uni-hdr { font-size: 15pt; font-weight: 700; color: #1e3a8a; letter-spacing: 0.6px; }
    .sub-hdr { font-size: 11pt; color: #475569; margin-top: 4px; }
    .proj-banner { background: linear-gradient(135deg, #1e3a8a, #2563eb); color: #ffffff; padding: 20px 18px; border-radius: 8px; margin: 14px 0; }
    .proj-banner h1 { color: #ffffff; border: none; font-size: 19.5pt; margin: 0 0 8px 0; padding: 0; }
    .proj-banner p { margin: 0; font-size: 10.2pt; opacity: 0.95; }
    h1 { font-size: 15.5pt; color: #0f172a; border-bottom: 2.5px solid #1d4ed8; padding-bottom: 4px; margin: 0 0 8px 0; page-break-after: avoid; }
    h2 { font-size: 12pt; color: #1e3a8a; border-bottom: 1px solid #cbd5e1; padding-bottom: 3px; margin: 11px 0 4px 0; page-break-after: avoid; }
    h3 { font-size: 10.4pt; color: #0f172a; margin: 8px 0 3px 0; page-break-after: avoid; }
    h4.prompt-title { font-size: 10.5pt; color: #1e3a8a; margin: 0 0 6px 0; page-break-after: avoid; }
    p { margin: 4px 0 6px 0; text-align: justify; }
    ul, ol { margin: 3px 0 7px 18px; padding: 0; }
    li { margin-bottom: 3px; }
    table { width: 100%; border-collapse: collapse; margin: 6px 0 9px 0; font-size: 8.6pt; }
    th, td { border: 1px solid #cbd5e1; padding: 4px 6px; text-align: left; vertical-align: top; word-wrap: break-word; }
    th { background: #1e3a8a; color: #ffffff; font-weight: 600; }
    tr:nth-child(even) td { background: #f8fafc; }
    pre, code { font-family: Consolas, "Courier New", monospace; font-size: 7.7pt; background: #f1f5f9; border-radius: 4px; }
    pre { padding: 7px 9px; border: 1px solid #cbd5e1; white-space: pre-wrap; word-break: break-word; margin: 4px 0 8px 0; }
    code { padding: 1px 4px; }
    .page-break { page-break-before: always; }
    .avoid-break { page-break-inside: avoid; }
    .card-block { border: 1px solid #cbd5e1; border-radius: 6px; padding: 9px 11px; margin-bottom: 10px; background: #ffffff; }
    .callout { background: #eff6ff; border-left: 4px solid #2563eb; padding: 7px 11px; margin: 6px 0; border-radius: 4px; }
    .diagram-card { border: 1px solid #cbd5e1; border-radius: 6px; padding: 7px; margin: 6px 0 10px 0; text-align: center; page-break-inside: avoid; }
    .diagram-card img { max-width: 100%; height: auto; max-height: 225px; }
    .shot-card { border: 1px solid #cbd5e1; border-radius: 6px; padding: 7px; margin: 6px 0 10px 0; text-align: center; page-break-inside: avoid; }
    .shot-card img { max-width: 100%; max-height: 265px; border: 1px solid #e2e8f0; }
    .caption { font-size: 8.3pt; color: #475569; margin-top: 4px; font-style: italic; text-align: center; }
    .pass { color: #166534; font-weight: 700; }
    .fail { color: #991b1b; font-weight: 700; }
    .toc td { border: none; border-bottom: 1px dotted #cbd5e1; padding: 3px 4px; background: transparent !important; }
    """

    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><style>{css}</style></head>
<body>

  <!-- FRONT MATTER: TITLE PAGE -->
  <div class="title-page">
    <div>
      <div class="uni-hdr">BENNETT UNIVERSITY</div>
      <div class="sub-hdr">School of Computer Science Engineering &amp; Technology · B.Tech 5th Semester</div>
      <div class="sub-hdr">Course: <strong>Prompt Engineering (SCSE4041)</strong> · Applied AI Mini-Project Final Report (Milestone 3)</div>
    </div>

    <div class="proj-banner">
      <h1>AssessMate: Exam Question Generator with Quality Check</h1>
      <p>Retrieval-Grounded Multi-Prompt Chaining &amp; Independent 5-Axis Rubric Moderation (Problem Pool ID: C3)</p>
    </div>

    <table style="text-align:left;">
      <tr><th style="width:28%;">Project Metadata</th><th>Verified Details</th></tr>
      <tr><td><strong>Team ID &amp; Name</strong></td><td><code>PE-B65-48</code> — <strong>BEYOND THE PROMPT</strong></td></tr>
      <tr><td><strong>Batch / Group</strong></td><td><strong>B75</strong> (Form Group: <code>B65-80</code>)</td></tr>
      <tr><td><strong>Faculty Mentor</strong></td><td><strong>Dr. Sonal Kukreja</strong></td></tr>
      <tr><td><strong>Team Members</strong></td><td>
        1. <strong>Jayant Kriplani</strong> (<code>S24CSEU2763</code>) — Team Leader (34%)<br/>
        2. <strong>Shubham Mittal</strong> (<code>S24CSEU2764</code>) — Member (33%)<br/>
        3. <strong>Ajay Chopra</strong> (<code>S24CSEU2827</code>) — Member (33%)
      </td></tr>
      <tr><td><strong>Live Prototype</strong></td><td><code>{esc(PROTO_URL)}</code></td></tr>
      <tr><td><strong>GitHub Repository</strong></td><td><code>{esc(REPO_URL)}</code></td></tr>
      <tr><td><strong>Demo Reel (141s)</strong></td><td><code>{esc(REEL_URL)}</code></td></tr>
    </table>

    <div class="sub-hdr">Submitted in partial fulfillment of SCSE4041 Mini-Project Assessment (Milestone 3) · December 2026</div>
  </div>

  <!-- FRONT MATTER: DECLARATION, ACKNOWLEDGEMENT, ABSTRACT, TOC -->
  <div class="page-break"></div>
  <h1>Declaration &amp; Acknowledgement</h1>
  <h2>Declaration of Originality</h2>
  <p>We, <strong>Jayant Kriplani (S24CSEU2763)</strong>, <strong>Shubham Mittal (S24CSEU2764)</strong>, and <strong>Ajay Chopra (S24CSEU2827)</strong> of Team <strong>BEYOND THE PROMPT (PE-B65-48)</strong>, hereby declare that this Final Project Report and the accompanying software prototype, prompt versions (<code>v1</code>–<code>v4</code>), evaluation logs, and diagrams represent our original academic work for the course <em>Prompt Engineering (SCSE4041)</em> at Bennett University. All external research papers, datasets, models, and tools used have been duly acknowledged, and all evaluation results reported herein reflect genuine live runs without fabrication.</p>

  <h2>Acknowledgement</h2>
  <p>We express our sincere gratitude to our course faculty mentor, <strong>Dr. Sonal Kukreja</strong>, for her continuous guidance across Milestones 1, 2, and 3—especially her early Milestone 1 suggestion to pair syllabus alignment and Bloom's cognitive validation with an independent reviewer prompt and mandatory teacher sign-off. We also thank Bennett University for providing the structured applied-learning framework and open-source communities behind Python, Streamlit, and Google's Gemini API.</p>

  <h2>Abstract / Executive Summary</h2>
  <p>Drafting high-quality university examination papers requires aligning every question stem with course syllabi, Revised Bloom's Taxonomy levels, target difficulty, unambiguous answer keys, and mathematically consistent marking schemes. Single-prompt generative AI tools frequently drift beyond syllabus bounds, leak answer hints inside question stems, misalign Bloom's cognitive verbs, or produce inconsistent mark totals. <strong>AssessMate</strong> addresses Problem Pool item <strong>C3</strong> through a 4-module retrieval-grounded architecture combining TF-IDF syllabus chunk retrieval (<code>code/rag.py</code>), deterministic input validation, and a 3-step sequential prompt pipeline (<code>P1</code> Question Generator → <code>P2</code> Answer Key &amp; Marking Scheme → <code>P3</code> Independent Quality Reviewer) deployed on Streamlit Cloud using Gemini Flash-Lite REST APIs.</p>
  <p>Iterative experimentation across four documented prompt versions (<code>v1</code>–<code>v4</code>) progressed from <strong>0/6 valid JSON</strong> in the Milestone 1 zero-shot baseline to <strong>4/6</strong> in <code>v2</code> (task decomposition), <strong>6/6</strong> in <code>v3</code> (few-shot JSON exemplars, Bloom's verbs, 5-axis rubric), and <strong>12/13 passed tests</strong> in the final <code>v4</code> suite (including 7/7 Normal cases scoring 5.0/5, 2/2 Invalid rejections at zero LLM cost, 3/4 Edge cases covering Hinglish normalization, off-syllabus refusal, and over-scoped 2-mark <code>REVISE</code> flags, plus 1 honest Edge failure on Test 13 illustrating lexical TF-IDF synonym limits).</p>

  <h2>Table of Contents</h2>
  <table class="toc">
    <tr><td><strong>Front Matter</strong> — Title Page, Declaration, Acknowledgement, Executive Summary &amp; Contents</td><td style="text-align:right;">Pages 1–2</td></tr>
    <tr><td><strong>Chapter 1</strong> — Introduction</td><td style="text-align:right;">Section 1</td></tr>
    <tr><td><strong>Chapter 2</strong> — Problem &amp; Domain Analysis</td><td style="text-align:right;">Section 2</td></tr>
    <tr><td><strong>Chapter 3</strong> — Existing Solutions &amp; Literature</td><td style="text-align:right;">Section 3</td></tr>
    <tr><td><strong>Chapter 4</strong> — Prompt / Solution Design <em>(Includes Final Prompt Sheet Section)</em></td><td style="text-align:right;">Section 4</td></tr>
    <tr><td><strong>Chapter 5</strong> — Prompt Development &amp; Implementation</td><td style="text-align:right;">Section 5</td></tr>
    <tr><td><strong>Chapter 6</strong> — Evaluation &amp; Testing</td><td style="text-align:right;">Section 6</td></tr>
    <tr><td><strong>Chapter 7</strong> — Results &amp; Discussion</td><td style="text-align:right;">Section 7</td></tr>
    <tr><td><strong>Chapter 8</strong> — Responsible AI, Educational Impact &amp; Team Contribution</td><td style="text-align:right;">Section 8</td></tr>
    <tr><td><strong>Chapter 9</strong> — Conclusion &amp; Future Scope</td><td style="text-align:right;">Section 9</td></tr>
    <tr><td><strong>References &amp; Appendices</strong> — Citations, Prompt History (v1–v4), Test Cases &amp; Git History</td><td style="text-align:right;">End Matter</td></tr>
  </table>

  <!-- CHAPTER 1 -->
  <div class="page-break"></div>
  <h1>Chapter 1 — Introduction</h1>
  <h2>1.1 Problem Context</h2>
  <p>In universities and schools, faculty members, teaching assistants, and examination coordinators must routinely create balanced question papers tailored to exact syllabus units, specific cognitive levels under Revised Bloom's Taxonomy, and clear grading rubrics. Writing fresh questions—alongside accurate model answers and granular stepwise marking schemes—is time-consuming and prone to subtle authoring flaws such as ambiguous wording, unintended hints inside question stems, cognitive mismatch (e.g., asking a <em>Remember</em> recall definition under an <em>Analyze</em> heading), or mark totals that fail to match paper allocations.</p>

  <h2>1.2 Motivation &amp; Role of Prompt Engineering</h2>
  <p>While general-purpose Large Language Models (LLMs) can draft exam text rapidly, naive single-turn prompting treats assessment creation as monolithic text completion. This causes four recurring failure modes observed directly in our baseline experiments: unstructured outputs unsuitable for downstream systems, off-syllabus factual drift, rubber-stamped self-evaluations, and broken mark-sum arithmetic. Prompt engineering transforms this problem from ad-hoc generation into a controlled, auditable pipeline using role prompting, retrieval-augmented context injection, cognitive action-verb constraints, few-shot JSON exemplars, and an independent critic prompt.</p>

  <h2>1.3 Project Objectives</h2>
  <ul>
    <li>Ground exam generation strictly in user-supplied syllabus documents (PDF/TXT/text) or a curated Computer Science syllabus corpus via lightweight TF-IDF retrieval.</li>
    <li>Decompose question authoring into specialized sequential prompts: Question Generation (<code>P1</code>), Answer Key &amp; Marking Scheme Synthesis (<code>P2</code>), and Independent Quality Review (<code>P3</code>).</li>
    <li>Enforce Revised Bloom's Taxonomy alignment across all six cognitive levels (<em>Remember, Understand, Apply, Analyze, Evaluate, Create</em>) and four question formats (<em>Short Answer, Long Answer, MCQ, Numerical</em>).</li>
    <li>Validate every output automatically via deterministic Python checks (input validation + rubric sum verification) and 5-axis LLM moderation (<code>PASS</code>/<code>REVISE</code> with concrete rewrites).</li>
    <li>Preserve responsible human oversight by flagging all generated packages for final faculty approval.</li>
  </ul>

  <h2>1.4 Target Users &amp; Scope</h2>
  <p>Primary users are university faculty, teaching assistants, and exam coordinators preparing formative quizzes and summative exams. Secondary beneficiaries are students receiving clearer, fairer, syllabus-grounded assessments. Scope covers text-based CS and technical subjects with English academic output (including normalization of informal/Hinglish topic queries) and excludes automated student grading or sensitive personal student data.</p>

  <!-- CHAPTER 2 -->
  <h1>Chapter 2 — Problem &amp; Domain Analysis</h1>
  <h2>2.1 Empirical Problem Evidence</h2>
  <p>A 2024 peer-reviewed evaluation published at the ACL BEA Workshop examined <strong>510 AI-generated questions</strong> aligned to an Indian state-board Social Science curriculum using two domain-expert reviewers and a nine-item pedagogical rubric. While <strong>91.56%</strong> of generated questions were rated relevant and high quality, the remaining <strong>~8.44%</strong> exhibited defects in clarity, curriculum grounding, answerability, or cognitive suitability. In high-stakes university exams, even an 8% defect rate translates to multiple flawed questions per exam paper unless every item undergoes structured moderation.</p>

  <h2>2.2 Stakeholders &amp; Requirements</h2>
  <table>
    <tr><th>Stakeholder</th><th>Primary Need</th><th>AssessMate Feature Mapping</th></tr>
    <tr><td><strong>Faculty &amp; Course Leads</strong></td><td>Fast drafting of Bloom-aligned questions with zero off-syllabus drift and exact mark totals.</td><td>RAG syllabus grounding + <code>P1</code> Bloom verbs + <code>P2</code> deterministic sum check + Teacher sign-off note.</td></tr>
    <tr><td><strong>Teaching Assistants (TAs)</strong></td><td>Observable, unambiguous grading rubrics to grade large cohorts consistently.</td><td><code>P2</code> stepwise criteria (0.5 / 1.0 mark increments) avoiding vague descriptions.</td></tr>
    <tr><td><strong>Exam Moderation Committees</strong></td><td>Audit trail verifying clarity, answerability, and difficulty calibration before printing.</td><td><code>P3</code> 5-axis 1–5 scoring rubric, issue flags, and automatic <code>REVISE</code> rewrites.</td></tr>
    <tr><td><strong>Students</strong></td><td>Fair, unambiguous questions completely answerable within closed-book time/marks limits.</td><td><code>P1</code> zero-hint-leakage constraint &amp; closed-book answerability validation.</td></tr>
  </table>

  <h2>2.3 Domain Constraints &amp; Cognitive Framework</h2>
  <p>AssessMate operationalizes Revised Bloom's Taxonomy by binding each level to explicit cognitive action verbs (e.g., <em>Remember: define/list; Understand: explain/classify; Apply: compute/trace/implement; Analyze: differentiate/diagnose; Evaluate: critique/justify; Create: design/formulate</em>). Domain constraints require: (1) strict syllabus fidelity (refuse if requested topic is absent from the excerpt), (2) mathematical exactness where rubric criteria sum to <code>marks_per_question</code>, (3) 4 plausible options <code>A)–D)</code> for MCQs, and (4) formal academic English output regardless of informal input.</p>

  <!-- CHAPTER 3 -->
  <div class="page-break"></div>
  <h1>Chapter 3 — Existing Solutions &amp; Literature</h1>
  <h2>3.1 Comparable Solutions &amp; Academic Foundations</h2>
  <p>Several commercial EdTech tools and academic workflows address automated question generation:</p>
  <ul>
    <li><strong>QuestionWell</strong> (<code>questionwell.org</code>): Generates learning outcomes, questions, and MCQ distractors from reading text, prioritizing rapid quiz export rather than transparent multi-axis moderation rubrics.</li>
    <li><strong>MagicSchool AI Assessment Generator</strong> (<code>magicschool.ai</code>): Offers teacher-facing quiz creation across grade levels via single-form templates without an exposed, programmable reviewer critic or deterministic rubric arithmetic audit.</li>
    <li><strong>Direct Single-Prompt LLM Chat (ChatGPT / Gemini UI):</strong> Flexible but suffers from ad-hoc formatting, cognitive verb drift, answer-stem leakage, and optimistic self-praise when asked to review its own output in the same turn.</li>
    <li><strong>Prompt Engineering &amp; RAG Literature:</strong> Retrieval-Augmented Generation (Lewis et al., 2020) grounds outputs in verifiable documents to curb hallucination; Few-Shot Prompting (Brown et al., 2020) stabilizes structured schema compliance; Task Decomposition and LLM-as-a-Judge critics reduce single-pass cognitive overload.</li>
  </ul>

  <h2>3.2 Gap Analysis</h2>
  <table>
    <tr><th>Capability</th><th>Direct LLM Chat</th><th>QuestionWell / MagicSchool</th><th>AssessMate (Ours)</th></tr>
    <tr><td><strong>Multi-Step Chaining (Gen → Rubric → Critic)</strong></td><td>Manual copy-paste</td><td>Opaque single workflow</td><td>Automated 3-prompt sequential chain</td></tr>
    <tr><td><strong>Syllabus PDF / Corpus RAG Grounding + Refusal</strong></td><td>Manual paste, prone to drift</td><td>Topic/text based, rare strict refusal</td><td>TF-IDF top-2 chunk injection + explicit <code>REJECTED</code> guardrail</td></tr>
    <tr><td><strong>Deterministic Mark-Sum Verification</strong></td><td>None (frequent math errors)</td><td>Limited point-sum checks</td><td>Python verification (<code>computed_marks_sum == target</code>)</td></tr>
    <tr><td><strong>Transparent 5-Axis 1–5 Reviewer + Rewrite</strong></td><td>Vague prose praise</td><td>Not exposed to teacher</td><td>Structured JSON scores, issues, and automatic <code>REVISE</code> rewrite</td></tr>
  </table>

  <!-- CHAPTER 4 -->
  <h1>Chapter 4 — Prompt / Solution Design</h1>
  <h2>4.1 End-to-End Task Definition &amp; Workflow</h2>
  <p>AssessMate formalizes exam authoring as a 4-stage pipeline: <strong>Module 1</strong> validates input parameters and retrieves the top-2 relevant syllabus chunks using TF-IDF scoring with exact topic boosting; <strong>Prompt P1</strong> generates clean question stems; <strong>Prompt P2</strong> generates model answers and stepwise rubrics; and <strong>Prompt P3</strong> audits the complete package against the retrieved syllabus context and 5-axis rubric.</p>

  <div class="diagram-card"><img src="{d1}" alt="Prompt Workflow"/><div class="caption">Figure 4.1: Prompt Workflow — Module 1 validation &amp; RAG retrieval feeding P1 → P2 → P3 with rejection short-circuits.</div></div>
  <div class="diagram-card"><img src="{d2}" alt="Task Decomposition"/><div class="caption">Figure 4.2: Task Decomposition — Problem C3 decomposed into four specialized functional modules.</div></div>
  <div class="diagram-card"><img src="{d3}" alt="Input Output Data Flow"/><div class="caption">Figure 4.3: Input–Output Data Flow — Strict JSON contracts linking each pipeline stage.</div></div>
  <div class="diagram-card"><img src="{d4}" alt="System Architecture"/><div class="caption">Figure 4.4: System Architecture — Streamlit presentation layer, Python RAG/pipeline controller, and Gemini API layer.</div></div>
  <div class="diagram-card"><img src="{d5}" alt="RAG Pipeline"/><div class="caption">Figure 4.5: Syllabus Document Grounding (RAG) Pipeline — PDF/Corpus chunking, TF-IDF scoring, context injection, and refusal guardrail.</div></div>

  <h2>4.2 Final Prompt Sheet Section (Required by Form Q7)</h2>
  <p>Below are the complete, verbatim production prompt sheets (<code>P1</code>, <code>P2</code>, <code>P3</code>) executed directly from <code>prompts/final/</code> by <code>code/pipeline.py</code>, including settings, template variables, and real observed Test 1 runs.</p>
  {ps1}
  {ps2}
  {ps3}

  <!-- CHAPTER 5 -->
  <div class="page-break"></div>
  <h1>Chapter 5 — Prompt Development &amp; Implementation</h1>
  <h2>5.1 Iterative Prompt Evolution (v1 → v4)</h2>
  <p>Every prompt version was benchmarked against six representative CS syllabus cases (<code>B1</code>–<code>B6</code>) before graduating to production:</p>
  <table>
    <tr><th>Version</th><th>Design Change</th><th>Rationale</th><th>Observed Benchmark Result (B1–B6)</th></tr>
    <tr><td><strong>v1 (M1 Baseline)</strong></td><td>Monolithic zero-shot generation prompt + unstructured prose reviewer.</td><td>Initial Milestone 1 baseline.</td><td><strong>0/6 valid JSON</strong>; B4 drifted to Compare for Evaluate yet Reviewer approved; B5 dropped TCP congestion control; B6 wasted Reviewer call stamping Approved on refusal.</td></tr>
    <tr><td><strong>v2 (Decomposed)</strong></td><td>Split generation into P1 + P2; kept P3; added system roles, JSON schemas, and P1 off-syllabus rejection.</td><td>Fix prose parsing failure, stop answer leakage, and short-circuit invalid syllabus calls.</td><td><strong>{s2_json}/6 JSON</strong>, <strong>{s2_marks}/6 mark-sums</strong>, <strong>{s2_bloom}/6 Bloom match</strong>; B6 rejected cleanly at P1; however P2 emitted bare JSON arrays on B2/B3, B1 used Explain for Apply, and B3 MCQs omitted A–D options.</td></tr>
    <tr><td><strong>v3 (Few-Shot + Rubric)</strong></td><td>Added Revised Bloom's action verbs, MCQ 4-option rules, few-shot JSON exemplars, and 5-axis 1–5 critic rubric.</td><td>Eliminate bare-array schema breaks, missing MCQ choices, and rubber-stamp reviews.</td><td><strong>{s3_json}/6 JSON</strong>, <strong>{s3_marks}/6 mark-sums</strong>, <strong>{s3_bloom}/6 Bloom match</strong>; MCQs gained A–D options and P3 caught vague B2 schema; however B4 self-rejected unnecessarily due to uncalibrated CoT conflict over learning-outcome wording.</td></tr>
    <tr><td><strong>v4 (Final Production)</strong></td><td>Added formal academic English lock, sub-topic completeness rule, temperature tuning (<code>0.2/0.2/0.1</code>), and TF-IDF RAG + Python mark-sum check.</td><td>Resolve B4 over-refusal, guarantee Hinglish sub-topic coverage (B5), and stabilize rubric determinism.</td><td><strong>12/13 tests passed</strong> in full evaluation suite (7/7 Normal 5.0/5 PASS, 2/2 Invalid rejected at Module 1, 3/4 Edge pass, 1 honest Edge failure on Test 13 lexical synonym query).</td></tr>
  </table>

  <h2>5.2 Model Configuration &amp; API Resilience</h2>
  <p>Implemented in Python 3.13 using Streamlit (<code>code/app.py</code>), <code>pypdf</code>, and direct HTTPS <code>v1beta</code> REST calls inside <code>code/pipeline.py</code>. During live deployment testing, <code>gemini-2.5-flash</code> returned HTTP 404 (deprecated for new API keys) and <code>gemini-3-flash-preview</code> enforced a 20 requests/day free-tier ceiling. Additionally, SDK version differences on Streamlit Cloud initially raised HTTP 401 <code>ACCESS_TOKEN_TYPE_UNSUPPORTED</code>. Switching to direct <code>v1beta</code> REST JSON-mode calls routed across <code>gemini-flash-lite-latest</code> with automatic fallback to <code>gemini-3.5-flash-lite</code> and RPM/503 backoff resolved all deployment failures while keeping keys isolated in <code>st.secrets</code> and gitignored <code>.env</code>.</p>

  <h2>5.3 Prototype Modules &amp; Status</h2>
  <table>
    <tr><th>Module</th><th>Implementation File &amp; Functionality</th><th>Status</th></tr>
    <tr><td><strong>1. Syllabus Grounding (RAG) &amp; Input Validator</strong></td><td><code>code/rag.py</code> — Parses PDF/TXT/corpus into ~160-word chunks, ranks via TF-IDF + topic boost, validates ranges, vague topics, and contradictory constraints.</td><td class="pass">Working</td></tr>
    <tr><td><strong>2. Bloom-Aligned Exam Question Generator (P1)</strong></td><td><code>code/pipeline.py</code> + <code>prompts/final/P1_question_generator.md</code> — Temperature <code>0.2</code>, JSON mode, Bloom verb enforcement, off-syllabus <code>REJECTED</code> rule.</td><td class="pass">Working</td></tr>
    <tr><td><strong>3. Answer Key &amp; Marking Scheme Generator (P2)</strong></td><td><code>code/pipeline.py</code> + <code>prompts/final/P2_answer_key_rubric.md</code> — Temperature <code>0.2</code>, observable criteria + Python <code>marks_sum_valid</code> check.</td><td class="pass">Working</td></tr>
    <tr><td><strong>4. Quality Check Reviewer &amp; Revision Engine (P3)</strong></td><td><code>code/pipeline.py</code> + <code>prompts/final/P3_quality_reviewer.md</code> — Temperature <code>0.1</code>, 5-axis 1–5 scores, <code>PASS</code>/<code>REVISE</code> + rewrite + human oversight note.</td><td class="pass">Working</td></tr>
  </table>

  <!-- CHAPTER 6 -->
  <div class="page-break"></div>
  <h1>Chapter 6 — Evaluation &amp; Testing</h1>
  <h2>6.1 Test Suite Design &amp; Evaluation Criteria</h2>
  <p>Our automated test runner (<code>code/run_tests.py</code>) evaluates <strong>13 distinct inputs</strong> (<code>test-data/test_inputs.json</code>): <strong>7 Normal</strong> (covering all 6 Bloom's levels and all 4 question types), <strong>4 Edge</strong> (Hinglish multi-topic input, out-of-syllabus topic, broad scope for 2 marks, paraphrased synonym query), and <strong>2 Invalid</strong> (meaningless topic <code>"idk"</code>, invalid Bloom level + <code>0</code> count + conflicting math constraint). Every run is evaluated automatically on structural validity, deterministic rubric sum match, Bloom's verb alignment, formal English compliance, and P3 moderation verdict.</p>

  <h2>6.2 Complete 13-Case Evaluation Results Table</h2>
  <table>
    <tr><th>No.</th><th>Input (Short)</th><th>Type</th><th>Expected Output</th><th>Actual Observed Output (Short)</th><th>Verdict</th></tr>
    {test_rows}
  </table>

  <h2>6.3 Live Application &amp; Repository Evidence Screenshots</h2>
  <div class="shot-card"><img src="{sc1}" alt="Test 1 Normal"/><div class="caption">Figure 6.1 (Test 1 — Normal): BST Deletion &amp; Inorder Traversal (Apply, 2x5M) achieving 2/2 Valid Mark Sums and 5.0/5 Reviewer PASS.</div></div>
  <div class="shot-card"><img src="{sc10}" alt="Test 10 Edge Revise"/><div class="caption">Figure 6.2 (Test 10 — Edge): Broad OS Scheduling syllabus for 2 marks — P3 flags REVISE (Answerability 3/5, Bloom Alignment 3/5) and outputs a focused rewrite.</div></div>
  <div class="shot-card"><img src="{sc11}" alt="Test 11 Invalid"/><div class="caption">Figure 6.3 (Test 11 — Invalid): Topic 'idk' blocked cleanly by Module 1 Input Validator prior to API invocation.</div></div>
  <div class="shot-card"><img src="{sc_repo}" alt="GitHub Repo"/><div class="caption">Figure 6.4 (Repository): Public GitHub repository jayantkriplani0-crypto/AssessMate-PE-B65-48 showing structured folders and commit history.</div></div>

  <h2>6.4 Error Analysis &amp; Notable Edge Findings</h2>
  <ul>
    <li><strong>Caught Subtle Bloom Camouflage (Test 10 — Pass):</strong> P1 wrote <em>"Design a comprehensive comparative synthesis..."</em> using the surface verb "Design" for a <code>Create</code> request. P3 looked past the surface verb, flagged <code>bloom_alignment: 2</code> and <code>answerability: 3</code> (<code>overall_score: 3.6</code>, <code>REVISE</code>), noting that a comparative synthesis tests analysis rather than creation and cannot fit 2 marks.</li>
    <li><strong>Honest Lexical RAG Synonym Failure (Test 13 — Fail):</strong> Querying <em>"Runtime cost of breaking recursive logic into subproblems"</em> failed to match <code>CS-DSA-02</code> (Master Theorem) because TF-IDF matched the word <code>"logic"</code> to <code>CS-PE-01</code> (<code>0.193</code>) instead. Crucially, P1 did <strong>not</strong> hallucinate: it cleanly returned <code>REJECTED</code> stating the retrieved context lacked Master Theorem material.</li>
  </ul>

  <!-- CHAPTER 7 -->
  <div class="page-break"></div>
  <h1>Chapter 7 — Results &amp; Discussion</h1>
  <h2>7.1 Quantitative Progression Summary</h2>
  <p>Across the four versions, prompt decomposition and structured constraints produced measurable reliability gains: JSON parseability rose from <strong>0% (0/6)</strong> in <code>v1</code> to <strong>66.7% (4/6)</strong> in <code>v2</code> and <strong>100% (6/6)</strong> in <code>v3</code> and <code>v4</code>. In the final 13-case suite, all <strong>7/7 Normal tests</strong> achieved exact deterministic mark sums and <strong>5.0/5</strong> P3 moderation scores, <strong>2/2 Invalid inputs</strong> were rejected locally at zero token cost, and <strong>3/4 Edge cases</strong> passed (with Test 13 deliberately exposing lexical retrieval boundaries).</p>

  <h2>7.2 Key Lessons from Prompt Iterations</h2>
  <ol>
    <li><strong>Separate Generation from Grading &amp; Moderation:</strong> Splitting <code>P1</code>, <code>P2</code>, and <code>P3</code> stops model answers from leaking into stems and lets <code>P3</code> critique independently at lower temperature (<code>0.1</code>).</li>
    <li><strong>Few-Shot Exemplars Anchor Schemas Better Than Prose Rules:</strong> Adding a single wrapped JSON example (<code>{{"solutions": [...]}}</code>) completely eliminated <code>v2</code>'s bare-array schema failures.</li>
    <li><strong>Grounding Guardrails Prevent Silent Hallucination:</strong> Even when TF-IDF retrieval missed <code>CS-DSA-02</code> on Test 13, <code>P1</code>'s explicit negative constraint prevented fabricating ungrounded Master Theorem questions.</li>
  </ol>

  <h2>7.3 System Limitations</h2>
  <ul>
    <li><strong>Lexical TF-IDF Sensitivity:</strong> Exact-token TF-IDF cannot bridge conceptual synonyms without shared keywords (proven by Test 13).</li>
    <li><strong>Single-Pass Critic Variance:</strong> A single call to <code>P3</code> can vary by ±1 point on subjective difficulty ratings across stochastic runs.</li>
    <li><strong>Free-Tier Peak Latency:</strong> Google's public free-tier Flash-Lite endpoints exhibit periodic HTTP 503 load spikes requiring multi-model retries.</li>
    <li><strong>Text-Only STEM Output:</strong> Tree diagrams, Gantt charts, and circuit figures are currently described textually rather than rendered as images.</li>
  </ul>

  <!-- CHAPTER 8 -->
  <h1>Chapter 8 — Responsible AI, Impact &amp; Team Contribution</h1>
  <h2>8.1 Responsible AI Practices</h2>
  <ul>
    <li><strong>Privacy &amp; Data Hygiene:</strong> AssessMate processes only public/faculty syllabus materials and stores zero student names, grades, or PII. All API keys are isolated in gitignored <code>.env</code> and Streamlit Cloud Secrets, verified via repository secret scanning.</li>
    <li><strong>Factuality &amp; Refusal Guardrails:</strong> Prompts strictly forbid adding facts absent from retrieved syllabus chunks and enforce deterministic <code>REJECTED</code> states on unsupported queries (Tests 9 &amp; 13).</li>
    <li><strong>Human-in-the-Loop Oversight:</strong> Every <code>P3</code> response includes a mandatory <code>human_oversight_note</code> displayed in the Streamlit UI reminding faculty that final examination papers require instructor sign-off before student distribution.</li>
  </ul>

  <h2>8.2 Educational &amp; Practical Impact</h2>
  <p>By automating initial drafting, stepwise rubric math verification, and first-pass moderation checks, AssessMate reduces repetitive preparation overhead for university educators while improving Bloom's taxonomy alignment and grading transparency for students.</p>

  <h2>8.3 Team Contribution Breakdown (Matching Form Q9)</h2>
  <table>
    <tr><th>Member Name</th><th>Enrollment No.</th><th>Role</th><th>Tasks Owned Across Milestones 2 &amp; 3</th><th>Evidence</th><th>Share</th></tr>
    <tr><td><strong>Jayant Kriplani</strong></td><td><code>S24CSEU2763</code></td><td>Architecture, App &amp; Deployment Lead</td><td>Built 3-step pipeline (<code>pipeline.py</code>), TF-IDF RAG (<code>rag.py</code>), Streamlit UI (<code>app.py</code>), Streamlit Cloud deployment, 141s demo reel, and final form coordination.</td><td><code>code/*.py</code>, live Streamlit URL, Demo Reel, commits <code>1bf828a</code>, <code>211541d</code></td><td><strong>34%</strong></td></tr>
    <tr><td><strong>Shubham Mittal</strong></td><td><code>S24CSEU2764</code></td><td>Prompt Design &amp; Iteration Lead</td><td>Authored and refined <code>v1</code>–<code>v4</code> prompts (<code>P1</code>–<code>P3</code>), Bloom's verb constraints, few-shot JSON exemplars, 5-axis 1–5 rubric, and Final Prompt Sheets.</td><td><code>prompts/v1..final/</code>, Chapter 4 Prompt Sheets, commits <code>d4797b4</code>, <code>77599f6</code>, <code>7e384b5</code></td><td><strong>33%</strong></td></tr>
    <tr><td><strong>Ajay Chopra</strong></td><td><code>S24CSEU2827</code></td><td>Testing, Diagrams &amp; Documentation Lead</td><td>Curated public CS syllabus corpus, built 13-case test harness (<code>run_tests.py</code>), drew 5 original SVG diagrams, compiled 9-chapter Final Report &amp; Presentation Slides PDF.</td><td><code>test-data/*</code>, <code>docs/diagrams/*.svg</code>, Chapters 1–9 &amp; Slides PDF</td><td><strong>33%</strong></td></tr>
    <tr><td colspan="5" style="text-align:right;"><strong>Total Team Contribution</strong></td><td><strong>100%</strong></td></tr>
  </table>

  <!-- CHAPTER 9 -->
  <h1>Chapter 9 — Conclusion &amp; Future Scope</h1>
  <p>AssessMate demonstrates how structured prompt engineering—specifically task decomposition, retrieval-augmented syllabus grounding, few-shot schema anchoring, and independent critic moderation—turns unreliable single-shot LLM text into an auditable academic assessment workflow. Across 13 live tests, the final <code>v4</code> pipeline achieved <strong>100% Normal accuracy (7/7)</strong>, <strong>100% Invalid rejection (2/2)</strong>, and zero fabricated answers even under retrieval failure.</p>
  <p><strong>Future Scope:</strong> (1) Hybrid dense+sparse retrieval using <code>gemini-embedding-001</code> to resolve Test 13 synonym queries; (2) 3-run self-consistency voting for <code>P3</code> moderation scores; (3) one-click printable PDF/DOCX question-paper and answer-key export; and (4) automated SVG/Mermaid diagram generation for data-structure and OS scheduling questions.</p>

  <!-- REFERENCES -->
  <h1>References</h1>
  <ol>
    <li>S. Kulkarni et al., "Evaluating AI-Generated Questions on Indian State-Board Curriculum," <em>Proceedings of the Workshop on Innovative Use of NLP for Building Educational Applications (BEA)</em>, ACL Anthology, 2024. <code>https://aclanthology.org/2024.bea-1.1/</code></li>
    <li>L. W. Anderson &amp; D. R. Krathwohl (Eds.), <em>A Taxonomy for Learning, Teaching, and Assessing: A Revision of Bloom's Taxonomy of Educational Objectives</em>, Longman, 2001.</li>
    <li>P. Lewis et al., "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks," <em>Advances in Neural Information Processing Systems (NeurIPS)</em>, 2020.</li>
    <li>T. Brown et al., "Language Models are Few-Shot Learners," <em>Advances in Neural Information Processing Systems (NeurIPS)</em>, 2020.</li>
    <li>QuestionWell AI Features — <code>https://questionwell.org/features</code>; MagicSchool AI Assessment Generator — <code>https://www.magicschool.ai/tools/multiple-choice-quiz-assessment</code>.</li>
    <li>Google Gemini API Documentation — <code>https://ai.google.dev/gemini-api/docs</code>; Streamlit Community Cloud — <code>https://docs.streamlit.io</code>.</li>
  </ol>

  <!-- APPENDICES -->
  <div class="page-break"></div>
  <h1>Appendices</h1>
  <h2>Appendix A — Full Historical Prompt Templates (v1 – v3)</h2>
  <p><em>(Final v4 templates are printed verbatim in Chapter 4, Section 4.2.)</em></p>
  <h3>Version v1 — Milestone 1 Baseline</h3>
  <pre>[v1 Generation]\n{esc(v1_p1['user'])}\n\n[v1 Reviewer]\n{esc(v1_p2['user'])}</pre>
  <h3>Version v2 — Task Decomposition &amp; JSON Schemas</h3>
  <pre>[v2 P1 System] {esc(v2_p1['system'])}\n[v2 P1 User]\n{esc(v2_p1['user'])}\n\n[v2 P2 System] {esc(v2_p2['system'])}\n[v2 P2 User]\n{esc(v2_p2['user'])}\n\n[v2 P3 System] {esc(v2_p3['system'])}\n[v2 P3 User]\n{esc(v2_p3['user'])}</pre>
  <h3>Version v3 — Bloom Verbs, Few-Shot Exemplars &amp; 5-Axis Rubric</h3>
  <pre>[v3 P1 System] {esc(v3_p1['system'])}\n[v3 P1 User]\n{esc(v3_p1['user'])}\n\n[v3 P2 System] {esc(v3_p2['system'])}\n[v3 P2 User]\n{esc(v3_p2['user'])}\n\n[v3 P3 System] {esc(v3_p3['system'])}\n[v3 P3 User]\n{esc(v3_p3['user'])}</pre>

  <h2>Appendix B — Repository Verification &amp; Commit History</h2>
  <p>Public Repository: <code>{esc(REPO_URL)}</code></p>
  <pre>d4797b4 Milestone 1 baseline: repository scaffold and v1 prompts
77599f6 v2 iteration: decompose into P1/P2/P3 JSON pipeline and benchmark v1 vs v2
7e384b5 v3 iteration: add Bloom verbs, MCQ rules, few-shot JSON exemplars, and 5-axis rubric
1bf828a v4 final: add RAG module, 3-step pipeline, Streamlit UI, 13-case suite, diagrams, and screenshots
b6013e9 Add PDF builder, Technical Report, Milestone 2 PDF, Reel script, and repo screenshot
3e23e0c Pin google-genai&gt;=2.22.0 and v1beta endpoint for Streamlit Cloud compatibility
211541d Use direct v1beta REST query-key call and masked key diagnostic in sidebar
23efd9f Update team batch information in README
fac3964 Ignore local recordings, sync B75 batch, and rebuild final M2 PDFs</pre>
</body>
</html>
"""


def build_presentation_slides() -> str:
    d1 = data_uri(ROOT / "docs" / "diagrams" / "01_prompt_workflow.svg")
    d4 = data_uri(ROOT / "docs" / "diagrams" / "04_system_architecture.svg")
    d5 = data_uri(ROOT / "docs" / "diagrams" / "05_rag_pipeline.svg")
    sc1 = data_uri(ROOT / "docs" / "screenshots" / "test1_normal.png")
    sc10 = data_uri(ROOT / "docs" / "screenshots" / "test10_edge_revise.png")
    sc11 = data_uri(ROOT / "docs" / "screenshots" / "test11_invalid_reject.png")
    sc_repo = data_uri(ROOT / "docs" / "screenshots" / "repo_structure.png")

    css = """
    @page { size: 338.67mm 190.5mm; margin: 0; }
    * { box-sizing: border-box; }
    body { margin: 0; font-family: "Segoe UI", Arial, sans-serif; color: #0f172a; background: #ffffff; }
    .slide {
      width: 338.67mm;
      height: 190.5mm;
      padding: 13mm 16mm 12mm 16mm;
      page-break-after: always;
      position: relative;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      background: #ffffff;
      overflow: hidden;
    }
    .slide.cover {
      background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 65%, #2563eb 100%);
      color: #ffffff;
      justify-content: center;
    }
    .slide-hdr {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      border-bottom: 2.5px solid #2563eb;
      padding-bottom: 5px;
      margin-bottom: 10px;
    }
    .slide-hdr h1 { margin: 0; font-size: 23pt; color: #1e3a8a; }
    .slide-tag { font-size: 10.5pt; color: #64748b; font-weight: 600; }
    .slide-ftr {
      display: flex;
      justify-content: space-between;
      font-size: 9pt;
      color: #64748b;
      border-top: 1px solid #e2e8f0;
      padding-top: 5px;
    }
    .content { flex: 1; display: flex; flex-direction: column; justify-content: center; gap: 10px; }
    .cols-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; align-items: stretch; }
    .cols-3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 14px; align-items: stretch; }
    .card { border: 1.5px solid #cbd5e1; border-radius: 10px; padding: 12px 14px; background: #f8fafc; }
    .card.blue { background: #eff6ff; border-color: #93c5fd; }
    .card.green { background: #f0fdf4; border-color: #86efac; }
    .card.amber { background: #fefce8; border-color: #fde047; }
    .card.red { background: #fef2f2; border-color: #fca5a5; }
    .card h3 { margin: 0 0 6px 0; font-size: 13pt; color: #1e3a8a; }
    p { margin: 4px 0; font-size: 11.5pt; line-height: 1.42; }
    ul { margin: 4px 0 4px 18px; padding: 0; font-size: 11pt; line-height: 1.45; }
    li { margin-bottom: 5px; }
    table { width: 100%; border-collapse: collapse; font-size: 10.2pt; }
    th, td { border: 1px solid #cbd5e1; padding: 6px 9px; text-align: left; vertical-align: top; }
    th { background: #1e3a8a; color: #ffffff; }
    tr:nth-child(even) td { background: #f8fafc; }
    code { font-family: Consolas, monospace; background: #e2e8f0; padding: 1px 5px; border-radius: 4px; font-size: 9.8pt; }
    .cover code { background: rgba(255,255,255,0.16); color: #ffffff; }
    .stat-box { text-align: center; padding: 14px; border-radius: 10px; background: #eff6ff; border: 1.5px solid #93c5fd; }
    .stat-num { font-size: 28pt; font-weight: 800; color: #1e3a8a; line-height: 1.1; }
    .stat-lbl { font-size: 10.5pt; color: #334155; margin-top: 4px; }
    .diag-box { text-align: center; border: 1px solid #cbd5e1; border-radius: 8px; padding: 6px; background: #fff; }
    .diag-box img { max-width: 100%; max-height: 112mm; height: auto; }
    .shot-box { text-align: center; border: 1px solid #cbd5e1; border-radius: 8px; padding: 6px; background: #fff; }
    .shot-box img { max-width: 100%; max-height: 92mm; border: 1px solid #e2e8f0; }
    .cap { font-size: 9.2pt; color: #475569; margin-top: 4px; font-weight: 600; }
    .pill { display: inline-block; padding: 3px 10px; border-radius: 999px; font-size: 10pt; font-weight: 700; background: #dbeafe; color: #1e3a8a; margin-right: 6px; }
    .pass { color: #166534; font-weight: 700; }
    .fail { color: #991b1b; font-weight: 700; }
    """

    def footer(num: int) -> str:
        return f"<div class='slide-ftr'><span>Team PE-B65-48 (BEYOND THE PROMPT) · AssessMate (Problem C3)</span><span>SCSE4041 Milestone 3 Presentation · Slide {num} / 12</span></div>"

    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><style>{css}</style></head>
<body>

  <!-- SLIDE 1: TITLE -->
  <div class="slide cover">
    <div style="margin-bottom:14px;">
      <span class="pill" style="background:rgba(255,255,255,0.2);color:#fff;">BENNETT UNIVERSITY · SCSE4041 PROMPT ENGINEERING</span>
      <span class="pill" style="background:rgba(255,255,255,0.2);color:#fff;">PROBLEM POOL ID: C3</span>
    </div>
    <h1 style="font-size:34pt; margin:6px 0 10px 0; color:#fff; line-height:1.15;">AssessMate: Exam Question Generator<br/>with Quality Check</h1>
    <p style="font-size:14pt; color:#dbeafe; max-width:255mm;">Syllabus-Grounded Retrieval (RAG) + 3-Step Prompt Chaining (Question Generator → Answer Key &amp; Rubric → 5-Axis Quality Reviewer)</p>
    <div style="margin-top:26px; display:grid; grid-template-columns:1fr 1fr; gap:16px; max-width:270mm;">
      <div style="background:rgba(255,255,255,0.1); padding:14px 18px; border-radius:10px; border:1px solid rgba(255,255,255,0.25);">
        <div style="font-size:11pt; color:#93c5fd; font-weight:700;">TEAM DETAILS</div>
        <p style="color:#fff; font-size:12pt; margin:6px 0;"><strong>Team ID:</strong> <code>PE-B65-48</code> &nbsp;|&nbsp; <strong>Name:</strong> BEYOND THE PROMPT</p>
        <p style="color:#fff; font-size:12pt; margin:4px 0;"><strong>Batch:</strong> B75 (Group B65-80) &nbsp;|&nbsp; <strong>Faculty:</strong> Dr. Sonal Kukreja</p>
      </div>
      <div style="background:rgba(255,255,255,0.1); padding:14px 18px; border-radius:10px; border:1px solid rgba(255,255,255,0.25);">
        <div style="font-size:11pt; color:#93c5fd; font-weight:700;">MEMBERS</div>
        <p style="color:#fff; font-size:11.5pt; margin:5px 0;">Jayant Kriplani (<code>S24CSEU2763</code>) — Team Leader</p>
        <p style="color:#fff; font-size:11.5pt; margin:4px 0;">Shubham Mittal (<code>S24CSEU2764</code>) &nbsp;|&nbsp; Ajay Chopra (<code>S24CSEU2827</code>)</p>
      </div>
    </div>
  </div>

  <!-- SLIDE 2: PROBLEM & MOTIVATION -->
  <div class="slide">
    <div class="slide-hdr"><h1>1. Problem Statement &amp; Research Motivation</h1><span class="slide-tag">Why Prompt Engineering Matters</span></div>
    <div class="content">
      <div class="cols-2">
        <div class="card red">
          <h3>The Real-World Problem</h3>
          <ul>
            <li>Faculty &amp; TAs spend hours drafting exam questions, model answers, and balanced marking schemes across Revised Bloom's levels.</li>
            <li>Single-prompt LLM chats frequently <strong>drift off-syllabus</strong>, leak hints into stems, misalign Bloom's verbs (e.g., <em>Compare</em> for <em>Evaluate</em>), or fail mark arithmetic.</li>
            <li>Existing tools (<em>QuestionWell</em>, <em>MagicSchool</em>) generate quizzes without a transparent, rubric-driven critic loop.</li>
          </ul>
        </div>
        <div class="card blue">
          <h3>Evidence &amp; Faculty Feedback</h3>
          <ul>
            <li><strong>BEA 2024 ACL Study:</strong> Evaluated <strong>510</strong> AI-generated questions for an Indian state-board curriculum; <strong>91.56%</strong> rated high quality — leaving <strong>~8.44% flawed</strong> without systematic quality review.</li>
            <li><strong>Faculty Mentor Guidance (M1):</strong> Recommended verifying syllabus grounding, Bloom's alignment, answer accuracy, and mark consistency via a <strong>second reviewer prompt</strong> + mandatory <strong>teacher approval</strong>.</li>
          </ul>
        </div>
      </div>
      <div class="cols-3">
        <div class="stat-box"><div class="stat-num">3 Chained</div><div class="stat-lbl">Prompts (P1 → P2 → P3) replacing monolithic text</div></div>
        <div class="stat-box"><div class="stat-num">5 Axes</div><div class="stat-lbl">Independent 1–5 Critic Rubric + Auto REVISE</div></div>
        <div class="stat-box"><div class="stat-num">12 / 13</div><div class="stat-lbl">Tests Passed (with honest Edge failure analysis)</div></div>
      </div>
    </div>
    {footer(2)}
  </div>

  <!-- SLIDE 3: SOLUTION OVERVIEW & WORKFLOW -->
  <div class="slide">
    <div class="slide-hdr"><h1>2. Solution Workflow: RAG + 3-Step Chained Pipeline</h1><span class="slide-tag">Problem C3 Reinterpreted</span></div>
    <div class="content">
      <div class="diag-box"><img src="{d1}" alt="Prompt Workflow"/></div>
      <div class="cols-2">
        <div class="card">
          <h3>Inputs Accepted</h3>
          <p><strong>Syllabus Source</strong> (Uploaded PDF/TXT, custom text, or 7-topic CS corpus) + <strong>Topic</strong> + <strong>Learning Outcome</strong> + <strong>Bloom's Level</strong> (Remember–Create) + <strong>Question Type</strong> (Short/Long/MCQ/Numerical) + <strong>Difficulty</strong> + <strong>Quantity &amp; Marks</strong>.</p>
        </div>
        <div class="card green">
          <h3>Structured Verified Outputs</h3>
          <p>Clean question stems (<code>P1</code>) + syllabus-grounded model answers &amp; Python-verified exact-sum rubrics (<code>P2</code>) + 5-axis quality audit with <code>PASS</code>/<code>REVISE</code> rewrite &amp; teacher sign-off notice (<code>P3</code>).</p>
        </div>
      </div>
    </div>
    {footer(3)}
  </div>

  <!-- SLIDE 4: SYSTEM ARCHITECTURE & RAG -->
  <div class="slide">
    <div class="slide-hdr"><h1>3. System Architecture &amp; Syllabus Grounding (RAG)</h1><span class="slide-tag">4 Working Modules</span></div>
    <div class="content">
      <div class="cols-2">
        <div class="diag-box"><img src="{d4}" alt="System Architecture"/><div class="cap">System Architecture (Streamlit + Python + Gemini v1beta REST)</div></div>
        <div class="diag-box"><img src="{d5}" alt="RAG Pipeline"/><div class="cap">TF-IDF Syllabus Grounding &amp; Refusal Guardrail</div></div>
      </div>
      <div class="card blue">
        <h3>Engineering &amp; API Resilience Decisions</h3>
        <p>Live testing caught <code>gemini-2.5-flash</code> HTTP 404 deprecation and <code>gemini-3-flash</code> 20 RPD caps. Our production engine (<code>code/pipeline.py</code>) uses direct <code>v1beta</code> REST JSON calls across <code>gemini-flash-lite-latest</code> with fallback to <code>gemini-3.5-flash-lite</code>, keeping API keys strictly in <code>st.secrets</code> / gitignored <code>.env</code>.</p>
      </div>
    </div>
    {footer(4)}
  </div>

  <!-- SLIDE 5: PROMPT STRATEGY P1-P3 -->
  <div class="slide">
    <div class="slide-hdr"><h1>4. Final Prompt Design Strategy (P1, P2, P3)</h1><span class="slide-tag">Zero Self-Grading Bias</span></div>
    <div class="content">
      <div class="cols-3">
        <div class="card blue">
          <h3>P1: Question Generator</h3>
          <p><code>temperature = 0.2</code> · JSON Mode</p>
          <ul>
            <li><strong>Role:</strong> Senior university professor.</li>
            <li><strong>Techniques:</strong> Revised Bloom's action verbs, MCQ 4-option rules, 2 few-shot JSON exemplars.</li>
            <li><strong>Guardrails:</strong> Zero hint leakage; formal academic English lock; returns <code>REJECTED</code> if off-syllabus.</li>
          </ul>
        </div>
        <div class="card amber">
          <h3>P2: Answer Key &amp; Rubric</h3>
          <p><code>temperature = 0.2</code> · JSON Mode</p>
          <ul>
            <li><strong>Role:</strong> Teaching assistant &amp; rubric designer.</li>
            <li><strong>Techniques:</strong> 2 few-shot exemplars forcing wrapped <code>{{"solutions":[...]}}</code> object; observable criteria.</li>
            <li><strong>Verification:</strong> Python asserts <code>sum(marks) == marks_per_question</code>.</li>
          </ul>
        </div>
        <div class="card green">
          <h3>P3: Quality Reviewer</h3>
          <p><code>temperature = 0.1</code> · JSON Mode</p>
          <ul>
            <li><strong>Role:</strong> Independent moderation critic.</li>
            <li><strong>Techniques:</strong> 5-axis 1–5 rubric (Clarity, Relevance, Answerability, Bloom, Difficulty) + 1 REVISE exemplar.</li>
            <li><strong>Rule:</strong> Forces <code>REVISE</code> + rewritten question if any score &lt; 4; appends teacher approval note.</li>
          </ul>
        </div>
      </div>
      <div class="card">
        <h3>Why 3 Separate Prompts Beat 1 Monolithic Prompt</h3>
        <p>Decoupling question synthesis from rubric creation eliminates answer-leakage in question stems, and running <code>P3</code> as a cold independent reviewer at <code>T=0.1</code> catches disguised cognitive mismatches (such as Test 10) that single-turn generation blindly approves.</p>
      </div>
    </div>
    {footer(5)}
  </div>

  <!-- SLIDE 6: ITERATIVE EVOLUTION v1-v4 -->
  <div class="slide">
    <div class="slide-hdr"><h1>5. Iterative Prompt Engineering Progression (v1 → v4)</h1><span class="slide-tag">Evidence-Driven Refinement</span></div>
    <div class="content">
      <table>
        <tr><th>Version</th><th>Changes Made</th><th>Why Changed</th><th>Observed Results (B1–B6 / Full Suite)</th></tr>
        <tr><td><strong>v1 (M1 Baseline)</strong></td><td>Single zero-shot generation prompt + unstructured prose reviewer.</td><td>Starting Milestone 1 baseline.</td><td><span class="fail">0/6 valid JSON</span>; B4 drifted to Compare for Evaluate; B5 dropped TCP congestion control; B6 wasted Reviewer call approving a refusal.</td></tr>
        <tr><td><strong>v2 (Decomposed)</strong></td><td>Split into P1, P2, P3 + System Roles + JSON schemas + P1 refusal.</td><td>Fix prose parsing &amp; prevent wasted reviewer calls.</td><td><strong>4/6 JSON, 4/6 Mark-Sums, 3/6 Bloom</strong>; B6 rejected cleanly at P1; P2 emitted bare JSON lists on B2/B3 and B3 MCQs omitted A–D options.</td></tr>
        <tr><td><strong>v3 (Few-Shot + Rubric)</strong></td><td>Added Bloom's verb table, MCQ options, few-shot JSON, 5-axis 1–5 rubric.</td><td>Eliminate bare-array breaks, missing MCQ choices &amp; lenient reviews.</td><td><strong>6/6 JSON, 6/6 Mark-Sums, 6/6 Bloom</strong>; however B4 self-rejected due to uncalibrated CoT conflict with learning-outcome verb.</td></tr>
        <tr><td><strong>v4 (Final Production)</strong></td><td>Formal English lock, sub-topic completeness, T=0.2/0.1, RAG + Python sum check.</td><td>Fix B4 over-refusal, Hinglish topic coverage &amp; stability.</td><td><span class="pass">12/13 Tests Passed</span> (7/7 Normal 5.0/5 PASS, 2/2 Invalid blocked locally, 3/4 Edge pass, 1 honest TF-IDF limit on Test 13).</td></tr>
      </table>
    </div>
    {footer(6)}
  </div>

  <!-- SLIDE 7: LIVE DEMO SCREENSHOTS -->
  <div class="slide">
    <div class="slide-hdr"><h1>6. Live Prototype Demonstration (Streamlit Cloud)</h1><span class="slide-tag">Real Executed Runs</span></div>
    <div class="content">
      <div class="cols-3">
        <div class="shot-box"><img src="{sc1}" alt="Normal Run"/><div class="cap">Test 1 (Normal): BST Apply → 2/2 Rubrics Valid, 5.0/5 PASS</div></div>
        <div class="shot-box"><img src="{sc10}" alt="Edge REVISE"/><div class="cap">Test 10 (Edge): Broad 2M Scope → P3 Flags REVISE + Rewrite</div></div>
        <div class="shot-box"><img src="{sc11}" alt="Invalid Reject"/><div class="cap">Test 11 (Invalid): 'idk' Blocked by Module 1 Validator</div></div>
      </div>
      <div class="card blue">
        <p><strong>Live App URL:</strong> <code>{esc(PROTO_URL)}</code> &nbsp;|&nbsp; Supports 7-topic public CS corpus, custom text, or <strong>PDF syllabus upload</strong> + JSON/Markdown export.</p>
      </div>
    </div>
    {footer(7)}
  </div>

  <!-- SLIDE 8: EVALUATION RESULTS & ERROR ANALYSIS -->
  <div class="slide">
    <div class="slide-hdr"><h1>7. 13-Case Evaluation &amp; Honest Error Analysis</h1><span class="slide-tag">7 Normal · 4 Edge · 2 Invalid</span></div>
    <div class="content">
      <div class="cols-2">
        <div class="card">
          <h3>Overall Benchmark Breakdown</h3>
          <table>
            <tr><th>Category</th><th>Count</th><th>Passed</th><th>Highlights</th></tr>
            <tr><td><strong>Normal (T1–T7)</strong></td><td>7</td><td class="pass">7 / 7</td><td>All 6 Bloom levels &amp; 4 types; 100% 5.0/5 P3 PASS</td></tr>
            <tr><td><strong>Edge (T8–T10, T13)</strong></td><td>4</td><td><strong>3 / 4</strong></td><td>Hinglish normalized; off-syllabus rejected; T10 REVISE caught</td></tr>
            <tr><td><strong>Invalid (T11–T12)</strong></td><td>2</td><td class="pass">2 / 2</td><td>Rejected at Module 1 Validator (0 LLM calls wasted)</td></tr>
          </table>
        </div>
        <div class="card amber">
          <h3>Two Key Diagnostic Cases</h3>
          <ul>
            <li><strong>Test 10 (Caught Disguised Bloom):</strong> P1 wrote <em>"Design a comparative synthesis..."</em> for <code>Create (2M)</code>. P3 detected it only tested analysis &amp; exceeded 2M scope (<code>3.6/5 REVISE</code>) and wrote a focused 2M question.</li>
            <li><strong>Test 13 (Honest Fail — Lexical RAG Limit):</strong> Querying <em>"Runtime cost of breaking recursive logic into subproblems"</em> matched <code>CS-PE-01</code> on word <code>"logic"</code> instead of Master Theorem (<code>CS-DSA-02</code>). P1 refused cleanly with zero hallucination.</li>
          </ul>
        </div>
      </div>
    </div>
    {footer(8)}
  </div>

  <!-- SLIDE 9: RESPONSIBLE AI & LIMITATIONS -->
  <div class="slide">
    <div class="slide-hdr"><h1>8. Responsible AI, Limitations &amp; Future Scope</h1><span class="slide-tag">Safety, Reliability &amp; Next Steps</span></div>
    <div class="content">
      <div class="cols-2">
        <div class="card green">
          <h3>Responsible AI Safeguards</h3>
          <ul>
            <li><strong>Zero Student PII:</strong> Processes only public/faculty syllabus materials.</li>
            <li><strong>Secret Isolation:</strong> API keys stored solely in <code>st.secrets</code> / gitignored <code>.env</code>; zero keys in Git history.</li>
            <li><strong>Grounding Refusal:</strong> Refuses out-of-context topics (Tests 9 &amp; 13) rather than fabricating facts.</li>
            <li><strong>Human Oversight:</strong> Every output mandates final faculty verification prior to exam use.</li>
          </ul>
        </div>
        <div class="card">
          <h3>Known Limitations &amp; Future Roadmap</h3>
          <ul>
            <li><strong>Lexical TF-IDF Limits (Test 13):</strong> Add hybrid dense embeddings (<code>gemini-embedding-001</code>) for semantic synonym matching.</li>
            <li><strong>Single-Pass Reviewer Variance:</strong> Add 3-pass self-consistency voting for borderline P3 scores.</li>
            <li><strong>Free-Tier 503 Spikes:</strong> Support multi-provider fallback &amp; async status updates.</li>
            <li><strong>STEM Diagrams &amp; Export:</strong> Add printable PDF/DOCX question papers &amp; rendered tree/Gantt visuals.</li>
          </ul>
        </div>
      </div>
    </div>
    {footer(9)}
  </div>

  <!-- SLIDE 10: REPOSITORY & TEAM CONTRIBUTIONS -->
  <div class="slide">
    <div class="slide-hdr"><h1>9. Team Contributions &amp; GitHub Repository</h1><span class="slide-tag">34% / 33% / 33% = 100%</span></div>
    <div class="content">
      <div class="cols-2">
        <div>
          <table>
            <tr><th>Member</th><th>Tasks Owned</th><th>Share</th></tr>
            <tr><td><strong>Jayant Kriplani</strong><br/><code>S24CSEU2763</code></td><td>3-step pipeline (<code>pipeline.py</code>), TF-IDF RAG (<code>rag.py</code>), Streamlit UI (<code>app.py</code>), Cloud deploy, 141s reel.</td><td><strong>34%</strong></td></tr>
            <tr><td><strong>Shubham Mittal</strong><br/><code>S24CSEU2764</code></td><td>Prompt design &amp; <code>v1</code>–<code>v4</code> iteration (<code>P1</code>–<code>P3</code>), Bloom's verbs, few-shot JSON &amp; 5-axis rubric.</td><td><strong>33%</strong></td></tr>
            <tr><td><strong>Ajay Chopra</strong><br/><code>S24CSEU2827</code></td><td>CS syllabus corpus, 13-case test harness, 5 SVG diagrams, Technical Report, M3 Report &amp; Slides.</td><td><strong>33%</strong></td></tr>
          </table>
        </div>
        <div class="shot-box"><img src="{sc_repo}" alt="GitHub Repo"/><div class="cap">Public GitHub Repo (9+ commits across M1 → M2 → M3)</div></div>
      </div>
    </div>
    {footer(10)}
  </div>

  <!-- SLIDE 11: CONCLUSION -->
  <div class="slide">
    <div class="slide-hdr"><h1>10. Key Takeaways &amp; Conclusion</h1><span class="slide-tag">From Ad-Hoc Prompts to Engineered Systems</span></div>
    <div class="content">
      <div class="cols-2">
        <div class="card blue">
          <h3>Core Engineering Outcomes</h3>
          <ul>
            <li>Delivered an end-to-end, publicly accessible assessment tool solving Problem Pool <strong>C3</strong>.</li>
            <li>Proved measurable iteration progress from <strong>0/6 JSON (v1)</strong> to <strong>12/13 full-suite pass rate (v4)</strong>.</li>
            <li>Demonstrated deterministic Python guardrails + independent 5-axis LLM moderation working together.</li>
          </ul>
        </div>
        <div class="card green">
          <h3>Project Artifacts Summary</h3>
          <ul>
            <li><strong>4 Versioned Prompt Sets</strong> (<code>v1</code>–<code>v4</code>) + 3 verbatim Final Prompt Sheets</li>
            <li><strong>5 Original Architecture/RAG Diagrams</strong> + 4 live UI/repo screenshots</li>
            <li><strong>13 Documented Evaluation Cases</strong> + 9-Chapter Final Technical Report</li>
          </ul>
        </div>
      </div>
    </div>
    {footer(11)}
  </div>

  <!-- SLIDE 12: THANK YOU / Q&A -->
  <div class="slide cover" style="text-align:center;">
    <h1 style="font-size:36pt; color:#ffffff; margin:0 0 12px 0;">Thank You — Questions &amp; Live Demo</h1>
    <p style="font-size:15pt; color:#dbeafe; margin:0 0 26px 0;">Team <strong>BEYOND THE PROMPT</strong> (<code>PE-B65-48</code>) · Batch B75 (B65-80) · Mentor: Dr. Sonal Kukreja</p>
    <div style="display:inline-block; text-align:left; background:rgba(255,255,255,0.12); padding:18px 26px; border-radius:12px; border:1px solid rgba(255,255,255,0.28);">
      <p style="color:#fff; font-size:12pt; margin:6px 0;"><strong>Live Streamlit Prototype:</strong> <code>{esc(PROTO_URL)}</code></p>
      <p style="color:#fff; font-size:12pt; margin:6px 0;"><strong>Public GitHub Repository:</strong> <code>{esc(REPO_URL)}</code></p>
      <p style="color:#fff; font-size:12pt; margin:6px 0;"><strong>Demo Walkthrough Reel (141s):</strong> <code>{esc(REEL_URL)}</code></p>
    </div>
  </div>

</body>
</html>
"""


def main() -> None:
    report_html = build_final_report()
    slides_html = build_presentation_slides()

    report_paths = [
        ROOT / "submission" / "PE-B65-48_B75.pdf",
        ROOT / "docs" / "PE-B65-48_B75.pdf",
    ]
    slides_paths = [
        ROOT / "submission" / "PE-B65-48_AssessMate_Slides.pdf",
        ROOT / "docs" / "PE-B65-48_AssessMate_Slides.pdf",
    ]

    render_pdf(report_html, report_paths)
    render_pdf(slides_html, slides_paths)
    print("Generated Milestone 3 Final Report and Slides PDFs cleanly.")


if __name__ == "__main__":
    main()
