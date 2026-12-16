/**
 * 이야기가 움직이는 미술관 — Google 시트 저장 템플릿 (Google Apps Script)
 *
 * 사용법
 *  1. 구글 드라이브에서 새 Google 스프레드시트를 만들고 이름을 정합니다 (예: 미술관 소원·이야기).
 *  2. 메뉴 [확장 프로그램] → [Apps Script] 에서 이 파일 내용을 그대로 붙여 넣습니다.
 *  3. 오른쪽 위 [배포] → [새 배포] → 유형 선택 [웹 앱].
 *     - 설명: story-museum
 *     - 다음 사용자로 실행: 나
 *     - 액세스 권한이 있는 사용자: 모든 사용자 (로그인 없이 저장해야 하므로)
 *  4. [배포] 후 나오는 웹 앱 URL (https://script.google.com/macros/s/.../exec) 을 복사해
 *     저장소의 js/config.js 에 있는 APPS_SCRIPT_URL 에 붙여 넣습니다.
 *
 * 브라우저는 CORS 프리플라이트를 피하려고 Content-Type: text/plain 으로 POST 합니다.
 * 데이터 종류: type = 'wish' (소원) | 'story' (녹음·메모 스토리북 도장)
 */
const SHEET_WISHES = '소원';
const SHEET_STORIES = '이야기';

function getSheet_(name, headers) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName(name);
  if (!sh) {
    sh = ss.insertSheet(name);
    sh.appendRow(headers);
    sh.setFrozenRows(1);
  }
  return sh;
}

function doPost(e) {
  try {
    const raw = (e && e.postData && e.postData.contents) || '{}';
    const data = JSON.parse(raw);
    const tz = Session.getScriptTimeZone() || 'Asia/Shanghai';
    const now = new Date();
    if (data.type === 'wish') {
      const sh = getSheet_(SHEET_WISHES, ['시각', '소원', '던진 보석 수', 'id']);
      sh.appendRow([data.ts ? new Date(data.ts) : now, data.text || '', data.gems || 0, data.id || '']);
    } else if (data.type === 'story') {
      const sh = getSheet_(SHEET_STORIES, ['시각', '작품ID', '제목', '메모', '도장', '녹음 있음', '녹음 파일 링크', 'id']);
      let link = '';
      if (data.audio && /^data:audio\//.test(data.audio)) {
        try {
          const parts = data.audio.split(',');
          const meta = parts[0];
          const mime = (meta.match(/data:(audio\/[^;]+)/) || [])[1] || 'audio/webm';
          const ext = mime.indexOf('wav') >= 0 ? 'wav' : (mime.indexOf('mp4') >= 0 || mime.indexOf('mpeg') >= 0 ? 'mp4' : 'webm');
          const blob = Utilities.newBlob(Utilities.base64Decode(parts[1]), mime, `${data.id || 'story'}.${ext}`);
          const folderName = '미술관 이야기 녹음';
          const it = DriveApp.getFoldersByName(folderName);
          const folder = it.hasNext() ? it.next() : DriveApp.createFolder(folderName);
          const file = folder.createFile(blob);
          file.setSharing(DriveApp.Access.ANYONE_WITH_LINK, DriveApp.Permission.VIEW);
          link = file.getUrl();
        } catch (err) {
          link = '(업로드 실패: ' + err.message + ')';
        }
      }
      const sh = getSheet_(SHEET_STORIES, ['시각', '작품ID', '제목', '메모', '도장', '녹음 있음', '녹음 파일 링크', 'id']);
      sh.appendRow([data.ts ? new Date(data.ts) : now, data.artId || '', data.title || '', data.memo || '', data.stamp ? '📖' : '', data.hasAudio ? 'Y' : 'N', link, data.id || '']);
    } else {
      return json_({ ok: false, error: 'unknown type' });
    }
    return json_({ ok: true, tz: tz });
  } catch (err) {
    return json_({ ok: false, error: String(err && err.message || err) });
  }
}

function doGet() {
  return json_({ ok: true, service: 'story-museum', time: new Date().toISOString() });
}

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}
