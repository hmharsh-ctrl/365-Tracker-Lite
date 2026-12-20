import streamlit as st
import pandas as pd
import sqlite3
import calendar
import html
import base64

from urllib.parse import quote
from datetime import date, timedelta


# =========================================================
# 1. PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="365 TRACKER",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =========================================================
# 2. DATABASE CONNECTION
# =========================================================

conn = sqlite3.connect(
    "tracker.db",
    check_same_thread=False
)

conn.execute("PRAGMA foreign_keys = ON")

conn.execute("""
CREATE TABLE IF NOT EXISTS habits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    frequency TEXT NOT NULL,
    target INTEGER NOT NULL
)
""")

conn.execute("""
CREATE TABLE IF NOT EXISTS logs (
    day TEXT NOT NULL,
    habit_id INTEGER NOT NULL,
    completed INTEGER DEFAULT 0,
    PRIMARY KEY (day, habit_id),
    FOREIGN KEY (habit_id) REFERENCES habits(id)
)
""")

conn.commit()


# =========================================================
# 3. DATABASE FUNCTIONS
# =========================================================

def get_habits():

    rows = conn.execute("""
        SELECT id, name, frequency, target
        FROM habits
        ORDER BY id
    """).fetchall()

    return [
        {
            "id": row[0],
            "name": row[1],
            "frequency": row[2],
            "target": row[3]
        }
        for row in rows
    ]


def get_count(habit_id, start, end):

    result = conn.execute("""
        SELECT COALESCE(SUM(completed), 0)
        FROM logs
        WHERE habit_id = ?
        AND day BETWEEN ? AND ?
    """, (
        habit_id,
        start.isoformat(),
        end.isoformat()
    )).fetchone()

    return max(0, result[0] or 0)


def update_count(habit_id, selected_date, change):

    day = selected_date.isoformat()

    if change > 0:

        conn.execute("""
            INSERT INTO logs (day, habit_id, completed)
            VALUES (?, ?, 1)

            ON CONFLICT(day, habit_id)
            DO UPDATE SET completed = completed + 1
        """, (day, habit_id))

    else:

        conn.execute("""
            UPDATE logs
            SET completed = MAX(0, completed - 1)
            WHERE day = ?
            AND habit_id = ?
        """, (day, habit_id))

    conn.commit()


def get_period_dates(selected_date, frequency):

    if frequency == "Daily":

        return selected_date, selected_date

    elif frequency == "Weekly":

        start = selected_date - timedelta(
            days=selected_date.weekday()
        )

        end = start + timedelta(days=6)

        return start, end

    else:

        start = selected_date.replace(day=1)

        last_day = calendar.monthrange(
            selected_date.year,
            selected_date.month
        )[1]

        end = selected_date.replace(day=last_day)

        return start, end


def delete_habit(habit_id):

    conn.execute(
        "DELETE FROM logs WHERE habit_id = ?",
        (habit_id,)
    )

    conn.execute(
        "DELETE FROM habits WHERE id = ?",
        (habit_id,)
    )

    conn.commit()


def get_yearly_completed(habit_id, year):

    result = conn.execute("""
        SELECT COALESCE(SUM(completed), 0)
        FROM logs
        WHERE habit_id = ?
        AND day BETWEEN ? AND ?
    """, (
        habit_id,
        date(year, 1, 1).isoformat(),
        date(year, 12, 31).isoformat()
    )).fetchone()

    return max(0, result[0] or 0)


# =========================================================
# 4. CUSTOM HABIT ILLUSTRATIONS
# =========================================================

def svg_to_base64(svg):

    encoded = base64.b64encode(
        svg.encode("utf-8")
    ).decode("utf-8")

    return f"data:image/svg+xml;base64,{encoded}"


