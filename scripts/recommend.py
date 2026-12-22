#!/usr/bin/env python3
"""백준 문제 추천.

usage:
  recommend.py today [--send]            오늘의 2문제 (쉬움 → 도전)
  recommend.py similar <문제번호> [--send]  비슷한 안 푼 문제 3개
--send 를 붙이면 DISCORD_WEBHOOK_URL 로 전송.
"""
import datetime as dt
import json
import os
import random
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HANDLE = "sunho329"
ROOT = Path(__file__).resolve().parent.parent
POOL_PATH = ROOT / "scripts" / "pool.json"
TAGS = {  # solved.ac v4 태그 키: 가중치
    "sim": 2, "impl": 2, "bfs": 2, "dfs": 2, "brute": 2, "backtrack": 2,
    "prefix_sum": 1, "greedy": 1, "binary_search": 1, "dp": 1,
}
SHORT_KO = {"sim": "시뮬레이션", "impl": "구현", "bfs": "BFS", "dfs": "DFS", "brute": "브루트포스",
            "backtrack": "백트래킹", "prefix_sum": "누적합", "greedy": "그리디", "binary_search": "이분탐색", "dp": "DP"}
TAG_KO = dict(SHORT_KO)  # load_pool()에서 pool.json의 tag_names(전체 태그 한글명)로 보충
EASY = (8, 10)    # 실버3 ~ 실버1
HARD = (11, 13)   # 골드5 ~ 골드3
REVIEW_DAYS = 60
REVIEW_EVERY = 3  # 복습은 며칠에 한 번
MIN_SOLVED = 200  # 맞은 사람 수 하한 (마이너 문제 제외)
TODAY = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()


def tier(level):  # 8 -> "s3"
    return "bsgdpr"[(level - 1) // 5] + str(5 - (level - 1) % 5)


def tier_ko(level):
    return ["브론즈", "실버", "골드", "플래티넘", "다이아", "루비"][(level - 1) // 5] + " " + tier(level)[1]


def api(query):
    """solved.ac v4 문제 검색. 인증 정보(SOLVEDAC_CLIENT_ID/SECRET)가 없거나 실패하면 None → pool.json 사용."""
    cid, secret = os.environ.get("SOLVEDAC_CLIENT_ID"), os.environ.get("SOLVEDAC_CLIENT_SECRET")
    if not (cid and secret):
        return None
    url = "https://solved.ac/api/v4/problems?" + urllib.parse.urlencode(
        {"q": query, "sort": "solved", "direction": "desc"})
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json",
                                                   "x-client-id": cid, "x-client-secret": secret})
        with urllib.request.urlopen(req, timeout=10) as r:
            return [{"id": p["problemId"], "level": p["level"], "tags": [t["key"] for t in p["tags"]],
                     "solved": p["solvedUserCount"],
                     "title": next((t["title"] for t in p["titles"] if t["language"] == "ko"), p["titles"][0]["title"])}
                    for p in json.load(r)["problems"]]
    except Exception:
        return None


def solved_dates():
    """git 기록에서 {문제번호: 마지막 커밋 날짜}."""
    out = subprocess.run(
        ["git", "-C", str(ROOT), "log", "--name-only", "--format=@%ad", "--date=short", "--", "Baekjoon"],
        capture_output=True, text=True, check=True).stdout
    dates, cur = {}, None
    for line in out.splitlines():
        if line.startswith("@"):
            cur = dt.date.fromisoformat(line[1:])
        elif m := re.match(r"Baekjoon/(\d+)", line):
            dates.setdefault(int(m[1]), cur)  # 최신순 로그라 첫 등장이 마지막 풀이일
    return dates


def load_pool():
    pool = json.loads(POOL_PATH.read_text())
    TAG_KO.update(pool.get("tag_names", {}), **SHORT_KO)
    return {p["id"]: p for p in pool["problems"]}, pool["classics"]


def candidates(tag, lo, hi, problems, solved):
    items = api(f"*{tier(lo)}..{tier(hi)} #{tag} -@{HANDLE} s#{MIN_SOLVED}..")
    if items is None:
        items = [p for p in problems.values()
                 if tag in p["tags"] and lo <= p["level"] <= hi and p["solved"] >= MIN_SOLVED]
    return [p for p in items if p["id"] not in solved]


def tag_days(problems, solved):
    """유형별 마지막 풀이 후 지난 일수 (안 푼 유형은 999)."""
    last = {}
    for pid, d in solved.items():
        for t in problems.get(pid, {}).get("tags", []):
            if t in TAGS and d > last.get(t, dt.date.min):
                last[t] = d
    return {t: (TODAY - last[t]).days if t in last else 999 for t in TAGS}


def tags_ko(p):
    return ", ".join(TAG_KO.get(t, t) for t in p["tags"])


