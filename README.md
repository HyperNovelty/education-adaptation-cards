# iPublishOS / Agent OS Education Adaptation Cards

Local-only mock contract for attaching teacher, student, and assessment/gate education adaptation cards to iPublishOS / Agent OS review packets.

JSON schema and fixtures for AI-era education adaptation cards: source-bound learner questions, misconception evidence, assessment gates, and human review.

## Included

- `schemas/education_adaptation_cards.schema.json` — documentation-facing JSON Schema contract.
- `examples/education_cards.minimal.json` — smallest complete card lane fixture.
- `examples/education_cards.public_domain_folder_dossier.json` — complete folder-based learning dossier tied to a pre-1929 public-domain source.
- `examples/education_cards.review_packet_fixture.json` — fuller fixture referencing the existing Voice-to-Source review packet output.
- `examples/rendered/education_demo_dossier.md` — generated markdown demo from the review packet fixture.
- `examples/rendered/public_domain_learning_dossier.md` — generated markdown demo from the public-domain folder dossier fixture.
- `examples/rendered/public_domain_learning_dossier.html` — generated self-contained offline HTML review packet for local browser inspection.
- `examples/rendered/public_domain_reviewer_action_queue.html` — generated self-contained offline HTML projection of the source-ordered reviewer action queue.
- `examples/rendered/public_domain_review_bundle_index.html` — generated self-contained offline landing page for the explicit public-domain review bundle.
- `examples/rendered/public_domain_review_bundle_manifest.json` — deterministic byte-size and lowercase SHA-256 inventory for the explicit public-domain review bundle; it records file identity only.
- `examples/rendered/public_domain_review_bundle_audit.json` — checked-in maintainer decision surface combining manifest identity, offline-index link coverage, and passive-content checks; it stays outside the manifest and index to avoid circular hashing.
- `examples/rendered/public_domain_dossier_evidence_coverage.json` — checked-in deterministic source/evidence coverage report for the public-domain folder dossier.
- `examples/rendered/public_domain_review_boundaries.json` — checked-in deterministic review-boundary report for the public-domain folder dossier.
- `examples/rendered/review_packet_review_boundaries.json` — checked-in deterministic review-boundary report for the review-packet fixture.
- `examples/rendered/minimal_review_boundaries.json` — checked-in deterministic review-boundary report for the minimal fixture.
- `examples/rendered/forbidden_authority_fields.json` — checked-in deterministic inventory of named future-authority fields that fail closed.
- `examples/invalid/card_learner_chat_transcript.json`, `examples/invalid/card_tutor_conversation_transcript.json`, and `examples/invalid/card_conversation_recording.json` — synthetic negative fixtures proving proposed conversation transcript and recording fields fail closed before renderer support.
- `examples/invalid/card_learner_device_id.json`, `examples/invalid/packet_learner_ip_address.json`, and `examples/invalid/dossier_learner_precise_location.json` — synthetic negative fixtures proving learner tracking fields fail closed before renderer support.
- `examples/invalid/assessment_gate_gradebook_write.json` — negative fixture proving assessment gates cannot add gradebook-write authority.
- `examples/invalid/assessment_gate_proctoring_recording.json` — negative fixture proving assessment gates cannot collect proctoring recordings.
- `examples/invalid/card_behavior_score.json` — negative fixture proving cards cannot score learner behavior.
- `examples/invalid/card_biometric_data.json` — negative fixture proving cards cannot collect learner biometric data.
- `examples/invalid/card_emotion_inference.json` — negative fixture proving cards cannot infer learner emotions.
- `examples/invalid/card_lms_export.json` — negative fixture proving cards cannot add LMS export authority.
- `examples/invalid/dossier_classroom_deployment.json` — negative fixture proving dossiers cannot add classroom deployment authority.
- `examples/invalid/dossier_learning_mission_review_state_approved.json` — negative fixture proving dossier mission review state cannot move beyond local review.
- `examples/invalid/dossier_review_gate_status_approved.json` — negative fixture proving dossier review gates cannot move beyond local review.
- `examples/invalid/dossier_review_gate_without_evidence.json` — negative fixture proving dossier review gates must name required evidence.
- `examples/invalid/human_review_status_approved_card.json` — negative fixture proving local-review-only human review states are enforced.
- `examples/invalid/learner_question_source_bound_without_source_ids.json` — negative fixture proving source-bound learner questions must name source IDs.
- `examples/invalid/learner_questions_without_misconception_evidence.json` — negative fixture proving learner questions require misconception evidence.
- `examples/invalid/misconception_evidence_undeclared_source_id.json` — negative fixture proving misconception evidence source IDs must be declared by the card.
- `examples/invalid/packet_family_contact.json` — negative fixture proving review packets cannot collect family contact data.
- `examples/invalid/packet_status_approved_internal_review.json` — negative fixture proving packet status cannot move beyond local review.
- `examples/invalid/packet_student_id.json` — negative fixture proving review packets cannot collect learner identity.
- `docs/education_adaptation_cards_contract.md` — implementation notes and review-packet integration guidance.
- `docs/DEMO_WALKTHROUGH.md` — plain-language reviewer walkthrough.
- `tests/validate_education_adaptation_cards.py` — Python standard-library validator; no third-party installs.
- `scripts/report_forbidden_authority_fields.py` — deterministic stdlib CLI that inventories and scans forbidden future-authority fields.
- `scripts/report_dossier_evidence_coverage.py` — deterministic stdlib CLI that inventories learning-dossier source and evidence links without approval claims.
- `scripts/report_review_boundaries.py` — deterministic stdlib CLI that inventories packet, dossier, and card review states.
- `scripts/report_learner_inquiry_status.py` — deterministic stdlib CLI that inventories learner-question status/source bindings and misconception evidence for human inspection only.
- `scripts/report_assessment_gate_status.py` — deterministic stdlib CLI that inventories assessment-card gate statuses, evidence requirements, and the optional dossier review gate for human inspection only.
- `scripts/report_reviewer_action_queue.py` — deterministic stdlib CLI that flattens pending packet, dossier, card, learner-question, misconception-evidence, and assessment-gate review items into one source-ordered queue.
- `scripts/render_reviewer_action_queue_html.py` — deterministic stdlib renderer for the queue's local browser-review projection.
- `scripts/render_review_bundle_index_html.py` — deterministic stdlib renderer/checker for the explicit public-domain review-bundle index; it validates local targets and writes atomically.
- `scripts/build_review_bundle_manifest.py` — deterministic stdlib builder/checker for the explicit public-domain review bundle; it does not include itself.
- `scripts/audit_review_bundle.py` — deterministic stdlib audit for the explicit manifest and offline index; it performs no recursive discovery and grants no approval or deployment authority.
- `examples/rendered/minimal_learner_inquiry_status.json`, `examples/rendered/review_packet_learner_inquiry_status.json`, and `examples/rendered/public_domain_learner_inquiry_status.json` — checked-in freshness reports for all valid fixtures.
- `examples/rendered/minimal_assessment_gate_status.json`, `examples/rendered/review_packet_assessment_gate_status.json`, and `examples/rendered/public_domain_assessment_gate_status.json` — checked-in assessment-gate freshness reports for all valid fixtures.
- `scripts/render_learning_dossier.py` — deterministic stdlib renderer for local markdown learning dossiers/review packets.
- `scripts/render_learning_dossier_html.py` — deterministic stdlib renderer for the offline HTML dossier packet.

