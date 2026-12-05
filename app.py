import streamlit as st
import pandas as pd
import altair as alt

st.set_page_config(
    page_title="Chicago's Late-Night Roadway Paradox",
    page_icon="🚦",
    layout="wide"
)

st.title("🚦 Rush Hour Fender-Benders vs. Midnight Danger: Chicago's Traffic Crash Paradox")
st.markdown("**By Harshal Panda** | *IS 445: Data Visualization (Final Project, Part 3.1)*")
st.markdown("---")

@st.cache_data
def load_data():
    url = "https://data.cityofchicago.org/resource/85ca-t3if.csv?$limit=50000"
    df = pd.read_csv(url)
    df['crash_date'] = pd.to_datetime(df['crash_date'], errors='coerce')
    df['injuries_total'] = pd.to_numeric(df['injuries_total'], errors='coerce').fillna(0)
    df['posted_speed_limit'] = pd.to_numeric(df['posted_speed_limit'], errors='coerce')
    
    day_map = {1: 'Sun', 2: 'Mon', 3: 'Tue', 4: 'Wed', 5: 'Thu', 6: 'Fri', 7: 'Sat'}
    df['day_name'] = df['crash_day_of_week'].map(day_map)
    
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

st.header("When Are Chicago Streets Actually Most Dangerous?")
st.markdown(
    """
    If you ask most Chicago drivers when the roads are at their worst, they will probably say afternoon rush hour. 
    Between 3:00 PM and 6:00 PM, major roads like the Kennedy Expressway, Lake Shore Drive, and busy city intersections 
    are packed bumper-to-bumper. Police crash records back this up, showing that the total number of collisions spikes during 
    these afternoon commuting hours. Simply counting how many crashes happen only tells part of the story, though, and 
    it hides a much more dangerous trend that shows up late at night.
    """
)

st.subheader("Interactive Explorer: Crash Volume vs. Injury Severity Around the Clock")
st.markdown(
    """
    Use the dropdown menus below to filter the data by **Lighting Condition** and **Primary Crash Type**. 
    Hover over any hour of the day to compare how many crashes happened against the average number of injuries per crash.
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
    "**Source:** Original interactive chart created by Harshal Panda using data from the "
    "[City of Chicago Data Portal (Traffic Crashes)](https://data.cityofchicago.org/Transportation/Traffic-Crashes-Crashes/85ca-t3if)."
)

st.markdown(
    """
    **The Midnight Spike:** Look closely at the red line showing average injuries per crash between 1:00 AM and 4:00 AM. 
    Even though total crashes drop to their lowest point of the entire day (shown by the short gray bars), the chance 
    of someone getting hurt in a crash nearly doubles compared to the middle of the day. During afternoon rush hour, 
    heavy traffic forces cars to slow down, leading to lots of minor fender-benders and sideswipes that dent bumpers 
    without causing serious injuries. Late at night, empty roads make it easier to speed, visibility is worse, and 
    impaired driving is more common, turning fewer crashes into much harder impacts.
    """
)

st.markdown("---")

st.header("What Causes These Crashes? Crash Types and Weekly Patterns")
st.markdown(
    """
    To see why daytime and nighttime crashes turn out so differently, it helps to look at the most common types 
    of collisions in Chicago and how crash activity changes throughout the week.
    """
)

ctx_col1, ctx_col2 = st.columns(2)

with ctx_col1:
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
        title="Contextual View 1: Most Common Crash Types and Severity"
    ).configure_axis(
        labelFontSize=11,
        titleFontSize=13
    ).configure_title(
        fontSize=15,
        anchor='start'
    )

    st.altair_chart(ctx_chart_1, use_container_width=True)
    st.caption(
        "**Source:** Original chart created by Harshal Panda using the "
        "[City of Chicago Traffic Crashes Dataset](https://data.cityofchicago.org/Transportation/Traffic-Crashes-Crashes/85ca-t3if). "
        "Code available on [GitHub](https://github.com/hp0525/is445-final-project)."
    )

with ctx_col2:
    day_order = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
    heatmap_df = df.dropna(subset=['day_name']).groupby(['day_name', 'crash_hour'], as_index=False).agg(
        crashes=('crash_record_id', 'count')
    )

    ctx_chart_2 = alt.Chart(heatmap_df).mark_rect().encode(
        x=alt.X('crash_hour:O', title='Hour of Day (0-23)', axis=alt.Axis(labelAngle=0)),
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
        "**Source:** Original chart created by Harshal Panda using the "
        "[City of Chicago Traffic Crashes Dataset](https://data.cityofchicago.org/Transportation/Traffic-Crashes-Crashes/85ca-t3if). "
        "Code available on [GitHub](https://github.com/hp0525/is445-final-project)."
    )

st.markdown(
    """
    **Frequent Crashes vs. Serious Injuries:** Contextual View 1 shows a big difference between the crashes that happen 
    most often and the ones that actually hurt people. Hitting a **parked car** or getting into a **rear-end collision** 
    makes up the largest share of police reports in Chicago, though those bars are shaded light orange since people rarely 
    get badly hurt. Crashes involving **pedestrians** or **cyclists** happen much less often overall, yet they show up 
    in dark red since people outside of cars take the full impact, leading to much higher injury rates.
    """
)

st.markdown(
    """
    **Weekday Commutes vs. Weekend Nights:** Contextual View 2 shows how daily routines shape crash patterns across the week. 
    Monday through Friday have dark-blue clusters between 7:00 AM and 9:00 AM and again between 3:00 PM and 6:00 PM, 
    matching the morning and evening commute. On Saturdays and Sundays, that morning rush disappears completely, replaced by 
    steady afternoon traffic and noticeably higher crash numbers between midnight and 3:00 AM. Overall, improving road safety 
    in Chicago takes two different approaches: managing traffic congestion and protecting bike and pedestrian lanes during the 
    day, while focusing on speed control and better street lighting late at night.
    """
)

st.markdown("---")

st.subheader("Data Sources & Citations")
st.markdown(
    """
    * **Primary Dataset:** City of Chicago Police Department & Department of Innovation and Technology. *Traffic Crashes - Crashes*. 
      Retrieved from the **City of Chicago Data Portal**: 
      [https://data.cityofchicago.org/Transportation/Traffic-Crashes-Crashes/85ca-t3if](https://data.cityofchicago.org/Transportation/Traffic-Crashes-Crashes/85ca-t3if)
    * **Direct API Subset Used in App:** `https://data.cityofchicago.org/resource/85ca-t3if.csv?$limit=50000` (50,000 recent crash records).
    * **License:** City of Chicago Data Portal Terms of Use (Public Domain / open city data).
    * **Author & Source Code:** All three visualizations were originally built in Python (`Altair` & `Streamlit`) by **Harshal Panda** for IS 445 (Final Project, Part 3.1). View the full code on [GitHub](https://github.com/hp0525/is445-final-project).
    """
)