def today(problems, classics, solved):
    rng = random.Random(TODAY.isoformat())  # 같은 날 다시 돌려도 같은 결과
    days = tag_days(problems, solved)

    def tag_order(exclude):  # 가중치 랜덤 순서 (오래 안 푼 유형일수록 앞)
        w = {t: TAGS[t] * (1 + min(days[t], 120) / 30) for t in TAGS if t not in exclude}
        return sorted(w, key=lambda t: -rng.random() ** (1 / w[t]))

    def fill(lo, hi, exclude, taken, fallback=None):
        for t in tag_order(exclude):
            c = candidates(t, lo, hi, problems, solved) or (fallback and candidates(t, *fallback, problems, solved))
            c = [p for p in c or [] if p["id"] not in taken]
            if c:
                return t, rng.choice(c)
        return None, None

    hard_lv = rng.randint(*HARD)
    easy = (EASY[0], EASY[1] - 1) if hard_lv == HARD[1] else EASY  # 골드3 날엔 쉬운 칸을 조금 더 쉽게
    picks, used = [], set()

    # 복습(3일에 한 번): 60일 넘게 안 푼 유형의 정석 문제로 쉬운 칸 대체. 오래된 유형일수록 잘 뽑힘
    stale = [t for t in tag_order(()) if days[t] > REVIEW_DAYS] if TODAY.toordinal() % REVIEW_EVERY == 0 else []
    for t in stale:
        ids = [i for i in classics.get(t, []) if i in problems]
        unsolved = [i for i in ids if i not in solved]
        easy_ones = [i for i in unsolved if problems[i]["level"] <= EASY[1]]
        pid = rng.choice(easy_ones or unsolved) if unsolved else min(ids, key=solved.get, default=None)
        if pid:
            when = "처음 보는 유형" if days[t] == 999 else f"마지막 풀이 {days[t]}일 전"
            picks.append((problems[pid], f"📚 복습 · {TAG_KO[t]} ({when})"))
            used.add(t)
            break

    if not picks:
        t, p = fill(*easy, used, set())
        if p:
            picks.append((p, "🟢 쉬움"))
            used.add(t)

    taken = {q["id"] for q, _ in picks}
    if picks and picks[0][0]["level"] >= HARD[0]:  # 복습 문제가 골드면 나머지는 실버로
        _, p = fill(*EASY, used, taken)
        note = "🟢 쉬움"
    else:
        _, p = fill(hard_lv, hard_lv, used, taken, fallback=HARD)
        note = "🔥 도전"
    if p:
        picks.append((p, note))
    return sorted(picks, key=lambda x: x[0]["level"])  # 쉬운 문제 먼저


def similar(pid, problems, solved, n=3):
    base = problems.get(pid)
    if not base and (j := api(f"id:{pid}")):
        base = j[0]
    if not base:
        sys.exit(f"{pid}: pool.json에 없고 solved.ac API도 응답이 없습니다.")
    bt = set(base["tags"])

    def score(p):
        s = set(p["tags"])
        return len(bt & s) / len(bt | s) - 0.1 * abs(p["level"] - base["level"]), p.get("solved", 0)

    cands = [p for p in problems.values()
             if p["id"] != pid and p["id"] not in solved
             and bt & set(p["tags"]) and abs(p["level"] - base["level"]) <= 2]
    return base, sorted(cands, key=score, reverse=True)[:n]


def send(header, picks):
    url = os.environ.get("DISCORD_WEBHOOK_URL") or sys.exit("DISCORD_WEBHOOK_URL 환경변수가 없습니다.")
    color = {"b": 0xAD5600, "s": 0x435F7A, "g": 0xEC9A00, "p": 0x27E2A4}
    embeds = [{
        "title": f"[{tier_ko(p['level'])}] {p['id']} {p['title']}",
        "url": f"https://www.acmicpc.net/problem/{p['id']}",
        "description": f"{note}\n유형: ||{tags_ko(p)}||",
        "color": color.get(tier(p["level"])[0], 0),
    } for p, note in picks]
    body = json.dumps({"content": header, "embeds": embeds}).encode()
    req = urllib.request.Request(url, body, {"Content-Type": "application/json",
                                             "User-Agent": "DiscordBot (boj-daily, 1.0)"})
    urllib.request.urlopen(req, timeout=10)


def main():
    args = [a for a in sys.argv[1:] if a != "--send"]
    problems, classics = load_pool()
    solved = solved_dates()
    if args == ["today"]:
        header = f"📅 {TODAY:%m/%d} 오늘의 백준"
        picks = today(problems, classics, solved)
    elif len(args) == 2 and args[0] == "similar" and args[1].isdigit():
        base, sims = similar(int(args[1]), problems, solved)
        header = f"🔗 {base['id']} {base['title']} 연관 문제"
        picks = [(p, "공통 유형: " + ", ".join(TAG_KO.get(t, t) for t in p["tags"] if t in base["tags"]))
                 for p in sims]
    else:
        sys.exit(__doc__)

    print(header)
    for p, note in picks:
        print(f"  [{tier(p['level']).upper()}] {p['id']} {p['title']} | {note} | {tags_ko(p)}"
              f" | https://www.acmicpc.net/problem/{p['id']}")
    if "--send" in sys.argv:
        send(header, picks)


if __name__ == "__main__":
    main()