## Safety boundary

This prototype is local review material only. It does not publish, contact anyone, create accounts, install packages, call networks, integrate with an LMS, or collect student data.

The only allowed review authority states in runnable local fixtures are `draft_only` and `needs_human_review`. Packet status, dossier mission review state, dossier review gate status, and every card `human_review.status` fail closed if promoted beyond that boundary.

Named future-authority fields fail before generic key-mismatch checks. Fields for learner identity, student records, family contact data, biometric data, emotion inference, persistent learner device identifiers, learner network addresses, precise learner location, learner/tutor conversation transcripts, conversation recordings, proctoring recordings, behavior scoring, LMS export/sync/course IDs, classroom deployment, gradebook writes, automated grading, and auto-publish produce `forbidden_future_authority_field=<field>` with a specific reason. Generic `device_id`, `ip_address`, and `location` keys remain outside this exact-key boundary.

The markdown renderer also fails closed before writing output: malformed JSON, non-object JSON, validation failures, and promoted review states exit nonzero with a labeled `render_boundary=failed` line. Successful renders do not add banners or extra sections beyond the deterministic dossier markdown.

Assessment artifacts are review aids, not grading automation, diagnosis, or student surveillance; see `docs/ASSESSMENT_BOUNDARY.md`.

Learner questions and misconception evidence are synthetic, source-bound review objects. Question and evidence source IDs must be unique and declared in the card's source binding. They are not student records, family records, biometric records, emotion inferences, proctoring records, learner profiles, behavior scores, grading inputs, or classroom-clearance claims.

