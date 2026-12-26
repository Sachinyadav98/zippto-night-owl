import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

st.set_page_config(page_title="Zippto Night Owl Dashboard", layout="wide")
st.title("Zippto Night Owl — Operations & Experiment Dashboard")

@st.cache_data
def load_data():
    df = pd.read_csv("data/cleaned_since_launch.csv")
    df['created_at_ist'] = pd.to_datetime(df['created_at_ist'])
    df['week_num'] = ((df['created_at_ist'] - pd.Timestamp('2026-09-28')).dt.days // 7) + 1
    df['on_time'] = df['delivered_minutes'] <= df['promised_minutes']
    return df

df = load_data()

# Sidebar Filters
st.sidebar.header("Filters")
cities = st.sidebar.multiselect("City", sorted(df['city_clean'].dropna().unique()), default=sorted(df['city_clean'].dropna().unique()))
bands = st.sidebar.multiselect("Hour Band", sorted(df['hour_band'].dropna().unique()), default=sorted(df['hour_band'].dropna().unique()))
weeks = st.sidebar.multiselect("Week (Since Launch)", sorted(df['week_num'].dropna().unique()), default=sorted(df['week_num'].dropna().unique()))
groups = st.sidebar.multiselect("Experiment Group", sorted(df['experiment_group'].dropna().unique()), default=sorted(df['experiment_group'].dropna().unique()))

filtered = df[
    (df['city_clean'].isin(cities)) &
    (df['hour_band'].isin(bands)) &
    (df['week_num'].isin(weeks)) &
    (df['experiment_group'].isin(groups))
]

# Top KPI Cards
orders_cnt = len(filtered)
gmv_sum = filtered['gmv'].sum()
aov = filtered['gmv'].mean() if orders_cnt else 0
var_cm = filtered['variable_cm'].mean() if orders_cnt else 0
ontime_pct = filtered['on_time'].mean() * 100 if orders_cnt else 0
cust_counts = filtered.groupby('customer_id').size()
repeat_pct = (cust_counts >= 2).mean() * 100 if len(cust_counts) else 0

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Orders", f"{orders_cnt:,}")
c2.metric("GMV (₹)", f"{gmv_sum:,.0f}")
c3.metric("AOV (₹)", f"{aov:.2f}")
c4.metric("Var. Margin / Order (₹)", f"{var_cm:.2f}")
c5.metric("Repeat Rate", f"{repeat_pct:.1f}%")
c6.metric("On-Time %", f"{ontime_pct:.1f}%")

st.markdown("---")

# Row 1: City Margin & Hourly Trend
col1, col2 = st.columns(2)
with col1:
    city_summary = filtered.groupby(['city_clean', 'hour_band'], as_index=False)['variable_cm'].mean()
    fig1 = px.bar(city_summary, x='city_clean', y='variable_cm', color='hour_band', barmode='group',
                  title="Variable Margin per Order by City & Hour Band (₹)",
                  labels={'city_clean': 'City', 'variable_cm': 'Var. Margin (₹)', 'hour_band': 'Hour Band'})
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    hourly = filtered.groupby('hour', as_index=False)['order_id'].count()
    fig2 = px.line(hourly, x='hour', y='order_id', markers=True,
                   title="Orders by Hour of Day (IST)",
                   labels={'hour': 'Hour (IST)', 'order_id': 'Orders'})
    st.plotly_chart(fig2, use_container_width=True)

# Row 2: Experiment Novelty Effect (Night Orders)
st.subheader("Experiment Novelty Effect: Weekly Night Orders")
night_f = filtered[filtered['hour_band'] == 'Night']
if not night_f.empty:
    weekly = night_f.groupby(['week_num', 'experiment_group'], as_index=False)['order_id'].count()
    fig3 = px.line(weekly, x='week_num', y='order_id', color='experiment_group', markers=True,
                   title="Night Orders by Week & Experiment Group",
                   labels={'week_num': 'Week Since Launch', 'order_id': 'Night Orders', 'experiment_group': 'Group'})
    st.plotly_chart(fig3, use_container_width=True)
else:
    st.info("Select 'Night' in Hour Band to view the experiment novelty trend.")

st.caption("Note: Dashboard displays variable contribution margin per order; fixed night store cost (₹2,300/store-night) is accounted for in the full report.")
