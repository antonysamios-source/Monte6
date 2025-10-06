
import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

st.set_page_config(layout="wide")

@st.cache_data
def load_stats():
    url = "https://raw.githubusercontent.com/antonysamios-source/Monte6/main/player_surface_stats_master.csv"
    return pd.read_csv(url)

stats_df = load_stats()

# UI Layout
col1, col2 = st.columns(2)
with col1:
    st.markdown("### 🎾 Match Setup")
    player_list = sorted(stats_df["player"].unique())
    player_a = st.selectbox("Player A", options=player_list, index=0)
    player_b = st.selectbox("Player B", options=player_list, index=1)
    surface = st.selectbox("Surface", ["Hard", "Clay", "Grass"])
    best_of = st.radio("Match Format", [3, 5])

with col2:
    st.markdown("### 📊 Bankroll & Odds")
    bankroll = st.number_input("Bankroll (£)", min_value=10.0, value=1000.0, step=10.0)
    odds_a = st.number_input("Betfair Odds A", value=2.0, step=0.01, key="odds_a")
    odds_b = st.number_input("Betfair Odds B", value=2.0, step=0.01, key="odds_b")
    commission = st.slider("Betfair Commission (%)", 0.0, 10.0, 5.0, 0.5)
    kelly_fraction = st.select_slider("Kelly Fraction", options=[0.25, 0.5, 1.0], value=0.5)

# Scoreboard
st.markdown("### 🎯 Scoreboard")
col1, col2 = st.columns(2)
with col1:
    sets_a = st.number_input(f"{player_a} Sets", min_value=0, max_value=5, step=1)
    games_a = st.number_input(f"{player_a} Games in Set", min_value=0, max_value=7, step=1)
    points_a = st.number_input(f"{player_a} Points", min_value=0, max_value=4, step=1)
with col2:
    sets_b = st.number_input(f"{player_b} Sets", min_value=0, max_value=5, step=1)
    games_b = st.number_input(f"{player_b} Games in Set", min_value=0, max_value=7, step=1)
    points_b = st.number_input(f"{player_b} Points", min_value=0, max_value=4, step=1)

# Get surface stats
def get_stats(player, surface):
    row = stats_df[(stats_df["player"] == player) & (stats_df["surface"] == surface)]
    if not row.empty:
        return float(row["serve_win"]), float(row["return_win"]), float(row.get("pressure_perf", 0))
    return 0.62, 0.38, 0.0

# Monte Carlo simulation
def monte_carlo_sim(p1_spw, p2_spw, p1_pressure, p2_pressure, sets, trials=10000):
    p1_wins = 0
    for _ in range(trials):
        p1_set_wins = 0
        p2_set_wins = 0
        while p1_set_wins < (sets // 2 + 1) and p2_set_wins < (sets // 2 + 1):
            p1_game_wins = 0
            p2_game_wins = 0
            while p1_game_wins < 6 and p2_game_wins < 6:
                p1_serve = np.random.rand() < (p1_spw + p1_pressure * 0.05)
                p2_serve = np.random.rand() < (p2_spw + p2_pressure * 0.05)
                if p1_serve: p1_game_wins += 1
                else: p2_game_wins += 1
            if p1_game_wins > p2_game_wins: p1_set_wins += 1
            else: p2_set_wins += 1
        if p1_set_wins > p2_set_wins: p1_wins += 1
    return p1_wins / trials

# Run sim
if st.button("Run Monte Carlo Sim"):
    a_sw, a_rw, a_pp = get_stats(player_a, surface)
    b_sw, b_rw, b_pp = get_stats(player_b, surface)
    win_prob = monte_carlo_sim(a_sw, b_sw, a_pp, b_pp, best_of)
    implied_odds = round(1 / win_prob, 2)
    ev = round((odds_a * win_prob - 1) * 100, 2)

    st.markdown(f"### 📈 {player_a} Win Probability: **{win_prob:.2%}**")
    st.markdown(f"**Implied Odds**: {implied_odds} | **EV**: {ev}%")

    stake = (bankroll * ((odds_a * win_prob - 1) / (odds_a - 1))) * kelly_fraction
    stake = max(2, round(stake, 2)) if ev > 0 else 0
    st.markdown(f"📌 Suggested Bet Size: **£{stake}**")

    if stake > 0:
        st.success(f"✅ Bet £{stake} on {player_a} at odds {odds_a}")
