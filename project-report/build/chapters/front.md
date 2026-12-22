== ABSTRACT ==
Preparing for a software engineering interview usually involves separate, unconnected activities: reviewing a resume, practising conceptual questions, solving coding problems and deciding what to study next. This report presents InterviewMind AI, an AI-powered interview preparation platform that connects these activities in a four-stage workflow. In Stage 1, a PDF or DOCX resume is analysed against one of ten job roles; each skill is linked to evidence classified as direct, equivalent, partial, listed only or shown in use, and a deterministic role match is computed from required skills (60%), preferred skills (15%) and practical evidence (25%). In Stage 2, an adaptive technical interview selects questions from the role, the resume and a curated question bank using rule-based filters and embedding-based semantic retrieval; answers are evaluated by a local large language model under a fixed JSON schema with misconception detection, and a labelled heuristic fallback is used when the model is unavailable. In Stage 3, three role-relevant coding problems are solved in a browser editor and judged on the server against visible and hidden tests, in a local operating-system sandbox or through Judge0; the score combines correctness (70), efficiency (15) and code quality (15), and problem difficulty adapts to performance. The problem dataset contains 568 problems from original and openly licensed sources, of which 551 were verified with passing reference solutions and rejected wrong submissions. In Stage 4, stage scores are combined with fixed weights re-normalised over the measured stages, and weaknesses are turned into a four-week training plan with measurable targets. The system is built with FastAPI, React and TypeScript, PostgreSQL hosted on Supabase, and Qwen3 models served locally by Ollama, so no cloud AI service is required and the language model never changes a computed score. The backend test suite passed 1,075 tests with none failing, and an end-to-end walkthrough with a synthetic candidate produced a consistent final report. Evaluation so far uses synthetic data only.

Keywords: interview preparation, resume analysis, job-role matching, adaptive interview, large language models, sentence embeddings, automated code assessment, online judge, personalised learning, explainable scoring

== ACKNOWLEDGEMENT ==
I express my sincere gratitude to my project supervisor, [Supervisor Name], for continuous guidance, constructive criticism and encouragement throughout the course of this project. The supervisor's insistence on accuracy and clarity shaped both the system and this report.

I am grateful to [Head of Department], Head of the Department of Computer Science and Engineering, for providing the facilities and a supportive environment for carrying out this work.

I thank the faculty members and the technical staff of [Institution Name] for their valuable suggestions and assistance during the reviews of this project.

I also acknowledge the developers and maintainers of the open-source software, models and openly licensed datasets on which this project builds.

Finally, I thank my family and friends for their patience, support and encouragement throughout my studies.

== DECLARATION ==
I, [Student Name], bearing Register Number [Register Number], hereby declare that the project report entitled "InterviewMind AI: An AI-Powered Interview Preparation Platform", submitted to [Institution Name] in partial fulfilment of the requirements for the award of the degree of Integrated Master of Technology in Computer Science and Engineering, is a record of original work carried out by me in the [Department] during the academic year [Academic Year], under the guidance of [Supervisor Name].

I further declare that the work reported in this project has not been submitted, either in part or in full, for the award of any other degree or diploma in this or any other institution, and that all sources used have been duly acknowledged.

== ABBREVIATIONS ==
AI | Artificial Intelligence
API | Application Programming Interface
AST | Abstract Syntax Tree
BERT | Bidirectional Encoder Representations from Transformers
CAT | Computerized Adaptive Testing
CORS | Cross-Origin Resource Sharing
CPU | Central Processing Unit
CSS | Cascading Style Sheets
DFD | Data Flow Diagram
DOCX | Office Open XML Word Document
ER | Entity–Relationship
ESCO | European Skills, Competences, Qualifications and Occupations
FR | Functional Requirement
GCC | GNU Compiler Collection
GPU | Graphics Processing Unit
HTML | HyperText Markup Language
HTTP | Hypertext Transfer Protocol
JDK | Java Development Kit
JSON | JavaScript Object Notation
JWT | JSON Web Token
LLM | Large Language Model
MBPP | Mostly Basic Programming Problems
NFR | Non-Functional Requirement
NLP | Natural Language Processing
ORM | Object-Relational Mapping
OS | Operating System
PDF | Portable Document Format
RAG | Retrieval-Augmented Generation
RAM | Random Access Memory
REST | Representational State Transfer
RLS | Row-Level Security
SHA | Secure Hash Algorithm
SLA | Service-Level Agreement
SPA | Single-Page Application
SQL | Structured Query Language
TF-IDF | Term Frequency–Inverse Document Frequency
UI | User Interface
UML | Unified Modeling Language
URL | Uniform Resource Locator
UUID | Universally Unique Identifier
