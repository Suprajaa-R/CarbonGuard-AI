# MRV project classifier annotation guide

Use one JSON object per independently reviewed project case in
`mrv_labeled_projects.jsonl`. Keep all documents and notes for the same project in
one record so they cannot leak across train and evaluation splits.

## Allowed labels

- `complete`: the reviewed packet meets the project's defined evidence checklist,
  and the adjudicator found no material contradiction.
- `incomplete`: required evidence is absent or insufficient, without a stronger
  adjudicated contradiction determining the outcome.
- `contradictory`: the packet contains material, documented conflicts between
  sources (for example, incompatible dates, coordinates, or project claims).
- `satellite_mismatch`: an independent reviewer confirmed a spatially and
  temporally comparable satellite observation conflicts with project evidence.
  Do not use this label for demo/simulated NDVI, an untrained segmentation model,
  or image-patch area compared with claimed project hectares.

Choose one label per case after human review. Record the rationale and identifiers
for the reviewed source documents. Do not derive labels from classifier output,
filename keywords, CCN core rows, or synthetic examples. CCN observations can
support scientific retrieval, but are not ground truth for MRV project outcomes.

## Record format

Copy the JSON object below for each adjudicated case, replacing every placeholder.
The validator requires non-empty values and at least 40 characters in `text`.

```json
{"project_id":"REPLACE_WITH_STABLE_CASE_ID","text":"Summarize the reviewed evidence packet and the relevant evidence, claims, and conflicts without copying a target label into the text.","label":"REPLACE_WITH_ONE_ALLOWED_LABEL","source_ids":["REPLACE_WITH_REVIEWED_DOCUMENT_OR_AUDIT_ID"],"annotator_id":"REPLACE_WITH_REVIEWER_ID","adjudication_reason":"Explain which reviewed evidence supports the outcome and why competing labels do not apply."}
```

Before training, confirm source IDs resolve to reviewed evidence, labels were
adjudicated independently of model predictions, and each class has enough distinct
projects for project-grouped train, validation, and held-out test splits.
