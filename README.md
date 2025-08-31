# Canvas Student Monitoring Report 🧪📊

A Python script that pulls live data from Canvas and turns it into an actionable, professor-friendly report—so you can spot struggling students early, nudge gently, and reclaim a bit of your evening.

---

## ✨ What it does

- **Retrieves live Canvas data**: Courses, enrollments, assignment submissions, and grades via the Canvas API.  
- **Analyzes performance**:
  - Flags **missing submissions**
  - Detects **zero scores**
  - Rolls up **overall grades** per student and per course
- **Builds a Watch List** (customizable) based on:
  - ≥ 2 missing assignments
  - ≥ 2 zero scores
  - Overall grade < 60%
- **Generates reports in multiple formats**:
  - Console printout (quick check)
  - **CSV** exports (for spreadsheets / further analysis)
  - **Email** summary (optional SMTP)
  - **PDF** (multi-page, meeting-ready)
- **Privacy-friendly Demo Mode**: Masks names to initials and hides IDs for trainings and screenshots.

---

## 🧠 How it works (high-level flow)

1. **Authenticate to Canvas** using your personal access token.  
2. **Fetch data** for your specified course IDs:
   - Students, assignments, submissions, and current grades.
3. **Analyze**:
   - Determine *missing* and *zero* assignments per student.
   - Compute per-student rollups and course summaries.
   - Apply **Watch List rules** to flag at-risk students.
4. **Render outputs** depending on your feature switches:
   - Console → immediate visibility  
   - CSV → timestamped files for grades, missing/zeros, summaries, watch list  
   - Email → send the report to your inbox  
   - PDF → cover page + watch list + student and class summaries

---

## 🧩 Requirements

- Windows/macOS/Linux with **Python 3.x**
- Internet access to your Canvas instance
- (Optional) A **virtual environment** for clean dependencies

---

## 📦 Installation

1. **Install Python** (3.x) and verify:
   ```bash
   python --version
   ```
2. **(Recommended) Create a virtual environment**:
   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # macOS/Linux
   source venv/bin/activate
   ```
3. **Install dependencies**:
   ```bash
   pip install requests
   # Only if you want PDF output:
   pip install reportlab
   ```
   *(Other modules used—`json`, `csv`, `datetime`, `smtplib`, `ssl`—are in the standard library.)*

---

## 🔑 Canvas credentials & course IDs

- **Create a Canvas Access Token**: Profile → **Settings** → *New Access Token* → copy securely.  
- **Find Course IDs**: Open each course in Canvas; the number at the end of the URL is the course ID, e.g.  
  `https://canvas.example.edu/courses/12345` → **12345**

---

## ⚙️ Configuration

Create a `settings.json` in the same directory as the script:

```json
{
  "CANVAS_API_URL": "https://canvas.yourinstitution.edu/api/v1",
  "ACCESS_TOKEN": "YOUR_CANVAS_ACCESS_TOKEN",
  "SMTPServer": "your.smtp.server",
  "from": "your_email@example.com",
  "to": "recipient_email@example.com",
  "SMTPPassword": "YOUR_SMTP_PASSWORD"
}
```

> **Tip:** SMTP settings are only needed if **EMAIL_ENABLED** is `True`.

### Feature switches (at the top of the script)

```python
SAVE_TO_CSV = False         # Export CSV snapshots
EMAIL_ENABLED = False       # Email the report
PRINT_TO_CONSOLE = True     # Print in terminal
PDF_REPORT_ENABLED = False  # Generate a PDF
DEMO_MODE = False           # Mask names/IDs for demos
```

- **DEMO_MODE** masks student names to initials and hides IDs (great for workshops).
- Toggle these to fit your workflow (e.g., turn on CSV for records, PDF for meetings).

---

## ▶️ Running the script

From the project folder:

```bash
# (activate your venv if you created one)
python gradereport.py
```

**What you’ll get** (based on switches):
- **Console** summary of watch list + per-student highlights
- **CSV** files: overall grades, missing/zero assignments, watch list, student summaries (timestamped)
- **Email** to your inbox (if SMTP configured + enabled)
- **PDF** report with cover page, watch list, student rollups, and class summaries

---

## 📄 Output details

- **CSV**: Easy to filter/sort, perfect for quick interventions or merges with your advising logs.
- **PDF**: Clean, multi-page layout suitable for meetings, archives, or sharing with support staff.
- **Email**: A lightweight summary so you don’t have to go looking.

---

## 🎯 Watch List logic (default)

A student is flagged if they meet **any** of the following (configurable):

- 2+ **missing** assignments  
- 2+ **zero** scores  
- Overall grade **< 60%**

> You can tune criteria and whether the rule is “**any**” vs “**all**” to match your intervention style.

---

## 🛡️ Privacy

- **Demo Mode**: Masks identity details for trainings, screenshots, or FERPA-safe demos.
- Keep your **access token** secret (treat it like a password).
- Store `settings.json` outside shared repos or exclude it via `.gitignore`.

---

## 🧰 Troubleshooting

- **401/403 errors**: Check `ACCESS_TOKEN` and `CANVAS_API_URL`.
- **Empty/partial data**: Verify **course IDs** and that your account has permission to view grades.
- **Email not sending**: Confirm SMTP server, credentials, and port/TLS requirements.
- **PDF not generated**: Ensure `reportlab` is installed and `PDF_REPORT_ENABLED = True`.

---

## ❓FAQ

**Can I run this for multiple courses at once?**  
Yes—list multiple course IDs; the script aggregates and separates by course in outputs.

**Can I customize the PDF layout or CSV fields?**  
Yes—adjust the rendering sections in the script (kept simple for easy tweaks).

**Is this safe to demo in class?**  
Use **DEMO_MODE** to anonymize student info.

---

## 🧭 Quick start checklist

- [ ] Python installed  
- [ ] `venv` activated (optional)  
- [ ] `pip install requests [reportlab]`  
- [ ] `settings.json` created  
- [ ] Course IDs collected  
- [ ] Feature switches set  
- [ ] `python gradereport.py` run → check outputs
