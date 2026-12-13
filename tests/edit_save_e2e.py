# 편집 → 저장/취소 동작 검증 (iPhone 13 화면, 초기데이터 불러온 상태)
import sys, subprocess, time
from playwright.sync_api import sync_playwright
root, data = sys.argv[1], sys.argv[2]
srv = subprocess.Popen([sys.executable,"-m","http.server","8769","--directory",root],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
time.sleep(1); errs=[]; bad=0; n=0
def ok(t,c,x=""):
  global bad,n; n+=1; bad+= (not c); print(("PASS " if c else "FAIL ")+t, x)
try:
  with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(**p.devices["iPhone 13"]); pg=ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.route("**/cdn.jsdelivr.net/**", lambda r: r.abort())
    pg.goto("http://localhost:8769/index.html"); pg.set_input_files("#fileIn", data); pg.wait_for_timeout(800)
    saved=lambda js: pg.evaluate("(()=>{const d=SYNC.loadLocal();return "+js+"})()")
    eA=pg.locator('#p1 [data-edit]').nth(0); cA=pg.locator('#p1 [data-edcancel]').nth(0)
    n0=pg.evaluate("DB.assets.length"); park0=saved("d.assets.find(a=>a.id==='a1').amount")
    # 1. 편집 중 수정은 기기에 저장되지 않음
    eA.click(); ok("편집 시작 → 버튼 '저장'", eA.inner_text()=="저장")
    ok("취소 버튼 보임", cA.is_visible())
    f=pg.locator('#tA [data-f=amount][data-id=a1]'); f.click(); f.fill("999"); pg.wait_for_timeout(500)
    ok("화면에는 즉시 반영", pg.evaluate("DB.assets.find(a=>a.id==='a1').amount")==999)
    ok("기기 저장은 보류", saved("d.assets.find(a=>a.id==='a1').amount")==park0)
    pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); pg.wait_for_timeout(300)
    ok("앱 전환해도 보류", saved("d.assets.find(a=>a.id==='a1').amount")==park0)
    # 2. 취소 → 되돌림
    pg.click("#bAddA"); pg.locator("#tA .xbtn").first.click(); pg.wait_for_timeout(200)
    cA.click(); pg.wait_for_timeout(300)
    ok("취소: 금액 원복", pg.evaluate("DB.assets.find(a=>a.id==='a1').amount")==park0)
    ok("취소: 추가·삭제 원복", pg.evaluate("DB.assets.length")==n0 and pg.evaluate("DB.assets[0].id")=="a1")
    ok("취소 후 보기 상태", eA.inner_text()=="편집" and not cA.is_visible())
    ok("취소 후 화면 금액 원복", "607" in pg.locator('#tA td[data-conv=a1]').inner_text())
    # 3. 저장 → 반영
    eA.click(); pg.locator('#tA tr:has([data-id=a9]) .xbtn').click(); pg.wait_for_timeout(200)
    ok("저장 전 기기에는 남아 있음", saved("d.assets.some(a=>a.id==='a9')"))
    eA.click(); pg.wait_for_timeout(300)
    ok("저장: 삭제 반영", not saved("d.assets.some(a=>a.id==='a9')") and pg.evaluate("DB.assets.length")==n0-1)
    ok("저장 후 보기 상태", eA.inner_text()=="편집")
    # 4. 부채·종목도 같은 방식
    eD=pg.locator('#p1 [data-edit]').nth(1); cD=pg.locator('#p1 [data-edcancel]').nth(1)
    d0=pg.evaluate("DB.debts.length"); eD.click(); pg.click("#bAddD"); cD.click()
    ok("부채 추가 후 취소", pg.evaluate("DB.debts.length")==d0)
    pg.click('button[data-p="p2"]'); pg.wait_for_timeout(300)
    eH=pg.locator('#p2 [data-edit]').nth(0); cH=pg.locator('#p2 [data-edcancel]').nth(0)
    h0=pg.evaluate("DB.holdings.length"); eH.click(); pg.locator("#tH .xbtn").first.click(); cH.click(); pg.wait_for_timeout(200)
    ok("종목 삭제 후 취소", pg.evaluate("DB.holdings.length")==h0 and pg.evaluate("DB.holdings[0].ticker")=="VOO")
    eH.click(); pg.locator("#tH .xbtn").last.click(); eH.click(); pg.wait_for_timeout(300)
    ok("종목 삭제 후 저장", saved("d.holdings.length")==h0-1)
    # 5. 편집 밖 입력(환율)은 평소처럼 자동 저장
    pg.click('button[data-p="p1"]'); fx=pg.locator("#fx"); fx.click(); fx.fill("1317"); pg.locator("body").click(position={"x":5,"y":400}); pg.wait_for_timeout(600)
    ok("편집 밖 환율은 자동 저장", saved("d.fx")==1317, saved("d.fx"))
    b.close()
finally: srv.terminate()
print("pageerrors", errs); print(f"{n}건 중 실패 {bad}")
