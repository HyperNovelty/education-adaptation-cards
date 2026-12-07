# Demo Walkthrough

This repository shows a small local pattern for reviewing education adaptation
cards. It uses synthetic data only. It does not handle student data, issue
grades, connect to an LMS, publish anything, or make compliance claims.

## What to Look At First

Start with `examples/education_cards.review_packet_fixture.json`. It is a fuller
sample fixture that attaches three education cards to a draft review packet:

- a teacher card for source-locked lesson planning
- a student card for guided source checking
- an assessment/gate card for reviewer checks before any education-facing use

The fixture is deliberately labeled `local_review_only` and `draft_only`. Its
review statuses stay at `needs_human_review`, so the sample is useful as review
material but not as classroom approval.

Then open `examples/education_cards.public_domain_folder_dossier.json`. It adds
a top-level folder dossier around a clearly identified public-domain source:
Lewis Carroll's 1865 `Alice's Adventures in Wonderland`, referenced by Project
Gutenberg URL with a short excerpt only. The folder dossier makes the mission,
source/reference sheet, question map, practice task, evidence checklist, and
review gate visible before the three-card lane.

## Review the Boundary Surface

Run:

```bash
python3 scripts/report_review_boundaries.py --input examples/education_cards.public_domain_folder_dossier.json
python3 scripts/report_review_boundaries.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_review_boundaries.json
python3 scripts/report_review_boundaries.py --input examples/education_cards.review_packet_fixture.json --check examples/rendered/review_packet_review_boundaries.json
python3 scripts/report_review_boundaries.py --input examples/education_cards.minimal.json --check examples/rendered/minimal_review_boundaries.json
```

The report inventories packet status, dossier mission review state, dossier
review gate status, and each card's human review status. Every listed state must
be `draft_only` or `needs_human_review`; promoted states fail closed and are
reported as violations.

Then inspect the named future-authority inventory:

```bash
python3 scripts/report_forbidden_authority_fields.py
python3 scripts/report_forbidden_authority_fields.py --check examples/rendered/forbidden_authority_fields.json
```

Those names are reserved for unsupported authority layers: learner identity,
student records, LMS fields, classroom deployment, gradebook writes, automated
grading, and auto-publish. If a fixture includes one, validation fails with
`forbidden_future_authority_field=<field>` before generic key validation.

## Review Learner-Inquiry Status

Run the deterministic reviewer report and all three freshness checks:

```bash
python3 scripts/report_learner_inquiry_status.py --input examples/education_cards.minimal.json --check examples/rendered/minimal_learner_inquiry_status.json
python3 scripts/report_learner_inquiry_status.py --input examples/education_cards.review_packet_fixture.json --check examples/rendered/review_packet_learner_inquiry_status.json
python3 scripts/report_learner_inquiry_status.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_learner_inquiry_status.json
```

The report preserves card, question, and misconception order while showing
question status/source IDs, misconception severity/source IDs, teacher
responses, reviewer notes, aggregate counts, and attention items. Attention
items request human inspection only; they are never scores, grades, diagnoses,
profiles, readiness claims, approvals, or deployment authorization.

## Review Assessment-Gate Status

Run the assessment-gate report and all three freshness checks:

```bash
python3 scripts/report_assessment_gate_status.py --input examples/education_cards.minimal.json --check examples/rendered/minimal_assessment_gate_status.json
python3 scripts/report_assessment_gate_status.py --input examples/education_cards.review_packet_fixture.json --check examples/rendered/review_packet_assessment_gate_status.json
python3 scripts/report_assessment_gate_status.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_assessment_gate_status.json
```

This preserves assessment-card order, gate IDs/names/statuses, required evidence
text, human-review roles, and (when present) dossier review-gate evidence IDs
and reviewer notes. Attention means human inspection only. The report never
scores learners, grades, diagnoses, profiles, decides a gate automatically,
claims readiness, approves use, or authorizes deployment.

## Review the Flat Action Queue

To inspect one source-ordered list instead of reconciling the separate reports:

```bash
python3 scripts/report_reviewer_action_queue.py --input examples/education_cards.minimal.json --check examples/rendered/minimal_reviewer_action_queue.json
python3 scripts/report_reviewer_action_queue.py --input examples/education_cards.review_packet_fixture.json --check examples/rendered/review_packet_reviewer_action_queue.json
python3 scripts/report_reviewer_action_queue.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_reviewer_action_queue.json
```

The queue includes only pending local-review states, unanswered or
insufficiently sourced/out-of-scope questions, high or unknown misconception
evidence, and assessment or dossier review conditions that need inspection.
Each item keeps its source location and any source or required-evidence IDs.
It is not ranked or weighted, and it never scores, grades, diagnoses, profiles,
claims readiness, approves use, or authorizes deployment.

For a single browser-openable projection of the public-domain queue, render or
check the deterministic HTML artifact:

```bash
python3 scripts/render_reviewer_action_queue_html.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_reviewer_action_queue.html
```

Open `examples/rendered/public_domain_reviewer_action_queue.html` locally to
inspect the seven source-ordered items, counts, reasons, locations, actions,
and source/evidence bindings. The exact boundary statement is shown at the top.
The page is self-contained and has no JavaScript, forms, network calls,
external assets, response collection, approval, readiness, or deployment
authority.

For one local entry point to the complete public-domain bundle, check and open
the deterministic index:

```bash
python3 scripts/render_review_bundle_index_html.py --check examples/rendered/public_domain_review_bundle_index.html
```

Open `examples/rendered/public_domain_review_bundle_index.html` locally. It
lists the source fixture, JSON reports, Markdown and HTML dossiers, HTML queue,
and exact-byte manifest in fixed order with relative local links. It is
navigation and orientation only, with no scoring, grading, ranking, readiness,
approval, or deployment authority.

## What the Validator Checks

For the complete maintainer freshness exam, run the tracked command below. It
covers the evidence, authority, review-boundary, learner-inquiry,
assessment-gate, reviewer-queue, Markdown dossier, and HTML artifact checks:

```bash
PYTHONDONTWRITEBYTECODE=1 bash scripts/check_generated_freshness.sh
```

The same freshness exam checks the explicit public-domain review bundle index
before the manifest and the combined audit. The manifest then binds the source
fixture, checked-in public-domain JSON, Markdown, HTML review artifacts, and
index in fixed source order. To inspect or verify that inventory directly:

```bash
python3 scripts/build_review_bundle_manifest.py
python3 scripts/build_review_bundle_manifest.py --bundle-root /path/to/copied/repo --check /path/to/copied/repo/examples/rendered/public_domain_review_bundle_manifest.json
```

Run that copied-root check in a local POSIX/WSL maintainer environment. The review artifacts remain portable and offline-openable; the integrity CLI fails closed where secure descriptor-relative I/O is unavailable. The manifest contains repository-relative paths, byte sizes, and lowercase SHA-256 hashes only. The copied-root check hashes members from the copied root and compares exact manifest bytes; it makes no signature or authenticity claim. Its file-integrity boundary is not evidence truth, educational quality, learner readiness, approval, grading, or deployment permission; the manifest does not include itself.

Run the combined maintainer audit with:

```bash
python3 scripts/audit_review_bundle.py --check examples/rendered/public_domain_review_bundle_audit.json
```

It checks only explicit manifest identity, local index-link coverage, and
passive index content. The report stays outside the manifest and index to
avoid circular hashing and inventory broadening; it does not establish truth,
quality, grading, readiness, approval, or deployment permission.

Run:

```bash
python3 tests/validate_education_adaptation_cards.py
```

The validator uses only the Python standard library. It checks the project's
current contract markers, including:

- the schema is the expected draft marker
- fixture safety mode is `local_review_only`
- each valid fixture has exactly one teacher card, one student card, and one
  assessment/gate card
- human review states remain review-only
- assessment gates are present where required
- folder dossiers, when present, link questions, practice tasks, evidence
  checklist items, and review-gate evidence IDs to declared sources/evidence
- named future-authority fields fail with specific forbidden-field reasons
- invalid fixtures fail for clear local-review reasons

It is not a general compliance checker or curriculum approval engine.

## What the Renderer Does

Run:

```bash
python3 scripts/render_learning_dossier.py --input examples/education_cards.review_packet_fixture.json --output /tmp/education_demo_dossier.md
python3 scripts/render_learning_dossier.py --input examples/education_cards.public_domain_folder_dossier.json --output /tmp/public_domain_learning_dossier.md
python3 scripts/render_learning_dossier.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_learning_dossier.md
```

The renderer converts the fixture into deterministic Markdown. It preserves the
review packet context, safety mode, card purposes, source-binding rules, risks,
human review notes, outputs, assessment gates, and any top-level folder dossier
metadata.

The renderer validates before writing markdown. Malformed JSON, non-object JSON,
ordinary validation failures, and promoted review states exit nonzero with a
labeled `render_boundary=failed` line; promoted states use the same packet,
dossier, gate, and card labels as the review-boundary report.

A checked-in demo render is available at
`examples/rendered/education_demo_dossier.md`. It is generated from
`examples/education_cards.review_packet_fixture.json` only.

A public-domain folder demo render is available at
`examples/rendered/public_domain_learning_dossier.md`. It is generated from
`examples/education_cards.public_domain_folder_dossier.json`.

For a Windows-openable packet, open
`examples/rendered/public_domain_learning_dossier.html` locally and check its
freshness with:

```bash
python3 scripts/render_learning_dossier_html.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_learning_dossier.html
```

The HTML packet includes packet metadata, the local-review-only boundary, all
six dossier sections, and all three cards with source IDs and review
statuses/roles. It has no JavaScript, forms, network calls, external assets,
or clickable source URL.

## How to Review in 90 Seconds

1. Open the fixture and confirm it is synthetic and `local_review_only`.
2. Run the validator and confirm both valid and invalid examples behave as
   expected.
3. Open the public-domain fixture and confirm the source sheet identifies title,
   creator, publication year, public-domain basis, URL, and minimal excerpt.
4. Run the review-boundary report and confirm every packet, dossier, gate, and
   card state remains local-only.
5. Run the flat action queue and inspect the source-ordered items and counts.
6. Run the forbidden-authority inventory check and confirm it is fresh.
7. Open the rendered dossier and confirm it says local review material only, not
   classroom-cleared, and no LMS/network/account/publish/student-data actions are
   authorized.
8. Optionally run an invalid fixture through the renderer and confirm it reports
   `render_boundary=failed` without writing markdown.
9. Open the HTML packet locally and confirm the exact check above prints
   `html_render_check=ok`.
10. Open the reviewer action queue HTML locally and confirm its exact check
   prints `reviewer_action_queue_html_check=ok`.
11. Open the review-bundle index locally and confirm its exact check prints
   `review_bundle_index_html_check=ok`, then follow its links in order.

That is the whole demo: a small fixture contract, a local validator, a
review-boundary inventory, a forbidden-authority inventory, and a deterministic
renderer for reviewer inspection.
