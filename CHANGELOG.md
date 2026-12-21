# Changelog

- Added exact fail-closed boundaries for proposed learner/tutor conversation transcript and conversation recording fields, with synthetic nested fixtures, inventory freshness, and renderer regression coverage.

- Added exact fail-closed boundaries for proposed learner device identifiers, network addresses, and precise-location fields, with synthetic nested fixtures, inventory freshness, and renderer regression coverage; generic near-miss keys remain allowed.

- Added `scripts/audit_review_bundle.py` and the checked-in public-domain audit report. It combines exact manifest identity, explicit offline-index link coverage, and passive-content checks without recursive discovery; the report is a maintainer-side decision surface and adds no truth, quality, grading, readiness, approval, or deployment authority.

- Added `scripts/render_review_bundle_index_html.py` and the checked-in public-domain offline review-bundle index. It presents the explicit source fixture, reports, dossier/queue surfaces, and exact-byte manifest in stable relative-link order; it is navigation only and adds no scoring, grading, ranking, readiness, approval, or deployment authority.

- Added `scripts/build_review_bundle_manifest.py` and the checked-in public-domain review-bundle manifest. It records the explicit source fixture and checked-in JSON, Markdown, and HTML review artifacts by repository-relative path, byte size, and lowercase SHA-256 hash; the manifest is an integrity aid only and adds no evidence, readiness, approval, grading, or deployment authority.

- Added `scripts/render_reviewer_action_queue_html.py` and the checked-in public-domain HTML queue artifact. It is a deterministic, self-contained browser projection of the existing source-ordered queue with counts, reasons, locations, and source/evidence bindings; it adds no ranking, scoring, readiness, approval, or deployment authority.

- Added `scripts/check_generated_freshness.sh` as the tracked canonical maintainer command for the complete checked-in generated-artifact freshness exam.

- Added `scripts/report_reviewer_action_queue.py` and three deterministic freshness reports. The flat source-ordered queue combines pending local packet, dossier, card, learner-question, misconception-evidence, and assessment-gate review items without ranking, scoring, readiness, approval, or deployment authority.

- Added `scripts/report_assessment_gate_status.py` and deterministic freshness reports for all three valid fixtures. The report inventories assessment-card gate statuses/evidence and the optional dossier review gate for human inspection only; attention items do not score, grade, diagnose, profile, decide gates automatically, claim readiness, approve use, or authorize deployment.

## 2026-10-26

- Added a deterministic, self-contained Windows-openable HTML review packet for the public-domain learning dossier, with fail-closed validation, offline boundaries, and focused tests. It remains local review material only.

## 2026-10-19

- Added `scripts/report_learner_inquiry_status.py` and deterministic freshness reports for all three valid fixtures. The report inventories learner-question status/source bindings and misconception evidence for human inspection only; attention items do not score, grade, diagnose, profile, claim readiness, approve use, or authorize deployment.

## 2026-10-12

- Extended the validator-level forbidden future-authority field scan for `biometric_data`, `emotion_inference`, `proctoring_recording`, `behavior_score`, and `family_contact`, each with a specific fail-closed reason before generic key checks.
- Added public-safe synthetic invalid fixtures and regression coverage proving exact locations, exact reasons, recursive scanning, and renderer fail-closed behavior without supporting real learner/family data or surveillance.
- Regenerated the deterministic forbidden-authority inventory at `examples/rendered/forbidden_authority_fields.json`.

## 2026-09-21

- Added `scripts/report_dossier_evidence_coverage.py`, a stdlib CLI that inventories public-domain learning-dossier source and evidence links without approval, grading, classroom-readiness, or deployment claims.
- Added a checked-in deterministic public-domain evidence-coverage report and unittest coverage for freshness checks, invalid input, validation failures, stale check non-mutation, and path/authority wording boundaries.

## 2026-09-01

- Added a validator-level forbidden future-authority field scan that fails before generic key checks for learner identity, student records, LMS fields, classroom deployment, gradebook writes, automated grading, and auto-publish.
- Added public-safe invalid fixtures for packet `student_id`, card `lms_export`, dossier `classroom_deployment`, and assessment-gate `gradebook_write`.
- Added `scripts/report_forbidden_authority_fields.py` and a checked-in deterministic inventory at `examples/rendered/forbidden_authority_fields.json`.

## 2026-08-31

- Hardened `scripts/render_learning_dossier.py` to fail closed with labeled `render_boundary=failed` output for malformed JSON, non-object JSON, validation failures, and promoted review-boundary states before any markdown write or check mutation.
- Added checked-in deterministic review-boundary JSON reports for the review-packet and minimal fixtures.
- Added unittest renderer/report regressions covering promoted packet, dossier mission, dossier gate, and card states plus freshness checks for all checked-in boundary reports and the public-domain markdown render.

## 2026-08-24

- Added `scripts/report_review_boundaries.py`, a stdlib CLI that inventories local-only packet, dossier, review-gate, and card human-review states with human or deterministic JSON output.
- Added a checked-in public-domain review-boundary JSON report plus check mode for freshness validation.
- Added public-safe invalid fixtures and regression tests for promoted packet status, dossier mission review state, and dossier review-gate status.

## 2026-08-03

- Hardened local validation for learner-question and misconception-evidence source bindings, including duplicate source IDs, status/source consistency, and undeclared card source references.
- Added public-safe invalid fixtures and focused regression tests for malformed learner-question source state and undeclared misconception evidence source IDs.
- Updated schema descriptions and reviewer docs to reflect enforced source-binding semantics.

## 2026-07-31

- Added optional top-level `learning_dossier` metadata for folder-based mission, source/reference sheet, question map, practice task, evidence checklist, and review gate sections.
- Added a public-domain folder dossier fixture and checked-in deterministic Markdown render using Lewis Carroll's 1865 `Alice's Adventures in Wonderland`.
- Added validator and renderer coverage for dossier evidence/review requirements while preserving the exactly-one teacher/student/assessment-gate card contract.
