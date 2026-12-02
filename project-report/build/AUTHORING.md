# Authoring guide for the final-year project report

You are writing chapters of a university final-year (5-year Integrated M.Tech CSE) project report about the
"InterviewMind AI" interview preparation platform in E:\interview. Formal academic English, understandable,
concepts explained before implementation. Everything must match the ACTUAL source code. Read
`project-report/build/FACTS.md` first: its numbers are verified and must be used exactly.

## Hard rules
- Documentation only. Do NOT modify anything outside `E:\interview\project-report\build\chapters\`,
  `...\build\diagrams\`, `...\build\refs\` and `E:\interview\project-report\assets\`. No git, no database access,
  no package installs, no network calls to project services. Do not read or quote `.env` files or secrets.
- Never invent: features, numbers, test results, algorithms, weights, file names, references, authors, DOIs, URLs.
  Verify weights/thresholds in the code before stating them (cite the file, e.g. `app/domain/coding_scoring.py`).
  If something cannot be verified, write that it could not be verified.
- Do not call a weighted score or rule-based method "machine learning". Distinguish deterministic algorithms,
  heuristics, embedding-based methods and LLM-based operations.
- Do not claim voice/camera features work everywhere; they depend on browser APIs (not verified in tests).
- Use synthetic examples only (e.g. the synthetic candidate "Alex Rivera (synthetic)"). No personal data.
- No placeholders such as "TBD", "lorem", "[insert]" in your chapters (university details are handled elsewhere).

## Chapter file format (`build/chapters/chNN.md`, UTF-8)
- `# Chapter Title` exactly once at the top (no number; the builder numbers chapters).
- `## Section title`, `### Subsection title` (numbered automatically: 5.1, 5.1.1). `#### Heading` = unnumbered
  run-in heading. Do not type numbers in headings.
- Paragraphs: plain text separated by a blank line. Inline: `**bold**`, `*italic*`, `` `code` ``.
- Lists: lines starting with `- ` (bullets) or `1. ` (numbered). One item per line; no nested lists.
- Figure: a line `[[FIG:fig5_match_flow|Caption sentence ending with a full stop.]]` where `fig5_match_flow` is a
  diagram id (rendered to `assets/fig5_match_flow.png`). Put an explanatory paragraph before or after each figure.
  Refer to figures in text as `{ref:fig5_match_flow}` (becomes "Figure 5.3").
- Table: a line `[[TABLE:tab5_weights|Caption.]]` immediately followed by a Markdown pipe table
  (header row, `|---|` separator row, data rows). Refer to it as `{ref:tab5_weights}` (becomes "Table 5.2").
  Keep tables at most 6 columns; cell text short.
- Equation: a line `$$ RoleMatch = 0.60·R + 0.15·P + 0.25·E $$ {eq:eq5_match}` (plain text / Unicode maths).
  Refer to it as `{ref:eq5_match}` (becomes "Equation (5.1)"). Define every symbol after the equation.
- Code / pseudocode: fenced blocks ```` ```text ```` (pseudocode) or ```` ```python ```` (short real excerpts,
  at most ~20 lines, never whole files). Pseudocode style: ALGORITHM name / INPUT / OUTPUT / numbered steps.
- Citations: `[@key]` (e.g. `[@vaswani2017]`). Keys must exist in your refs file `build/refs/<yourletter>.md`
  with one line per entry: `key | IEEE-style reference text | URL`. Only real, verifiable sources: official
  documentation pages (FastAPI, React, PostgreSQL, Supabase, Ollama, Judge0, Monaco, SQLAlchemy, Vite, OWASP ...)
  and genuine papers. Verify with WebSearch/WebFetch before adding a paper. If unsure, use the official
  documentation instead. Do not cite the same thing under two keys; prefer these shared keys when relevant:
  fastapi, react, typescript, vite, tailwind, sqlalchemy, alembic, pydantic, postgresql, supabase_rls, ollama,
  qwen3, judge0, monaco, vitest, pytest, owasp_top10, rfc7519_jwt (only define a shared key in your refs file if
  you cite it).

## Diagram specs (`build/diagrams/<id>.json`, rendered by `python build/render.py build/diagrams/<id>.json`)
Read the docstring at the top of `build/render.py`. Types: flow/blocks (rows of nodes, edges, groups), sequence,
er, usecase. Rules for readable A4 output:
- At most ~5 nodes per row and ~9 rows; node text <= 12 words; set `"w"` (2.0-3.4) for wider boxes.
- Edge labels <= 4 words. Back edges (to an earlier row) are routed along the left/right side automatically.
- Sequence diagrams: <= 6 participants, <= 14 messages, message text <= 10 words.
- After rendering, LOOK at the PNG (Read the image file) and fix overlaps or clipping by changing rows, widths,
  `col_gap`, or shortening text. Every diagram must reflect the real implementation.
- Ids are prefixed by chapter: `fig5_...`, `fig7_...`. Existing: `fig4_1_architecture` (overall architecture),
  `fig4_3_workflow` (four-stage workflow) — owned by the Chapter 4 writer; `fig7_seq` is a sample that the
  Chapter 7 writer should replace with its own `fig7_submit_seq` (delete nothing; just do not reference fig7_seq).

## Shared figure ids for screenshots (provided by the editor; you may reference them, do not create them)
`shot_home_stage1`, `shot_stage1_breakdown`, `shot_stage2_interview`, `shot_stage2_results`,
`shot_stage3_problem`, `shot_stage3_evaluation`, `shot_stage3_results`, `shot_stage4_report` — real screenshots of
the synthetic end-to-end run (Chapter 14 uses them).

## When done
Report: files written, word count per chapter, figure ids, table ids, refs keys, and anything you could not verify.
