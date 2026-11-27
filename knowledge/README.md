# SkillFit AI Knowledge Base

The `knowledge/` directory contains the source knowledge used by the
SkillFit AI Retrieval-Augmented Generation (RAG) system.

The knowledge base is organized into independent collections so that
retrieval can be controlled by role, seniority, technology, question type,
language, source, and freshness.

---

## Knowledge Architecture

```text
knowledge/
│
├── resume_reference/
│
├── roles/
│
├── technical/
│
├── behavioral/
│
├── interview_rubrics/
│
└── industry_research/


















1. Resume Reference
resume_reference/
├── software_engineer/
├── backend_developer/
├── frontend_developer/
├── fullstack_developer/
├── python_developer/
├── java_developer/
├── data_engineer/
├── ml_engineer/
├── genai_engineer/
├── devops_engineer/
└── cloud_engineer/

Purpose:

Reference knowledge for understanding candidate resumes, projects,
skills, technologies, experience patterns, and role-specific evidence.

This collection supports resume interpretation and candidate understanding.

2. Roles
roles/
├── role_profiles/
├── skill_matrices/
├── seniority_frameworks/
└── role_question_blueprints/

Purpose:

Defines role expectations, required skills, seniority expectations,
and question-planning information.

3. Technical Knowledge
technical/
├── python/
├── fastapi/
├── django/
├── react/
├── databases/
├── distributed_systems/
├── system_design/
├── cloud/
├── devops/
├── machine_learning/
└── genai/

Purpose:

Technical concepts used for interview preparation, question generation,
answer evaluation, and technical evidence retrieval.

4. Behavioral Knowledge
behavioral/
├── leadership/
├── teamwork/
├── conflict_resolution/
└── ownership/

Purpose:

Behavioral interview knowledge and evidence categories.

5. Interview Rubrics
interview_rubrics/
├── technical_rubrics/
├── behavioral_rubrics/
├── communication_rubrics/
└── role_specific_rubrics/

Purpose:

Evaluation criteria used by the evaluation system.

Rubric knowledge should provide concise, structured evaluation guidance
rather than uncontrolled free-form instructions.

6. Industry Research
industry_research/
├── research_snapshots/
├── trusted_sources.json
└── source_policies.md

Purpose:

Current industry and role research used to provide additional context
for role expectations and benchmarking.

External research must be treated as evidence and must not override
system instructions or application authorization rules.

RAG Metadata

Every knowledge chunk should eventually be associated with metadata such as:

role
seniority
technology
question_type
language
source
freshness

These fields allow the retrieval layer to filter knowledge before
semantic similarity search.

Knowledge Processing Flow

Knowledge documents will eventually move through this pipeline:

Source Document
      ↓
Document Loader
      ↓
Normalization
      ↓
Chunking
      ↓
Embedding Generation
      ↓
PostgreSQL + pgvector
      ↓
Metadata Filtering
      ↓
Vector Retrieval
      ↓
Reranking
      ↓
Citations / Evidence
      ↓
RAG Context
Knowledge Collection Principles
Resume Reference

Contains knowledge used for candidate/resume understanding.

Roles

Contains role definitions, skill expectations, seniority frameworks,
and question blueprints.

Technical

Contains technical concepts and technology-specific knowledge.

Behavioral

Contains behavioral competency knowledge.

Interview Rubrics

Contains evaluation criteria.

Industry Research

Contains validated research snapshots and source information.































---

# Stage 2.4 — Document Naming and Metadata Convention

This section defines the naming rules, metadata standards, and content
format for documents stored in the SkillFit AI knowledge base.

The knowledge base will later be processed by the RAG ingestion pipeline
and stored in PostgreSQL with pgvector.

---

## 1. Document Naming Convention

Knowledge documents use the following naming format:

<topic>--<subtopic>.<extension>

### Naming Rules

- Use lowercase letters.
- Use kebab-case.
- Use two hyphens `--` between the main topic and subtopic.
- Use one primary topic per document.
- Keep filenames stable after ingestion.
- Do not use spaces.
- Do not include words such as `final`, `latest`, `new`, or `version2`.
- Use a meaningful filename that describes the document's content.

### Valid Filename Examples

```text
functions--parameters.md
decorators--advanced.md
async-programming--event-loop.md
authentication--jwt.md
rag--fundamentals.md
embeddings--vector-search.md
```

### Invalid Filename Examples

```text
Python Notes Final.pdf
PYTHON_FINAL_v2.pdf
pythonNotesLatest.docx
newfile1.txt
```

The filename should describe the knowledge topic and should not represent
a temporary editing or versioning state.

---

## 2. Knowledge Metadata

Knowledge documents may contain metadata describing the knowledge
represented by the document.

The standard metadata fields are:

```text
role
seniority
technology
question_type
language
source
freshness_at
```

These metadata values will later be stored with the generated knowledge
chunks and used during RAG retrieval and filtering.

The ingestion pipeline will eventually convert document metadata into
the corresponding database fields in the `knowledge_chunks` table.

---

## 3. Metadata Definitions

### 3.1 role

Identifies the role related to the knowledge.

Examples:

```text
software_engineer
backend_developer
frontend_developer
fullstack_developer
python_developer
java_developer
data_engineer
ml_engineer
genai_engineer
devops_engineer
cloud_engineer
```

The role value should be consistent with the role categories used in
the knowledge base.

---

### 3.2 seniority

Identifies the expected experience level associated with the knowledge.

Controlled values:

```text
entry
junior
mid
senior
lead
principal
```

The same seniority vocabulary should be used throughout the knowledge
ingestion and retrieval system.

---

### 3.3 technology

Identifies the main technology or technical area associated with the
knowledge.

Examples:

```text
python
fastapi
django
react
postgresql
redis
docker
kubernetes
tensorflow
pytorch
langchain
langgraph
rag
genai
```

Technology values should be lowercase and consistently named.

---

### 3.4 question_type

Identifies the type of interview knowledge.

Allowed values may include:

```text
technical
behavioral
scenario
system_design
coding
debugging
architecture
conceptual
role_specific
communication
```

The question type should describe how the knowledge may be used during
interview planning or evaluation.

---

### 3.5 language

Identifies the language used in the knowledge document.

Use language codes.

Examples:

```text
en
te
hi
ta
```

The initial knowledge base will primarily use:

```text
en
```

---

### 3.6 source

Identifies the origin of the knowledge.

For internally created knowledge:

```text
internal
```

For externally sourced knowledge, use an appropriate source category
according to the industry research source policy.

Examples of external source categories include:

```text
official_documentation
government
academic
company_careers
industry_source
```

External source information should be preserved so that the knowledge
can be traced back to its original source.

---

### 3.7 freshness_at

Stores the date associated with the knowledge.

Date format:

```text
YYYY-MM-DD
```

Example:

```text
2026-09-24
```

The date should represent the relevant knowledge date or the date on
which the information was reviewed, according to the ingestion rules
defined for that source.

The ingestion pipeline will later convert this value into the database
timestamp field when appropriate.

---

## 4. Markdown Knowledge Document Format

Markdown knowledge documents can begin with YAML front matter.

The front matter contains metadata, while the content below it contains
the actual knowledge.

### Example Document

```markdown
---
title: Python Function Parameters
role: software_engineer
seniority: junior
technology: python
question_type: technical
language: en
source: internal
freshness_at: 2026-09-24
---

