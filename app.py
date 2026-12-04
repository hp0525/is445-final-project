import streamlit as st
import pandas as pd
import altair as alt

# Page Configuration
st.set_page_config(
    page_title="Chicago's Late-Night Roadway Paradox",
    page_icon="🚦",
    layout="wide"
)

# --- Title & Author (Rubric: Title + Group Member Name) ---
st.title("🚦 Rush Hour Fender-Benders vs. Midnight Danger: Inside Chicago's Traffic Crash Paradox")
st.markdown("**By Harshal Panda** | *IS 445: Data Visualization — Final Project, Part 3.1*")
st.markdown("---")

# --- Load & Cache Data ---
@st.cache_data
def load_data():
    url = "https://data.cityofchicago.org/resource/85ca-t3if.csv?$limit=50000"
    df = pd.read_csv(url)
    df['crash_date'] = pd.to_datetime(df['crash_date'], errors='coerce')
    df['injuries_total'] = pd.to_numeric(df['injuries_total'], errors='coerce').fillna(0)
    df['posted_speed_limit'] = pd.to_numeric(df['posted_speed_limit'], errors='coerce')
    
    # Map numeric day of week (1=Sunday ... 7=Saturday in Chicago Data Portal)
    day_map = {1: 'Sun', 2: 'Mon', 3: 'Tue', 4: 'Wed', 5: 'Thu', 6: 'Fri', 7: 'Sat'}
    df['day_name'] = df['crash_day_of_week'].map(day_map)
    
    # Clean lighting labels for readability
    df['lighting_clean'] = df['lighting_condition'].replace({
        'DARKNESS, LIGHTED ROAD': 'Dark (Lighted Road)',
        'DAYLIGHT': 'Daylight',
        'DARKNESS': 'Dark (Unlighted)',
        'DUSK': 'Dusk',
        'DAWN': 'Dawn',
        'UNKNOWN': 'Unknown'
    })
    return df

with st.spinner("Loading 50,000 Chicago traffic crash records..."):
    df = load_data()

# --- Narrative Paragraph 1: Introduction ---
st.header("When Are Chicago Streets Actually Most Dangerous?")
st.markdown(
    """
    If you ask an average Chicago commuter when the city's roads are most hazardous, they will almost 
    certainly point to the gridlock of afternoon rush hour. Between 3:00 PM and 6:00 PM, major arteries 
    like the Kennedy Expressway, Lake Shore Drive, and busy neighborhood intersections are packed bumper-to-bumper. 
    As expected, police reports confirm that total collision counts surge during these afternoon commuting windows. 
    However, looking solely at the *number* of crashes tells only half the story—and hides a much deadlier pattern 
    that emerges long after rush hour clears.
    """
)

# --- Central Interactive Visualization ---
st.subheader("Interactive Explorer: Crash Volume vs. Injury Severity Around the Clock")
st.markdown(
    """
    Use the controls below to filter by **Lighting Condition** and **Primary Crash Type**. Hover over any hour 
    to compare the total number of reported collisions against the average number of people injured per crash.
    """
)

col1, col2 = st.columns(2)
with col1:
    lighting_options = ["All Lighting Conditions"] + sorted(df['lighting_clean'].dropna().unique().tolist())
    selected_lighting = st.selectbox("Filter by Lighting Condition:", lighting_options)

with col2:
    top_crash_types = df['first_crash_type'].value_counts().head(8).index.tolist()
    crash_options = ["All Crash Types"] + top_crash_types
    selected_crash = st.selectbox("Filter by Crash Type (Top 8):", crash_options)

# Apply interactive filters
filtered_df = df.copy()
if selected_lighting != "All Lighting Conditions":
    filtered_df = filtered_df[filtered_df['lighting_clean'] == selected_lighting]
if selected_crash != "All Crash Types":
    filtered_df = filtered_df[filtered_df['first_crash_type'] == selected_crash]

hourly_summary = filtered_df.groupby('crash_hour', as_index=False).agg(
    total_crashes=('crash_record_id', 'count'),
    avg_injuries=('injuries_total', 'mean'),
    total_injuries=('injuries_total', 'sum')
)

# Ensure all 24 hours exist for clean axis continuity
all_hours = pd.DataFrame({'crash_hour': range(24)})
hourly_summary = all_hours.merge(hourly_summary, on='crash_hour', how='left').fillna(0)

