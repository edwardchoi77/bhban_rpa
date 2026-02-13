import json
import random
import urllib.error
import urllib.request
from collections import Counter
from dataclasses import dataclass
from typing import List

API_URL = "https://www.dhlottery.co.kr/common.do?method=getLottoNumber&drwNo={draw_no}"
NUMBER_MIN = 1
NUMBER_MAX = 45
PICK_COUNT = 6


@dataclass
class DrawResult:
    draw_no: int
    numbers: List[int]


def fetch_draw(draw_no: int) -> DrawResult | None:
    url = API_URL.format(draw_no=draw_no)
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None

    if payload.get("returnValue") != "success":
        return None

    numbers = [payload[f"drwtNo{i}"] for i in range(1, PICK_COUNT + 1)]
    return DrawResult(draw_no=draw_no, numbers=numbers)


def fetch_all_draws() -> List[DrawResult]:
    draws: List[DrawResult] = []
    draw_no = 1

    while True:
        draw = fetch_draw(draw_no)
        if draw is None:
            break
        draws.append(draw)
        draw_no += 1

    if not draws:
        raise RuntimeError("로또 데이터를 가져오지 못했습니다. 네트워크 상태를 확인해주세요.")

    return draws


def build_weight_table(draws: List[DrawResult]) -> dict[int, float]:
    frequency = Counter()
    for draw in draws:
        frequency.update(draw.numbers)

    latest_window = draws[-20:] if len(draws) >= 20 else draws
    recent_frequency = Counter()
    for draw in latest_window:
        recent_frequency.update(draw.numbers)

    weights: dict[int, float] = {}
    for number in range(NUMBER_MIN, NUMBER_MAX + 1):
        total_score = frequency[number] + 1
        recent_penalty = recent_frequency[number] * 0.25
        weights[number] = max(total_score - recent_penalty, 0.1)

    return weights


def generate_numbers(weights: dict[int, float], game_count: int = 5) -> List[List[int]]:
    candidates = list(range(NUMBER_MIN, NUMBER_MAX + 1))
    games: List[List[int]] = []

    for _ in range(game_count):
        selected: List[int] = []
        available = candidates[:]
        local_weights = weights.copy()

        while len(selected) < PICK_COUNT:
            weight_values = [local_weights[number] for number in available]
            picked = random.choices(available, weights=weight_values, k=1)[0]
            selected.append(picked)
            available.remove(picked)

        games.append(sorted(selected))

    return games


def print_summary(draws: List[DrawResult]) -> None:
    latest_draw = draws[-1]
    print(f"최신 회차: {latest_draw.draw_no}회")
    print(f"최신 당첨 번호: {', '.join(map(str, latest_draw.numbers))}")
    print(f"누적 회차 수: {len(draws)}")


if __name__ == "__main__":
    print("최신 로또 데이터를 가져오는 중입니다...")
    all_draws = fetch_all_draws()
    print_summary(all_draws)

    weight_table = build_weight_table(all_draws)
    recommendations = generate_numbers(weight_table, game_count=5)

    print("\n추천 번호(5게임):")
    for idx, numbers in enumerate(recommendations, start=1):
        print(f"{idx}게임: {' '.join(f'{number:02d}' for number in numbers)}")
