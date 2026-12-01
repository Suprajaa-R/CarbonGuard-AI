# CarbonGuard model training data

## Evidence outcome classifier

`prepare_training_data.py` validates a project-level, human-adjudicated JSONL dataset at
`backend/ml/data/mrv_labeled_projects.jsonl`. Each line is one independent project case:

```json
{"project_id":"case-001","text":"Project-level evidence summary...","label":"incomplete","source_ids":["proposal-001","review-001"],"annotator_id":"reviewer-01","adjudication_reason":"No baseline or land-tenure evidence was supplied."}
```

Allowed labels are `complete`, `incomplete`, `contradictory`, and `satellite_mismatch`.
The `text` must summarize the evidence packet for one project, not an individual CCN
core or site. Source IDs should resolve to the reviewed documents or audit record. Use
adjudicated outcomes, not labels inferred from the fields or wording being classified.

CCN data is valuable for scientific grounding, retrieval, and carbon-stock analysis, but
does not label MRV verification outcomes. In particular, a soil-core depth is not a
satellite-derived soil depth, and missing CCN metadata does not mean a project is incomplete.

At least five distinct projects per class are required before the grouped train/validation/
test split. Keep every document from the same project in one split. Do not train or publish
metrics until the dataset has been reviewed and a held-out evaluation set is available.

## Optional machine-learning dependencies

Install `requirements-ml.txt` in addition to the application requirements to train and
evaluate the DistilBERT evidence classifier and plot measured metrics. These dependencies
are separate from the FastAPI/RAG runtime because PyTorch and Transformers are large.
