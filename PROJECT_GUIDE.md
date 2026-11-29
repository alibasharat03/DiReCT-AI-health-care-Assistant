# DiReCTcare - system guide

## Patient journey
Typed patient name -> generated patient ID and visit reference -> spoken/text intake -> contextual symptom questions -> review with editable original/cleaned note -> saved PDF -> relevant-speciality referral tiles -> optional patient doctor preference saved in the record and PDF.

Urgent symptoms interrupt the routine journey and request staff immediately. A routine doctor chooser does not appear on an urgent handover screen. Doctor suggestions are based on reported symptom categories, not a claim of diagnostic certainty or provider quality.

## Directory and scheduling
`direct/doctors.py` persists editable doctor profiles and validated weekly schedules. The ten initial profiles are starting configuration, not verified clinicians or live availability. Confirmed hours drive Scheduled now / Next hours using the clinic timezone. There is no appointment-slot reservation or live capacity feed. Patient selection records a preference requiring reception confirmation.

## Access and storage
First-use setup stores a salted staff-access hash in `directory.sqlite3`. Subsequent login verifies it. An environment override supports administrator recovery. Staff-only routes create/edit/deactivate doctors and manage records. Signed cookies, CSRF and per-visit ownership guard browser requests. Staff session expiry is ten minutes. `visits.sqlite3` stores patient name/ID, visit metadata, answers and report PDF. Existing schemas migrate without dropping prior records.

## Wording cleanup
`direct/wording.py` applies bounded spelling and grammar rules. It preserves the original text in the event record and report, never guesses medicine names or adds missing clinical facts, and allows patient correction at review. This is conservative text cleanup rather than unrestricted generative clinical summarisation. Complex or ambiguous language may remain unchanged and needs human review.

## Voice transport
The browser posts both spoken and screen answers to the same local API. Speech recognition output is context-parsed; e.g. 80 without units in a weight question means kg. Answer event IDs and revisions prevent duplicate or stale processing. The page stays loaded, speaks only the question and starts the microphone after speech output ends. A quiet-window timer ends the turn; explicit timeout/retry handles delivery failures.

## Clinical and operational interpretation
The software collects self-reported information and limited symptom patterns for clinician review. It does not establish a diagnosis, rule out illness, validate safety to wait or replace examination/tests. Passing code checks is not clinical validation. Clinic-approved clinical pathways, data governance, security and appropriate regulatory assessment are required for reliance in real care. Software tests, simulated speech tests and PDF rendering are documented in reports/VALIDATION.md; target-device speech and rendered-browser behaviour require local verification.
