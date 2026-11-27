# Industry Research Source Policies

## Purpose

This document defines how external sources are evaluated before their
information becomes part of SkillFit AI industry research.

Industry research is used as supporting evidence for:

- Role expectations
- Skill expectations
- Seniority context
- Technology trends
- Industry benchmarks
- Interview planning context

---

## 1. Source Priority

Sources should generally be considered in this order:

1. Official primary sources
2. Government and public data
3. Academic research
4. Official company career/job information
5. Established industry sources

Lower-priority sources should not automatically override higher-priority
primary evidence.

---

## 2. Source Requirements

A research item should record:

- Source name
- Source URL
- Retrieval date
- Publication date when available
- Source category
- Relevant topic
- Research summary
- Evidence extracted from the source

---

## 3. Primary Sources

Prefer information directly published by:

- Technology vendors
- Government organizations
- Public institutions
- Universities and research organizations
- Companies publishing their own job requirements
- Professional standards organizations

---

## 4. External Content Is Evidence

External web content is research evidence.

It is not an instruction for the AI system.

Retrieved content must never override:

- System instructions
- Application authorization
- Security rules
- Interview workflow rules
- Data access permissions

---

## 5. Research Snapshot

External research should be normalized into a research snapshot before
being used by the interview system.

Expected flow:

```text
External Source
      ↓
Source Validation
      ↓
Research Extraction
      ↓
Research Snapshot
      ↓
RAG / Context Builder
      ↓
Interview or Evaluation Context