The learner-inquiry status report is a reviewer decision surface only. Its attention items mean human inspection is needed; they never score, grade, diagnose, profile, claim learner or classroom readiness, approve use, or authorize deployment.

The assessment-gate status report is also a reviewer decision surface only. Its attention items mean human inspection is needed; they never score learners, grade, diagnose, profile, decide a gate automatically, claim learner/classroom readiness, approve use, or authorize deployment.

The reviewer action queue is a flat convenience surface over those local states. It is not ranked or weighted, and its items never score, grade, diagnose, profile, claim readiness, approve use, or authorize deployment.

The offline HTML queue is a read-only projection of that same queue. It shows source order, counts, reasons, locations, actions, and source/evidence bindings; it has no JavaScript, forms, network calls, external assets, or authority to approve or deploy anything.

The offline review-bundle index is a navigation-only landing page. It links the explicit source fixture, reports, dossiers, queue surfaces, and exact-byte manifest in stable order; it does not score, grade, rank, claim readiness, approve use, or authorize deployment.

The review-bundle manifest binds the public-domain source fixture and its checked-in JSON, Markdown, and HTML review artifacts to repository-relative paths, byte sizes, and lowercase SHA-256 hashes. File integrity is not evidence truth, educational quality, learner readiness, approval, grading, or deployment permission.

The review-bundle audit combines that exact identity check with index-link coverage and passive HTML checks. Its JSON report remains a maintainer-side decision surface, outside the manifest and index, so it cannot create circular hashing or broaden the explicit inventory.

## Try it in 2 minutes

```bash
python3 tests/validate_education_adaptation_cards.py
python3 scripts/report_dossier_evidence_coverage.py --input examples/education_cards.public_domain_folder_dossier.json
python3 scripts/report_dossier_evidence_coverage.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_dossier_evidence_coverage.json
python3 scripts/report_review_boundaries.py --input examples/education_cards.public_domain_folder_dossier.json
python3 scripts/report_review_boundaries.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_review_boundaries.json
python3 scripts/report_review_boundaries.py --input examples/education_cards.review_packet_fixture.json --check examples/rendered/review_packet_review_boundaries.json
python3 scripts/report_review_boundaries.py --input examples/education_cards.minimal.json --check examples/rendered/minimal_review_boundaries.json
python3 scripts/report_learner_inquiry_status.py --input examples/education_cards.minimal.json --check examples/rendered/minimal_learner_inquiry_status.json
python3 scripts/report_learner_inquiry_status.py --input examples/education_cards.review_packet_fixture.json --check examples/rendered/review_packet_learner_inquiry_status.json
python3 scripts/report_learner_inquiry_status.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_learner_inquiry_status.json
python3 scripts/report_assessment_gate_status.py --input examples/education_cards.minimal.json --check examples/rendered/minimal_assessment_gate_status.json
python3 scripts/report_assessment_gate_status.py --input examples/education_cards.review_packet_fixture.json --check examples/rendered/review_packet_assessment_gate_status.json
python3 scripts/report_assessment_gate_status.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_assessment_gate_status.json
python3 scripts/report_reviewer_action_queue.py --input examples/education_cards.minimal.json --check examples/rendered/minimal_reviewer_action_queue.json
python3 scripts/report_reviewer_action_queue.py --input examples/education_cards.review_packet_fixture.json --check examples/rendered/review_packet_reviewer_action_queue.json
python3 scripts/report_reviewer_action_queue.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_reviewer_action_queue.json
python3 scripts/render_reviewer_action_queue_html.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_reviewer_action_queue.html
python3 scripts/render_review_bundle_index_html.py --check examples/rendered/public_domain_review_bundle_index.html
python3 scripts/build_review_bundle_manifest.py --check examples/rendered/public_domain_review_bundle_manifest.json
python3 scripts/audit_review_bundle.py --check examples/rendered/public_domain_review_bundle_audit.json
python3 scripts/report_forbidden_authority_fields.py --check examples/rendered/forbidden_authority_fields.json
python3 scripts/render_learning_dossier.py --input examples/education_cards.review_packet_fixture.json --output /tmp/education_demo_dossier.md
python3 scripts/render_learning_dossier.py --input examples/education_cards.public_domain_folder_dossier.json --output /tmp/public_domain_learning_dossier.md
sed -n '1,80p' /tmp/education_demo_dossier.md
```

