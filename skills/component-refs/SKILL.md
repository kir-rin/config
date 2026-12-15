---
name: component-refs
description: 화면 조각 하나(카드·목록·단계·타임라인·설정·표·폼 등)를 만들거나 다듬기 전에 shadcn/ui·shadcn blocks·ReUI·21st.dev·blocks.so 같은 컴포넌트 사이트에서 쓸 만한 참고를 찾아, 빌려 올 점과 함께 3~5개로 추린다. "참고할 만한 거 없을까", "참고할 컴포넌트 찾아 줘", "shadcn 에서 찾아봐", "reui 나 21st.dev 에 비슷한 거", "이거 좀 예쁘게 하고 싶은데 참고", "블록 중에 쓸 만한 거", "component-refs" 요청에 쓴다. 랜딩 페이지 전체의 레퍼런스는 design-refs, 시안 그리기는 t3v 를 쓴다.
---

# component-refs

화면 조각 하나를 컴포넌트 사이트에서 찾아 **그림으로 본 것만** 3~5개로 추린다. 결과는 「무엇을 빌려 올지」다. 코드를 가져오거나 화면을 고치는 일은 사용자가 고른 뒤에 한다.

## 1. 찾을 것을 구조로 바꾼다

지금 화면(캡처나 코드)을 보고, 내용이 어떤 모양인지 적는다. 사이트에는 업무 이름이 아니라 모양 이름으로 올라와 있다.

| 화면의 내용 | 찾을 말 |
| --- | --- |
| 회의록·요약·결정사항 | thread summary, summary card, task list |
| 이름과 값 여러 줄 | description list, payment summary, item |
| 처음 설정·여러 단계 | stepper, onboarding, wizard |
| 시간순 기록 | timeline, activity feed |
| 확인하고 승인 | approval card, confirmation |
| 많은 줄을 훑고 고르기 | data grid, list, inbox |

한 화면이 여러 조각이면 조각마다 따로 찾는다. 검색어는 영어 2~5단어. 「예쁜」「고급스러운」 같은 말은 검색어에 넣지 않고 그림을 보며 직접 거른다.

## 2. 찾는다

아래를 한 번에 같이 돌린다. 21st.dev 는 그림이 같이 와서 가장 먼저 본다.

| 사이트 | 찾는 법 | 그림 | 값 |
| --- | --- | --- | --- |
| 21st.dev | MCP `find`, `type: "component"`, 검색어 2~3개 | 결과에 같이 옴 | 찾기는 무료, 코드 받기는 하루 한도 있음 |
| ReUI | `curl -sL https://reui.io/llms-full.txt` 를 받아 `grep -iE` | 페이지를 열어 본다 | 기본 조각·예시는 무료, blocks 는 유료 |
| shadcn/ui | `npx -y shadcn@latest search @shadcn -q "<말>" -l 10` | 페이지를 열어 본다 | 무료 |
| blocks.so | `npx -y shadcn@latest search @blocks-so -q "<말>" -l 10` | 페이지를 열어 본다 | 무료 |
| shadcnblocks.com | `npx -y shadcn@latest search @shadcnblocks -q "<말>" -l 10` | 사이트가 자동 접속을 막음 | 유료가 섞여 있음 |

맞는 것이 없으면 shadcn 공식 목록에서 다른 곳을 찾는다.

```bash
curl -sL https://ui.shadcn.com/r/registries.json \
  | jq -r '.[] | select((.name+" "+.description) | test("<말>";"i")) | "\(.name) \(.homepage) \(.description)"'
```

나온 이름은 위와 똑같이 `shadcn search <@이름>` 으로 찾는다. 대화·AI 화면은 chatcn, 문서 화면은 docscn 처럼 한 분야만 다루는 곳이 더 잘 맞을 때가 많다.

ReUI 는 조각 페이지 주소 뒤에 `.md` 를 붙이면 언제 쓰고 언제 쓰지 말지가 글로 나온다.

## 3. 거른다

- **그림을 실제로 본 것만 남긴다.** 이름과 설명만 본 것은 빼거나 「그림 확인 안 됨」이라고 적는다
- 빌려 올 점을 한 문장으로 못 쓰면 뺀다. 「깔끔하다」는 빌려 올 점이 아니다. 「결정은 ✓, 묶음 제목 옆에 개수」가 빌려 올 점이다
- 실제 내용을 넣었을 때도 성립하는지 본다. 사진·큰 숫자·짧은 영어 낱말 덕에 좋아 보이는 것은 긴 한국어 문장에서 무너진다
- 색·글꼴은 빌리지 않는다. 구조와 동작만 빌리고 모양은 그 프로젝트의 디자인 규칙을 따른다
- 프로젝트에 같은 일을 하는 조각이 이미 있으면 그것을 첫 추천으로 둔다
- 유료는 유료라고 적는다

3개가 안 되면 있는 만큼만 낸다. 채우려고 안 맞는 것을 넣지 않는다.

## 4. 답

추천 하나를 맨 앞에 두고, 나머지는 표로 낸다.

| 참고 (링크) | 빌려 올 점 | 우리 화면 어디에 |
| --- | --- | --- |

- 링크는 그 조각의 소개 페이지로. 그림 파일 주소를 주지 않는다
- 21st 결과는 MCP `show` 로 모아 보여 줄 수 있다. 검색마다 부르지 말고 추린 뒤 한 번만
- 사용자가 자기 화면에 얹은 모습을 보고 싶어 하면 t3v 로 이어 간다. 안마다 참고 그림을 작게 붙이고 무엇을 빌렸는지 한 줄 적는다

## 알아둘 것

- 전제: 21st 는 MCP 서버가 붙어 있어야 한다. 나머지는 `npx`·`curl`·`jq` 만 있으면 된다
- `shadcn search` 는 느슨하게 찾는다. ReUI 에서 timeline 을 찾으면 635개가 나온다. 개수를 믿지 말고 앞의 10개만 본다. ReUI 는 `llms-full.txt` 를 grep 하는 쪽이 정확하다
- 21st 의 `find` 에 `type` 을 빼면 실제 회사 랜딩 페이지가 나온다. 앱 안의 조각이면 꼭 `component` 를 준다
- shadcnblocks.com 은 자동 접속에 429 확인 화면을 준다. 우회하지 말고 위의 `search` 만 쓴다
- 21st 코드 받기 한도는 답의 `next` 에 남은 횟수가 나온다. 고르기 전에는 쓰지 않는다
