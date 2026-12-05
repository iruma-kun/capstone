# FAP Copilot

FAP Copilot. NMC Family Adoption Programme. Offline-first health log. Indian MBBS students. Community Medicine faculty.

What: field capture. Notes. Vitals. Voice. Photo. Offline. Local AI. NMC reflections. Approve. Report.

Why: bus-to-hostel. Phone. No signal. Paper logbook pain.

How: capture PWA. Queue IndexedDB. Sync local hub. MedGemma. Approve HITL. 3-year report. Viva.

Run: uvicorn app.main:app. Login student@fap.test demo1234.

## Vision

- Make India paper-free by 2030.

- Digital logbook for every family.

- Zero paper. Zero cloud. Zero compromise.

## FAQ

**Q: What is FAP Copilot?**
A: Offline-first family health log for NMC Family Adoption Programme.

**Q: Why FAP?**
A: Digital family health record for adoption programme.

**Q: Who is it for?**
A: MBBS students first to third year. Community Medicine faculty.

**Q: What problem does it solve?**
A: Field capture offline. Hostel output. Paper logbook pain.

**Q: What does it capture?**
A: Notes. Vitals. Voice. Photo.

**Q: How does offline capture work?**
A: PWA queues in IndexedDB. Auto sync on online.

**Q: How does sync work?**
A: POST /api/v1/sync/visits. Idempotent via client_uuid.

**Q: Which AI model is used?**
A: MedGemma 2 E4B via litert-lm. Ollama fallback.

**Q: Why local AI?**
A: Privacy. DPDP. Air-gapped. No cloud.

**Q: How are NMC reflections made?**
A: Deterministic math plus local LLM. NMC what happened, so what, what next.

**Q: How is HITL done?**
A: pending_review. Approve or reject. Approve creates follow-up tasks.

**Q: How is 3-year report made?**
A: Approved visits. Trajectory. Viva questions.

**Q: How is clinical math done?**
A: Pure Python. BMI, BP, BG Prasad, dependency. No LLM math.

**Q: How is auth done?**
A: Argon2. JWT HTTP-only cookie. RBAC. Audit log.

**Q: How is audit done?**
A: Append-only. Actions logged.

**Q: How is security done?**
A: Local first. No cloud. Audit.

**Q: How is deployment done?**
A: Docker Compose. Postgres. Local AI.

**Q: What does it cost?**
A: Single box. Local LLM. Low marginal cost. No cloud LLM fees.

**Q: What are limitations?**
A: Local model accuracy. Offline OCR. Small pilot.

**Q: What makes it unique?**
A: Bus-to-hostel. Offline. Local AI. NMC specific.

**Q: What real-world usage?**
A: Village visits. Hostel review.

**Q: What is next?**
A: Pilot. More families. Faculty sign-off.

**Q: How is success measured?**
A: Fewer paper logs. Faster sign-off. Better trends.

**Q: How are failures handled?**
A: AI status failed. Retry. Mock mode.

**Q: How is LLM mock mode used?**
A: Tests. Offline fallback.

**Q: How is data kept private?**
A: Local first. No cloud. Audit.

**Q: How is faculty workflow handled?**
A: Faculty sign-off. Remarks.

**Q: How is student workflow handled?**
A: Own families. Own visits. Own tasks.

**Q: How is testing done?**
A: pytest. Clinical math. RBAC. Sync. HITL.

**Q: How is scale handled?**
A: Single box. Cohort. Families.

**Q: How is India paper-free by 2030 addressed?**
A: Digital logbook. Zero paper.