def get_icon(name):

    name = name.lower()

    illustrations = {

        "exercise": """
        <circle cx="60" cy="60" r="55" fill="#EEEAFE"/>
        <g fill="none" stroke="#7966C7"
        stroke-width="5" stroke-linecap="round"
        stroke-linejoin="round">
            <path d="M40 60H80"/>
            <rect x="19" y="38" width="10" height="44" rx="4"/>
            <rect x="31" y="29" width="10" height="62" rx="4"/>
            <rect x="79" y="29" width="10" height="62" rx="4"/>
            <rect x="91" y="38" width="10" height="44" rx="4"/>
        </g>
        <circle cx="60" cy="60" r="5" fill="#A99BE8"/>
        """,

        "medicine": """
        <circle cx="60" cy="60" r="55" fill="#FCEEF0"/>
        <g transform="rotate(-42 60 60)">
            <rect x="28" y="43" width="64" height="34"
            rx="17" fill="#FFFFFF"
            stroke="#D77D91" stroke-width="4"/>
            <path d="M60 44V76"
            stroke="#D77D91" stroke-width="4"/>
            <path d="M29 60H59" fill="#E9A9B7"/>
        </g>
        <path d="M82 20L87 14M87 20L82 14"
        stroke="#D77D91" stroke-width="2"
        stroke-linecap="round"/>
        """,

        "reading": """
        <circle cx="60" cy="60" r="55" fill="#EDF5EE"/>
        <g fill="none" stroke="#638B70"
        stroke-width="4" stroke-linejoin="round">
            <path d="M60 45C45 30 25 35 18 40V82
            C33 75 49 77 60 88Z"/>
            <path d="M60 45C75 30 95 35 102 40V82
            C87 75 71 77 60 88Z"/>
            <path d="M60 45V88"/>
        </g>
        """,

        "study": """
        <circle cx="60" cy="60" r="55" fill="#F0EDFC"/>
        <rect x="32" y="22" width="56" height="76"
        rx="7" fill="#FFFFFF"
        stroke="#8978D9" stroke-width="4"/>
        <path d="M44 43H76M44 57H76M44 71H69"
        stroke="#8978D9" stroke-width="4"
        stroke-linecap="round"/>
        """,

        "water": """
        <circle cx="60" cy="60" r="55" fill="#EAF4FC"/>
        <path d="M60 20C60 20 30 57 30 75
        C30 94 43 103 60 103
        C77 103 90 94 90 75
        C90 57 60 20 60 20Z"
        fill="#B6D9F5" stroke="#629BCB" stroke-width="4"/>
        <path d="M45 75C45 85 51 91 60 91"
        stroke="#FFFFFF" stroke-width="4"
        stroke-linecap="round"/>
        """,

        "sleep": """
        <circle cx="60" cy="60" r="55" fill="#F0EFFB"/>
        <path d="M82 78C58 92 32 70 39 45
        C42 33 52 25 64 23
        C39 19 19 40 24 65
        C29 91 59 104 82 88
        C89 83 94 75 96 67
        C92 73 87 77 82 78Z"
        fill="#A99BE8"/>
        <circle cx="82" cy="29" r="4" fill="#8978D9"/>
        """,

        "meditation": """
        <circle cx="60" cy="60" r="55" fill="#F5EFE7"/>
        <circle cx="60" cy="39" r="13"
        fill="none" stroke="#B18B68" stroke-width="4"/>
        <path d="M35 86C38 65 82 65 85 86"
        fill="none" stroke="#B18B68" stroke-width="4"
        stroke-linecap="round"/>
        <path d="M25 91H95"
        stroke="#B18B68" stroke-width="4"
        stroke-linecap="round"/>
        """,

        "default": """
        <circle cx="60" cy="60" r="55" fill="#F0EDFC"/>
        <circle cx="60" cy="60" r="30"
        fill="none" stroke="#8978D9" stroke-width="4"/>
        <path d="M60 40V60L77 70"
        fill="none" stroke="#8978D9" stroke-width="4"
        stroke-linecap="round"/>
        """
    }

    selected = illustrations["default"]

    for keyword in illustrations:

        if keyword != "default" and keyword in name:

            selected = illustrations[keyword]
            break

    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg"
    width="120" height="120"
    viewBox="0 0 120 120">
        {selected}
    </svg>
    """

    return svg_to_base64(svg)


# =========================================================
# 5. PREMIUM BOTANICAL BACKGROUND
# =========================================================

background_svg = """
<svg xmlns="http://www.w3.org/2000/svg"
width="700" height="850" viewBox="0 0 700 850">

<g fill="none" stroke="#A99BE8"
stroke-width="2" opacity="0.22">

    <path d="M650 850 C570 650 680 400 490 100"/>

    <path d="M620 680 C500 640 460 550 490 460
    C590 490 630 570 620 680Z"/>

    <path d="M560 510 C680 470 700 370 660 300
    C570 350 540 420 560 510Z"/>

    <path d="M520 350 C400 300 380 220 410 150
    C500 190 540 260 520 350Z"/>

    <path d="M490 210 C580 180 610 100 570 40
    C490 90 470 150 490 210Z"/>