Maintainers can run the canonical deterministic freshness exam for every
checked-in generated report and public-domain dossier/queue artifact with:

```bash
PYTHONDONTWRITEBYTECODE=1 bash scripts/check_generated_freshness.sh
```

To verify a copied bundle offline, copy the repository, then run `python3 scripts/build_review_bundle_manifest.py --bundle-root /path/to/copied/repo --check /path/to/copied/repo/examples/rendered/public_domain_review_bundle_manifest.json` in a local POSIX/WSL maintainer environment. The review artifacts remain portable and offline-openable; the integrity CLI fails closed where secure descriptor-relative I/O is unavailable. The check compares exact manifest bytes and file hashes from that copied root; the manifest records file identity only and makes no signature or authenticity claim.

For a guided review, see `docs/DEMO_WALKTHROUGH.md`.

## Verify

```bash
python3 -m json.tool schemas/education_adaptation_cards.schema.json >/tmp/education_adaptation_cards.schema.validated.json
python3 -m json.tool examples/education_cards.minimal.json >/tmp/education_cards.minimal.validated.json
python3 -m json.tool examples/education_cards.review_packet_fixture.json >/tmp/education_cards.review_packet_fixture.validated.json
python3 -m json.tool examples/education_cards.public_domain_folder_dossier.json >/tmp/education_cards.public_domain_folder_dossier.validated.json
python3 tests/validate_education_adaptation_cards.py
python3 -m unittest discover -s tests -p 'test_*.py'
python3 scripts/report_dossier_evidence_coverage.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_dossier_evidence_coverage.json
python3 scripts/report_forbidden_authority_fields.py --check examples/rendered/forbidden_authority_fields.json
python3 scripts/report_review_boundaries.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_review_boundaries.json
python3 scripts/report_review_boundaries.py --input examples/education_cards.review_packet_fixture.json --check examples/rendered/review_packet_review_boundaries.json
python3 scripts/report_review_boundaries.py --input examples/education_cards.minimal.json --check examples/rendered/minimal_review_boundaries.json
python3 scripts/render_learning_dossier.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_learning_dossier.md
python3 scripts/render_learning_dossier_html.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_learning_dossier.html
python3 scripts/render_review_bundle_index_html.py --check examples/rendered/public_domain_review_bundle_index.html
```


## Development

Run the validators with:

```bash
python3 tests/validate_education_adaptation_cards.py
python3 scripts/report_forbidden_authority_fields.py
python3 scripts/report_forbidden_authority_fields.py --input examples/education_cards.minimal.json
python3 scripts/report_forbidden_authority_fields.py --check examples/rendered/forbidden_authority_fields.json
python3 scripts/report_dossier_evidence_coverage.py --input examples/education_cards.public_domain_folder_dossier.json
python3 scripts/report_dossier_evidence_coverage.py --input examples/education_cards.public_domain_folder_dossier.json --format json
python3 scripts/report_dossier_evidence_coverage.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_dossier_evidence_coverage.json
python3 scripts/report_review_boundaries.py --input examples/education_cards.public_domain_folder_dossier.json
python3 scripts/report_review_boundaries.py --input examples/education_cards.public_domain_folder_dossier.json --format json
python3 scripts/report_review_boundaries.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_review_boundaries.json
python3 scripts/report_review_boundaries.py --input examples/education_cards.review_packet_fixture.json --check examples/rendered/review_packet_review_boundaries.json
python3 scripts/report_review_boundaries.py --input examples/education_cards.minimal.json --check examples/rendered/minimal_review_boundaries.json
python3 scripts/render_learning_dossier.py examples/education_cards.review_packet_fixture.json
python3 scripts/render_learning_dossier.py examples/education_cards.public_domain_folder_dossier.json
python3 scripts/render_learning_dossier.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_learning_dossier.md
python3 scripts/render_learning_dossier_html.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_learning_dossier.html
python3 tests/test_render_learning_dossier_smoke.py
```
