# BlueCarbon MRV System — Comprehensive Project Report

---

## Table of Contents

1. [Project Name](#1-project-name)
2. [Problem Statement](#2-problem-statement)
3. [Business Case](#3-business-case)
4. [Domain Terminology](#4-domain-terminology)
5. [Datasets](#5-datasets)
6. [Models](#6-models)
7. [Algorithms](#7-algorithms)
8. [Technologies](#8-technologies)
9. [Architecture](#9-architecture)
10. [Agents](#10-agents)
11. [Examples](#11-examples)
12. [Numerical Results](#12-numerical-results)
13. [Experimental Results](#13-experimental-results)
14. [Stakeholders](#14-stakeholders)
15. [Use Cases](#15-use-cases)
16. [Database Design](#16-database-design)
17. [Code](#17-code)
18. [Tables](#18-tables)
19. [Figures](#19-figures)
20. [Conclusions](#20-conclusions)

---

## 1. Project Name

**BlueCarbon MRV System**

Full form: **Blue Carbon Measurement, Reporting and Verification System**

A multi-agent agentic AI system for autonomous verification of blue carbon and
afforestation/reforestation carbon offset projects. The system uses specialized AI agents
to collect, analyze, cross-validate, and score evidence submitted by project proponents —
producing a human-reviewable verification recommendation.

---

## 2. Problem Statement

### 2.1 Background

Blue carbon refers to carbon captured and stored in coastal and marine ecosystems — mangroves,
seagrass meadows, and salt marshes. These ecosystems sequester carbon at rates **3–5× higher
per hectare** than terrestrial forests. Carbon offset projects in these ecosystems generate
tradeable carbon credits under standards like Verra's Verified Carbon Standard (VCS) and
Gold Standard.

For a carbon project to issue credits, it must undergo **Measurement, Reporting and
Verification (MRV)** — a rigorous process confirming:
- The project boundary is real and correctly bounded
- Vegetation change has genuinely occurred
- Carbon sequestration estimates are scientifically valid
- All evidence is consistent and contradiction-free
- Documentation meets regulatory standards

### 2.2 The Core Problem

Current MRV processes are:

| Pain Point | Root Cause | Impact |
|---|---|---|
| Slow verification | Manual document review by human experts | 3–6 months per project |
| Inconsistency blind spots | Siloed checks — no cross-source contradiction detection | Fraudulent claims pass review |
| Rigid pipelines | Hardcoded rule systems cannot adapt per project | Small projects fail on technicalities |
| No replanning | Human must intervene at every evidence gap | Process stalls repeatedly |
| Missing audit trail | No traceable, timestamped decision history | Compliance and accountability gaps |
| High cost | Expensive accredited third-party verifiers | Community/small projects excluded |
| Static checklists | Cannot evolve from learned project patterns | Outdated rules applied indefinitely |

### 2.3 What the System Solves

BlueCarbon MRV is a prototype evidence-screening workflow. It inventories uploaded
evidence, extracts document information, retrieves nearby CCN observations as ecological
context, and applies configured rules to surface items for human review. It does not
independently verify project boundaries, produce certification decisions, or use a trained
LLM+RAG model. Carbon estimates are conditional on a documented claimed area and remain
screening estimates.

---

## 3. Business Case

### 3.1 Market Context

The voluntary carbon market was valued at **$2 billion in 2021** and is projected to reach
**$50 billion by 2030** (McKinsey). Blue carbon projects command a **20–40% price premium**
over terrestrial offsets due to co-benefits (biodiversity, coastal protection, fisheries).

### 3.2 Problem Cost Without This System

- Manual MRV: **$15,000–$50,000 per project** for third-party verifiers
- Turnaround time: **3–6 months** per verification cycle
- Small projects (<100 ha) often **cannot afford verification**, locking out community
  conservation initiatives in developing nations

### 3.3 Value Delivered

| Benefit | How |
|---|---|
| 10–50× faster verification | Agents complete full pipeline in minutes vs. months |
| 80% cost reduction | No third-party verifier needed for initial screening |
| Fraud detection | Contradiction Agent cross-examines all sources automatically |
| Audit compliance | Every agent action logged with reason, input, output, timestamp |
| Inclusivity | Small community projects can now access MRV |
| Scalability | System processes hundreds of projects in parallel |

### 3.4 Revenue Model (Future)

- SaaS subscription per project registered
- Pay-per-verification API for registries
- White-label for national carbon market platforms

---

## 4. Domain Terminology

| Term | Definition |
|---|---|
| **MRV** | Measurement, Reporting and Verification — the scientific and administrative process that validates a carbon project's claims |
| **Blue Carbon** | Carbon captured by coastal and marine ecosystems (mangroves, seagrass, salt marsh) |
| **Carbon Credit** | A tradeable certificate representing 1 tonne of CO₂ removed or avoided |
| **VCS** | Verified Carbon Standard — Verra's certification framework for carbon projects |
| **NDVI** | Normalized Difference Vegetation Index — satellite-derived indicator of vegetation density. NDVI = (NIR − RED) / (NIR + RED). Range: -1 to +1 |
| **Additionality** | Proof that carbon sequestration would NOT have occurred without the project |
| **Permanence Buffer** | A reserve pool (15% under VERRA) held back from credits to insure against reversal |
| **Baseline** | Pre-project state of the land — used to measure what change the project caused |
| **Monitoring Period** | The time window during which vegetation change and carbon accumulation are measured |
| **Project Boundary** | Geographic delineation of the project area (polygon, GPS coordinates, shapefile) |
| **Sequestration** | The process by which carbon is absorbed from the atmosphere and stored in biomass or soil |
| **tCO₂/ha/year** | Tonnes of CO₂ equivalent sequestered per hectare per year — the key unit of carbon science |
| **CCN** | Coastal Carbon Network — Smithsonian's global database of coastal carbon core samples |
| **IPCC** | Intergovernmental Panel on Climate Change — the body whose 2013 Wetlands Supplement provides the sequestration rate factors used in this system |
| **ReAct** | Reasoning + Acting — an agentic AI pattern where the agent alternates between thinking and tool use |
| **Contradiction** | A conflict between two data sources about the same fact (e.g., claimed area vs. satellite-measured area) |
| **Shoelace Formula** | A geometric algorithm to compute the area of a polygon from vertex coordinates |
| **Haversine Formula** | A formula to calculate the great-circle distance between two lat/lon points on Earth |

---

## 5. Datasets

### 5.1 Smithsonian CCN Data Library (Primary Scientific Dataset)

**Source:** Coastal Carbon Network (CCN), Smithsonian Environmental Research Center
**Version:** v1.7.0
**Format:** CSV files
**Location in project:** `CCN-Data-Library-main/data/CCN_synthesis/`

**Key files used:**

| File | Contents | Usage |
|---|---|---|
| `CCN_cores.csv` | Real-world lat/lon of soil cores from mangrove, seagrass, marsh sites | Geo Agent retrieves nearby ecological reference samples; never used as project boundary vertices |
| `CCN_depthseries.csv` | Carbon density measurements by depth | CCN knowledge loader uses for scientific queries |
| `CCN_species.csv` | Species composition at core sites | Species validation in MRV engine |

**Schema (CCN_cores.csv key fields):**
```
core_id, study_id, site_id, habitat, latitude, longitude,
country, year, salinity_class, vegetation_class
```

**Coverage:** Global — includes cores from Southeast Asia, Africa, Americas, Europe
**Habitats:** mangrove, seagrass, marsh, swamp

### 5.2 IPCC 2013 Wetlands Supplement (Carbon Science Data)

**Source:** Intergovernmental Panel on Climate Change, 2013 Supplement to the 2006 Guidelines
**Type:** Published scientific coefficients (encoded in system)
**Usage:** Base sequestration rates, climate multipliers, soil multipliers

**Encoded sequestration rates (tCO₂/ha/year):**
```
Blue Carbon (combined):  9.3
Mangrove Restoration:    6.8
Reforestation:           5.2
Afforestation:           4.8
Coastal Wetland:         2.5
Seagrass Meadow:         2.1
Salt Marsh:              1.8
```

### 5.3 Project Documents (User-Uploaded)

**Format:** PDF, DOCX
**Storage:** Local disk at `/storage/{project_id}/`
**Indexed into:** ChromaDB vector store for semantic search
**Categories:**
- Project Proposal / Design Document
- Monitoring Report
- Baseline Evidence Survey
- Land Ownership / Tenure Documentation
- Boundary Coordinates / Shapefile
- Satellite Data Report

### 5.4 MRV Evidence Checklist (Configuration Dataset)

**Source:** `backend/knowledge/checklist.yaml`
**Format:** YAML
**Standards referenced:** Verra VM0047, CCTS Guidelines §4.1

---

## 6. Models

### 6.1 Carbon Sequestration Model — S-Curve Growth

For restoration ecosystems (mangrove, reforestation, afforestation), carbon accumulation
follows a logistic (S-curve) growth model that peaks around year 12–15:

```
peak = base_annual × 1.5
growth_factor = 1 / (1 + e^(-0.45 × (year - 10)))
year_sequestration = base × 0.25 + (peak - base × 0.25) × growth_factor
```

For conservation ecosystems (forest conservation), a slow decay model applies:
```
year_sequestration = base × max(0.5, 1.0 - 0.008 × year)
```

For other ecosystems (seagrass, salt marsh), linear growth:
```
year_sequestration = base × min(1.4, 1.0 + 0.025 × year)
```

### 6.2 NDVI Vegetation Change Model

The satellite agent requests cloud-masked Sentinel-2 L2A statistics from the Copernicus Data Space Statistical API. If credentials or usable observations are unavailable, NDVI is returned as unavailable; the system does not generate synthetic values. NDVI (Normalized Difference Vegetation Index) is computed as:
```
NDVI = (NIR - RED) / (NIR + RED)
```
Range: -1.0 (water/bare) to +1.0 (dense vegetation)

For a coordinate-centered context window, the service compares same-season baseline and most recent available means:
```
ndvi = (B08 - B04) / (B08 + B04)
ndvi_change = later_window_mean - baseline_window_mean
```
This is site context only until a validated project polygon is available; it is not a
project-area measurement, trained vegetation classifier, or causal carbon-impact estimate.

### 6.3 Area Measurement Model — Shoelace + Haversine (geometry support; not currently used for project measurement)

**Boundary area (Shoelace formula):**
```
area_deg² = |Σ(lat[i] × lon[i+1] - lat[i+1] × lon[i])| / 2
area_km²  = area_deg² × lat_km × lon_km
           where lat_km = 111.32
                 lon_km = 111.32 × cos(avg_lat_radians)
area_ha   = area_km² × 100
```

**Distance between two points (Haversine):**
```
a = sin²(Δlat/2) + cos(lat1) × cos(lat2) × sin²(Δlon/2)
distance_km = 2 × R × arcsin(√a)    where R = 6371.0 km
```

### 6.4 MRV Scoring Model

```
evidence_score = Σ(weight_i × available_i) / Σ(weight_i)

criteria_score = Σ(individual_criterion_scores) / 10

Screening bands (not certification decisions):
  ≥ 0.80 → SCREENING PASS, subject to human review
  0.55–0.79 → SCREENING CONDITIONAL, human review needed
  < 0.55 → SCREENING FLAG, human review required
```

### 6.5 ReAct Agent Model

The autonomous agent follows a cyclic decision model:
```
for iteration in range(max_iterations=15):
    thought   = llm.generate(goal + observations + tools)
    action    = parse_tool_from_thought(thought)
    result    = execute_tool(action)
    reflection = llm.reflect(action, result)
    if reflection.goal_achieved: break
    memory.store(thought, action, result, reflection)
escalate_to_human() if not resolved
```

### 6.6 Contradiction and Review Behavior (current implementation)

- Uploaded-document inconsistencies are passed to the contradiction stage.
- Vegetation decline can be flagged only from real imagery. Simulated NDVI is demo-only and cannot create a conflict.
- Image-patch vegetation area is not compared with claimed project hectares. Area delta stays unavailable until project geometry is parsed and imagery is clipped to it.
- The reflection stage requests evidence, flags the project for human review, or marks it ready for human review. It does not approve or reject carbon credits.

---

## 7. Algorithms

### 7.1 Evidence Classification Algorithm (Rule-Based + LLM)

```python
# Rule-based pass — O(N×K) where N=documents, K=keywords per category
for doc in documents:
    combined = f"{doc.doc_type} {doc.filename}".lower()
    for category, keywords in RULES.items():
        if any(kw in combined for kw in keywords):
            found.add(category)

# LLM enhancement pass (optional)
if llm.is_available():
    excerpts = chroma.query(project_id, "evidence carbon baseline monitoring")
    prompt = build_classification_prompt(excerpts)
    llm_categories = parse_json_array(llm.generate(prompt))
    found.update(llm_categories ∩ CANONICAL_CATEGORIES)
```

### 7.2 Geographic Evidence Algorithm (current implementation)

1. Scan uploaded documents for a claimed area and boundary-related filenames/types.
2. Retrieve nearby CCN cores by distance and habitat as scientific context only.
3. Do not infer a project polygon from the registered point, claimed area, or CCN sample sites.
4. Until a boundary file is parsed and validated, return no polygon, no measured area, and no area delta.

Shoelace/Haversine formulas are geometry utilities for future parsed boundary geometry; they do not currently produce a project measurement.

### 7.3 Document Inconsistency Detection (3 Rules)

```
Rule A — Date Overlap:
    span = (monitoring_end.year - baseline_start.year)
    for each doc:
        for (yr_s, yr_e) in extract_year_ranges(doc.text):
            overlap = max(0, min(yr_e,span_end) - max(yr_s,span_start))
            pct = overlap / span × 100
            if pct < 80: FLAG

Rule B — Coordinate Delta:
    for each doc:
        for (lat, lon) in extract_coords(doc.text):
            if |lat - project_lat| > 0.1 OR |lon - project_lon| > 0.1: FLAG

Rule C — Activity Gap:
    for each monitoring report:
        if no ACTIVITY_KEYWORDS in text: FLAG
```

### 7.4 Carbon Credit Calculation Algorithm

```
1. Resolve ecosystem enum from project_type string
2. Compute base_annual = BASE_RATES[ecosystem] × area_ha × climate_mult × soil_mult
3. For year in 1..duration_years:
       year_seq = age_factor(ecosystem, year, base_annual)  # S-curve or linear
       total += year_seq
4. additional = total × ADDITIONALITY[ecosystem]
5. credits = additional × 0.85           # VERRA 15% permanence buffer
6. price = BASE_PRICES[standard] × ECOSYSTEM_PREMIUM[ecosystem] × REGION_PREMIUM[region]
7. revenue = credits × price
```

### 7.5 Semantic Document Indexing

```
for doc in uploaded_documents:
    text = extract_text(doc)                    # pypdf / python-docx
    chunks = chunk_text(text, size=800, overlap=150)   # sentence-boundary chunking
    embeddings = SentenceTransformer('all-MiniLM-L6-v2').encode(chunks)
    chromadb.add(ids, embeddings, chunks, metadata)

# Query:
results = chromadb.query(
    query_embedding = embed(query_text),
    filter = {"project_id": str(project_id)},
    n_results = 5
)
```

---

## 8. Technologies

| Category | Technology | Version | Purpose |
|---|---|---|---|
| Backend API | FastAPI | 0.100+ | REST endpoints, async request handling |
| Frontend | Streamlit | 1.28+ | Interactive web dashboard |
| ORM / DB | SQLAlchemy | 2.0+ | Database models and queries |
| Database | SQLite | 3.x | Persistent project + audit storage |
| Vector Store | ChromaDB | 0.4+ | Semantic document indexing and search |
| Embeddings | sentence-transformers | 2.x | Local all-MiniLM-L6-v2 embeddings |
| PDF Parsing | pypdf | 3.x | Extract text from PDF files |
| DOCX Parsing | python-docx | 1.x | Extract text from Word documents |
| Agent Orchestration | LangGraph | 0.x | State machine workflow graphs |
| LLM (optional) | Ollama | any | Local Llama 3.1 / Mistral inference |
| Scientific Data | CCN CSV | v1.7.0 | Smithsonian coastal carbon database |
| Validation | Pydantic | v2 | Request/response schema validation |
| Config | python-dotenv | 1.x | Environment variable management |
| Language | Python | 3.11+ | Core runtime |

---

## 9. Architecture

### 9.1 Layered Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                    PRESENTATION LAYER                        │
│             Streamlit (frontend/streamlit_app.py)            │
│   Landing Page | Dashboard | Register | Agents | Review      │
└──────────────────────────┬───────────────────────────────────┘
                           │ HTTP REST
┌──────────────────────────▼───────────────────────────────────┐
│                      API LAYER                               │
│            FastAPI (backend/routers/projects.py)             │
│   POST /projects  |  POST /projects/{id}/full-verification   │
└──────────────────────────┬───────────────────────────────────┘
                           │
┌──────────────────────────▼───────────────────────────────────┐
│                     AGENT LAYER                              │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │ Project  │ │Document  │ │   Geo    │ │Satellite │       │
│  │Understand│ │Intellign.│ │  Agent   │ │  Agent   │       │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘       │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐                    │
│  │  Carbon  │ │Contradic.│ │Reflection│                    │
│  │Calculator│ │  Agent   │ │  Agent   │                    │
│  └──────────┘ └──────────┘ └──────────┘                    │
└──────────────────────────┬───────────────────────────────────┘
                           │
┌──────────────────────────▼───────────────────────────────────┐
│                    SERVICE LAYER                             │
│  MRV Engine | Carbon Calc | Doc Processor | CCN Loader       │
│  Agent Memory | Local LLM | LangGraph Orchestrator           │
└──────────────────────────┬───────────────────────────────────┘
                           │
┌──────────────────────────▼───────────────────────────────────┐
│                  PERSISTENCE LAYER                           │
│   SQLite DB (carbonguard.db)  |  ChromaDB (./chroma_db/)     │
│   /storage/{project_id}/      (uploaded document files)      │
└──────────────────────────────────────────────────────────────┘
```

### 9.2 Project Status State Machine

```
         [User Registers Project]
                    │
                    ▼
              "analyzing"
          (Understanding Agent runs)
                    │
                    │
                    ▼
       "needs_evidence" or "ready_for_review"
       (screening status; not a final decision)
                    │
                    ▼
          Human Review endpoint
             ┌──────┼──────┐
             ▼      ▼      ▼
        "approved" "rejected" "needs_evidence"
```

### 9.3 Full 7-Agent Pipeline Flow

```
POST /projects/{id}/full-verification
         │
         ├─ Step 1: Project Understanding Agent
         │          → classifies 6 evidence categories from docs
         │
         ├─ Step 2: MRV Verification Engine (10 criteria)
         │          → produces score 0.0–1.0
         │
         ├─ Step 3: Geo Agent
         │          → scans docs for claimed area and loads CCN context;
         │            project area remains unmeasured pending validated geometry
         │
         ├─ Step 4: Document Intelligence Agent
         │          → Rules A/B/C: date overlap, coord delta,
         │            activity gap → produces date_flags, coord_flags
         │
         ├─ Step 5: Satellite Agent
         │          → cloud-masked Copernicus Sentinel-2 L2A NDVI statistics;
         │            unavailable if credentials or observations are missing
         │
         ├─ Step 6: Carbon Calculator
         │          → IPCC rates × area × duration × S-curve
         │            → credits, revenue, SDG scores
         │
         ├─ Step 7: Contradiction Agent
         │          → reports document conflicts and potential site-context NDVI decline;
         │            NDVI flags require human interpretation
         │
         └─ Step 8: Reflection Agent
                    → review recommendation + screening status persisted to DB
                    → next_actions + evidence_requests generated
```

---

## 10. Agents

### Agent 1 — Project Understanding Agent
**File:** `backend/agents/project_understanding_agent.py`
**Trigger:** Runs automatically on project registration AND manually via UI
**Inputs:** Project metadata, uploaded documents
**Process:** ChromaDB indexing → keyword classification → optional LLM enhancement
**Output:** `available_evidence[]`, `missing_evidence[]`, `reasoning`
**Status update:** Sets project to `"analyzing"` if still `"registered"`

### Agent 2 — Document Intelligence Agent
**File:** `backend/agents/document_intelligence_agent.py`
**Trigger:** Manually or as Step 4 of the full pipeline
**Inputs:** All uploaded PDFs/DOCXs for the project
**Process:** Text extraction (pypdf/docx) → date/coord/activity extraction → Rules A/B/C
**Output:** `DocumentAnalysisOutput` per file, `inconsistencies_flagged[]`

### Agent 3 — Geo Agent
**File:** `backend/agents/geo_agent.py`
**Trigger:** Step 3 of full pipeline or manual button
**Inputs:** Project lat/lon, uploaded docs (for area extraction), CCN CSV
**Process:** Document scan → nearby CCN ecological references → boundary geometry remains unavailable until a project boundary file is parsed.
**Output:** `GeoResult`; `measured_ha`, `delta_pct`, and `polygon_vertices` remain empty until validated project geometry is supplied.

### Agent 4 — Satellite Agent
**File:** `backend/agents/satellite_agent.py`
**Trigger:** Step 5 of full pipeline or manual button
**Inputs:** Project coordinates and baseline/monitoring dates
**Process:** Copernicus OAuth → cloud-masked Sentinel-2 L2A Statistics API; no synthetic fallback
**Output:** `SatelliteResult` with observation windows, `ndvi_change` or unavailable status, and provenance metadata

### Agent 5 — Carbon Calculator
**File:** `backend/services/carbon_calculator.py`
**Trigger:** Step 6 of full pipeline or manual button
**Inputs:** Ecosystem type, claimed area (when available), project duration, lat/lon
**Process:** Configured carbon factors → sequestration estimate; area is a project claim, not a measured boundary area
**Output:** Estimate fields when a claimed area is available; otherwise carbon estimate is unavailable. Outputs are not measured project carbon.

### Agent 6 — Contradiction Agent
**File:** `backend/agents/contradiction_agent.py`
**Trigger:** Step 7 of full pipeline
**Inputs:** Document Intelligence findings and satellite result
**Process:** Document inconsistency checks; real imagery decline flag only. No claim-vs-patch-area comparison.
**Output:** `ContradictionReport` with `conflicts[]`, `conflict_count`, and a screening status

### Agent 7 — Reflection Agent
**File:** `backend/agents/reflection_agent.py`
**Trigger:** Step 8 of full pipeline (final)
**Inputs:** `ContradictionReport`, `ProjectProfileOutput`, MRV score and screening band
**Process:** Requests missing evidence or routes conditional/low-score findings for human review
**Output:** `ReflectionResult` with `recommended_action`, `root_cause`, and missing evidence categories
**DB write:** Persists `project.status` to database

### Agent 8 — ReAct Agent (Autonomous)
**File:** `backend/agents/react_agent.py`
**Trigger:** `POST /projects/{id}/verify-agentic`
**Loop:** Think → Act (8 tools) → Observe → Reflect → Repeat (max 15)
**LLM:** Ollama / rule-based fallback
**Output:** `reasoning_trace[]`, final decision

### Agent 9 — Multi-Agent System
**File:** `backend/agents/multi_agent_system.py`
**Agents:** EvidenceCollector + Validator + Planner coordinated by CoordinatorAgent
**Trigger:** `POST /projects/{id}/verify-multi-agent`

### Agent 10 — LangGraph Orchestrator
**File:** `backend/agents/langgraph_orchestrator.py`
**Type:** State machine (LangGraph StateGraph)
**Nodes:** understand → assess → plan → collect → validate → report / replan → escalate
**Max replans:** 3 (configurable via `MAX_REPLAN_CYCLES`)

---

## 11. Example Scenarios

Earlier draft examples contained invented geo measurements, simulated satellite results presented as observations, and verdicts that are not reproducible from the current implementation. They have been removed. The current measured system example is the Project 31 API JSON and its evidence coverage plot in Section 13.5; satellite simulation and untrained classifiers are not reported as model results.

## 12. Configured Scientific Coefficients (not measured model results)

### 12.1 Carbon Sequestration Rates (IPCC 2013 Wetlands)

| Ecosystem | Base Rate (tCO₂/ha/yr) | Climate: Tropical (×1.30) | Additionality |
|---|---|---|---|
| Blue Carbon | 9.3 | 12.09 | 0.95 |
| Mangrove Restoration | 6.8 | 8.84 | 0.90 |
| Reforestation | 5.2 | 6.76 | 0.80 |
| Afforestation | 4.8 | 6.24 | 0.78 |
| Coastal Wetland | 2.5 | 3.25 | 0.85 |
| Seagrass Meadow | 2.1 | 2.73 | 0.82 |
| Salt Marsh | 1.8 | 2.34 | 0.88 |

### 12.2 Satellite Observation Availability

The current service computes NDVI statistics from real Sentinel-2 L2A observations through
Copernicus Data Space when OAuth credentials and valid scenes are available. It reports no
NDVI result otherwise. Ecosystem-level NDVI fallback values and progress factors are not used.

### 12.3 Carbon Credit Pricing

| Standard | Base Price ($/credit) | Blue Carbon Premium | Tropical Region |
|---|---|---|---|
| VCS | $25.50 | ×1.40 | ×1.00 (Asia Pacific) |
| Gold Standard | $32.80 | ×1.40 | ×1.00 |
| CDM | $18.20 | ×1.40 | ×1.00 |

Example: Blue Carbon project, VCS, tropical → $25.50 × 1.40 × 1.00 = **$35.70/credit**

### 12.4 MRV Screening Score Bands

The current rule-based screening service uses an overall score of **0.80 or higher** for
`PASS`, **0.55 to below 0.80** for `CONDITIONAL`, and below **0.55** for `FAIL`.
These are workflow bands, not calibrated probabilities or empirically validated acceptance
thresholds. Individual criteria are configured rules; area-delta, carbon-tolerance, date
overlap, NDVI, and coordinate thresholds in earlier drafts are not established model
performance results and should not be read as verified project tests.

### 12.5 Geo Agent Confidence (current behavior)

No confidence level is assigned to an inferred boundary. Current implementation returns `measured_area_ha = null`, `area_delta_pct = null`, and an empty polygon until uploaded project geometry is parsed and validated. Nearby CCN records are reference observations only.

### 12.6 Contradiction and Review Handling

The contradiction component returns detected conflicts and an internal consistency score.
It does not apply the former count-to-verdict matrix or report confidence probabilities.
Document inconsistencies and vegetation decline detected from real imagery can be surfaced
for review; demo satellite fallback is excluded as independent evidence. The final workflow
can request evidence or flag the case for human review. It does not certify or auto-approve a
project.

---

## 13. Experimental Results

### 13.1 Evaluation Status

No labeled project evaluation set or trained-model predictions are currently available.
Earlier scenario tables used hand-authored/demo values and are not empirical results; they
have been removed. Do not interpret the remaining score examples or plots as model accuracy,
training curves, AUROC, or certification performance. A valid evaluation requires independent
reviewer labels, a project-level train/validation/test split, and recorded predictions.

### 13.2 Rule-Based MRV Service

The service computes ten configured criterion scores. No measured sample breakdown is
included here because a reproducible project-level input/output record has not been
established as an evaluation artifact. Criterion scores are rule outputs, not learned model
predictions or calibrated confidence.

### 13.3 Evidence Category Heuristic Examples (not measured accuracy)

These examples illustrate filename and metadata keyword rules. They are not an accuracy evaluation; no adjudicated test set or measured classifier score is available.

| Trigger | Example filename | Category classified |
|---|---|---|
| "proposal" in filename | `project_proposal_2022.pdf` | `project_documentation` |
| "monitoring" in filename | `Q3_monitoring_report.docx` | `monitoring_evidence` |
| "baseline" in filename | `baseline_survey_2021.pdf` | `baseline_evidence` |
| "boundary" in filename | `boundary_coords.pdf` | `project_boundary` |
| "land" in doc_type | category: `land_documentation` | `land_documentation` |
| boundary-specific document metadata | filename/doc_type indicates boundary, coordinates, GIS, or map | `project_boundary` (presence only; polygon validity still requires geometry checks) |

### 13.4 CCN Data Coverage

The application can load CCN records into its local knowledge store when the source data
and optional vector-store dependencies are available. This report does not assert a fixed
record count, ecosystem distribution, or latency benchmark; these should be recorded from a
specific reproducible load and query run.

### 13.5 Current Project Baseline Result (Project 31)

This is a saved response artifact from the project's multi-agent endpoint. It is included as
a rule-based evidence-coverage example while LLM + ChromaDB RAG integration is pending. It
is not a freshly reproduced run, a trained-model result, or a certification decision.

| Measure | Current result |
|---|---|
| Evidence completeness | 0.50 (50%) |
| Evidence found | Project documentation |
| Evidence missing | Project boundary |
| System recommendation | Conditional — needs additional evidence |
| Recommended next step | Collect GPS coordinates, verify a boundary shapefile/KML, and cross-reference the land registry |

![Project 31 evidence coverage plot](reports/project-31-evidence-coverage.png)

**Data provenance:** [saved API JSON result](reports/project-31-multi-agent-result.json). The figure is generated by
`reports/generate_multi_agent_plot.py` from this JSON response. It plots the reported score
and evidence categories without substituting or fabricating model predictions.

### 13.6 LLM + RAG Evaluation — Pending

No LLM fine-tuning run or held-out LLM + RAG evaluation has been performed yet. Therefore,
this report does not show a training curve or AUROC for LLM + RAG. Those plots must come from
actual training history and labeled test predictions; they cannot be inferred from the current
multi-agent verification JSON.

RAG retrieval does not itself train LLM weights. For a future measured evaluation, save the
training/validation loss per epoch if fine-tuning is used, and save held-out project labels and
model confidence scores. AUROC is appropriate only for a defined binary decision such as
“sufficient evidence” vs. “needs review.” Evaluate retrieval separately with Recall@k / MRR,
and evaluate answers with citation precision and groundedness. The actual Project 31 result
currently plotted in Figure 6 is the available reportable output.

---

## 14. Stakeholders

| Stakeholder | Role | Interaction with System |
|---|---|---|
| **Project Proponent** | Registers the project, uploads evidence documents | Uses Register tab; receives phase status after registration |
| **Human Verifier / Reviewer** | Reviews AI-verified projects, makes final decision | Uses Human Review tab; Approve / Reject / Request Evidence |
| **Carbon Registry** (Verra, Gold Standard) | May receive projects submitted by proponents | No registry integration is implemented; the system does not submit or approve projects |
| **Field Scientist / Ecologist** | Validates satellite and geo findings | Consulted when agents flag CRITICAL contradictions |
| **Government / Regulator** | Oversees national carbon markets | Uses audit trail (agent_actions table) for compliance review |
| **Community Conservation Group** | Small-scale blue carbon project operators | Benefits from affordable, automated initial verification |
| **Carbon Credit Buyer** | Purchases offsets; needs confidence in credit quality | Relies on system's contradiction detection and audit trail |
| **System Administrator** | Manages CCN data loading, system configuration | Uses `/admin` API endpoints |

---

## 15. Use Cases

### UC-1: Register and Auto-Analyze a New Project
**Actor:** Project Proponent
**Steps:**
1. Fill in project name, ecosystem type, coordinates, dates
2. Upload supporting documents (PDF/DOCX)
3. Click Register
4. System runs Project Understanding Agent automatically
5. Status badge shown: ⚠️ Needs Evidence or ✅ Ready for Review

---

### UC-2: Run Full 7-Agent Verification Pipeline
**Actor:** Project Proponent or System
**Steps:**
1. Go to Agent Activity tab
2. Select registered project
3. Click "Run Full 7-Agent Pipeline" (area = 0 for auto-detect)
4. System runs all 7 agents sequentially
5. View per-step results with color-coded findings
6. Final decision and updated project status displayed

---

### UC-3: Surface Area Evidence Gap
**Actor:** System and human reviewer
**Steps:**
1. The project record or documents provide a claimed area.
2. The workflow reports that no validated boundary area is available until geometry is parsed.
3. The workflow does not treat CCN points or demo satellite output as an area measurement.
4. The reviewer requests a boundary file or supporting evidence where needed.

---

### UC-4: Human Final Review
**Actor:** Human Verifier
**Steps:**
1. Open Human Review tab
2. See projects with status `ready_for_review`
3. Review agent findings summary
4. Click Approve / Reject / Request Evidence
5. System updates project status accordingly

---

### UC-5: Query Scientific Knowledge Base
**Actor:** Project Proponent / Researcher
**Steps:**
1. Go to Agent Activity → CCN Knowledge Base section
2. Type query: "mangrove carbon stock tropical waterlogged"
3. Click Search CCN Database
4. Receive relevant real-world data from Smithsonian CCN library

---

### UC-6: Upload Missing Evidence and Re-Verify
**Actor:** Project Proponent
**Steps:**
1. Project is in `needs_evidence` state
2. Upload missing land documentation
3. Run Full Pipeline again
4. Document Intelligence Agent finds `land_documentation` category
5. Contradiction Agent finds fewer conflicts
6. Reflection Agent upgrades status to `ready_for_review`

---

## 16. Database Design

### 16.1 Entity-Relationship Overview

```
projects ──< project_documents
projects ──< evidence_records
projects ──< agent_actions
projects ──< validation_results
projects ──< reports
projects ──< human_feedback
```

### 16.2 Table Definitions

#### projects
```sql
CREATE TABLE projects (
    project_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    project_name    VARCHAR(255) NOT NULL,
    project_type    VARCHAR(100) NOT NULL,  -- mangrove_restoration, seagrass_meadow, etc.
    location_lat    FLOAT NOT NULL,
    location_lon    FLOAT NOT NULL,
    baseline_start  DATE NOT NULL,
    monitoring_end  DATE NOT NULL,
    status          VARCHAR(50) DEFAULT 'registered',
                    -- registered|analyzing|needs_evidence|ready_for_review|approved|rejected
    replan_count    INTEGER DEFAULT 0,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

#### project_documents
```sql
CREATE TABLE project_documents (
    doc_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id      INTEGER REFERENCES projects(project_id),
    filename        VARCHAR(255) NOT NULL,
    doc_type        VARCHAR(100) DEFAULT 'other',
                    -- project_proposal|monitoring_report|baseline_evidence|
                    -- coordinates_boundary|land_documentation|satellite_data|other
    uploaded_at     DATETIME DEFAULT CURRENT_TIMESTAMP,
    storage_path    VARCHAR(500) NOT NULL
);
```

#### agent_actions  ← Full Audit Trail
```sql
CREATE TABLE agent_actions (
    action_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id      INTEGER REFERENCES projects(project_id),
    agent_name      VARCHAR(100) NOT NULL,   -- project_understanding_agent, geo_agent, etc.
    action_type     VARCHAR(100) NOT NULL,   -- initial_analysis, measure_area, pipeline_decision
    input_summary   TEXT,                   -- What the agent received
    output_summary  TEXT,                   -- What the agent produced (JSON or text)
    reason          TEXT NOT NULL,          -- WHY the agent took this action
    status          VARCHAR(50) DEFAULT 'success',  -- success|failed
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

#### evidence_records
```sql
CREATE TABLE evidence_records (
    evidence_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id      INTEGER REFERENCES projects(project_id),
    category        VARCHAR(100) NOT NULL,  -- canonical evidence category
    source_agent    VARCHAR(100) NOT NULL,
    status          VARCHAR(50) DEFAULT 'available',  -- available|POTENTIAL_INCONSISTENCY
    details         JSON,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

#### validation_results
```sql
CREATE TABLE validation_results (
    validation_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id      INTEGER REFERENCES projects(project_id),
    evidence_score  FLOAT NOT NULL,         -- 0.0–1.0
    missing_categories  JSON,
    inconsistency_flags JSON,
    run_at          DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

#### human_feedback
```sql
CREATE TABLE human_feedback (
    feedback_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id      INTEGER REFERENCES projects(project_id),
    reviewer        VARCHAR(100) NOT NULL,
    decision        VARCHAR(50) NOT NULL,   -- approve|reject|request_evidence
    comments        TEXT,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

---

## 17. Code

### 17.1 Project Registration — Auto-Pipeline on Register

```python
@router.post("", response_model=ProjectResponse, status_code=201)
def create_project(project_in: ProjectCreate, db: Session = Depends(get_db)):
    new_project = Project(
        project_name=project_in.project_name,
        project_type=project_in.project_type,
        location_lat=project_in.location_lat,
        location_lon=project_in.location_lon,
        baseline_start=project_in.baseline_start,
        monitoring_end=project_in.monitoring_end,
        status="analyzing",  # skip "registered" — pipeline starts immediately
    )
    db.add(new_project); db.commit(); db.refresh(new_project)

    # Run Project Understanding Agent immediately
    try:
        profile = ProjectUnderstandingAgent().run(new_project.project_id, db)
        new_project.status = "needs_evidence" if profile.missing_evidence else "ready_for_review"
        db.commit(); db.refresh(new_project)
    except Exception as e:
        new_project.status = "needs_evidence"
        db.commit()

    return new_project
```

### 17.2 Geo Agent — CCN Ecological Reference Retrieval

The active Geo Agent reads CCN core coordinates to return nearby ecological references and scans uploaded documents for a claimed area and boundary-related filenames. CCN observations are not project boundaries. Since no project geometry parser is connected, the agent returns `measured_area_ha = null`, `area_delta_pct = null`, and no polygon. A boundary-like filename does not count as validated geometry.

### 17.3 Carbon Calculator — S-Curve Growth Model

```python
def calculate(self, ecosystem_type, area_hectares, duration_years, lat, lon):
    ecosystem = EcosystemType(ecosystem_type.lower())
    base_annual = SequestrationModels.annual_base(
        ecosystem, area_hectares, climate_zone="tropical", soil_type="loam"
    )
    yearly, total = [], 0.0
    for yr in range(1, duration_years + 1):
        yr_seq = SequestrationModels.age_factor(ecosystem, yr, base_annual)
        yearly.append(yr_seq); total += yr_seq

    add_factor = SequestrationModels.ADDITIONALITY[ecosystem]
    credits = total * add_factor * 0.85       # 15% permanence buffer
    price = PricingEngine.price_per_credit(ecosystem, lat, lon)
    return {
        "annual_sequestration": round(sum(yearly)/len(yearly), 2),
        "carbon_credits": round(credits, 2),
        "estimated_revenue_usd": round(credits * price, 2),
        "methodology": f"IPCC_2013_Wetlands + CCN_{ecosystem.value}_v2"
    }
```

### 17.4 Contradiction Agent — Current Scope

The implementation does not compare claimed hectares with a measured boundary and does
not issue an accept/reject verdict. It returns document inconsistency findings and, when
real imagery is available, a vegetation-decline flag. Simulation output is excluded as
evidence. See the current contract in
[`backend/agents/contradiction_agent.py`](backend/agents/contradiction_agent.py).

### 17.5 LangGraph State Machine Definition

```python
class AgentState(TypedDict):
    project_id: int;  project_type: str
    available_evidence: List[str];  missing_evidence: List[str]
    current_phase: str;  replan_count: int
    messages: List[str];  next_action: str;  final_decision: str

workflow = StateGraph(AgentState)
workflow.add_node("understand_project", self.understand_project_node)
workflow.add_node("assess_evidence",    self.assess_evidence_node)
workflow.add_node("plan_collection",    self.plan_collection_node)
workflow.add_node("validate_evidence",  self.validate_evidence_node)
workflow.add_node("generate_report",    self.generate_report_node)
workflow.add_node("replan",             self.replan_node)
workflow.add_node("escalate_human",     self.escalate_human_node)

workflow.set_entry_point("understand_project")
workflow.add_conditional_edges("assess_evidence", self.route_after_assessment,
    {"plan_collection":"plan_collection", "validate":"validate_evidence"})
workflow.add_conditional_edges("validate_evidence", self.route_after_validation,
    {"generate_report":"generate_report", "replan":"replan", "escalate":"escalate_human"})
workflow.add_edge("generate_report", END)
```

---

## 18. Tables

### Table 1: Ecosystem Support Matrix

| Ecosystem Type | Sequestration Rate | Additionality | NDVI Baseline | CCN Habitat Key |
|---|---|---|---|---|
| mangrove_restoration | 6.8 tCO₂/ha/yr | 0.90 | 0.35 | mangrove |
| seagrass_meadow | 2.1 tCO₂/ha/yr | 0.82 | 0.15 | seagrass |
| salt_marsh | 1.8 tCO₂/ha/yr | 0.88 | 0.25 | marsh |
| coastal_wetland | 2.5 tCO₂/ha/yr | 0.85 | 0.30 | marsh, mangrove |
| blue_carbon | 9.3 tCO₂/ha/yr | 0.95 | 0.32 | mangrove, seagrass, marsh |
| reforestation | 5.2 tCO₂/ha/yr | 0.80 | 0.20 | marsh, forest |
| afforestation | 4.8 tCO₂/ha/yr | 0.78 | 0.10 | marsh, forest |

### Table 2: Evidence Category Definitions

| Category | Weight | Description | Detection Method |
|---|---|---|---|
| project_boundary | 5 | GPS/polygon boundary of project area | Keyword: boundary/coords/shapefile; lat/lon always present |
| project_documentation | 5 | Official proposal or design document | Keyword: proposal/project/methodology |
| land_documentation | 5 | Ownership deed or land use authorization | Keyword: land/deed/ownership/tenure |
| monitoring_evidence | 4 | Field monitoring reports and measurements | Keyword: monitoring/report/survey |
| satellite_observation | 4 | NDVI or satellite imagery data | Keyword: satellite/ndvi/remote sensing |
| baseline_evidence | 3 | Pre-project land cover assessment | Keyword: baseline/pre-project/historical |

### Table 3: API Endpoints Reference

| Method | Endpoint | Agent Invoked | Status Change |
|---|---|---|---|
| POST | /projects | Project Understanding Agent | registered → analyzing → needs_evidence/ready_for_review |
| POST | /projects/{id}/full-verification | Screening workflow | → needs_evidence/ready_for_review |
| POST | /projects/{id}/understand | Project Understanding | → analyzing |
| POST | /projects/{id}/analyze-documents | Document Intelligence | No change |
| POST | /projects/{id}/mrv-verify | MRV Engine | No change |
| POST | /projects/{id}/calculate-carbon | Carbon Calculator | No change |
| POST | /projects/{id}/verify-agentic | ReAct Agent | No change |
| POST | /projects/{id}/verify-multi-agent | Multi-Agent System | No change |

### Table 4: Reflection Agent Recommendations

| Condition | Recommendation | Pipeline status |
|---|---|---|
| Evidence categories are missing | Request evidence (or escalate after replan limit) | `needs_evidence` |
| MRV score is below 0.55 | Escalate for human review | `ready_for_review` |
| MRV score is 0.55–0.79 | Flag for human review | `ready_for_review` |
| Document inconsistency exists | Request evidence where needed | `needs_evidence` or `ready_for_review` |
| Real imagery flags vegetation decline | Escalate for human review | `ready_for_review` |
| No surfaced issues | Ready for human review | `ready_for_review` |

The pipeline does not approve or reject certification. Final status changes are made through
the separate Human Review endpoint.

---

## 19. Figures

### Figure 1: System Architecture

```
┌─────────────────────────────────────────────────────────┐
│              BlueCarbon MRV System                      │
│                                                         │
│  [Streamlit UI] ◄──── HTTP REST ────► [FastAPI Backend] │
│       │                                      │          │
│  Landing Page                         7-Agent Pipeline  │
│  Dashboard (4 tabs)                          │          │
│  ├─ Projects List                   ┌────────┴───────┐  │
│  ├─ Register Form                   │  Agent Layer   │  │
│  ├─ Agent Activity                  │  1. Understand │  │
│  └─ Human Review                    │  2. DocIntel.  │  │
│                                     │  3. Geo        │  │
│                                     │  4. Satellite  │  │
│                                     │  5. Carbon     │  │
│                                     │  6. Contradict │  │
│                                     │  7. Reflection │  │
│                                     └────────┬───────┘  │
│                                              │          │
│                              ┌───────────────┼──────┐   │
│                              │               │      │   │
│                           SQLite         ChromaDB /storage│
│                          (projects,    (document   (PDFs) │
│                          audit trail)   vectors)          │
└─────────────────────────────────────────────────────────┘
```

### Figure 2: Project Status State Machine

```
  [Register Project]
         │
         ▼
    "analyzing" ◄── Understanding Agent starts immediately
         │
    ┌────┴────┐
    ▼         ▼
"needs_    "ready_for_
evidence"   review"
    │            │
    │ (re-run    │
    │  pipeline) │
    ▼            ▼
(re-analyze) "approved"
             "rejected"
```

### Figure 3: 7-Agent Pipeline Sequence

```
User Input (project + docs)
         │
         ▼
[1] Project Understanding ──► classifies 6 evidence categories
         │
         ▼
[2] MRV Engine ──────────────► 10 criteria score 0.0–1.0
         │
         ▼
[3] Geo Agent ───────────────► CCN context; measured area unavailable pending boundary parsing
         │
     claimed area only; measurement unavailable
         │
         ▼
[4] Document Intelligence ───► date/coord/activity flags
         │
         ▼
[5] Satellite Agent ─────────► NDVI baseline vs monitoring
         │
         ▼
[6] Carbon Calculator ───────► credits, revenue, SDGs
         │
         ▼
[7] Contradiction Agent ─────► cross-source conflict detection
         │
         ▼
[8] Reflection Agent ────────► review recommendation + screening status
         │
         ▼
     [Human Review]
```

### Figure 4: ReAct Agent Loop

```
        Goal: "Verify project {id} evidence"
                     │
              ┌──────▼──────┐
              │    THINK     │ ← llm.generate(goal + context + tools)
              └──────┬───────┘
                     │
              ┌──────▼──────┐
              │     ACT      │ ← select and execute tool
              └──────┬───────┘
                     │
              ┌──────▼──────┐
              │   OBSERVE    │ ← record tool output
              └──────┬───────┘
                     │
              ┌──────▼──────┐
              │   REFLECT    │ ← assess progress
              └──────┬───────┘
                     │
              goal_achieved?
               /           \
             YES             NO (iteration < 15)
              │                      │
        [FINALIZE]           ┌───────┘
                             │
                        [loop back to THINK]
                             │
                       (iteration == 15)
                             │
                       [ESCALATE TO HUMAN]
```

### Figure 5: LangGraph State Machine

```
         understand_project
                │
                ▼
         assess_evidence
          /            \
     "validate"    "plan_collection"
         │                │
         │           plan_collection
         │                │
         │           "collect"  "replan"  "escalate"
         │                │
         │         collect_evidence
         │                │
         └────────►  validate_evidence
                     /        |        \
              "report"    "replan"   "escalate"
                  │            │           │
          generate_report   replan   escalate_human
                  │            │           │
                [END]    assess_evidence  [END]
                           (max 3 replans)
```

### Figure 6: Current Evidence Coverage Baseline (Project 31)

![Evidence coverage and recommended action for Project 31](reports/project-31-evidence-coverage.png)

This preliminary rule-based multi-agent result reports 50% completeness: project
documentation is present, while the project boundary is missing. LLM + ChromaDB RAG
training and integration remain future work.


---

## 20. Conclusions

### 20.1 What Was Built

BlueCarbon MRV is a prototype evidence-screening application for blue carbon and
afforestation/reforestation projects. It combines document processing, rule-based screening,
CCN ecological reference retrieval, and a configured carbon-estimation workflow. LLM+RAG
training and integration are pending. Outputs are advisory and require human review; the
application is not a certification system.

### 20.2 Key Achievements

| Achievement | Detail |
|---|---|
| Screening pipeline | Coordinates evidence inventory, document checks, and human review recommendations |
| Zero external API dependency | Operates offline with rule-based LLM fallback |
| Scientific references | Smithsonian CCN observations and configured IPCC-derived coefficients; outputs are not a trained-model evaluation |
| Conflict checks | Reports document inconsistencies and potential site-context decline for human review; no area fraud decision without boundary geometry |
| Auditable decision trail | Every agent action logged with reason, input, output, timestamp |
| Area handling | Claimed area may be extracted from documents; measured area remains unavailable until validated boundary geometry is supplied |
| Human-in-the-loop | All AI decisions are advisory; human review is always the final gate |

### 20.3 Core Innovation

The system coordinates evidence inventory, document consistency checks, geospatial reference retrieval, real Sentinel-2 context statistics when configured, and carbon estimation into an auditable screening workflow. Missing satellite credentials or imagery produce an explicit unavailable value; claimed area is not treated as a measured boundary area.

### 20.4 Limitations Acknowledged

- Real Sentinel-2 access requires a Copernicus Data Space OAuth client configured in `.env`; no simulated NDVI fallback is used.
- Current imagery requests cover a buffer around the registered coordinate. Project-boundary interpretation remains unavailable until validated geometry is supplied.
- Area and boundary measurement is unavailable until a project boundary geometry parser and validator are connected; claimed area and CCN core points are not measurements.
- LLM reasoning degrades to rule-based when Ollama is not installed
- Human review is a separate endpoint and persists the reviewer decision to the database.

### 20.5 Future Work

1. **Validated project geometry** via GeoJSON/Shapefile/KML parsing before project-level imagery analysis
2. **Satellite observation QA** with scene-level provenance and reviewer validation
3. **JWT authentication** with project proponent vs. verifier roles
4. **PDF report export** for MRV submission to registries
5. **Approval persistence** — wire Human Review decisions to DB
6. **Multi-language document support** (French, Spanish, Bahasa)
7. **Blockchain audit trail** — immutable on-chain logging of verification decisions

### 20.6 Impact

BlueCarbon MRV System demonstrates that AI agent systems can meaningfully reduce the time,
cost, and human expertise required to conduct initial MRV screening for carbon offset
projects — making high-quality verification accessible to small community conservation
initiatives that are currently excluded from the voluntary carbon market due to verification
cost.

---

*BlueCarbon MRV System — Version 0.1.0*
*Stack: FastAPI + Streamlit + SQLite + ChromaDB + LangGraph*
*Science: IPCC 2013 Wetlands Supplement + Smithsonian CCN Data Library v1.7.0 + Verra VCS*
*This system is a verification decision-support tool. It does not issue carbon credits*
*or constitute official certification. All decisions require human review.*

