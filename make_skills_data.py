"""Builds skills_map.xlsx: the roles, skills and topics the app uses.

Edit the Excel directly to change roles, importance or topics. No code change needed.
Importance (1-3) and target level (1-5) are a starting point based on common entry-level
job descriptions, not market research. Say that on stage.
Run: python make_skills_data.py
"""
import pandas as pd

TOPICS = {
    "Python": ["Basics and syntax", "Functions and loops", "pandas", "NumPy", "OOP and classes", "Git and clean scripts"],
    "SQL": ["SELECT and WHERE", "GROUP BY", "JOINs", "Subqueries and CTEs", "Window functions", "Query speed basics"],
    "Statistics": ["Mean, median, spread", "Probability", "Distributions", "Hypothesis testing", "A/B testing", "Regression basics"],
    "Excel and BI": ["Formulas and lookups", "Pivot tables", "Charts", "Power BI or Tableau dashboards", "DAX basics", "Telling a story with data"],
    "Machine Learning": ["Train/test split", "Regression and classification", "Trees and ensembles", "Evaluation metrics", "Feature engineering", "Cross-validation and tuning"],
    "Deep Learning": ["Neural network basics", "PyTorch or TensorFlow", "CNNs", "Transformers basics", "Transfer learning", "Training on a GPU"],
    "LLMs and Prompting": ["Prompt design", "Calling an LLM API", "Structured output (JSON)", "Embeddings", "RAG basics", "Evaluating LLM output"],
    "Deployment and Product": ["Streamlit or Gradio app", "GitHub", "APIs with FastAPI", "Deploying to the cloud", "Docker basics", "Getting your first users"],
    "Communication": ["Explaining results simply", "Writing a project README", "Presenting to a room", "Writing resume bullets"],
}

ROLES = {  # skill: (importance 1-3, target level 1-5)
    "Data Scientist": {"Python": (3, 4), "Statistics": (3, 4), "Machine Learning": (3, 4), "SQL": (2, 3),
                       "Communication": (2, 3), "Deployment and Product": (2, 3), "Deep Learning": (1, 2),
                       "LLMs and Prompting": (1, 2)},
    "Data Analyst": {"SQL": (3, 4), "Excel and BI": (3, 4), "Communication": (3, 4), "Statistics": (2, 3),
                     "Python": (2, 3), "Machine Learning": (1, 2), "Deployment and Product": (1, 2)},
    "AI / LLM Engineer": {"Python": (3, 4), "LLMs and Prompting": (3, 4), "Deployment and Product": (3, 4),
                          "Machine Learning": (2, 3), "Deep Learning": (2, 3), "SQL": (1, 2), "Communication": (1, 3)},
}

roles = pd.DataFrame([{"role": r, "skill": s, "importance": i, "target_level": t}
                      for r, d in ROLES.items() for s, (i, t) in d.items()])
topics = pd.DataFrame([{"skill": s, "order": n, "topic": t}
                       for s, ts in TOPICS.items() for n, t in enumerate(ts, 1)])
about = pd.DataFrame({"sheet": ["roles", "topics"], "what it holds": [
    "Each role's skills. importance: 1 = nice to have, 3 = must have. target_level: where an entry-level hire should be, 1 to 5.",
    "Topics inside each skill, in the order to learn them. The app suggests the first ones a student hasn't ticked."]})
with pd.ExcelWriter("skills_map.xlsx") as xw:
    roles.to_excel(xw, sheet_name="roles", index=False)
    topics.to_excel(xw, sheet_name="topics", index=False)
    about.to_excel(xw, sheet_name="about", index=False)

# A sample class for the "whole class" view: ratings 1-5 per skill
import numpy as np
rng = np.random.default_rng(7)
skills = list(TOPICS)
cls = pd.DataFrame(rng.integers(1, 5, size=(12, len(skills))), columns=skills)
cls.insert(0, "role", rng.choice(list(ROLES), 12))
cls.insert(0, "name", [f"Student {i}" for i in range(1, 13)])
cls.to_excel("sample_class_skills.xlsx", index=False)
print("Saved skills_map.xlsx and sample_class_skills.xlsx")
