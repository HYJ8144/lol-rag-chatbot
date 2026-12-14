import json
import time
import re
import requests
from pathlib import Path
from playwright.sync_api import sync_playwright

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)
OUTPUT_FILE = DATA_DIR / "lol_docs.json"

STAT_MOD_MAP = {
    "5001": "Health",
    "5002": "Armor",
    "5003": "Magic Resist",
    "5005": "Attack Speed",
    "5007": "Ability Haste",
    "5008": "Adaptive Force",
    "5010": "Movement Speed",
    "5011": "Health Scaling",
    "5013": "Tenacity"
}


def get_latest_version():
    return requests.get("https://ddragon.leagueoflegends.com/api/versions.json").json()[0]


def load_ddragon_names(version):
    base = f"https://ddragon.leagueoflegends.com/cdn/{version}/data/en_US"

    runes_data = requests.get(f"{base}/runesReforged.json").json()
    rune_names = set()
    for tree in runes_data:
        for slot in tree["slots"]:
            for rune in slot["runes"]:
                rune_names.add(rune["name"].lower())

    items_data = requests.get(f"{base}/item.json").json()["data"]
    item_names = set(item["name"].lower() for item in items_data.values() if "name" in item)

    return rune_names, item_names


def crawl_ddragon(version):
    docs = []
    base = f"https://ddragon.leagueoflegends.com/cdn/{version}/data/ko_KR"

    print("Data Dragon 수집 중...")

    champs = requests.get(f"{base}/champion.json").json()["data"]
    for key, c in champs.items():
        docs.append({
            "id": f"champion_{key}",
            "title": f"{c['name']} 기본 정보",
            "champion": c["name"],
            "content": f"이름: {c['name']}\n역할: {', '.join(c['tags'])}\n설명: {c['blurb']}",
            "source": "Data Dragon",
            "type": "champion"
        })
    print(f"  챔피언: {len(champs)}개")

    items = requests.get(f"{base}/item.json").json()["data"]
    item_count = 0
    for iid, item in items.items():
        if "name" in item and item["name"]:
            docs.append({
                "id": f"item_{iid}",
                "title": f"{item['name']} 아이템",
                "content": f"이름: {item['name']}\n설명: {item.get('description', '')}",
                "source": "Data Dragon",
                "type": "item"
            })
            item_count += 1
    print(f"  아이템: {item_count}개")

    runes = requests.get(f"{base}/runesReforged.json").json()
    rune_count = 0
    for tree in runes:
        for slot in tree["slots"]:
            for rune in slot["runes"]:
                docs.append({
                    "id": f"rune_{rune['id']}",
                    "title": f"{rune['name']} 룬",
                    "content": f"이름: {rune['name']}\n설명: {rune['longDesc']}",
                    "source": "Data Dragon",
                    "type": "rune"
                })
                rune_count += 1
    print(f"  룬: {rune_count}개")

    return docs


