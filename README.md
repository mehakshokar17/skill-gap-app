# What should I learn next? (skill gap finder)

The live demo for the Christ talk (slide 13). Everything here is ready to run.

## What it does

1. A student picks the role they want: Data Scientist, Data Analyst, or AI / LLM Engineer.
2. They rate each skill 1 to 5 and tick the topics they've actually used.
3. The app shows how ready they are, the 3 skills to focus on in order, and the next 2 topics for each.
4. "Make my 4-week plan": Claude writes a plan from their gaps. Week 4 is always "build something and get 5 people to use it".
5. They can download their report as Excel.
6. For teachers: upload a class Excel (one row per student, skills rated 1 to 5) to see where the batch is weakest.

How the level is worked out: 60% the student's own rating, 40% how many topics they ticked. So ticking topics keeps the self-rating honest.

## Files

| File | What it is |
|---|---|
| `app.py` | The app |
| `skills_map.xlsx` | Roles, skills, importance, target levels and topics. Edit this to change anything, no code needed |
| `sample_class_skills.xlsx` | 12 sample students for the teachers' view |
| `make_skills_data.py` | Rebuilds `skills_map.xlsx` and the sample class |
| `requirements.txt` | Libraries the server installs |
| `.streamlit/config.toml` | Dark theme with orange buttons |
| `secrets.toml.example` | The one line to paste when you add your Claude key |
| `make_qr.py` | Makes a QR code for your app's link |

The importance and target levels are a starting point based on common entry-level job posts, not market research. Say that if anyone asks.

## Works with no setup

- No Claude key, or no Wi-Fi: everything still works, and the plan comes from a simple offline version. The bottom line says "Plan writer: offline".
- With a key: the bottom line says "Plan writer: Claude".

## Put it online (about 10 minutes, on your own accounts)

1. Make a new **public** GitHub repo and upload everything in this folder (the `.streamlit` folder too).
2. Go to share.streamlit.io, sign in with GitHub, choose **Create app**, pick the repo, set the main file to `app.py`, then **Deploy**.
3. In the app's **Settings → Secrets**, paste: `ANTHROPIC_API_KEY = "your-key"`. Save.
4. In the Claude Console, set a monthly spend limit on that key before sharing the QR with the hall.
5. Run `pip install qrcode pillow`, then `python make_qr.py <your-app-url>`. Put `app_qr.png` on slide 13.

Step 3 is optional. Without it the app still works.

## Run it on your laptop instead

```
pip install -r requirements.txt
streamlit run app.py
```

For Claude on your laptop, create `.streamlit/secrets.toml` with the line from `secrets.toml.example`. Never upload that file.

## Notes

The plan uses `claude-opus-5-5` at low effort, with server-side fallbacks on, so if a request is ever refused the server retries it on a fallback model. Nothing a student enters or uploads is stored.
