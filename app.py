"""Skill gap finder: what should I learn next?

A student picks the role they want, rates each skill 1 to 5 and ticks the topics they
already know. The app shows how ready they are, the 3 skills to focus on and the next
topics to learn. Claude turns that into a 4-week plan.

Runs with zero setup:
- Roles, skills and topics come from skills_map.xlsx. Edit the Excel to change them.
- No API key, or no internet? The app writes a simple plan itself instead of Claude.
Nothing a student enters or uploads is stored.
"""
import io
import os
from pathlib import Path

import pandas as pd
import streamlit as st

HERE = Path(__file__).parent
MODEL_NAME = "claude-opus-5-5"
LEVELS = {1: "Never used it", 2: "Did a tutorial", 3: "Used it in a project", 4: "Comfortable, can explain it", 5: "Could teach it"}

st.set_page_config(page_title="What should I learn next?", page_icon="🧭", layout="centered")


# ---------- data ----------
@st.cache_data
def load_map():
    xl = HERE / "skills_map.xlsx"
    roles = pd.read_excel(xl, sheet_name="roles")
    topics = pd.read_excel(xl, sheet_name="topics").sort_values(["skill", "order"])
    return roles, topics


ROLES_DF, TOPICS_DF = load_map()
ROLE_NAMES = list(dict.fromkeys(ROLES_DF["role"]))


def topics_for(skill):
    return TOPICS_DF.loc[TOPICS_DF["skill"] == skill, "topic"].tolist()


def get_api_key():
    key = os.environ.get("ANTHROPIC_API_KEY")
    if key:
        return key
    try:
        return st.secrets.get("ANTHROPIC_API_KEY")
    except Exception:  # no secrets file at all
        return None


API_KEY = get_api_key()


# ---------- scoring ----------
def analyse(role, ratings, known):
    """ratings: skill -> 1..5. known: skill -> list of topics ticked.
    Level = 60% self-rating + 40% topic coverage, so ticking topics keeps the rating honest."""
    rows = []
    for _, r in ROLES_DF[ROLES_DF["role"] == role].iterrows():
        skill, imp, target = r["skill"], int(r["importance"]), int(r["target_level"])
        all_t = topics_for(skill)
        have = [t for t in all_t if t in known.get(skill, [])]
        coverage = len(have) / len(all_t) if all_t else 0
        level = round(0.6 * ratings[skill] + 0.4 * (1 + 4 * coverage), 1)
        gap = max(0.0, target - level)
        rows.append({"skill": skill, "importance": imp, "target": target, "your_level": level,
                     "gap": round(gap, 1), "priority": round(gap * imp, 2),
                     "next_topics": [t for t in all_t if t not in have][:2]})
    df = pd.DataFrame(rows).sort_values(["priority", "importance"], ascending=False).reset_index(drop=True)
    ready = (df[["your_level", "target"]].min(axis=1) * df["importance"]).sum() / (df["target"] * df["importance"]).sum()
    return df, float(ready)


def offline_plan(role, focus, hours):
    # one skill per week, round-robin, so the first 3 weeks cover the top 3 skills
    lists = [[(r["skill"], t) for t in r["next_topics"]] for _, r in focus.iterrows()]
    queue = [x for i in range(2) for lst in lists if i < len(lst) for x in [lst[i]]]
    weeks = []
    for i in range(3):
        if i < len(queue):
            s, t = queue[i]
            weeks.append(f"**Week {i + 1}: {s}, {t}.** Spend about {hours} hours. Learn it, then use it on one small dataset you care about.")
    main = focus.iloc[0]["skill"] if len(focus) else "your strongest skill"
    weeks.append(f"**Week {len(weeks) + 1}: build and ship.** Make one small project that uses {main}, put it online, "
                 "and get 5 people who aren't your friends to try it.")
    return "\n\n".join(weeks)


