# Resume

Everything for Wayne "Weez" Johnson's resume lives here.

| File | What it is |
|---|---|
| `Wayne_Johnson_Master_Resume.txt` | The long master version. Every job, every number. Edit facts here first. |
| `resume_data.json` | The one-page content the build script uses. |
| `build_resume.py` | Rebuilds the one-page PDF and DOCX. |
| `contact.example.json` | Template for your private contact info. |

## Rebuild the one-page PDF and DOCX

```bash
cd resume
pip3 install -r requirements.txt
cp contact.example.json contact.local.json   # first time only, then add your email/phone
python3 build_resume.py
```

The files land in `resume/output/`. The PDF shrinks its type a little if it ever
runs past one page.

## Keeping your info private

This repo is public. `contact.local.json` and `output/` are in `.gitignore`, so
your email, phone and the built files never get pushed to GitHub.

## Editing tips

- Jobs are listed newest first.
- To hide a job without deleting it, set `"draft": true` on it in `resume_data.json`.
- Use real results numbers in the "40% faster" style: what improved, and by how much.
  Keep a list of them in the metric bank at the bottom of the master file.
