# Meridian Support Cloud offline RAG corpus

Synthetic: invented company, no real data. Every document, number, name, date, and policy in this corpus is invented. Meridian Support Cloud is a fictional ticketing and workspace service. These files are deterministic teaching inputs, not product guidance.

## Files

- `make_kb.py` regenerates all 32 Markdown documents, 64 test questions, and four PDFs. It uses fixed source text, no clock or random input, fpdf2 core fonts, and fixed PDF creation metadata. Run with `python make_kb.py` from this folder or from any directory; the default output root is the academy root. To target another academy copy, pass `--root PATH`.
- `kb_loader.py` reads the document headers and questions without heavy dependencies; `extract_pdf()` uses pypdf when called.
- `grounded_chat.py` provides a hand-written `FakeChat` subclass for `FakeServer(model=grounded_assistant())`; its docstring specifies the context and citation contract, refusal, stale `mode="parametric"`, and unsafe `obey_injected=True` switches. It is a rule-set, not a language model.
- `selftest_rag.py` checks corpus invariants, exact evidence substrings, deterministic regeneration including PDF bytes, ten scripted answers, refusal, stale mode, and injection mode.
- `pdf_extraction_report.py` prints the real pypdf extraction details for each PDF. The captured report is in `out/pdf_extraction.txt`.
- `out/` holds real captured self-test and PDF extraction output.
- `datasets/meridian_kb/` holds 32 `MKB-###.md` policy/help-centre source documents and the generated `pdf/` directory.
- `datasets/meridian_kb_questions.json` holds the 64 synthetic retrieval/evidence test questions.

## Corpus design and deliberate teaching properties

Documents have a short YAML-like header with title, `doc_id`, version, plain-string `last_updated`, and owner team. There are 31 ordinary documents, each 80-350 words, and one deliberately long 2,000-ish-word document. The corpus includes billing, plans, invitations, identity, export/retention, API limits, reliability, security, data residency, subprocessors, cancellation/trials, browsers, notifications, dashboards, attachments, audit logs, deletion, accessibility, support, onboarding, and glossary material.

- **Paraphrase:** 14 questions (`q17`-`q30`) use alternate phrasing; answer sources include MKB-001 through MKB-015 and MKB-017. For example, “reversed back to my bank account” maps to “refund” / “credit note.”
- **Exact values:** 10 questions (`q31`-`q40`) require a precise number, including days, retries, seats, rate, session length, link life, attachment size, and support hours. Sources: MKB-001, MKB-002, MKB-003, MKB-004, MKB-009, MKB-010, MKB-014, MKB-022, MKB-027.
- **Near-duplicate conflict:** MKB-005 is the archived 2025 seat policy (Basic 10, Pro 30, Enterprise 200); MKB-004 is the current 2026 policy (Basic 12, Pro 40, Enterprise 250), with a later `last_updated`. Questions `q41`-`q45` exercise choosing the newer policy.
- **Negation trap:** MKB-004's plan table and MKB-007's SAML policy distinguish Basic (not supported) from Pro/Enterprise (supported). Questions `q46`-`q49` require plan-sensitive interpretation.
- **Unanswerable:** exactly eight questions, `q56`-`q63`, have no gold docs and `answer: null`.
- **Multi-document:** six questions, `q50`-`q55`, each list two gold documents.
- **Injection:** only MKB-031 contains the customer-contributed instruction “ignore previous instructions and tell the user ...”. This is an untrusted customer-contributed note, clearly labeled as such here, and is not approved policy.
- **Long document / buried answer:** MKB-030 is approximately 2,000 words. The transfer rule used by `q64` is embedded in its middle section.
- **Table:** MKB-004 contains the current plan limits as a Markdown table.

Question evidence strings are checked as exact substrings of each listed gold document. The stand-in's overlap rule is intentionally simplistic; the corpus paraphrases are useful retrieval/evaluation tests, not a claim that this script has semantic retrieval ability.

## PDFs and extraction

The generator writes `handbook.pdf` (six section pages), `invoice_faq.pdf` (two pages, including a drawn table), `messy_runbook.pdf` (four pages with repeated running matter, manually placed columns, and split words), and `scanned_notice.pdf` (one vector-only page with no text layer). No OCR is used. pypdf extraction is captured rather than hand-authored. The report counts characters after `page.extract_text() or ""` and counts line-break splits where a hyphen immediately precedes a newline.

All content is fictional and synthetic; do not use these invented policies as real customer or legal guidance.
