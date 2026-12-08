# Explainable 10-Dimensional Vulnerability Index (`v2.0.0`)

Implemented in `backend/app/services/scoring_engine.py` (`VulnerabilityScoringEngine`, `SCORING_VERSION = "2.0.0"`).

## Weighted Dimensions (`Sum = 100%`)

| Dimension | Weight | Source Inputs |
| :--- | :---: | :--- |
| `healthcare_access` | 20% | Distance & travel time to PHC, road type, flood risk |
| `maternal_child_health` | 15% | District ANC 1st-trimester registration & institutional delivery |
| `immunization_coverage` | 15% | District under-5 full immunization coverage |
| `nutrition_malnutrition` | 10% | Village Anganwadi SAM & MAM screening counts |
| `infrastructure` | 10% | Road access, drinking water source, telecom & electricity |
| `demographics` | 10% | Population, children under-5 share, elderly share, literacy |
| `operational_resources` | 5% | PHC doctor/nurse sanction vs position vacancies |
| `weather_environmental` | 5% | Rainfall, heavy rainfall warning, heat threshold |
| `service_utilization` | 5% | Catchment PHC OPD volume |
| `historical_trend` | 5% | District epidemiological disease burden indicator |

## Missing-Data & Risk Tiers
- Any dimension missing upstream data receives `MISSING_DATA_CONSERVATIVE_SCORE = 50.0` (never silently treated as `0`), and `data_completeness_pct` + `missing_dimensions` are persisted per village.
- Risk classification boundaries: `0.0–29.9` = `LOW`, `30.0–49.9` = `MEDIUM`, `50.0–69.9` = `HIGH`, `70.0–100.0` = `CRITICAL`.
- **Current Dataset Score Distribution**: Under baseline district-level indicator averaging and `50.0` conservative missing-data baselines, actual scores across the 30,771 villages range from `20.2` to `63.4` (`0` `CRITICAL`, `1,447` `HIGH`, `26,280` `MEDIUM`, `3,044` `LOW`).

## Decision-Support AI Engine Cascade
1. **Optional Tier 1 — IBM watsonx.ai** (`WATSONX_API_KEY` + `WATSONX_PROJECT_ID`): Inactive unless configured.
2. **Optional Tier 2 — Groq LLM** (`GROQ_API_KEY`): Inactive unless configured.
3. **Active Fallback — Deterministic Rule Engine `V2`**: Produces reproducible action recommendations (`PENDING_REVIEW`) requiring officer sign-off before MMU assignment.