</g>

<g fill="none" stroke="#B7A9EC"
stroke-width="1.5" opacity="0.15">

    <circle cx="560" cy="180" r="65"/>
    <circle cx="560" cy="180" r="85"/>
    <circle cx="560" cy="180" r="105"/>

    <path d="M30 700 C150 620 140 510 80 430"/>
    <path d="M80 620 C180 570 200 500 170 440"/>

</g>

</svg>
"""

background_uri = (
    "data:image/svg+xml,"
    + quote(background_svg)
)


# =========================================================
# 6. PREMIUM DASHBOARD CSS
# =========================================================

st.markdown(f"""

<style>

@import url(
'https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Outfit:wght@400;500;600;700&display=swap'
);

:root {{

    --accent: #8978D9;
    --accent-dark: #7160C2;
    --background: #F8F7FC;
    --card: rgba(255,255,255,0.82);
    --text: #302D40;
    --muted: #918DA1;
    --border: rgba(180,165,220,0.25);

}}

html, body, [class*="css"] {{
    font-family: 'DM Sans', sans-serif;
}}

.stApp {{

    background-color: #F8F7FC;

    background-image:
        radial-gradient(
            ellipse at 10% 5%,
            rgba(190,176,245,0.22),
            transparent 38%
        ),
        radial-gradient(
            ellipse at 95% 35%,
            rgba(215,204,248,0.24),
            transparent 35%
        ),
        radial-gradient(
            ellipse at 50% 100%,
            rgba(220,215,240,0.18),
            transparent 40%
        ),
        url("{background_uri}");

    background-repeat: no-repeat;
    background-position:
        center,
        right top,
        center bottom,
        right top;

    background-size:
        cover,
        cover,
        cover,
        520px auto;

    background-attachment: fixed;

    color: var(--text);

}}

.block-container {{
    padding-top: 2.5rem;
    padding-bottom: 3rem;
    max-width: 1250px;
}}

h1, h2, h3 {{
    font-family: 'Outfit', sans-serif !important;
}}

.main-title {{
    font-family: 'Outfit', sans-serif;
    font-size: 46px;
    font-weight: 700;
    letter-spacing: -2px;
    color: var(--text);
}}

.subtitle {{
    font-size: 11px;
    letter-spacing: 4px;
    color: var(--muted);
}}

.section-title {{
    font-family: 'Outfit', sans-serif;
    font-size: 25px;
    font-weight: 600;
    margin-top: 32px;
    margin-bottom: 15px;
    color: var(--text);
}}


/* PROGRESS CARDS */

.metric-box {{

    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 17px;
    padding: 20px;

    box-shadow:
        0 8px 30px rgba(70,55,120,0.045);

    backdrop-filter: blur(14px);

    transition: transform 0.25s ease;

}}

.metric-box:hover {{
    transform: translateY(-3px);
}}

.metric-label {{
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1.5px;
    color: var(--muted);
}}

.metric-number {{
    font-family: 'Outfit', sans-serif;
    font-size: 29px;
    font-weight: 600;
    color: var(--accent);
    margin-top: 7px;
}}


/* QUOTE CARD */

.quote-card {{

    background: rgba(255,255,255,0.78);

    border: 1px solid var(--border);
    border-left: 4px solid var(--accent);

    border-radius: 18px;

    padding: 22px 26px;

    min-height: 215px;

    backdrop-filter: blur(14px);

    box-shadow:
        0 8px 30px rgba(70,55,120,0.045);

    box-sizing: border-box;

}}

.quote-label {{
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 2.5px;
    color: var(--accent);
    margin-bottom: 15px;
}}

.quote-text {{
    font-family: 'Outfit', sans-serif;
    font-size: 18px;
    line-height: 1.7;
    color: #777188;
}}

.quote-divider {{
    width: 45px;
    height: 2px;
    background: #B8A9E8;
    margin: 16px 0;
}}

.quote-footer {{
    font-size: 9px;
    letter-spacing: 2px;
    color: var(--muted);
    margin-top: 18px;
}}


/* HABIT CARDS */

