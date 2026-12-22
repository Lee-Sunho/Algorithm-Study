#!/usr/bin/env python3
"""디스코드 ✅/✖️ 버튼 처리 봇. 맥에서 상시 실행 (launchd).

✅ 풀었음  → Baekjoon/<번호>.* 를 "<번호>: <제목>" 으로 커밋 후 push
✖️ 패스    → [나중에 다시](14일 제외) / [추천에서 빼기](영구 제외) 선택 → skip.json 커밋 후 push

설정: scripts/.env 에 DISCORD_BOT_TOKEN=..., DISCORD_OWNER_ID=<내 디스코드 유저 ID>
"""
import asyncio
import datetime as dt
import json
import os
import re
import subprocess
from pathlib import Path

import discord

import recommend as r

for line in (Path(__file__).parent / ".env").read_text().splitlines() if (Path(__file__).parent / ".env").exists() else []:
    if "=" in line and not line.startswith("#"):
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())

OWNER_ID = int(os.environ["DISCORD_OWNER_ID"])  # 이 사람만 버튼으로 커밋 가능
KST = dt.timezone(dt.timedelta(hours=9))
git_lock = asyncio.Lock()


def git(*args):
    return subprocess.run(["git", "-C", str(r.ROOT), *args], capture_output=True, text=True, check=True).stdout


def push():
    try:
        git("push", "-q", "origin", "HEAD")
    except subprocess.CalledProcessError:
        git("pull", "-q", "--rebase", "--autostash")
        git("push", "-q", "origin", "HEAD")


def title_of(pid, message):
    problems, _ = r.load_pool()
    if pid in problems:
        return problems[pid]["title"]
    for e in message.embeds if message else []:  # pool에 없으면 추천 메시지 제목에서
        if m := re.search(rf"\] {pid} (.+)$", e.title or ""):
            return m[1]
    return str(pid)


def commit_solution(pid, title):
    changed = [line[3:] for line in git("status", "--porcelain", "--untracked-files=all", "--", "Baekjoon").splitlines()]
    paths = [f for f in changed if re.fullmatch(rf"Baekjoon/{pid}(?:[-_]\d+)?\.\w+", f)]
    if not paths:
        return f"커밋할 파일이 없어요. `Baekjoon/{pid}.cpp`를 저장했는지 확인해 주세요."
    git("add", "--", *paths)
    git("commit", "-q", "-m", f"{pid}: {title}", "--", *paths)
    push()
    return f"✅ `{pid}: {title}` 커밋·푸시 완료 ({', '.join(paths)})"


def mark_skip(pid, kind, title):
    s = json.loads(r.SKIP_PATH.read_text()) if r.SKIP_PATH.exists() else {}
    never, later = set(s.get("never", [])), s.get("later", {})
    later.pop(str(pid), None)
    if kind == "never":
        never.add(pid)
    else:
        later[str(pid)] = dt.datetime.now(KST).date().isoformat()
    r.SKIP_PATH.write_text(json.dumps({"never": sorted(never), "later": later}, indent=2) + "\n")
    label = "추천 제외" if kind == "never" else f"{r.LATER_DAYS}일 뒤 다시"
    git("add", "--", str(r.SKIP_PATH))
    git("commit", "-q", "-m", f"skip: {pid} {title} ({label})", "--", str(r.SKIP_PATH))
    push()
    return f"👌 {pid} {title}: {label}"


client = discord.Client(intents=discord.Intents.none())


@client.event
async def on_interaction(it: discord.Interaction):
    m = re.fullmatch(r"(done|x|later|never):(\d+)", (it.data or {}).get("custom_id", ""))
    if not m:
        return
    kind, pid = m[1], int(m[2])
    if it.user.id != OWNER_ID:
        return await it.response.send_message("이 버튼은 주인만 누를 수 있어요.", ephemeral=True)
    if kind == "x":
        view = discord.ui.View()  # 클릭은 아래 later/never 분기에서 처리
        view.add_item(discord.ui.Button(label="나중에 다시", style=discord.ButtonStyle.secondary, custom_id=f"later:{pid}"))
        view.add_item(discord.ui.Button(label="추천에서 빼기", style=discord.ButtonStyle.danger, custom_id=f"never:{pid}"))
        return await it.response.send_message(f"{pid}번을 어떻게 할까요?", view=view, ephemeral=True)

    await it.response.defer(ephemeral=True, thinking=True)  # git push가 3초를 넘길 수 있음
    title = title_of(pid, it.message)
    async with git_lock:
        try:
            if kind == "done":
                msg = await asyncio.to_thread(commit_solution, pid, title)
            else:
                msg = await asyncio.to_thread(mark_skip, pid, kind, title)
        except subprocess.CalledProcessError as e:
            msg = f"⚠️ git 실패: {(e.stderr or e.stdout).strip()[:300]}"
    await it.followup.send(msg, ephemeral=True)


client.run(os.environ["DISCORD_BOT_TOKEN"])
