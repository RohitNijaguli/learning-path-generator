"""Learning Path Generator - Streamlit dashboard.  Run:  python -m streamlit run app.py"""
import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import config
import utils

st.set_page_config(page_title="Learning Path Generator", page_icon="🧭", layout="wide")

INK, TEAL, AMBER, MIST = "#14213D", "#0F766E", "#E09F1F", "#E6EBF2"

st.markdown(
    f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@500;700&family=Manrope:wght@400;500;600&display=swap');
html, body, [class*="css"] {{ font-family: 'Manrope', sans-serif; }}
h1, h2, h3 {{ font-family: 'Sora', sans-serif; color: {INK}; letter-spacing: -0.01em; }}
.stApp {{ background: #F5F7FB; }}
section[data-testid="stSidebar"] {{ background: {INK}; }}
section[data-testid="stSidebar"] * {{ color: #E8ECF4 !important; }}
section[data-testid="stSidebar"] input, section[data-testid="stSidebar"] textarea {{ color: {INK} !important; }}
.kpi {{ background: #fff; border: 1px solid {MIST}; border-radius: 10px; padding: 14px 18px; }}
.kpi .v {{ font-family: 'Sora'; font-size: 1.7rem; color: {INK}; line-height: 1.1; }}
.kpi .l {{ color: #5B6779; font-size: .85rem; }}
.hero {{ background: {INK}; color: #fff; border-radius: 14px; padding: 22px 26px; margin-bottom: 14px; }}
.hero h2 {{ color: #fff; margin: 0 0 6px 0; }}
.hero p {{ color: #C9D3E3; margin: 0; max-width: 70ch; }}
.pill {{ display:inline-block; background:{MIST}; color:{INK}; border-radius:999px; padding:2px 10px; font-size:.78rem; margin:0 6px 6px 0; }}
.stTabs [data-baseweb="tab"] {{ font-weight: 600; }}
</style>
""",
    unsafe_allow_html=True,
)

ss = st.session_state
ss.setdefault("plan", None)
ss.setdefault("videos", {})

# ----------------------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown("### Settings")
    api_key = st.text_input("Gemini API key", value=config.GEMINI_API_KEY, type="password")
    model = st.text_input("Gemini model", value=config.GEMINI_MODEL)
    st.markdown("### Integrations")
    yt_url = st.text_input("YouTube MCP URL", value=config.YOUTUBE_MCP_URL, type="password")
    drive_url = st.text_input("Google Drive MCP URL", value=config.GOOGLE_DRIVE_MCP_URL, type="password")
    notion_url = st.text_input("Notion MCP URL", value=config.NOTION_MCP_URL, type="password")
    st.caption("Integrations are optional. Without them the app still builds the plan and links to YouTube searches.")

# ----------------------------------------------------------------------------- input
st.title("Learning Path Generator")
st.write("Describe what you want to learn and by when. You get a day-by-day plan you can tick off, with videos and exports.")

with st.form("goal_form"):
    goal = st.text_area("What do you want to learn?", placeholder="I want to learn Python basics in 5 days", height=80)
    c1, c2 = st.columns(2)
    level = c1.selectbox("Your level", ["Beginner", "Intermediate", "Advanced"])
    hpd = c2.slider("Hours per day", 0.5, 8.0, 2.0, 0.5)
    go_btn = st.form_submit_button("Generate learning path", type="primary")

if go_btn:
    if not api_key:
        st.error("Add your Gemini API key in the sidebar.")
    elif not goal.strip():
        st.error("Enter a learning goal first.")
    else:
        with st.spinner("Designing your plan..."):
            try:
                ss.plan = utils.generate_plan(goal.strip(), api_key, model, level, hpd)
                ss.videos = {}
                for k in [k for k in ss if k.startswith("t_")]:
                    del ss[k]
            except Exception as e:
                st.error(f"Could not generate the plan: {e}")
        if ss.plan and yt_url:
            with st.spinner("Finding videos on YouTube..."):
                try:
                    ss.videos = utils.find_videos(ss.plan, api_key, model, yt_url)
                except Exception as e:
                    st.warning(f"YouTube MCP unavailable, using search links instead. ({e})")

plan = ss.plan
if not plan:
    st.info("Your dashboard will appear here after you generate a path.")
    st.stop()

# ----------------------------------------------------------------------------- derived stats
rows, done_hours, total_tasks, done_tasks = [], 0.0, 0, 0
for d in plan.days:
    n = len(d.tasks)
    c = sum(1 for i in range(n) if ss.get(f"t_{d.day}_{i}", False))
    total_tasks += n
    done_tasks += c
    done_hours += d.hours * (c / n if n else 0)
    rows.append({"Day": f"Day {d.day}", "Hours": d.hours, "Done": c, "Tasks": n, "Pct": round(100 * c / n) if n else 0})
df = pd.DataFrame(rows)
total_hours = float(df["Hours"].sum())
pct = round(100 * done_tasks / total_tasks) if total_tasks else 0
next_day = next((r["Day"] for r in rows if r["Pct"] < 100), "All done")

# ----------------------------------------------------------------------------- header + KPIs
st.markdown(
    f"""<div class="hero"><h2>{plan.title}</h2><p>{plan.summary}</p></div>""", unsafe_allow_html=True
)
k = st.columns(5)
for col, (val, lab) in zip(
    k,
    [
        (len(plan.days), "Days"),
        (f"{total_hours:g} h", "Total study time"),
        (f"{done_tasks}/{total_tasks}", "Tasks completed"),
        (f"{pct}%", "Progress"),
        (next_day, "Up next"),
    ],
):
    col.markdown(f'<div class="kpi"><div class="v">{val}</div><div class="l">{lab}</div></div>', unsafe_allow_html=True)
st.progress(pct / 100)

tab_road, tab_prog, tab_export = st.tabs(["Roadmap", "Progress", "Export"])

# ----------------------------------------------------------------------------- roadmap
with tab_road:
    for d in plan.days:
        n = len(d.tasks)
        c = sum(1 for i in range(n) if ss.get(f"t_{d.day}_{i}", False))
        status = "Complete" if c == n and n else f"{c}/{n} tasks"
        with st.expander(f"Day {d.day}: {d.title}  ({d.hours:g} h, {status})", expanded=(f"Day {d.day}" == next_day)):
            st.markdown(f"**Goal:** {d.objective}")
            st.markdown("".join(f'<span class="pill">{t}</span>' for t in d.topics), unsafe_allow_html=True)
            left, right = st.columns([3, 2])
            with left:
                st.markdown("**Tasks**")
                for i, t in enumerate(d.tasks):
                    st.checkbox(t, key=f"t_{d.day}_{i}")
                st.markdown(f"**Practice:** {d.practice}")
            with right:
                v = ss.videos.get(d.day)
                if v:
                    st.markdown(f"**Watch:** [{v['title']}]({v['url']})")
                    st.video(v["url"])
                else:
                    st.markdown(f"**Watch:** [Search YouTube for “{d.youtube_query}”]({utils.youtube_search_link(d.youtube_query)})")

# ----------------------------------------------------------------------------- progress
with tab_prog:
    a, b = st.columns([3, 2])
    with a:
        fig = go.Figure()
        fig.add_bar(x=df["Day"], y=df["Hours"], name="Planned hours", marker_color=MIST)
        fig.add_bar(x=df["Day"], y=df["Hours"] * df["Pct"] / 100, name="Completed hours", marker_color=TEAL)
        fig.update_layout(barmode="overlay", title="Hours per day", height=340, margin=dict(t=50, b=10, l=10, r=10),
                          paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", legend=dict(orientation="h", y=-0.2))
        st.plotly_chart(fig, use_container_width=True)
    with b:
        fig2 = go.Figure(go.Pie(values=[done_tasks, max(total_tasks - done_tasks, 0)], labels=["Done", "Remaining"],
                                hole=0.7, marker_colors=[TEAL, MIST], sort=False, textinfo="none"))
        fig2.update_layout(title="Overall completion", height=340, margin=dict(t=50, b=10, l=10, r=10),
                           paper_bgcolor="rgba(0,0,0,0)", showlegend=False,
                           annotations=[dict(text=f"<b>{pct}%</b>", x=0.5, y=0.5, font_size=30, showarrow=False)])
        st.plotly_chart(fig2, use_container_width=True)
    fig3 = go.Figure(go.Bar(x=df["Pct"], y=df["Day"], orientation="h", marker_color=AMBER, text=df["Pct"].astype(str) + "%"))
    fig3.update_layout(title="Completion by day", height=60 + 40 * len(df), xaxis=dict(range=[0, 100]),
                       yaxis=dict(autorange="reversed"), margin=dict(t=50, b=10, l=10, r=10),
                       paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig3, use_container_width=True)

# ----------------------------------------------------------------------------- export
with tab_export:
    md = utils.plan_to_markdown(plan, ss.videos)
    d1, d2 = st.columns(2)
    d1.download_button("Download Markdown", md, file_name="learning_path.md", mime="text/markdown")
    d2.download_button("Download JSON", json.dumps(plan.model_dump(), indent=2), file_name="learning_path.json",
                       mime="application/json")
    st.markdown("#### Send to your tools")
    n_col, g_col = st.columns(2)
    if n_col.button("Save to Notion", disabled=not notion_url):
        with st.spinner("Creating Notion page..."):
            try:
                st.success(utils.export_to_notion(plan, md, api_key, model, notion_url))
            except Exception as e:
                st.error(f"Notion export failed: {e}")
    if g_col.button("Save to Google Drive", disabled=not drive_url):
        with st.spinner("Creating Drive document..."):
            try:
                st.success(utils.export_to_drive(plan, md, api_key, model, drive_url))
            except Exception as e:
                st.error(f"Drive export failed: {e}")
    if not (notion_url and drive_url):
        st.caption("Buttons unlock when the matching MCP URL is set in the sidebar.")
    with st.expander("Preview Markdown"):
        st.code(md, language="markdown")
