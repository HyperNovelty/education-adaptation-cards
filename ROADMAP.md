# Roadmap

This repository explores the idea that the next classroom may be a folder: a durable workspace where mission, sources, questions, misconceptions, assessment evidence, and human review gates live in files rather than only in chat memory.

## Near-term maintainer work

- Keep renderer and report regression fixtures fresh for every valid review-state surface.
- Keep `examples/rendered/public_domain_learning_dossier.html` fresh with the exact offline HTML check command in the README; it is a local reviewer surface, not a classroom-readiness or deployment artifact.
- Keep the learner-inquiry status report and its three checked-in freshness artifacts fresh; it is a human-review surface, not learner scoring, diagnosis, readiness, approval, or deployment authority.
- Keep the assessment-gate status report and its three checked-in freshness artifacts fresh; it is a human-review surface, not scoring, grading, diagnosis, profiling, automatic gate decisions, readiness, approval, or deployment authority.
- Keep the reviewer action queue and its three checked-in freshness artifacts fresh; it is a flat source-ordered convenience surface, not a ranking, score, readiness decision, approval, or deployment authority.
- Keep `examples/rendered/public_domain_reviewer_action_queue.html` fresh with its exact offline HTML check; it is a read-only browser projection of the queue, not a ranking, score, readiness decision, approval, or deployment authority.
- Keep `examples/rendered/public_domain_review_bundle_manifest.json` fresh with its exact-byte check; it binds the explicit public-domain review bundle for offline handoff inspection, not evidence truth, educational quality, readiness, approval, grading, or deployment.
- Keep `examples/rendered/public_domain_review_bundle_index.html` fresh with its exact offline HTML check; it is a navigation-only entry point, not scoring, grading, ranking, readiness, approval, or deployment authority.
- Keep `examples/rendered/public_domain_review_bundle_audit.json` fresh with its exact-byte audit check; it combines explicit manifest identity, offline link coverage, and passive-content checks without recursive discovery or authority to approve or deploy.
- Use `scripts/check_generated_freshness.sh` as the canonical maintainer exam for all checked-in generated reports and public-domain dossier/queue artifacts.
- Keep the project local/reference-only: no student or family data, no biometric collection, no emotion inference, no proctoring recordings, no behavior scoring, no LMS integration, no classroom deployment, and no account actions.
- Keep proposed learner/tutor conversation transcripts and conversation recordings blocked by exact named-field checks before any renderer or schema support.
- Keep proposed learner device identifiers, network addresses, and precise locations blocked by exact named-field checks before any renderer or schema support; generic device, IP, and location keys remain unbanned.

## Program fit

- **Codex for OSS:** Codex can help maintain fixture coverage, validator behavior, docs, and issue triage for a public education-verification schema.
- **Codex Open Source Fund:** API credits would support expansion of open fixtures and verification examples around AI-assisted learning infrastructure.

## Good first issues

- Add more invalid examples for future local-only surfaces as new field names are proposed, before any renderer support is added.

## Recently completed

- Added exact forbidden-field checks, synthetic nested fixtures, deterministic inventory coverage, and renderer fail-closed regressions for learner/tutor conversation transcripts and conversation recordings.
- Added exact forbidden-field checks, synthetic nested fixtures, deterministic inventory coverage, and renderer fail-closed regressions for learner tracking fields: persistent device identifiers, network addresses, and precise location.

- Added a deterministic, self-contained offline HTML review packet for the public-domain folder dossier, with fail-closed validation, escaping, freshness checks, and focused regression coverage.
- Added a deterministic, self-contained offline HTML projection of the public-domain reviewer action queue, with source-ordered items, counts, bindings, fail-closed input handling, atomic output, freshness checks, and focused regression coverage.
- Added a deterministic standard-library public-domain review-bundle manifest with fixed inventory order, byte sizes, lowercase SHA-256 hashes, fail-closed path checks, atomic output, exact-byte check mode, and adversarial regression coverage.
- Added a deterministic, self-contained offline review-bundle index with explicit relative links, fail-closed target checks, atomic output, freshness integration, manifest binding, and adversarial regression coverage.
- Added a deterministic standard-library review-bundle audit for explicit manifest identity, offline-index coverage, and passive-content boundaries; its maintainer-side report remains outside the manifest and index to avoid circular hashing.

- Added a deterministic learner-inquiry status report CLI with minimal, review-packet, and public-domain freshness artifacts and explicit non-authority attention semantics.
- Added a deterministic assessment-gate status report CLI with minimal, review-packet, and public-domain freshness artifacts and explicit non-authority attention semantics.
- Added a deterministic flat reviewer action queue CLI with minimal, review-packet, and public-domain freshness artifacts and explicit non-authority semantics.

- Added a deterministic dossier evidence-coverage report CLI and checked-in public-domain freshness report for source/evidence link inspection.
- Extended the forbidden future-authority field gate for biometric data, emotion inference, proctoring recordings, learner behavior scores, and family contact data.
- Added public-safe invalid fixtures proving those sensitive learner-data fields fail closed before generic key checks.
- Added a named forbidden future-authority field gate for learner identity, student records, LMS fields, classroom deployment, gradebook writes, automated grading, and auto-publish.
- Added public-safe invalid fixtures for `review_packet.student_id`, card `lms_export`, dossier `classroom_deployment`, and assessment-gate `gradebook_write`.
- Added a deterministic forbidden-authority inventory CLI and checked-in freshness report.
- Added schema fields for learner questions that remain unanswered or insufficiently sourced.
- Added misconception evidence objects with source IDs, severity, and teacher/reviewer response.
- Added a negative fixture for a card that has learner questions without misconception evidence.
- Expanded the markdown renderer with learner-question and misconception-evidence sections.
- Added a public-domain folder-based learning dossier example with mission, source/reference sheet, question map, practice task, evidence checklist, and review gate metadata.
- Hardened card-level learner-question and misconception-evidence source bindings, including duplicate source IDs, malformed status/source combinations, and undeclared source references.
- Added invalid fixtures for source-bound learner questions without source IDs and misconception evidence with undeclared source IDs.
- Added a deterministic review-boundary report CLI with checked-in JSON freshness checks for packet, dossier, review-gate, and card human-review states.
- Added packet, dossier mission, and dossier review-gate negative fixtures for promoted review states.
- Added renderer fail-closed review-boundary handling so promoted or invalid fixtures exit with labeled `render_boundary=failed` output before markdown writes.
- Added checked-in review-boundary JSON reports for the review-packet and minimal fixtures, with unittest freshness checks.