def claude_plan(role, df, hours):
    import anthropic
    client = anthropic.Anthropic(api_key=API_KEY, timeout=40, max_retries=1)
    table = "\n".join(f"- {r.skill}: level {r.your_level}/5, target {r.target}/5, importance {r.importance}/3, "
                      f"next topics: {', '.join(r.next_topics) or 'none'}" for r in df.itertuples())
    prompt = (
        f"A college data science student wants an entry-level {role} role and has about {hours} hours a week.\n"
        f"Their skills, highest priority first:\n{table}\n\n"
        "Write a 4-week learning plan focused on the top 3 skills. For each week give one line on what to learn "
        "(use the next topics listed) and one line on a small hands-on task. Week 4 must be a small project they put "
        "online and get 5 real people to use. Format: '**Week N: title.**' then the two lines. Plain, friendly words. "
        "No intro, no closing paragraph, under 180 words."
    )
    resp = client.beta.messages.create(
        model=MODEL_NAME,
        max_tokens=1500,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",  # if a request is refused, the server retries it on a fallback model
        output_config={"effort": "low"},
        messages=[{"role": "user", "content": prompt}],
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError("refused")
    text = "".join(b.text for b in resp.content if b.type == "text").strip()
    if not text:
        raise RuntimeError("empty")
    return text


def class_view(cls):
    """cls: one row per student, columns = skills rated 1-5, optional name and role."""
    cls = cls.copy()
    cls.columns = [str(c).strip() for c in cls.columns]
    skill_cols = [c for c in cls.columns if c in set(TOPICS_DF["skill"])]
    if not skill_cols:
        return None
    r = cls[skill_cols].apply(pd.to_numeric, errors="coerce").clip(1, 5)
    out = pd.DataFrame({"skill": skill_cols, "class_average": r.mean().round(1).values,
                        "students_at_1_or_2": (r <= 2).sum().values})
    return out.sort_values("class_average").reset_index(drop=True)


# ---------- page ----------
st.title("What should I learn next?")
st.caption("Rate yourself honestly. Nothing you enter is saved.")

role = st.selectbox("Which role are you aiming for?", ROLE_NAMES)
hours = st.select_slider("Hours a week you can give", options=[3, 5, 8, 10, 15], value=5)
skills = ROLES_DF.loc[ROLES_DF["role"] == role, "skill"].tolist()

with st.form("skills"):
    st.write("For each skill: where are you now, and which topics have you actually used?")
    ratings, known = {}, {}
    for s in skills:
        st.markdown(f"**{s}**")
        ratings[s] = st.select_slider(f"{s} level", options=list(LEVELS), value=2,
                                      format_func=lambda v: f"{v} · {LEVELS[v]}", key=f"r_{role}_{s}",
                                      label_visibility="collapsed")
        known[s] = st.multiselect(f"Topics you know in {s}", topics_for(s), key=f"t_{role}_{s}",
                                  placeholder="Tick the topics you've used")
    submitted = st.form_submit_button("Show me what to focus on", type="primary")

if submitted:
    df, ready = analyse(role, ratings, known)
    st.session_state.result = {"role": role, "hours": hours, "df": df, "ready": ready}
    st.session_state.pop("plan", None)

res = st.session_state.get("result")
if res and res["role"] == role:
    df, ready = res["df"], res["ready"]
    focus = df[df["priority"] > 0].head(3)
    article = "an" if role[0].upper() in "AEIOU" else "a"
    st.subheader(f"You're about {ready:.0%} ready for {article} {role} role.")
    if focus.empty:
        st.success("You're at or above the target on every skill. Time to build something people use.")
    else:
        st.write("Focus on these, in this order:")
        for i, r in enumerate(focus.itertuples(), 1):
            nxt = " and ".join(r.next_topics) if r.next_topics else "go deeper with a project"
            st.markdown(f"{i}. **{r.skill}**: you're at {r.your_level}, the target is {r.target}. Learn next: {nxt}.")

    chart = df.set_index("skill")[["your_level", "target"]].rename(columns={"your_level": "You", "target": "Target"})
    st.bar_chart(chart, horizontal=True, stack=False)

    if st.button("Make my 4-week plan"):
        source = "the app (offline)"
        plan = None
        if API_KEY:
            try:
                with st.spinner("Claude is writing your plan..."):
                    plan = claude_plan(role, df, res["hours"])
                source = "Claude"
            except Exception:
                plan = None
        if plan is None:
            plan = offline_plan(role, focus if not focus.empty else df.head(3), res["hours"])
        st.session_state.plan = (plan, source)

    if "plan" in st.session_state:
        plan, source = st.session_state.plan
        st.markdown(plan)
        st.caption(f"Plan written by {source}.")

    report = df.assign(next_topics=df["next_topics"].apply(", ".join))
    buf = io.BytesIO()
    with pd.ExcelWriter(buf) as xw:
        report.to_excel(xw, sheet_name="my skills", index=False)
        if "plan" in st.session_state:
            pd.DataFrame({"plan": st.session_state.plan[0].split("\n\n")}).to_excel(xw, sheet_name="plan", index=False)
    st.download_button("Download my report (Excel)", buf.getvalue(), file_name="my_skill_report.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

st.divider()

with st.expander("For teachers: see a whole class's gaps from an Excel file"):
    st.write("One row per student, one column per skill, each rated 1 to 5. Columns must match the skill names exactly.")
    sample = HERE / "sample_class_skills.xlsx"
    if sample.exists():
        st.download_button("Download a sample class file", sample.read_bytes(), file_name="sample_class_skills.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    up = st.file_uploader("Class file", type=["xlsx", "csv"])
    if up is not None:
        try:
            cls = pd.read_csv(up) if up.name.lower().endswith(".csv") else pd.read_excel(up)
            view = class_view(cls)
            if view is None:
                st.error("I couldn't find any skill columns. Use the sample file's column names.")
            else:
                st.write(f"{len(cls)} students. Weakest skills first:")
                st.dataframe(view, hide_index=True)
        except Exception:
            st.error("I couldn't read that file. Save it as .xlsx or .csv and try again.")

with st.expander("Change the roles, skills or topics"):
    st.write("Everything comes from skills_map.xlsx. Edit it in Excel and upload it to the app's repo. No code change needed.")
    st.download_button("Download skills_map.xlsx", (HERE / "skills_map.xlsx").read_bytes(), file_name="skills_map.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

st.caption("Plan writer: " + ("Claude" if API_KEY else "offline (no API key set)")
           + ". Targets are a starting point from common entry-level job posts, not market research.")
