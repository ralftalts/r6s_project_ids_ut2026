# Time as the 6th Defender: Real-Time Win Probability in Pro Rainbow Six Siege

Author: Ralf Talts (Group E1)  
Course: LTAT.02.002 Introduction to Data Science, University of Tartu (Autumn 2026)

## Motivation and Goal
Predicting who will win a round in an e-sport often feels like a coin toss. Standard match stats only show who won at the end of a round, ignoring how the clock and the number of players alive change the odds while the round is still going.

Using just 4 live inputs (attackers alive, defenders alive, time left on the clock and whether the bomb is planted), I built a Logistic Regression model that predicts live round win probability from 180s down to 0s.

## Data
- Source: All 16 official replay zip archives from the 2026 Esports World Cup (EWC 2026).
- Parsing: Extracted 905 completed pro rounds (83 full maps, 6,321 kills, 92 bomb plants) using a modified version of r6-dissect.
- Cleaning: Removed 18 aborted/rehost rounds, separated the 45s post-plant timer from the 180s pre-plant round timer, and handled the 0:00 final-kill clock freeze that appears in 551 rounds.
- Snapshots: Froze each active round every 5 seconds (180s, 175s, ..., 0s) to create 26,624 state snapshots saved in `data/round_timeline_states_clean.csv`.

### Dataset Columns (`data/round_timeline_states_clean.csv`)
- `round_id`, `match_id`: Unique round and map identifiers (used for grouped train/test splits).
- `map`, `site`: Competitive map name and bomb site.
- `win_condition`: How the round ended (KilledOpponents, Time, DisabledDefuser, DefusedBomb; excluded from model inputs).
- `clock_sec`: Seconds remaining on the active clock (180 down to 0 pre-plant, 45 down to 0 post-plant).
- `is_planted`: 0 before bomb plant, 1 after bomb plant.
- `atk_alive`, `def_alive`, `player_diff`: Living players on each side and `def_alive - atk_alive`.
- `def_win`: Target variable (1 if defense won the round, 0 if attack won).
- `round_weight`: Inverse round length (`1 / snapshots_in_round`) so every round has equal total weight.

## Key Findings
- Rounds are mostly decided in the mid-game: predictability starts at 0.50 ROC-AUC during the first 30s of droning, climbs to 0.71 ROC-AUC (67% accuracy) at 90s left, and hits 0.86-0.87 ROC-AUC (78%-85% accuracy) in the last 30 seconds.
- Time erases a man-advantage: even when attack is up 5v4 (74.8% attack win odds at 150s), stalling until 5s left without a plant flips the odds back to 51.9% defense.
- Aggression favors attack: every 1-for-1 trade shifts win odds roughly 3% toward attack (at 90s left, trading down from 5v5 to 1v1 drops defense win odds from 56.9% to 45.4%).
- Equal-round weighting: weighting each snapshot by 1 / round_length fixes the bias where longer rounds had more rows, while keeping 5-fold grouped cross-validation calibration basically unchanged (Brier score 0.2137 vs 0.2489 baseline).

## Evolution of the Project
At first the goal of the project was to objectively figure out which characters in Rainbow Six Siege are the most viable and best in any given situation. In casual play people tend to pick characters who they like or feel comfortable with. That is seldom the most effective choice however. My idea was to parse nearly 1000 rounds of pro-level Rainbow Six Siege gameplay and based on that data calculate who are the best. I quite quickly ran into multiple issues. In short I did not have enough data since there are 9 maps and 4 different sites where play can occur on each map and after accounting for all combinations I ended up with some maps and some sites having about 10 rounds played which is not enough to grasp how good the operators who played there are. Let's say for those 10 rounds one single operator was picked each time and they ended up winning each round which would give them a 100% win rate. But maybe on other sites they aren't played at all. Those niche picks would end up spoiling my analysis. Also the META or "most effective tactic available" changes every 3-6 months due to updates to the game and such. Had I stuck with my original idea, my work would have been obsolete already as of December 2026. That's why I pivoted to predicting live win probabilities.

## Repository Structure
- `data/round_timeline_states_clean.csv`: Prepared 5-second state dataset (26,624 rows across 905 rounds).
- `notebooks/win_probability_analysis.ipynb`: Main notebook with the 5-fold GroupKFold split, Logistic Regression model and poster graphs.
- `parser/`: Patched and recompiled r6-dissect binaries (macOS and Linux), modified Go source (`parser/r6-dissect-src/`), and `build_snapshots.py` which turns raw .rec replays into `data/round_timeline_states_clean.csv`.
- `graphs/`: Final exported poster graphs (.png).
- `pre-pivot/`: Earlier exploratory work on operator pick rates, win deltas and round-by-round operator bans across all 9 maps before pivoting to the live win-probability model.

## How to Reproduce
1. Clone or download this repository.
2. Open `notebooks/win_probability_analysis.ipynb` in Jupyter and run Kernel > Restart & Run All (the required Python packages are installed automatically in the first cell).
3. To rebuild `data/round_timeline_states_clean.csv` from raw `.rec` replay files, see `parser/README.md`.