base = alt.Chart(hourly_summary).encode(
    x=alt.X('crash_hour:O', title='Hour of Day (0 = Midnight, 12 = Noon, 23 = 11 PM)', axis=alt.Axis(labelAngle=0))
)

bars = base.mark_bar(color='#94a3b8', opacity=0.75).encode(
    y=alt.Y('total_crashes:Q', title='Total Reported Crashes', axis=alt.Axis(titleColor='#475569')),
    tooltip=[
        alt.Tooltip('crash_hour:O', title='Hour of Day'),
        alt.Tooltip('total_crashes:Q', title='Total Crashes', format=','),
        alt.Tooltip('avg_injuries:Q', title='Avg Injuries / Crash', format='.3f'),
        alt.Tooltip('total_injuries:Q', title='Total People Injured', format=',')
    ]
)

line = base.mark_line(color='#dc2626', strokeWidth=3, point=alt.OverlayMarkDef(color='#dc2626', size=60)).encode(
    y=alt.Y('avg_injuries:Q', title='Average Injuries per Crash', axis=alt.Axis(titleColor='#dc2626')),
    tooltip=[
        alt.Tooltip('crash_hour:O', title='Hour of Day'),
        alt.Tooltip('avg_injuries:Q', title='Avg Injuries / Crash', format='.3f'),
        alt.Tooltip('total_crashes:Q', title='Total Crashes', format=',')
    ]
)

central_chart = alt.layer(bars, line).resolve_scale(
    y='independent'
).properties(
    height=420,
    title=f"Hourly Crash Frequency vs. Injury Rate ({selected_lighting} | {selected_crash})"
).configure_axis(
    labelFontSize=12,
    titleFontSize=14
).configure_title(
    fontSize=16,
    anchor='start'
)

st.altair_chart(central_chart, use_container_width=True)
st.caption(
    "**Source:** Original interactive visualization created by Harshal Panda using data from the "
    "[City of Chicago Data Portal — Traffic Crashes](https://data.cityofchicago.org/Transportation/Traffic-Crashes-Crashes/85ca-t3if)."
)

# --- Narrative Paragraph 2: Explaining the Inverse Pattern ---
st.markdown(
    """
    **The Midnight Spike:** Look closely at the red line tracking average injuries per crash between 1:00 AM and 4:00 AM. 
    While overall crash volume drops to its lowest point of the entire day (represented by the short gray bars), the 
    injury rate per collision nearly doubles compared to midday traffic. During afternoon gridlock, heavy congestion forces 
    drivers to move slowly, resulting in high numbers of low-speed rear-end collisions and sideswipes that dent bumpers 
    without sending people to the hospital. Late at night, wide-open lanes enable higher travel speeds, reduced visibility, 
    and higher rates of impaired driving—turning every crash that does occur into a far more violent impact.
    """
)

st.markdown("---")

# --- Contextual Visualizations Section (2 Contextual Charts) ---
st.header("What Drives These Collisions? Crash Types & Weekly Rhythms")
st.markdown(
    """
    To understand *why* daytime and nighttime crashes behave so differently, we can look at the specific types of 
    collisions occurring on city streets and how crash activity shifts across the days of the week.
    """
)

ctx_col1, ctx_col2 = st.columns(2)

with ctx_col1:
    # Contextual Viz 1: Horizontal Bar Chart of Top Crash Types & Injury Rates
    crash_type_stats = df.groupby('first_crash_type', as_index=False).agg(
        count=('crash_record_id', 'count'),
        avg_injuries=('injuries_total', 'mean')
    ).sort_values('count', ascending=False).head(8)

    ctx_chart_1 = alt.Chart(crash_type_stats).mark_bar().encode(
        x=alt.X('count:Q', title='Number of Reported Crashes'),
        y=alt.Y('first_crash_type:N', sort='-x', title='First Crash Type'),
        color=alt.Color(
            'avg_injuries:Q',
            title='Avg Injuries / Crash',
            scale=alt.Scale(scheme='orangered')
        ),
        tooltip=[
            alt.Tooltip('first_crash_type:N', title='Crash Type'),
            alt.Tooltip('count:Q', title='Total Crashes', format=','),
            alt.Tooltip('avg_injuries:Q', title='Avg Injuries / Crash', format='.3f')
        ]
    ).properties(
        height=360,
        title="Contextual View 1: Most Common Crash Types & Severity"
    ).configure_axis(
        labelFontSize=11,
        titleFontSize=13
    ).configure_title(
        fontSize=15,
        anchor='start'
    )

    st.altair_chart(ctx_chart_1, use_container_width=True)
    st.caption(
        "**Source:** Original visualization created by Harshal Panda using the "
        "[City of Chicago Traffic Crashes Dataset](https://data.cityofchicago.org/Transportation/Traffic-Crashes-Crashes/85ca-t3if). "
        "Code hosted in this app's public GitHub repository."
    )

