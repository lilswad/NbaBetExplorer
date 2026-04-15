"""
NBA Betting Simulation
----------------------
Simulates placing a $10 bet on EVERY game for EACH team.
Reads the CSV files produced by betexplorer_scraper.py and outputs:
  - nba_simulation_<season>.csv   — per-season results per team
  - nba_simulation_combined.csv   — totals across all 4 seasons
"""

import re
import glob
import pandas as pd

BET_AMOUNT = 10  # dollars per game

# ── Helpers ──────────────────────────────────────────────────────────────────

def parse_teams(match_str):
    """Split 'Team A - Team B' into (team_a, team_b)."""
    # Use the LAST ' - ' in case a team name contains a dash
    idx = match_str.rfind(' - ')
    if idx == -1:
        return None, None
    return match_str[:idx].strip(), match_str[idx + 3:].strip()


def parse_score(score_str):
    """
    Parse scores like '110:105', '110-105', '110 - 105', or overtime variants.
    Returns (score1, score2) as ints, or (None, None) on failure.
    """
    if not isinstance(score_str, str):
        return None, None
    # Strip overtime suffixes like 'OT', 'OT2' etc.
    score_str = re.sub(r'\s*(OT\d*|ET)\s*$', '', score_str.strip(), flags=re.IGNORECASE)
    m = re.match(r'^(\d+)\s*[:\-]\s*(\d+)$', score_str.strip())
    if m:
        return int(m.group(1)), int(m.group(2))
    return None, None


def parse_odds(value):
    """Return float odds or None if missing / non-numeric."""
    try:
        f = float(str(value).replace(',', '.'))
        return f if f > 1.0 else None
    except (ValueError, TypeError):
        return None


# ── Core simulation ───────────────────────────────────────────────────────────

def simulate(df, season_label="ALL"):
    """
    For every row in df, bet $10 on each team.
    Returns a DataFrame with one row per team and columns:
      Team, Games, Wins, Losses, Win_Rate_pct,
      Total_Bet, Total_Return, Profit_Loss, ROI_pct
    """
    skipped = 0
    team_stats = {}

    for _, row in df.iterrows():
        team1, team2 = parse_teams(str(row.get('Match', '')))
        if not team1 or not team2:
            skipped += 1
            continue

        s1, s2 = parse_score(str(row.get('Score', '')))
        if s1 is None or s2 is None:
            skipped += 1
            continue

        odds1 = parse_odds(row.get('Odds_1'))
        odds2 = parse_odds(row.get('Odds_2'))
        if odds1 is None or odds2 is None:
            skipped += 1
            continue

        team1_won = s1 > s2
        team2_won = s2 > s1
        # (draws don't exist in NBA)

        for team, won, odds in [(team1, team1_won, odds1), (team2, team2_won, odds2)]:
            if team not in team_stats:
                team_stats[team] = {'games': 0, 'wins': 0,
                                    'total_bet': 0.0, 'total_return': 0.0}
            s = team_stats[team]
            s['games']       += 1
            s['total_bet']   += BET_AMOUNT
            if won:
                s['wins']        += 1
                s['total_return'] += BET_AMOUNT * odds   # decimal odds: stake × odds

    if skipped:
        print(f"  [{season_label}] Skipped {skipped} rows (missing/invalid data).")

    rows = []
    for team, s in team_stats.items():
        profit = s['total_return'] - s['total_bet']
        roi    = (profit / s['total_bet'] * 100) if s['total_bet'] else 0
        losses = s['games'] - s['wins']
        rows.append({
            'Team':          team,
            'Games':         s['games'],
            'Wins':          s['wins'],
            'Losses':        losses,
            'Win_Rate_%':    round(s['wins'] / s['games'] * 100, 1) if s['games'] else 0,
            'Total_Bet_$':   round(s['total_bet'],    2),
            'Total_Return_$':round(s['total_return'], 2),
            'Profit_Loss_$': round(profit,            2),
            'ROI_%':         round(roi,               2),
        })

    result = pd.DataFrame(rows).sort_values('Profit_Loss_$', ascending=False)
    result.insert(0, 'Rank', range(1, len(result) + 1))
    return result


# ── Main ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # Discover per-season CSV files produced by the scraper
    season_files = sorted(glob.glob("nba_20??-20??.csv"))

    if not season_files:
        # Fall back: try the combined file
        if glob.glob("nba_all_seasons.csv"):
            print("No individual season CSVs found; using nba_all_seasons.csv.")
            season_files = ["nba_all_seasons.csv"]
        else:
            print("ERROR: No NBA CSV files found. Run betexplorer_scraper.py first.")
            raise SystemExit(1)

    print(f"Found {len(season_files)} season file(s): {season_files}\n")

    all_dfs     = []
    season_sims = []

    for fpath in season_files:
        df = pd.read_csv(fpath)
        # Determine season label from the 'Season' column or the filename
        if 'Season' in df.columns and df['Season'].nunique() == 1:
            label = str(df['Season'].iloc[0])
        else:
            label = fpath.replace("nba_", "").replace(".csv", "")

        print(f"Simulating season: {label}  ({len(df)} rows)")
        sim = simulate(df, season_label=label)
        sim.insert(1, 'Season', label)

        out_name = f"nba_simulation_{label}.csv"
        sim.to_csv(out_name, index=False)
        print(f"  -> Saved {out_name}  ({len(sim)} teams)\n")

        season_sims.append(sim)
        all_dfs.append(df)

    # ── Combined simulation across all seasons ────────────────────────────────
    print("Running combined simulation across all seasons...")
    df_all     = pd.concat(all_dfs, ignore_index=True)
    sim_all    = simulate(df_all, season_label="ALL")

    combined_out = "nba_simulation_combined.csv"
    sim_all.to_csv(combined_out, index=False)
    print(f"  -> Saved {combined_out}  ({len(sim_all)} teams)\n")

    # ── Summary print ─────────────────────────────────────────────────────────
    print("=" * 60)
    print(f"  COMBINED SIMULATION SUMMARY  (${BET_AMOUNT} per game per team)")
    print("=" * 60)
    pd.set_option('display.max_rows', None)
    pd.set_option('display.float_format', '{:.2f}'.format)
    print(sim_all[['Rank','Team','Games','Wins','Win_Rate_%',
                   'Total_Bet_$','Total_Return_$','Profit_Loss_$','ROI_%']].to_string(index=False))
    print("=" * 60)
    total_bet    = sim_all['Total_Bet_$'].sum()
    total_return = sim_all['Total_Return_$'].sum()
    total_profit = sim_all['Profit_Loss_$'].sum()
    print(f"  Total wagered across all teams : ${total_bet:,.2f}")
    print(f"  Total returned                 : ${total_return:,.2f}")
    print(f"  Net profit / loss              : ${total_profit:,.2f}")
    print("=" * 60)
    print("Done.")