def extract_build(page, champion, opponent, lane, rune_names, item_names):
    url = f"https://lolalytics.com/lol/{champion}/vs/{opponent}/build/?lane={lane}&vslane={lane}"
    page.goto(url, timeout=60000)
    page.wait_for_timeout(6000)

    text = page.inner_text("body")

    win_rate = ""
    games = ""
    wr_match = re.search(r"(\d+\.\d+%)\s*Win Rate\s*([\d,]+)\s*Games", text)
    if wr_match:
        win_rate = wr_match.group(1)
        games = wr_match.group(2)

    skill_priority = ""
    sp_match = re.search(r"Skill Priority\s*\n\s*\?\s*\n([QWER\s\n]+)", text)
    if sp_match:
        skill_priority = " ".join(sp_match.group(1).split())

    skill_order = ""
    so_section = re.search(r"Skill Order([\s\S]*?)Primary Runes", text)
    if so_section:
        section = so_section.group(1)

        def clean_numbers(s):
            nums = re.findall(r'\b([1-9]|1[0-8])\b', s)
            return " ".join(nums[:5])

        q = clean_numbers(re.search(r"Q([\s\S]*?)W", section).group(1) if re.search(r"Q([\s\S]*?)W", section) else "")
        w = clean_numbers(re.search(r"W([\s\S]*?)E", section).group(1) if re.search(r"W([\s\S]*?)E", section) else "")
        e = clean_numbers(re.search(r"E([\s\S]*?)R", section).group(1) if re.search(r"E([\s\S]*?)R", section) else "")
        r = clean_numbers(re.search(r"R([\s\S]*?)$", section).group(1) if re.search(r"R([\s\S]*?)$", section) else "")
        skill_order = f"Q({q}) W({w}) E({e}) R({r})"

    img_data = page.locator("img").evaluate_all("""
        els => els.map(e => ({
            alt: (e.alt || '').trim(),
            className: e.className || '',
            src: e.src || ''
        })).filter(i => i.alt)
    """)

    selected_runes = []
    for img in img_data:
        alt = img["alt"]
        cls = img["className"]
        is_active = "grayscale" not in cls and "opacity-70" not in cls and "opacity-40" not in cls
        if is_active and alt and alt.lower() in rune_names and alt not in selected_runes:
            selected_runes.append(alt)

    primary_runes = ", ".join(selected_runes[:4])
    secondary_runes = ", ".join(selected_runes[4:6])

    stat_mods = []
    for img in img_data:
        src = img["src"]
        cls = img["className"]
        is_active = "grayscale" not in cls and "opacity-40" not in cls
        if is_active and ".webp" in src:
            mid = src.split("/")[-1].replace(".webp", "")
            if mid in STAT_MOD_MAP:
                stat_mods.append(STAT_MOD_MAP[mid])

    spells = []
    for img in img_data:
        alt = img["alt"]
        if alt.lower() in ["flash", "teleport", "ignite", "exhaust", "barrier", "heal", "ghost"]:
            if alt not in spells:
                spells.append(alt)
            if len(spells) >= 2:
                break
    summoner_spells = ", ".join(spells)

    matched_items = []
    for img in img_data:
        alt = img["alt"]
        if alt and alt.lower() in item_names and alt.lower() not in rune_names and alt not in matched_items:
            matched_items.append(alt)

    starting_keywords = [
        "doran", "potion", "refillable",
        "seedling", "gustwalker", "scorchclaw", "mosstomper",
        "atlas", "relic", "spellthief", "shoulder", "world atlas"
    ]
    starting_items_list = [i for i in matched_items if any(k in i.lower() for k in starting_keywords)]
    starting_items = ", ".join(starting_items_list[:2]) if starting_items_list else ""

    core_items = [i for i in matched_items if not any(k in i.lower() for k in starting_keywords)]
    core_build = ", ".join(core_items[:3]) if core_items else ""

    doc = {
        "id": f"{champion}_vs_{opponent}_{lane}",
        "title": f"{champion} vs {opponent} ({lane}) Highest Win Build",
        "champion": champion,
        "opponent": opponent,
        "lane": lane,
        "win_rate": win_rate,
        "games": games,
        "skill_priority": skill_priority,
        "skill_order": skill_order,
        "summoner_spells": summoner_spells,
        "primary_runes": primary_runes,
        "secondary_runes": secondary_runes,
        "stat_mods": ", ".join(stat_mods),
        "starting_items": starting_items,
        "core_build": core_build,
        "source": url,
        "type": "build"
    }

    doc["content"] = (
        f"{champion} vs {opponent} build\n"
        f"Win Rate: {win_rate} ({games} games)\n"
        f"Skill Priority: {skill_priority}\n"
        f"Skill Order: {skill_order}\n"
        f"Summoner Spells: {summoner_spells}\n"
        f"Primary Runes: {primary_runes}\n"
        f"Secondary Runes: {secondary_runes}\n"
        f"Stat Mods: {', '.join(stat_mods)}\n"
        f"Starting Items: {starting_items}\n"
        f"Core Build: {core_build}"
    )
    return doc