with ctx_col2:
    # Contextual Viz 2: Day of Week vs. Hour Heatmap
    day_order = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
    heatmap_df = df.dropna(subset=['day_name']).groupby(['day_name', 'crash_hour'], as_index=False).agg(
        crashes=('crash_record_id', 'count')
    )

    ctx_chart_2 = alt.Chart(heatmap_df).mark_rect().encode(
        x=alt.X('crash_hour:O', title='Hour of Day (0–23)', axis=alt.Axis(labelAngle=0)),
        y=alt.Y('day_name:N', sort=day_order, title='Day of Week'),
        color=alt.Color(
            'crashes:Q',
            title='Crash Count',
            scale=alt.Scale(scheme='blues')
        ),
        tooltip=[
            alt.Tooltip('day_name:N', title='Day'),
            alt.Tooltip('crash_hour:O', title='Hour'),
            alt.Tooltip('crashes:Q', title='Crashes', format=',')
        ]
    ).properties(
        height=360,
        title="Contextual View 2: Weekly Crash Intensity Heatmap"
    ).configure_axis(
        labelFontSize=11,
        titleFontSize=13
    ).configure_title(
        fontSize=15,
        anchor='start'
    )

    st.altair_chart(ctx_chart_2, use_container_width=True)
    st.caption(
        "**Source:** Original visualization created by Harshal Panda using the "
        "[City of Chicago Traffic Crashes Dataset](https://data.cityofchicago.org/Transportation/Traffic-Crashes-Crashes/85ca-t3if). "
        "Code hosted in this app's public GitHub repository."
    )

# --- Narrative Paragraphs 3 & 4: Contextual Takeaways & Conclusion ---
st.markdown(
    """
    **High Volume vs. High Vulnerability:** Contextual View 1 highlights a critical distinction between frequent collisions 
    and dangerous ones. Hitting a **parked motor vehicle** or experiencing a **rear-end collision** accounts for the largest 
    share of police reports in Chicago, yet their shading remains relatively light because occupants rarely sustain severe 
    injuries. By contrast, collisions involving **pedestrians** or **pedalcyclists** occur less frequently overall, but appear 
    in dark red because unprotected road users absorb the full force of a vehicle impact—driving up average injury rates dramatically.
    """
)

st.markdown(
    """
    **Weekday Commutes vs. Weekend Nights:** Contextual View 2 reinforces how human schedules shape urban road risk. 
    Monday through Friday show dense dark-blue bands concentrated squarely between 7:00 AM–9:00 AM and 3:00 PM–6:00 PM, 
    reflecting daily work and school commutes. On Saturdays and Sundays, those morning commuter peaks vanish completely, 
    replaced by steadier midday travel and noticeably higher late-night activity between midnight and 3:00 AM. Together, 
    these patterns show that improving street safety in Chicago requires two different strategies: congestion management and 
    protected bike/pedestrian lanes during the day, paired with speed-calming and lighting interventions late at night.
    """
)

st.markdown("---")

# --- Data Citations & Access Section ---
st.subheader("Data Sources & Citations")
st.markdown(
    """
    * **Primary Dataset:** City of Chicago Police Department & Department of Innovation and Technology. *Traffic Crashes - Crashes*. 
      Retrieved from the **City of Chicago Data Portal**: 
      [https://data.cityofchicago.org/Transportation/Traffic-Crashes-Crashes/85ca-t3if](https://data.cityofchicago.org/Transportation/Traffic-Crashes-Crashes/85ca-t3if)
    * **Direct API Subset Used in App:** `https://data.cityofchicago.org/resource/85ca-t3if.csv?$limit=50000` (50,000 recent crash records).
    * **License:** City of Chicago Data Portal Terms of Use (Public Domain / open municipal data).
    * **Author & Source Code:** All three visualizations were originally designed and coded in Python (`Altair` & `Streamlit`) by **Harshal Panda** for IS 445 (Final Project, Part 3.1).
    """
)
