import sys, subprocess, time
from playwright.sync_api import sync_playwright
root, data = sys.argv[1], sys.argv[2]
srv = subprocess.Popen([sys.executable,"-m","http.server","8768","--directory",root],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
time.sleep(1); errs=[]
def ok(t,c,x=""): print(("PASS " if c else "FAIL ")+t, x)
try:
  with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(**p.devices["iPhone 13"]); pg=ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.route("**/cdn.jsdelivr.net/**", lambda r: r.abort())
    pg.goto("http://localhost:8768/index.html"); pg.set_input_files("#fileIn", data); pg.wait_for_timeout(700)
    pg.evaluate("document.querySelectorAll('.toast').forEach(t=>t.style.visibility='hidden')")
    A=pg.locator("#tA").locator("xpath=ancestor::section[contains(@class,'panel')] | ancestor::div[contains(@class,'panel')]").first
    vis=lambda sel: pg.evaluate(f"(()=>{{const e=document.querySelector('{sel}');return !!e && e.getClientRects().length>0}})()")
    ok("보기 상태: 추가 버튼 숨김", not vis("#bAddA"))
    ok("보기 상태: 삭제 아이콘 숨김", not vis("#tA .xbtn"))
    ok("보기 상태: 분류칸 숨김", not vis('#tA select[data-f=cat]'))
    pg.locator("#tA").scroll_into_view_if_needed(); pg.evaluate("window.scrollTo(0, document.getElementById('tA').getBoundingClientRect().top + scrollY - 140)")
    pg.screenshot(path="/tmp/e_view.png")
    btn=pg.locator('[data-edit]').nth(0); btn.click(); pg.wait_for_timeout(200)
    ok("편집 전환 문구", btn.inner_text()=="저장", btn.inner_text())
    ok("편집 상태: 추가·삭제 보임", vis("#bAddA") and vis("#tA .xbtn"))
    pg.evaluate("window.scrollTo(0, document.getElementById('tA').getBoundingClientRect().top + scrollY - 140)")
    pg.screenshot(path="/tmp/e_edit.png")
    n0=pg.evaluate("DB.assets.length"); pg.click("#bAddA"); pg.wait_for_timeout(200)
    ok("자산 추가", pg.evaluate("DB.assets.length")==n0+1)
    pg.locator("#tA .xbtn").last.click(); pg.wait_for_timeout(200)
    ok("자산 삭제", pg.evaluate("DB.assets.length")==n0)
    ok("추가 후에도 편집 상태 유지", btn.inner_text()=="저장")
    btn.click(); ok("저장 → 보기", btn.inner_text()=="편집" and not vis("#bAddA"))
    # 부채·주식도 같은 동작
    pg.locator('[data-edit]').nth(1).click(); n1=pg.evaluate("DB.debts.length"); pg.click("#bAddD"); pg.locator("#tD .xbtn").last.click()
    ok("부채 추가·삭제", pg.evaluate("DB.debts.length")==n1)
    pg.click('button[data-p="p2"]'); pg.wait_for_timeout(300)
    pg.evaluate("window.scrollTo(0, document.getElementById('tH').getBoundingClientRect().top + scrollY - 140)")
    pg.screenshot(path="/tmp/e_hview.png")
    hb=pg.locator('#p2 [data-edit]').nth(0); hb.click(); n2=pg.evaluate("DB.holdings.length"); pg.click("#bAddH"); pg.wait_for_timeout(200)
    ok("종목 추가", pg.evaluate("DB.holdings.length")==n2+1)
    pg.locator("#tH .xbtn").last.click(); ok("종목 삭제", pg.evaluate("DB.holdings.length")==n2)
    # 아이콘 동일 여부: 삭제 아이콘 배경색이 세 표 모두 같음
    cols=pg.evaluate("['#tA','#tD','#tH'].map(s=>{const e=document.querySelector(s+' .xbtn');return e?getComputedStyle(e).backgroundColor:null})")
    ok("삭제 아이콘 통일", len(set(cols))==1, cols)
    adds=pg.evaluate("['#bAddA','#bAddD','#bAddH','#bAddEvt'].map(s=>getComputedStyle(document.querySelector(s+' i')).backgroundColor)")
    ok("추가 아이콘 통일", len(set(adds))==1, adds)
    b.close()
finally: srv.terminate()
print("pageerrors", errs)