.habit-card {{

    background: rgba(255,255,255,0.80);

    border: 1px solid rgba(180,165,220,0.30);

    border-radius: 20px;

    padding: 20px;

    min-height: 125px;

    box-shadow:
        0 8px 30px rgba(70,55,120,0.045);

    backdrop-filter: blur(14px);

    transition: all 0.3s ease;

    box-sizing: border-box;

}}

.habit-card:hover {{

    transform: translateY(-4px);

    box-shadow:
        0 14px 35px rgba(85,65,140,0.10);

}}

.habit-name {{
    font-family: 'Outfit', sans-serif;
    font-size: 19px;
    font-weight: 600;
    color: var(--text);
}}

.habit-detail {{
    color: var(--muted);
    font-size: 12px;
    margin-top: 5px;
}}

.premium-icon {{

    width: 75px;
    height: 75px;

    display: flex;
    align-items: center;
    justify-content: center;

    border-radius: 20px;

    background: rgba(245,242,255,0.75);

    flex-shrink: 0;

}}

.premium-icon img {{
    width: 68px;
    height: 68px;
    object-fit: contain;
    display: block;
}}


/* BUTTONS */

.stButton button {{

    border-radius: 12px !important;

    min-height: 38px;

    font-weight: 600 !important;

    transition: all 0.25s ease !important;

}}

.stButton button:hover {{

    transform: translateY(-2px);

    border-color: var(--accent) !important;

    color: var(--accent) !important;

}}

.stDownloadButton button {{

    background: var(--accent);

    color: white;

    border: none;

    border-radius: 10px;

}}

.stProgress > div > div > div > div {{
    background-color: var(--accent) !important;
    transition: width 0.7s ease-in-out;
}}


/* FOOTER */

.footer {{
    text-align: center;
    color: var(--muted);
    padding: 35px 10px;
    font-size: 11px;
    letter-spacing: 2px;
}}


/* ANIMATION */

@keyframes cardAppear {{

    from {{
        opacity: 0;
        transform: translateY(12px);
    }}

    to {{
        opacity: 1;
        transform: translateY(0);
    }}

}}


/* MOBILE RESPONSIVENESS */

@media (max-width: 768px) {{

    .main-title {{
        font-size: 34px;
    }}

    .stApp {{
        background-size:
            cover,
            cover,
            cover,
            250px auto;
    }}

    .block-container {{
        padding-top: 1rem;
    }}

    .premium-icon {{
        width: 60px;
        height: 60px;
    }}

    .premium-icon img {{
        width: 55px;
        height: 55px;
    }}

    .quote-text {{
        font-size: 16px;
    }}

    .habit-card {{
        min-height: auto;
    }}

}}


/* DARK MODE */

@media (prefers-color-scheme: dark) {{

    :root {{

        --background: #171722;

        --card: rgba(35,34,49,0.90);

        --text: #F1EFF9;

        --muted: #A8A4B8;

        --border: rgba(150,140,190,0.20);

        --accent: #B6A8FF;

    }}

    .stApp {{
        background-color: #171722;
    }}

    .quote-card {{
        background: rgba(35,34,49,0.90);
    }}

    .quote-text {{
        color: #C1BBD1;
    }}

    .habit-card {{
        background: rgba(35,34,49,0.88);
    }}

    .metric-box {{
        background: rgba(35,34,49,0.90);
    }}

}}

</style>

