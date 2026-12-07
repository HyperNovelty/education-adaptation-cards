#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONDONTWRITEBYTECODE=1

python3 scripts/report_dossier_evidence_coverage.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_dossier_evidence_coverage.json
python3 scripts/report_forbidden_authority_fields.py --check examples/rendered/forbidden_authority_fields.json

for fixture in minimal review_packet public_domain; do
  case "$fixture" in
    minimal) input=examples/education_cards.minimal.json ;;
    review_packet) input=examples/education_cards.review_packet_fixture.json ;;
    public_domain) input=examples/education_cards.public_domain_folder_dossier.json ;;
  esac
  python3 scripts/report_review_boundaries.py --input "$input" --check "examples/rendered/${fixture}_review_boundaries.json"
  python3 scripts/report_learner_inquiry_status.py --input "$input" --check "examples/rendered/${fixture}_learner_inquiry_status.json"
  python3 scripts/report_assessment_gate_status.py --input "$input" --check "examples/rendered/${fixture}_assessment_gate_status.json"
  python3 scripts/report_reviewer_action_queue.py --input "$input" --check "examples/rendered/${fixture}_reviewer_action_queue.json"
done

python3 scripts/render_learning_dossier.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_learning_dossier.md
python3 scripts/render_learning_dossier_html.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_learning_dossier.html
python3 scripts/render_reviewer_action_queue_html.py --input examples/education_cards.public_domain_folder_dossier.json --check examples/rendered/public_domain_reviewer_action_queue.html
python3 scripts/render_review_bundle_index_html.py --check examples/rendered/public_domain_review_bundle_index.html
python3 scripts/build_review_bundle_manifest.py --check examples/rendered/public_domain_review_bundle_manifest.json
python3 scripts/audit_review_bundle.py --check examples/rendered/public_domain_review_bundle_audit.json
