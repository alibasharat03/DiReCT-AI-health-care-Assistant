# DiReCTcare

A local patient check-in and staff workspace with conversational voice input, saved assessment reports, an editable care-team directory and patient doctor preferences.

## Start
Open Command Prompt in this folder:

```bat
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

Open **http://localhost:8765** in Chrome/Edge. Keep the terminal open. Python 3.10-3.12 is recommended. First installation requires internet. Do not use the old Streamlit command. macOS/Linux: `bash run_mac_linux.sh`.

## Patient check-in
Type the patient's full name before starting. The app creates a separate **patient ID** and **visit reference**. They appear in the screen, saved records and PDF. IDs are issued for each check-in; matching names are not automatically merged into a longitudinal medical record.

Questions are spoken one at a time. After the question finishes, the mic opens; approximately three seconds of detected quiet submits the answer. Height, age, weight and complaint responses are interpreted in their current question context. Screen controls, Pause, Repeat and Retry remain available. Browser voice may use an external online provider; obtain appropriate consent and assess provider suitability for clinical information.

At the review step, wording cleanup lightly improves common spelling/grammar errors in the final note. The original text remains visible and is retained in the report. The patient can edit the original note and update the cleaned wording before saving. Unknown medicine names are not guessed, and no missing diagnoses/facts are inserted.

After saving, referral tiles offer relevant specialities plus general assessment options. The patient may view all active clinic doctors and save a preference. The choice also appears in the PDF. An urgent handover bypasses routine doctor selection so that it cannot delay urgent care.

## Set up staff access
Open **Staff workspace**. On first use, choose **Create staff access**, enter and repeat a private code of at least eight characters. The code is stored as a salted password hash, not plaintext, and survives server restarts. Keep it private. Later, use that code to unlock the workspace. Access expires after ten minutes and can be locked manually.

If `DIRECT_STAFF_PIN` is set in the launching terminal, it overrides the stored code; the first-use setup screen is then hidden. The clinic administrator can use this override for access recovery. Do not expose the local server publicly.

## Manage doctors and hours
After unlocking:
1. Select **Add doctor +**, or **Edit profile & hours** on a directory card.
2. Enter name, speciality, clinic days, opening and closing time.
3. Check **I confirm these clinic hours are correct** only after verifying the hours.
4. Save. Use **Active profile** to include/exclude a doctor from patient options. Inactive profiles remain editable by staff.

Ten starting directory profiles cover general medicine, cardiology, orthopaedics, gynaecology, paediatrics, neurology and urology. Names and speciality labels are clinic-configurable starting data, not externally verified credentials. Confirm all profile details before presenting them as your clinic's team. Starting profiles have **no confirmed hours**; the app does not invent live availability.

Once hours are confirmed, tiles show **Scheduled now** or **Next hours** in the clinic timezone. These labels reflect the weekly schedule, not live queue capacity or guaranteed appointment slots. A saved preference is not a confirmed booking; reception must confirm a time. Default timezone is **Asia/Karachi**; configure `DIRECT_CLINIC_TIMEZONE` before starting for another clinic location.

## Saved records
PDFs and structured answers are committed together to SQLite. Staff can reopen a report, assign a doctor and mark reviewed. Existing records are preserved and missing database columns are added automatically.

Default data folder:
- Windows: `%LOCALAPPDATA%\DiReCT\clinic_data`
- Other systems: `~/.local/share/DiReCT/clinic_data`

`visits.sqlite3` contains reports and records; `directory.sqlite3` contains editable profiles, confirmed hours and the hashed staff access code. Protect and back up both files under the clinic's data policy. `DIRECT_DATA_DIR` overrides the folder. Data is not encrypted by this application; protect the device/folder appropriately. Unfinished visits remain in memory and are lost on server restart, while saved reports persist.

The server binds to localhost, uses signed HTTP-only session cookies, CSRF checks and visit ownership checks. These controls do not replace organisation-wide identity, device security, audit/retention procedures or clinical governance.

## Assessment scope
This report is preliminary, self-reported information for a clinician to review. It is not a confirmed diagnosis, treatment recommendation or permission to wait. The limited pattern/alert rules do not include examination, vitals, ECG or lab data and cannot rule out serious illness. Clinical diagnostic accuracy and real-world browser/microphone performance have not been independently validated. Operator clinical, regulatory, privacy and security review remains necessary before relying on it in care.

## Verification
Install test dependencies if running checks:

```sh
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
python tests/run_http_voice_check.py
node tests/check_silence.js
node --check web/app.js
```

Node is needed only for JavaScript/integration tests. The direct HTTP integration uses real Python networking and the actual voice-controller code, with speech hardware/provider output simulated. `reports/VALIDATION.md` records completed checks and their limits. The included sample PDF uses made-up patient details.