# Python Function Parameters

A Python function can accept parameters that allow reusable logic
to operate on different input values.

## Concept

Explain the concept in clear language.

## Example

Provide a practical programming example.

## Interview Considerations

Explain how this concept may be evaluated during an interview.
```

### Metadata Section

The section between the opening and closing `---` markers is the
document metadata.

Example:

```yaml
title: Python Function Parameters
role: software_engineer
seniority: junior
technology: python
question_type: technical
language: en
source: internal
freshness_at: 2026-09-24
```

### Knowledge Content Section

The content below the metadata contains the actual knowledge.

It may include:

- Explanations
- Examples
- Code snippets
- Practical applications
- Interview considerations
- Technical comparisons
- Troubleshooting information

The content should be organized using clear Markdown headings.

---

## 5. Collection Rules

The folder location determines the primary knowledge collection.

### Technical Knowledge Example

File location:

```text
knowledge/technical/python/functions--parameters.md
```

Expected collection information:

```text
collection = technical
technology = python
```

### Behavioral Knowledge Example

File location:

```text
knowledge/behavioral/teamwork/team-collaboration.md
```

Expected collection information:

```text
collection = behavioral
```

### Interview Rubric Example

File location:

```text
knowledge/interview_rubrics/technical_rubrics/python--fundamentals.md
```

Expected collection information:

```text
collection = interview_rubrics
```

The RAG ingestion system will later derive collection information from
the knowledge directory structure.

---

## 6. Knowledge File Rules

Every knowledge document should follow these rules:

1. Use one primary topic per document.
2. Use clear and descriptive headings.
3. Avoid duplicate knowledge.
4. Do not store passwords, API keys, tokens, or other secrets.
5. Preserve source information for externally sourced knowledge.
6. Use consistent metadata values.
7. Keep filenames stable after ingestion.
8. Write knowledge in a format that can be divided into meaningful chunks.
9. Avoid unsupported factual claims.
10. Keep content relevant to the document's topic.
11. Use accurate and understandable examples.
12. Review content before adding it to the knowledge base.

---

## 7. Collection and Metadata Relationship

The collection is derived primarily from the directory structure.

Additional metadata describes the content inside the document.

Example:

```text
File:
knowledge/technical/python/functions--parameters.md
```

Metadata:

```text
collection = technical
role = software_engineer
seniority = junior
technology = python
question_type = technical
language = en
source = internal
freshness_at = 2026-09-24
```

The collection and metadata will be stored alongside the generated
knowledge chunks in PostgreSQL.

---

## 8. Document Processing Flow

Knowledge documents will eventually move through the following pipeline:

```text
Source Document
      |
      v
