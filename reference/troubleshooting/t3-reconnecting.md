# T3 Code에서 한 맥의 여러 대화가 동시에 Reconnecting으로 바뀔 때

2026-12-28 집 맥에서 원격 MacBook Pro에 연결한 사례. 두 기기 모두 T3 Code Nightly 0.1.14-nightly.20261201.5550을 사용했다.

## 먼저 확인할 것

집 맥의 T3에서 해당 기기의 **Details**를 펼쳐 **Route**, **Cause**, 재시도 시각을 확인한다. 여러 경로를 번갈아 시도하므로 한 번의 오류만으로 전체 연결 상태를 판단하기 어렵다.

| 관찰한 현상 | 의미와 다음 확인 |
| --- | --- |
| T3 Connect가 timeout이고 맥북 터널과 T3 Code는 Not checked | 릴레이 응답을 기다리다 중단됐다. 맥북이 꺼졌는지는 이 결과로 알 수 없다. Tailscale 주소로 직접 확인한다. |
| Tailscale HTTPS에서 T3 페이지가 HTTP 200으로 열림 | 서버까지 도달했다. 앱에 저장된 인증 정보가 유효한지는 별도로 확인한다. |
| 집 맥에 The environment credential is invalid, 같은 시각 맥북에 Session token expired | 접속 시각과 대상 기기가 일치하면 세션 만료를 의심하고 새로 페어링한다. |
| 에이전트가 원격 대화를 조회할 수 있지만 사이드바에는 Reconnecting 표시 | 에이전트와 데스크톱 앱의 연결 상태가 다를 수 있다. 집 맥의 앱 화면에서 복구를 검증한다. |

## 두 맥에서 원인 확인

1. 원격 맥북에서 `tailscale serve status`로 T3 서버에 연결된 HTTPS 주소를 찾는다. 집 맥에서 아래 명령으로 상태 코드와 페이지 제목을 확인한다. 직접 연결도 실패하면 Tailscale 연결과 Serve 설정부터 점검한다.

   ```sh
   curl -sS --max-time 5 -w '\nHTTP %{http_code}\n' 'https://<맥북의-Tailscale-호스트>/' | grep -Ei '<title>|^HTTP '
   ```

2. 두 맥에서 아래 명령을 실행해 최근 오류 시각을 비교한다. 로그가 교체됐다면 파일명 뒤에 .1, .2가 붙은 파일도 확인한다. Details의 Z 시각은 UTC다. 다른 기기의 만료 기록이 섞일 수 있다.

   ```sh
   python3 - <<'PY'
   import datetime, json, pathlib
   path = pathlib.Path.home() / ".t3/userdata/logs/server.trace.ndjson"
   with path.open() as lines:
       for line in lines:
           for error in ("The environment credential is invalid", "Session token expired"):
               if error in line:
                   event = json.loads(line)
                   at = datetime.datetime.fromtimestamp(int(event["startTimeUnixNano"]) / 1e9).astimezone()
                   print(at.isoformat(), event.get("name"), error)
   PY
   ```

## 세션이 만료됐을 때 복구

1. 원격 맥북에서 실행 중인 T3 서버에 대해 일회용 코드를 발급한다. 집 맥에서 해당 맥북으로 SSH 접속해 실행해도 된다.

   ```sh
   ~/.t3/bin/t3 pair --ttl 15m --label home-mac-reconnect
   ```

2. 집 맥의 T3 앱에서 환경 연결 화면을 열고 앞에서 확인한 Tailscale HTTPS 주소와 발급된 Token을 입력한다. 출력된 App link가 같은 HTTPS 주소를 가리키면 집 맥에서 그 링크로 T3 앱을 열어도 된다. localhost는 집 맥 자신을 가리키므로 원격 주소로 쓰지 않는다.
3. 일반 Pairing URL을 브라우저에서 열면 브라우저가 일회용 코드를 먼저 사용할 수 있다. 이미 사용했다면 새로 발급한다. 15분은 코드의 유효 시간이다. 토큰, QR, 링크는 채팅이나 저장소에 남기지 않는다.
4. 집 맥의 T3 사이드바에서 문제가 있던 대화들의 상태를 확인한다. 에이전트는 집 맥에서 아래 명령으로 각 대화 행의 접근성 이름을 확인할 수 있다. 대화 본문에도 Reconnecting이라는 단어가 남아 있을 수 있으므로 화면 전체의 단순 문자열 검색은 피한다.

   ```sh
   agent-desktop snapshot --app 'T3 Code (Nightly)'
   ```

이번에는 기존 기기를 삭제하거나 재부팅하지 않았다. 새 세션 연결 후 원격 요청이 성공했고 다섯 대화가 모두 Waiting으로 돌아왔다. Waiting은 작업 완료를 뜻하지 않는다. Tailscale을 통해 접속을 복구했으며 T3 Connect 릴레이 시간 초과의 원인은 확인하지 못했다.
