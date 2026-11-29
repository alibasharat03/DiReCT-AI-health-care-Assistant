# DiReCTcare validation - 29 October 2026

## Completed checks
- 57 Python tests passed, including staff access setup/hash persistence, repeat-setup protection, doctor add/edit/deactivation, invalid-hour rejection, timezone and closing-boundary calculations, patient-name requirement, separate patient/visit IDs, conservative note cleanup, original-word preservation, note correction, doctor preferences saved to PDF, urgent-path selection blocking and public UI branding checks.
- The direct HTTP integration passed using actual Python/Waitress networking and the actual JavaScript voice controller. Five consecutive synthetic spoken turns registered and returned the correct next question. Speech hardware/provider output and speech-end events were simulated; HTTP and parsing were real.
- JavaScript syntax, quiet-window regression, Python compilation and HTML/JS element-ID consistency checks passed.
- The updated two-page PDF was rendered and visually checked with patient name/ID, separate visit reference, doctor preference, corrected note plus original words, and clinician-review language. No clipped text or split question/answer blocks were observed in the sample.
- Existing databases are migrated without dropping records. Editable doctor profiles/access configuration are stored separately from patient report data.

## Interpretation limits
Software checks do not establish clinical diagnostic accuracy, provider quality or appointment availability. Schedule labels reflect confirmed clinic hours, not live capacity. Starting directory profiles require clinic verification. Report wording remains preliminary for clinician review. Actual Windows microphone/service and rendered-browser behaviour on the target computer were not exercised; the browser UI was checked structurally and API flows were tested. Data remains locally stored without application-level encryption.
