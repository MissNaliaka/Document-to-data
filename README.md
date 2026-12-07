# Document-to-data: structured extraction from CBK Monetary Policy Statements

Turns Central Bank of Kenya (CBK) Monetary Policy Statements (PDF) into validated, structured data, and measures how accurate the extraction is against a hand-labeled test set.

**Result:** 164/164 fields correct on 10 statements (31 rate decisions) after correcting five errors in my own labels. The first run, before those corrections, scored 155/160 (97%). Details and caveats below.

## What it does

Each statement is a semi-annual review covering several Monetary Policy Committee (MPC) meetings. For every statement the pipeline extracts:

- the statement number and the last month of the review period
- one record per MPC meeting: month, exact date (only if the document states one), direction of the decision, change in basis points, and the Central Bank Rate after the meeting
- overall inflation for the last month of the period
- the PDF page each fact came from

Example output (58th statement, June 2026):

```json
{
  "statement_number": 58,
  "period_end_month": "2026-06",
  "decisions": [
    {"meeting_month": "2026-02", "meeting_date": "2026-02-10", "decision": "lowered",
     "change_bps": -25, "cbr_after_pct": 8.75, "source_page": 9},
    {"meeting_month": "2026-04", "meeting_date": "2026-04-08", "decision": "retained",
     "change_bps": 0, "cbr_after_pct": 8.75, "source_page": 9},
    {"meeting_month": "2026-06", "meeting_date": null, "decision": "retained",
     "change_bps": 0, "cbr_after_pct": 8.75, "source_page": 6}
  ],
  "overall_inflation_end_pct": 6.4,
  "inflation_source_page": 6
}
```

## How it works

```
PDF
 -> PyMuPDF: text per page, with a [PDF PAGE n] marker before each page (pages 1-15 only)
 -> Gemini (gemini-3.6-flash) with the Pydantic JSON schema as the response format
 -> Pydantic validation (field rules + cross-field rules)
      |-- valid   -> JSON file in data/outputs/
      '-- invalid -> error list sent back to the model, up to 2 retries
 -> eval/evaluate.py scores the outputs against data/labels/
```

Design choices:

- **Schema first.** `src/schemas.py` defines two models, `MPCDecision` and `MonetaryPolicyStatement`. A statement holds a *list* of decisions, because statements cover three or four meetings, not a fixed number.
- **Rules the API cannot enforce live in Pydantic.** Examples: a decision of "retained" must have `change_bps == 0`, and each meeting's rate must equal the previous rate plus the change. Violations are sent back to the model as a short, plain list, and it gets two retries.
- **Normalised vocabulary.** The documents say "lowered/reduced" and "retained/maintained". The schema allows only `lowered`, `raised`, `retained`.
- **No invented dates.** `meeting_date` is nullable. Most statements give only a month, and the model is told to leave it empty rather than guess.
- **Page markers.** Each page is prefixed with `[PDF PAGE n]` so the model cites the PDF page index, not the printed page number (which uses roman numerals and is offset by the cover pages).
- **Two separate retry loops.** One handles bad answers (validation errors). The other handles API outages (HTTP 5xx, exponential backoff). Quota errors (HTTP 429) stop the batch instead of retrying.

## Evaluation

**Test set:** 10 statements, the 49th (December 2021) to the 58th (June 2026), 31 MPC decisions in total. I labeled each by hand from the PDFs, in a JSON file per statement (`data/labels/`).

**Scored fields:** statement number, period end month, overall inflation, number of decisions, and per decision: direction, change in basis points, rate after, exact date. `source_page` is not scored, because it can legitimately vary between runs (the same fact appears on several pages).

**First run:** 155/160 (97%). Both documents with mismatches turned out to be label errors, confirmed against the PDFs:

| Statement | Problem | Fix |
|---|---|---|
| 51st (Dec 2022) | I labeled one meeting with the wrong month (June instead of July), so all of that decision's fields scored wrong | Corrected to July |
| 52nd (Jun 2023) | I labeled three meetings; the PDF lists four | Added the missing meeting |

**After corrections:**

| Field | Correct |
|---|---|
| statement_number | 10/10 |
| period_end_month | 10/10 |
| overall_inflation_end_pct | 10/10 |
| decision_count | 10/10 |
| decision.decision | 31/31 |
| decision.change_bps | 31/31 |
| decision.cbr_after_pct | 31/31 |
| decision.meeting_date | 31/31 |
| **Overall** | **164/164** |

In both cases the model was right and my labels were wrong. The model read the documents more carefully than I did while labeling.

**Cost and latency:** [TODO: fill in after a full run with usage logging: average calls, seconds and tokens per document, from `python eval/usage_summary.py`]

## Limitations

Please read the headline number with these in mind:

- **Easy task.** Every extracted field is stated in plain prose in the Executive Summary. There are no tables to parse and little ambiguity. A perfect score on this task says little about harder documents.
- **Small test set.** Ten documents, one document family, one labeler.
- **Label corrections were guided by the eval.** Disagreements between my labels and the model's output pointed me to the errors. I checked each against the PDF, but an error where my label and the model made the same mistake would not have been caught.
- **Possible training-data exposure.** These are public documents, so the model may have seen some of them. The score may be optimistic for unseen documents.
- **One model, one run.** I did not measure run-to-run variation or compare models.
- **Fixed page window.** Only PDF pages 1-15 are sent to the model.
- **Free-tier API.** The Gemini free tier allowed 20 requests per day for this model, which limited how often I could rerun the full set.

## What went wrong along the way

- **The first schema was wrong.** I assumed one decision per document. The statements are semi-annual reviews covering three or four meetings, so the schema became a list of decisions.
- **A deliberately impossible rule produced runaway output.** To test the retry loop I set a numeric limit the real value could not satisfy. Because the schema constraints are sent to the API, the model could not produce a valid answer and emitted tens of thousands of characters of zeros. Fix: a cap on output length, and the bad answer is truncated before being sent back in a retry. The forced-failure test was redone with a cross-field rule that exists only in Pydantic.
- **503 versus 429.** Server overload (503) is transient and worth retrying with waiting. A daily quota error (429) is not. Retrying it only burns quota, so the batch now stops.
- **Citation pages vary.** For the same document, `source_page` differed between runs, since the same fact appears on several pages. I excluded it from scoring.

## Run it

Requires Python 3.12+.

```bash
pip install pydantic python-dotenv pymupdf google-genai pytest
```

Create a `.env` file with your key:

```
GEMINI_API_KEY=your-key
```

Download the statements from the CBK website (centralbank.go.ke) into `data/raw/`, then:

```bash
python -m src.run_all          # extract every PDF into data/outputs/ (skips ones already done)
python eval/evaluate.py        # score outputs against data/labels/
python eval/check_labels.py    # sanity-check the labels (rate chain, dates)
python eval/usage_summary.py   # average calls, seconds and tokens per document
python -m pytest               # unit tests for the schema rules
```

## Layout

```
src/
  schemas.py       Pydantic models and validation rules
  pdf_reader.py    PDF to page-tagged text
  extract.py       model call, validation, retries
  run_all.py       batch runner, usage logging
eval/
  evaluate.py      accuracy against hand labels
  check_labels.py  consistency checks on the labels
  usage_summary.py cost/latency summary
data/
  raw/             source PDFs
  labels/          hand-written answer key (+ CORRECTIONS.md)
tests/
  test_schemas.py
```

## Next

- A second, harder document type (table-heavy) with its own schema, and a router that chooses the schema per document.
- Compare two models on the same labels: accuracy against cost.
- Feed the extracted data into the retrieval and analytics work in the follow-up project.

