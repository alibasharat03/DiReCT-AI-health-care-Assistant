# Windows setup

Stop any older running server with Ctrl+C. Extract the updated ZIP into a new folder and open the `DiReCT` folder containing `app.py`. Type `cmd` in File Explorer's address bar and press Enter.

```bat
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

Open **http://localhost:8765** in Chrome/Edge. Keep the terminal running. Start check-in after typing the patient name. Allow microphone access; questions are read aloud and the microphone opens after each question.

For later starts, only `.venv\Scripts\python.exe app.py` is needed. If Windows blocks the optional batch launcher, use these commands directly and leave Windows security enabled.

## Staff workspace
On first use, open **Staff workspace**, enter a private access code of at least eight characters twice and press **Create staff access**. Later visits show **Unlock workspace**. Keep the code private. It expires from the browser session after ten minutes; use **Lock records** when done.

For administrator recovery or centrally configured access, set an override before launching:

```bat
set "DIRECT_STAFF_PIN=YOUR-PRIVATE-ADMIN-CODE"
.venv\Scripts\python.exe app.py
```

An override takes precedence over the saved code. Remove the environment variable to return to the saved code.

## Doctors and schedules
Unlock staff records, then use **Add doctor +** or **Edit profile & hours**. Choose speciality, days and same-day start/end hours. Confirm the clinic hours and save. Profiles without confirmed hours display **Hours not confirmed**. Reception must verify appointments; the app records preferences rather than reserving time slots.

The timezone defaults to Asia/Karachi. To change it before launch:
`set DIRECT_CLINIC_TIMEZONE=Europe/London`

Additional doctors are configurable starting profiles. Confirm their real names and credentials before presenting them as your clinic's staff.

## Reports and data
Records are in `%LOCALAPPDATA%\DiReCT\clinic_data`. Back up both `visits.sqlite3` and `directory.sqlite3` to retain reports, profile schedules and staff access configuration. Existing saved visits migrate automatically; historical records without a recorded name remain labelled accordingly. The database is not encrypted by the app. Protect the device and apply the clinic's patient-data policy.

## Helpful controls
**Pause voice** stops listening and speech. **Repeat question** resumes. **Previous question** corrects a recent answer. At final review, edit the original note and choose **Update note wording** if necessary. Original words are retained beside cleaned wording.

If the page does not match the update, check you launched the extracted folder and refresh with Ctrl+F5. Use port 8765; the earlier Streamlit address is not used.
