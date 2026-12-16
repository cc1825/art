# Google 시트 저장 연결 (Apps Script)

미술관은 로그인 없이 기기 `localStorage`에 소원·이야기 녹음·스토리북 도장을 저장합니다.
여러 기기에서 모아 보려면 아래 두 단계만 하면 됩니다.

1. Google 스프레드시트를 새로 만들고 → `확장 프로그램` → `Apps Script` 에 `Code.gs` 내용을 붙여 넣습니다.
2. `배포` → `새 배포` → 유형 `웹 앱`:
   - 다음 사용자로 실행: **나**
   - 액세스 권한이 있는 사용자: **모든 사용자**
   - 배포 후 나온 `https://script.google.com/macros/s/.../exec` 주소를 복사합니다.
3. 저장소의 `js/config.js` 에서
   ```js
   export const APPS_SCRIPT_URL = 'https://script.google.com/macros/s/.../exec';
   ```
   로 바꾸면, 이후 소원과 이야기를 저장할 때마다 자동으로 `소원`·`이야기` 시트에 한 줄씩 쌓입니다.
   (녹음이 있으면 Drive의 `미술관 이야기 녹음` 폴더에 올리고 링크를 시트에 남깁니다.)

- `APPS_SCRIPT_URL`이 비어 있으면 전송은 생기지 않고 기기 저장만 합니다.
- 브라우저는 프리플라이트를 피하려고 `Content-Type: text/plain`으로 POST합니다.