""", unsafe_allow_html=True)


# =========================================================
# 7. SIDEBAR
# =========================================================

st.sidebar.title("◈ Your Space")

selected_date = st.sidebar.date_input(
    "Choose date",
    value=date.today()
)

st.sidebar.divider()

st.sidebar.subheader("Create a Habit")

with st.sidebar.form(
    "add_habit",
    clear_on_submit=True
):

    name = st.text_input(
        "Habit name",
        placeholder="e.g. Exercise"
    )

    frequency = st.selectbox(
        "Frequency",
        ["Daily", "Weekly", "Monthly"]
    )

    target = st.number_input(
        "Target",
        min_value=1,
        max_value=100,
        value=1
    )

    submit = st.form_submit_button(
        "＋ Add Habit",
        use_container_width=True
    )

    if submit:

        if name.strip():

            conn.execute("""
                INSERT INTO habits
                (name, frequency, target)
                VALUES (?, ?, ?)
            """, (
                name.strip(),
                frequency,
                int(target)
            ))

            conn.commit()

            st.rerun()

        else:

            st.error("Enter a habit name.")


# =========================================================
# 8. MANAGE HABITS
# =========================================================

habits = get_habits()

st.sidebar.divider()

st.sidebar.subheader("Manage Habits")

if habits:

    options = {
        f"{h['name']} — ID {h['id']}": h["id"]
        for h in habits
    }

    selected = st.sidebar.selectbox(
        "Select habit",
        list(options.keys())
    )

    if st.sidebar.button(
        "Delete Habit",
        use_container_width=True
    ):

        delete_habit(options[selected])

        st.rerun()

else:

    st.sidebar.info("No habits created yet.")


# =========================================================
# 9. CALCULATE PROGRESS
# =========================================================

habits = get_habits()

total_done = 0
total_target = 0
completed_habits = 0

for habit in habits:

    start, end = get_period_dates(
        selected_date,
        habit["frequency"]
    )

    completed = get_count(
        habit["id"],
        start,
        end
    )

    target = habit["target"]

    total_done += min(completed, target)

    total_target += target

    if completed >= target:

        completed_habits += 1


overall = (

    min(total_done / total_target, 1)

    if total_target > 0

    else 0

)


# =========================================================
# 10. HEADER
# =========================================================

left, right = st.columns([4, 1])

with left:

    st.markdown("""
    <div class="main-title">
        365 TRACKER
    </div>

    <div class="subtitle">
        CONSISTENCY OVER PERFECTION.
    </div>
    """, unsafe_allow_html=True)


with right:

    st.html("""
    <svg width="110" height="110"
    viewBox="0 0 120 120"
    xmlns="http://www.w3.org/2000/svg">

        <circle cx="60" cy="60" r="52"
        fill="none"
        stroke="#A99BE8"
        stroke-width="1.2"
        opacity=".4"/>

        <g fill="none"
        stroke="#8978D9"
        stroke-width="2"
        stroke-linecap="round">

            <path d="M60 95V28"/>

            <path d="M60 68C40 68 30 54 31 38
            C48 38 59 50 60 68Z"/>

            <path d="M60 52C78 52 91 38 91 23
            C73 23 61 37 60 52Z"/>

            <path d="M60 82C77 82 85 70 85 58
            C70 58 61 68 60 82Z"/>

        </g>

    </svg>
    """)


# =========================================================
# 11. TOP DASHBOARD: PROGRESS + QUOTES
# =========================================================


progress_col, quote_col = st.columns(
    [1, 1],
    gap="large"
)


# LEFT: YOUR PROGRESS

with progress_col:

    st.html("""
        <div class="section-title">
            Your Progress
        </div>
    """)

    metric_col1, metric_col2 = st.columns(2)

    with metric_col1:

        st.html(f"""
            <div class="metric-box">

                <div class="metric-label">
                    TOTAL HABITS
                </div>

                <div class="metric-number">
                    {len(habits)}
                </div>

            </div>
        """)

    with metric_col2:

        st.html(f"""
            <div class="metric-box">

                <div class="metric-label">
                    TARGETS COMPLETED
                </div>

                <div class="metric-number">
                    {completed_habits}/{len(habits)}
                </div>

            </div>
        """)

    st.write("")

    st.html(f"""
        <div class="metric-box">

            <div class="metric-label">
                OVERALL PROGRESS
            </div>

            <div class="metric-number">
                {overall * 100:.1f}%
            </div>

        </div>
    """)

    st.progress(overall)

    st.caption(
        "Your combined current-period target completion."
    )


# RIGHT: PERSONAL QUOTES

with quote_col:

    st.html("""
        <div class="section-title">
            A Reminder
        </div>

        <div class="quote-card">

            <div class="quote-label">
                A REMINDER TO MYSELF
            </div>

            <div class="quote-text">
                “Man may see your failures and laugh at you,
                but God sees your sincerity.”
            </div>

            <div class="quote-divider"></div>

            <div class="quote-text">
                “Don't feel guilty for doing your own thing.”
            </div>

            <div class="quote-footer">
                STAY SINCERE. STAY TRUE TO YOURSELF.
            </div>

        </div>
    """)
# =========================================================
# 12. YOUR HABITS - TWO COLUMN LAYOUT
# =========================================================

st.markdown(
    '<div class="section-title">Your Habits</div>',
    unsafe_allow_html=True
)

if not habits:

    st.info(
        "Your journey starts with one small habit."
    )

else:

    habit_rows = [
        habits[i:i + 2]
        for i in range(0, len(habits), 2)
    ]

    for row in habit_rows:

        columns = st.columns(2, gap="large")

        for col, habit in zip(columns, row):

            with col:

                hid = habit["id"]

                name = habit["name"]

                frequency = habit["frequency"]

                target = habit["target"]

                start, end = get_period_dates(
                    selected_date,
                    frequency
                )

                completed = get_count(
                    hid,
                    start,
                    end
                )

                progress = min(
                    completed / target,
                    1
                )

                safe_name = html.escape(name)

                icon_url = get_icon(name)

                # Native Streamlit container keeps
                # the habit components grouped.

                with st.container(border=True):

                    st.html(f"""
                        <div style="
                            display:flex;
                            align-items:center;
                            gap:15px;
                            padding:5px 0 12px 0;
                        ">

                            <div class="premium-icon">

                                <img
                                    src="{icon_url}"
                                    alt="{safe_name} illustration"
                                >

                            </div>

                            <div>

                                <div class="habit-name">
                                    {safe_name}
                                </div>

                                <div class="habit-detail">
                                    {frequency} · Target {target}
                                </div>

                            </div>

                        </div>
                    """)

                    st.progress(progress)

                    st.caption(
                        f"{completed} / {target} completed"
                        f" · {progress * 100:.0f}%"
                    )

                    add_col, undo_col = st.columns(2)

                    with add_col:

                        if st.button(
                            "＋ Add",
                            key=f"add_{hid}",
                            use_container_width=True
                        ):

                            update_count(
                                hid,
                                selected_date,
                                1
                            )

                            st.rerun()

                    with undo_col:

                        if st.button(
                            "↶ Undo",
                            key=f"undo_{hid}",
                            use_container_width=True
                        ):

                            update_count(
                                hid,
                                selected_date,
                                -1
                            )

                            st.rerun()


# =========================================================
# 13. YOUR 365-DAY JOURNEY
# =========================================================

st.markdown(
    '<div class="section-title">Your 365-Day Journey</div>',
    unsafe_allow_html=True
)

year = selected_date.year

annual_data = []

for habit in habits:

    completed = get_yearly_completed(
        habit["id"],
        year
    )

    if habit["frequency"] == "Daily":

        annual_target = habit["target"] * (
            366 if calendar.isleap(year) else 365
        )

    elif habit["frequency"] == "Weekly":

        annual_target = habit["target"] * 52

    else:

        annual_target = habit["target"] * 12

    annual_progress = min(
        completed / annual_target,
        1
    )

    annual_data.append({

        "Habit": habit["name"],

        "Frequency": habit["frequency"],

        "Yearly Target": annual_target,

        "Completed": completed,

        "Progress": f"{annual_progress * 100:.1f}%"

    })


if annual_data:

    df = pd.DataFrame(annual_data)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "↓ Download Annual Report",

        data=df.to_csv(
            index=False
        ).encode("utf-8"),

        file_name="365_annual_report.csv",

        mime="text/csv"
    )

else:

    st.info(
        "Your annual report will appear here."
    )


# =========================================================
# 14. HABIT ANALYTICS
# =========================================================

st.markdown(
    '<div class="section-title">Habit Analytics</div>',
    unsafe_allow_html=True
)

if habits:

    analytics = []

    for habit in habits:

        completed = get_yearly_completed(
            habit["id"],
            year
        )

        analytics.append({

            "Habit": habit["name"],

            "Frequency": habit["frequency"],

            "Target": habit["target"],

            "Total Completed": completed

        })

    analytics_df = pd.DataFrame(analytics)

    st.dataframe(
        analytics_df,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "↓ Export Analytics",

        data=analytics_df.to_csv(
            index=False
        ).encode("utf-8"),

        file_name="365_tracker_analytics.csv",

        mime="text/csv"
    )


# =========================================================
# 15. FOOTER
# =========================================================

st.markdown("""
<div class="footer">

    365 TRACKER LITE

    <br><br>

    SHOW UP · TRACK YOUR EFFORT · KEEP MOVING

</div>
""", unsafe_allow_html=True)