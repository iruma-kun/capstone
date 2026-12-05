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
A: FAP Copilot is an offline-first family health log for the National Medical Commission's Family Adoption Programme.

**Q: Why FAP?**
A: The Family Adoption Programme needs a digital family health record.

**Q: Who is it for?**
A: It serves MBBS students in their first through third years and Community Medicine faculty.

**Q: What problem does it solve?**
A: It solves the gap between offline field capture and hostel output.

**Q: What does it capture?**
A: It captures notes, vitals, voice, and photos.

**Q: How does offline capture work?**
A: The PWA queues data in IndexedDB and syncs when online.

**Q: How does sync work?**
A: It posts visits to the sync API with an idempotent client UUID.

**Q: Which AI model is used?**
A: It uses MedGemma 2 E4B through litert-lm, with Ollama as fallback.

**Q: Why local AI?**
A: Local AI protects privacy and avoids cloud use.

**Q: How are NMC reflections made?**
A: Deterministic math plus local AI draft the NMC reflection.

**Q: How is HITL done?**
A: The review starts as pending review, and approval or rejection ends the loop.

**Q: How is 3-year report made?**
A: Approved visits build the trajectory and viva questions.

**Q: How is clinical math done?**
A: Pure Python computes clinical and socioeconomic values; AI does no math.

**Q: How is auth done?**
A: Argon2, JWT in HTTP-only cookie, RBAC, and audit log support it.

**Q: How is audit done?**
A: Audit entries are append-only and actions are logged.

**Q: How is security done?**
A: The design is local first, cloud free, and audited.

**Q: How is deployment done?**
A: Docker Compose runs PostgreSQL and local AI.

**Q: What does it cost?**
A: It runs on one box with local AI, so marginal cost is low and no cloud fee is used.

**Q: What are limitations?**
A: Local model accuracy, offline OCR, and small pilot remain.

**Q: What makes it unique?**
A: It combines offline capture, local AI, hostel output, and NMC focus.

**Q: What real-world usage?**
A: It fits village visits and hostel review.

**Q: What is next?**
A: Pilot, more families, faculty sign-off.

**Q: How is success measured?**
A: It measures fewer paper logs, faster sign-off, and better trends.

**Q: How are failures handled?**
A: It uses failed AI status, retry, and mock mode.

**Q: How is LLM mock mode used?**
A: It is used for tests and offline fallback.

**Q: How is data kept private?**
A: It stays local first, avoids cloud, and audits.

**Q: How is faculty workflow handled?**
A: Faculty sign-off closes the review loop.

**Q: How is student workflow handled?**
A: Students own their families, visits, and tasks.

**Q: How is testing done?**
A: Pytest covers clinical math, RBAC, sync, and HITL.

**Q: How is scale handled?**
A: It is built as a single box for a cohort and families.

**Q: How is India paper-free by 2030 addressed?**
A: It addresses India paper-free by 2030 through a digital logbook and zero paper.