def crawl_lolalytics(rune_names, item_names):
    targets = [
        # Top
        {"champion": "darius", "opponent": "garen", "lane": "top"},
        {"champion": "darius", "opponent": "camille", "lane": "top"},
        {"champion": "darius", "opponent": "fiora", "lane": "top"},
        {"champion": "garen", "opponent": "darius", "lane": "top"},
        {"champion": "garen", "opponent": "camille", "lane": "top"},
        {"champion": "garen", "opponent": "sett", "lane": "top"},
        {"champion": "camille", "opponent": "darius", "lane": "top"},
        {"champion": "camille", "opponent": "fiora", "lane": "top"},
        {"champion": "camille", "opponent": "jax", "lane": "top"},

        # Jungle
        {"champion": "leesin", "opponent": "vi", "lane": "jungle"},
        {"champion": "leesin", "opponent": "khazix", "lane": "jungle"},
        {"champion": "leesin", "opponent": "jarvaniv", "lane": "jungle"},
        {"champion": "vi", "opponent": "leesin", "lane": "jungle"},
        {"champion": "vi", "opponent": "khazix", "lane": "jungle"},
        {"champion": "vi", "opponent": "elise", "lane": "jungle"},
        {"champion": "khazix", "opponent": "leesin", "lane": "jungle"},
        {"champion": "khazix", "opponent": "vi", "lane": "jungle"},
        {"champion": "khazix", "opponent": "rengar", "lane": "jungle"},

        # Middle
        {"champion": "ahri", "opponent": "zed", "lane": "middle"},
        {"champion": "ahri", "opponent": "yasuo", "lane": "middle"},
        {"champion": "ahri", "opponent": "sylas", "lane": "middle"},
        {"champion": "yasuo", "opponent": "zed", "lane": "middle"},
        {"champion": "yasuo", "opponent": "ahri", "lane": "middle"},
        {"champion": "yasuo", "opponent": "yone", "lane": "middle"},
        {"champion": "zed", "opponent": "ahri", "lane": "middle"},
        {"champion": "zed", "opponent": "yasuo", "lane": "middle"},
        {"champion": "zed", "opponent": "sylas", "lane": "middle"},

        # Bottom
        {"champion": "jinx", "opponent": "caitlyn", "lane": "bottom"},
        {"champion": "jinx", "opponent": "kaisa", "lane": "bottom"},
        {"champion": "jinx", "opponent": "ezreal", "lane": "bottom"},
        {"champion": "caitlyn", "opponent": "jinx", "lane": "bottom"},
        {"champion": "caitlyn", "opponent": "kaisa", "lane": "bottom"},
        {"champion": "caitlyn", "opponent": "ashe", "lane": "bottom"},
        {"champion": "kaisa", "opponent": "jinx", "lane": "bottom"},
        {"champion": "kaisa", "opponent": "caitlyn", "lane": "bottom"},
        {"champion": "kaisa", "opponent": "ezreal", "lane": "bottom"},

        # Support
        {"champion": "thresh", "opponent": "lulu", "lane": "support"},
        {"champion": "thresh", "opponent": "nautilus", "lane": "support"},
        {"champion": "thresh", "opponent": "leona", "lane": "support"},
        {"champion": "lulu", "opponent": "thresh", "lane": "support"},
        {"champion": "lulu", "opponent": "nautilus", "lane": "support"},
        {"champion": "lulu", "opponent": "morgana", "lane": "support"},
        {"champion": "nautilus", "opponent": "thresh", "lane": "support"},
        {"champion": "nautilus", "opponent": "lulu", "lane": "support"},
        {"champion": "nautilus", "opponent": "leona", "lane": "support"},
    ]

    docs = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        for t in targets:
            print(f"수집 중: {t['champion']} vs {t['opponent']} ({t['lane']})")
            try:
                doc = extract_build(page, t["champion"], t["opponent"], t["lane"], rune_names, item_names)
                docs.append(doc)
                print("  → 성공")
            except Exception as e:
                print("  → 실패:", e)
            time.sleep(2)

        browser.close()
    return docs


def main():
    version = get_latest_version()
    print(f"Data Dragon 버전: {version}\n")

    all_docs = []
    all_docs.extend(crawl_ddragon(version))

    print("\nlolalytics 빌드 수집 중...")
    rune_names, item_names = load_ddragon_names(version)
    all_docs.extend(crawl_lolalytics(rune_names, item_names))

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(all_docs, f, ensure_ascii=False, indent=2)

    print(f"\n총 {len(all_docs)}개 문서 저장 완료 → {OUTPUT_FILE}")


if __name__ == "__main__":
    main()