"""
Converts raw .rec replay files into data/round_timeline_states_clean.csv
using the patched r6-dissect binary in this folder.

Usage:
    python3 parser/build_snapshots.py /path/to/replays_folder
"""
import json
import os
import platform
import subprocess
import sys
import pandas as pd

PARSER_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(PARSER_DIR)
DISSECT_BIN = os.path.join(
    PARSER_DIR,
    "r6-dissect-linux-amd64" if platform.system() == "Linux" else "r6-dissect",
)
OUT_CSV = os.path.join(REPO_DIR, "data", "round_timeline_states_clean.csv")

CUSTOM_MAPS = {
    398899676157: "Fortress",
    407193663917: "Clubhouse",
    407558616688: "Chalet",
    407987100456: "Border",
    413779563590: "Bank",
    413845419788: "Kafe Dostoyevsky",
    417890697769: "Lair",
    418119057546: "Nighthaven Labs",
    418126004176: "Consulate",
}


def resolve_map_name(map_info):
    mid = map_info.get("id") if isinstance(map_info, dict) else None
    if mid in CUSTOM_MAPS:
        return CUSTOM_MAPS[mid]
    return map_info.get("name", "Unknown") if isinstance(map_info, dict) else str(map_info)


def is_valid_completed_round(d):
    site = d.get("site")
    if not site or str(site).strip() in ("", "None", "Unknown"):
        return False
    teams = d.get("teams") or []
    return any((t.get("score") or 0) > (t.get("startingScore") or 0) for t in teams)


def parse_rec_to_snapshots(rec_path):
    proc = subprocess.run([DISSECT_BIN, rec_path], capture_output=True, text=True, timeout=45)
    if proc.returncode != 0 or not proc.stdout.strip():
        return []
    d = json.loads(proc.stdout)
    if not is_valid_completed_round(d):
        return []

    team_roles = {}
    winner, win_cond = "Unknown", "Unknown"
    for idx, t in enumerate(d.get("teams") or []):
        role = t.get("role", "Unknown")
        team_roles[idx] = role
        if t.get("won") is True:
            winner = role
            win_cond = t.get("winCondition", "Unknown")

    if winner not in ("Attack", "Defense"):
        return []

    pmap = {}
    for p in d.get("players") or []:
        if p.get("username"):
            pmap[p["username"]] = team_roles.get(p.get("teamIndex"))

    def_win = 1 if winner == "Defense" else 0
    match_id = d.get("matchID") or os.path.basename(os.path.dirname(rec_path))
    round_id = f"{match_id}_{os.path.basename(rec_path)}"
    map_name = resolve_map_name(d.get("map") or {})
    site = d.get("site") or "Unknown"

    atk_alive, def_alive = 5, 5
    planted, plant_clock = 0, None
    pre_transitions, post_transitions = [(180, 5, 5)], []

    for ev in d.get("matchFeedback") or []:
        etype = (ev.get("type") or {}).get("name")
        sec = ev.get("timeInSeconds")
        if sec is None:
            continue
        if etype == "DefuserPlantComplete":
            planted, plant_clock = 1, sec
            post_transitions.append((45, atk_alive, def_alive))
        elif etype == "Kill":
            v_side = pmap.get(ev.get("target"))
            if v_side == "Attack":
                atk_alive = max(0, atk_alive - 1)
            elif v_side == "Defense":
                def_alive = max(0, def_alive - 1)
            if planted == 0:
                pre_transitions.append((sec, atk_alive, def_alive))
            else:
                post_transitions.append((sec, atk_alive, def_alive))

    # Stop pre-plant grid at last non-zero event unless round ended by Time (fixes 0:00 final-kill freeze)
    if planted == 1:
        end_pre = plant_clock
    elif win_cond == "Time":
        end_pre = 0
    else:
        nz = [s for s, _, _ in pre_transitions if s > 0]
        end_pre = min(nz) if nz else 180

    rows = []
    for t_sec in range(180, max(-1, end_pre - 1), -5):
        cur_a, cur_d = 5, 5
        for ev_sec, a, d_cnt in pre_transitions:
            if ev_sec >= t_sec and (ev_sec > 0 or win_cond == "Time"):
                cur_a, cur_d = a, d_cnt
        if cur_a == 0 or cur_d == 0:
            continue
        rows.append({
            "round_id": round_id, "match_id": match_id, "map": map_name, "site": site,
            "win_condition": win_cond, "clock_sec": t_sec, "is_planted": 0,
            "atk_alive": cur_a, "def_alive": cur_d, "player_diff": cur_d - cur_a, "def_win": def_win,
        })

    if planted == 1:
        end_post = 0 if win_cond == "DefusedBomb" else min([s for s, _, _ in post_transitions if s > 0] or [45])
        for t_sec in range(45, max(-1, end_post - 1), -5):
            cur_a, cur_d = post_transitions[0][1], post_transitions[0][2]
            for ev_sec, a, d_cnt in post_transitions:
                if ev_sec >= t_sec and (ev_sec > 0 or win_cond == "DefusedBomb"):
                    cur_a, cur_d = a, d_cnt
            if cur_a == 0 or cur_d == 0:
                continue
            rows.append({
                "round_id": round_id, "match_id": match_id, "map": map_name, "site": site,
                "win_condition": win_cond, "clock_sec": t_sec, "is_planted": 1,
                "atk_alive": cur_a, "def_alive": cur_d, "player_diff": cur_d - cur_a, "def_win": def_win,
            })

    return rows


def main(replays_root):
    all_rows = []
    seen = set()
    for root, _, files in os.walk(replays_root):
        for fname in sorted(files):
            if not fname.lower().endswith(".rec") or fname.startswith("._"):
                continue
            fpath = os.path.join(root, fname)
            key = (os.path.basename(root), fname, os.path.getsize(fpath))
            if key in seen:
                continue
            seen.add(key)
            all_rows.extend(parse_rec_to_snapshots(fpath))

    df = pd.DataFrame(all_rows)
    df["round_weight"] = 1.0 / df.groupby("round_id")["clock_sec"].transform("count")
    df.to_csv(OUT_CSV, index=False)
    print(f"Saved {len(df)} snapshots across {df['round_id'].nunique()} rounds to {OUT_CSV}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 parser/build_snapshots.py /path/to/replays_folder")
        sys.exit(1)
    main(sys.argv[1])