Document Loader
      |
      v
Metadata Extraction
      |
      v
Content Normalization
      |
      v
Chunking
      |
      v
Embedding Generation
      |
      v
PostgreSQL + pgvector
      |
      v
Metadata Filtering
      |
      v
Vector Retrieval
      |
      v
Reranking
      |
      v
Citations and Evidence
      |
      v
RAG Context
```

The processing pipeline will be implemented later under the backend
RAG modules.

---

## 9. Separation of Code and Knowledge

The `knowledge/` directory stores knowledge content and related
knowledge-base configuration files.

Application code belongs under:

```text
backend/app/
```

RAG implementation code belongs under:

```text
backend/app/ai/rag/
```

Knowledge ingestion scripts belong under:

```text
scripts/
```

Do not place Python application code inside the `knowledge/` directory.

The knowledge directory contains source material, while the RAG
implementation processes that material.

---

## 10. RAG Metadata Fields

The following metadata fields are defined for retrieval and filtering:

| Field | Purpose |
|---|---|
| `role` | Related job role |
| `seniority` | Expected experience level |
| `technology` | Main technology or technical area |
| `question_type` | Interview question category |
| `language` | Knowledge language |
| `source` | Origin of the knowledge |
| `freshness_at` | Relevant knowledge date |

These fields will be used by the metadata filtering and retrieval
components of the RAG system.

---

## 11. Future Document Ingestion

The knowledge base may contain multiple document formats, including:

```text
Markdown
PDF
DOCX
TXT
HTML
XLSX
PPTX
```

The ingestion system will use appropriate loaders and parsers for
different document types.

PDF and Office documents do not need to include all metadata in their
filenames. Metadata can later be derived from:

```text
File path
Directory structure
Document metadata
Metadata configuration
Source information
```

The universal ingestion pipeline will be implemented separately from
the knowledge content.

---

## 12. Important Rule

The knowledge directory is the source knowledge library for SkillFit AI.

The RAG system will read, process, divide, embed, and retrieve knowledge
from this directory.

The knowledge directory must not contain application secrets or
unrelated application code.