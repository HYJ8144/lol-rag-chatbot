# 롤 빌드 RAG 챗봇

## 1. RAG 챗봇 개요

### 1.1 개요

리그 오브 레전드(LoL)는 매 패치마다 아이템, 룬, 챔피언 밸런스가 변경되어 최적의 빌드를 파악하기 어려운 게임이다. 기존에는 OP.GG, U.GG, Lolalytics 등의 사이트를 직접 방문하여 매치업별 빌드를 확인해야 했으나, 이는 시간이 걸리고 여러 페이지를 오가야 하는 불편함이 있었다.

본 챗봇은 사용자가 자연어로 질문하면 해당 매치업의 최적 빌드(룬, 스킬 순서, 아이템)를 즉시 제공하는 서비스를 목표로 한다. 예를 들어 "미드 아리 vs 제드 빌드 알려줘"라고 입력하면 해당 매치업의 Highest Win Build 정보를 구조화된 형태로 응답한다.

유사 서비스로는 OP.GG, U.GG, Lolalytics 등이 있으나, 이들은 웹사이트 형태로 사용자가 직접 탐색해야 한다. 본 챗봇은 대화형 인터페이스를 통해 원하는 정보를 빠르게 얻을 수 있다는 점에서 차별화된다.

### 1.2 Golden 질문-응답 데이터

| 구분 | 질문 | 응답 |
|------|------|------|
| Golden QA 1 | 미드 아리 vs 제드 빌드 알려줘 | 소환사 주문: 점멸, 순간이동 / 주 룬: 죽음의 불꽃 손길, 마나순환 팔찌, 깨달음, 주문 작열 / 부 룬: 뼈 방패, 과잉성장 / 스킬 순서: Q > W > E / 시작 아이템: 도란의 반지, 체력 물약 / 코어 빌드: 루덴의 메아리, 마법사의 신발, 폭풍쇄도 |
| Golden QA 2 | 정글 리신 vs 바이 시작 아이템이랑 룬 알려줘 | 소환사 주문: 점멸, 점화 / 주 룬: 정복자, 승전보, 전설: 민첩함, 최후의 일격 / 부 룬: 마법의 신발, 우주적 통찰력 / 시작 아이템: 이끼콡콡이, 체력 물약 / 코어 빌드: 칠흑의 양날 도끼, 헤르메스의 발걸음, 죽음의 무도 |

---

## 2. 지식 구축

### 2.1 수집한 데이터의 기본 정보

| 항목 | 내용 |
|------|------|
| 총 데이터 건수 | 약 500~600개 (Data Dragon + 빌드) |
| Data Dragon | 챔피언, 아이템, 룬 기본 정보 |
| 빌드 데이터 | 라인별 3챔피언 × 3매치업 = 45개 |
| 출처 | Data Dragon (Riot API), Lolalytics |

**데이터 구성 항목 (빌드)**
- champion, opponent, lane
- win_rate, games
- skill_priority, skill_order
- summoner_spells
- primary_runes, secondary_runes, stat_mods
- starting_items, core_build

### 2.2 지식 구축을 위한 JSON 스키마

```json
{
  "id": "ahri_vs_zed_middle",
  "title": "ahri vs zed (middle) Highest Win Build",
  "champion": "ahri",
  "opponent": "zed",
  "lane": "middle",
  "win_rate": "52.37%",
  "games": "12,179",
  "skill_priority": "Q W E",
  "skill_order": "Q(1 4 5 7 9) W(2 8 10 12 13) E(3 14 15) R(6 11)",
  "summoner_spells": "Flash, Teleport",
  "primary_runes": "Deathfire Touch, Manaflow Band, Transcendence, Scorch",
  "secondary_runes": "Bone Plating, Overgrowth",
  "stat_mods": "Adaptive Force, Movement Speed, Health Scaling",
  "starting_items": "Doran's Ring, Health Potion",
  "core_build": "Luden's Echo, Sorcerer's Shoes, Stormsurge",
  "source": "https://lolalytics.com/...",
  "type": "build",
  "content": "전체 내용을 하나의 텍스트로 합친 필드 (RAG용)"
}
```

---

## 3. 지침

시스템 프롬프트는 다음 원칙으로 구성했다.

1. 참고 문서에 있는 정보만 사용
2. 없는 정보는 추측하지 않고 거절 메시지 출력
3. 답변은 한국어로 작성
4. 룬/아이템/스펠 이름은 한국어로 번역
5. 구조화된 형식(소환사 주문, 룬, 스킬 순서, 아이템 빌드)으로 응답

구현 과정에서 라인전 팁 항목을 제거했고, 마크다운 형식 일관성을 위해 출력 형식을 더 엄격하게 지정했다.

---

## 4. 테스트 결과

<img width="1560" height="1378" alt="image" src="https://github.com/user-attachments/assets/430cecf7-de9a-4b9c-bda1-dfd4afffcdd7" />
<img width="1580" height="830" alt="image" src="https://github.com/user-attachments/assets/a3dce3ce-73fd-4c5d-b2c7-2bd1c3cdc942" />
<img width="1578" height="1380" alt="image" src="https://github.com/user-attachments/assets/e70c2413-2f8e-47d4-9206-01622eef98cf" />
<img width="1580" height="962" alt="image" src="https://github.com/user-attachments/assets/6788b1a5-ca64-457e-bb0a-61bc0e539205" />
<img width="1600" height="730" alt="image" src="https://github.com/user-attachments/assets/153b2200-39af-4103-9d2e-41b2853b9773" />

---

## 5. 결론 및 느낀점

Lolalytics 크롤링 시 페이지가 JavaScript로 렌더링되어 Playwright를 사용해야 했다. 룬 추출 시 grayscale 클래스로 선택된 룬을 구분하는 방식이 효과적이었다. 아이템과 룬이 섞이는 문제가 있었으나 Data Dragon 이름 매칭으로 해결했다.

향후 개선 방향으로는 더 많은 매치업 데이터 수집, 패치 버전별 데이터 관리, 실시간 데이터 업데이트 등이 있다.
