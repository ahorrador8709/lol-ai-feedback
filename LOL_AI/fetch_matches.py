"""
1주차: Riot ID로 최근 경기 + 타임라인을 받아서 data/ 폴더에 저장한다.

사용법:
    python fetch_matches.py "닉네임#KR1" --count 10
    python fetch_matches.py "닉네임#KR1" --count 20 --queue 420   # 솔로랭크만

저장 위치:
    data/matches/<matchId>.json     매치 상세
    data/timelines/<matchId>.json   타임라인 (1분 단위)
이미 받은 경기는 다시 요청하지 않는다(캐시).
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path
from urllib.parse import quote

import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("RIOT_API_KEY")

# 한국 서버: 계정/매치 API는 asia 라우팅
REGION = "asia"
BASE = f"https://{REGION}.api.riotgames.com"

DATA_DIR = Path("data")
MATCH_DIR = DATA_DIR / "matches"
TIMELINE_DIR = DATA_DIR / "timelines"

# 2분에 100번 제한 → 요청 사이 1.25초 쉬면 안전
REQUEST_INTERVAL = 1.25
_last_request = 0.0


def riot_get(path, params=None):
    """Riot API GET 요청. 호출 간격 유지 + 429(너무 많은 요청) 자동 재시도."""
    global _last_request
    url = BASE + path
    headers = {"X-Riot-Token": API_KEY}

    for attempt in range(5):
        wait = REQUEST_INTERVAL - (time.time() - _last_request)
        if wait > 0:
            time.sleep(wait)
        _last_request = time.time()

        res = requests.get(url, headers=headers, params=params, timeout=10)

        if res.status_code == 200:
            return res.json()
        if res.status_code == 429:
            retry = int(res.headers.get("Retry-After", 10))
            print(f"  호출 제한에 걸림 → {retry}초 대기")
            time.sleep(retry)
            continue
        if res.status_code in (500, 502, 503, 504):
            print(f"  서버 오류 {res.status_code} → 3초 후 재시도")
            time.sleep(3)
            continue
        if res.status_code == 401 or res.status_code == 403:
            sys.exit("API 키가 잘못됐거나 만료됐어요. .env의 RIOT_API_KEY를 확인하세요.")
        if res.status_code == 404:
            return None
        res.raise_for_status()

    sys.exit("재시도 횟수를 넘었어요. 잠시 후 다시 실행하세요.")


def get_puuid(riot_id):
    if "#" not in riot_id:
        sys.exit('Riot ID는 "닉네임#태그" 형태로 입력하세요. 예: "Hide on bush#KR1"')
    game_name, tag_line = riot_id.rsplit("#", 1)
    path = f"/riot/account/v1/accounts/by-riot-id/{quote(game_name)}/{quote(tag_line)}"
    data = riot_get(path)
    if data is None:
        sys.exit(f"'{riot_id}' 계정을 찾을 수 없어요. 닉네임과 태그를 확인하세요.")
    return data["puuid"]


def get_match_ids(puuid, count, queue=None):
    params = {"start": 0, "count": count}
    if queue:
        params["queue"] = queue
    return riot_get(f"/lol/match/v5/matches/by-puuid/{puuid}/ids", params) or []


def fetch_and_cache(match_id):
    """매치 상세와 타임라인을 받아 저장. 이미 있으면 파일에서 읽음."""
    match_path = MATCH_DIR / f"{match_id}.json"
    timeline_path = TIMELINE_DIR / f"{match_id}.json"

    if match_path.exists():
        match = json.loads(match_path.read_text(encoding="utf-8"))
    else:
        match = riot_get(f"/lol/match/v5/matches/{match_id}")
        match_path.write_text(json.dumps(match, ensure_ascii=False), encoding="utf-8")

    if not timeline_path.exists():
        timeline = riot_get(f"/lol/match/v5/matches/{match_id}/timeline")
        timeline_path.write_text(json.dumps(timeline, ensure_ascii=False), encoding="utf-8")

    return match


def summarize(match, puuid):
    """내 기록 한 줄 요약."""
    info = match["info"]
    me = next(p for p in info["participants"] if p["puuid"] == puuid)
    minutes = info["gameDuration"] / 60
    cs = me["totalMinionsKilled"] + me["neutralMinionsKilled"]
    result = "승" if me["win"] else "패"
    return (
        f"{result} | {me['championName']:<12} {me.get('teamPosition') or '-':<8} "
        f"{me['kills']}/{me['deaths']}/{me['assists']}  "
        f"CS {cs} ({cs / minutes:.1f}/분)  {minutes:.0f}분"
    )


def main():
    parser = argparse.ArgumentParser(description="최근 롤 경기 + 타임라인 저장")
    parser.add_argument("riot_id", help='예: "닉네임#KR1"')
    parser.add_argument("--count", type=int, default=10, help="가져올 경기 수 (최대 100)")
    parser.add_argument("--queue", type=int, help="420=솔로랭크, 440=자유랭크, 450=칼바람")
    args = parser.parse_args()

    if not API_KEY:
        sys.exit(".env 파일에 RIOT_API_KEY=... 를 넣어주세요.")

    MATCH_DIR.mkdir(parents=True, exist_ok=True)
    TIMELINE_DIR.mkdir(parents=True, exist_ok=True)

    puuid = get_puuid(args.riot_id)
    print(f"PUUID 확인 완료")

    match_ids = get_match_ids(puuid, min(args.count, 100), args.queue)
    print(f"최근 경기 {len(match_ids)}개를 받아올게요.\n")

    for i, match_id in enumerate(match_ids, 1):
        match = fetch_and_cache(match_id)
        print(f"[{i:>2}/{len(match_ids)}] {summarize(match, puuid)}")

    print(f"\n저장 완료 → {MATCH_DIR}/, {TIMELINE_DIR}/")


if __name__ == "__main__":
    main()
