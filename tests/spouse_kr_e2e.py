# 와이프 탭 · 국내주식 종목별 입력 · 가족 합계 · 편집 범위 분리 검증
import sys, subprocess, time
from playwright.sync_api import sync_playwright
root, data = sys.argv[1], sys.argv[2]; shots = sys.argv[3] if len(sys.argv) > 3 else None
srv = subprocess.Popen([sys.executable,"-m","http.server","8771","--directory",root],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
time.sleep(1); errs=[]; bad=0; n=0
def ok(t,c,x=""):
  global bad,n; n+=1; bad+=(not c); print(("PASS " if c else "FAIL ")+t, x)
def fill(pg, sel, v):
  el=pg.locator(sel); el.click(); el.fill(str(v)); el.dispatch_event("input")
try:
  with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_context(**p.devices["iPhone 13"]).new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.route("**/cdn.jsdelivr.net/**", lambda r: r.abort())
    pg.goto("http://localhost:8771/index.html"); pg.set_input_files("#fileIn", data); pg.wait_for_timeout(800)
    ev=pg.evaluate
    net0=ev("totals(DB).net"); ok("기존 데이터 그대로 (소유자 기본값 '나', 시장 기본값 '미국')", ev("DB.holdings.every(h=>h.owner==='me'&&h.market==='US') && DB.assets.every(a=>a.owner==='me')"))
    ok("기존 순자산 유지 36,061.75", abs(net0-36061.75)<0.01, net0)
    # 내 국내주식
    pg.click('button[data-p="p2"]'); pg.wait_for_timeout(200)
    eK=pg.locator('#p2 [data-edit]').nth(1); eK.click(); pg.click("#bAddK"); pg.wait_for_timeout(150)
    hid=ev("DB.holdings[DB.holdings.length-1].id")
    fill(pg, f'#tK [data-id={hid}][data-f=ticker]', "삼성전자"); fill(pg, f'#tK [data-id={hid}][data-f=shares]', 3)
    fill(pg, f'#tK [data-id={hid}][data-f=price]', 180000); fill(pg, f'#tK [data-id={hid}][data-f=avgKRW]', 257833)
    eK.click(); pg.wait_for_timeout(300)
    h=ev(f"DB.holdings.find(x=>x.id==='{hid}')")
    ok("국내주식 저장(나·국내)", h["owner"]=="me" and h["market"]=="KR" and h["shares"]==3, h)
    ok("국내 평가 = 3×180,000 = 54만원(환율 무관)", ev(f"valueKRW(DB.holdings.find(x=>x.id==='{hid}'), DB.fx)")==540000)
    ok("국내 손익 = 54만 − 77.35만", round(ev(f"gainKRW(DB.holdings.find(x=>x.id==='{hid}'), DB.fx)"))==540000-773499)
    ok("주식 탭 요약에 국내 포함", "국내 1종목" in pg.locator("#hValS").inner_text(), pg.locator("#hValS").inner_text())
    ok("국내주식은 양도세 계산 제외", "미국주식 보유 손익" in pg.locator("#tAll").inner_text())
    # 와이프
    pg.click('button[data-p="p6"]'); pg.wait_for_timeout(200)
    ok("와이프 탭 열림", ev("document.getElementById('p6').classList.contains('on')"))
    E=lambda i: pg.locator('#p6 [data-edit]').nth(i)
    E(0).click(); pg.click("#bAddWH"); pg.wait_for_timeout(150); w1=ev("DB.holdings[DB.holdings.length-1].id")
    fill(pg, f'#tWH [data-id={w1}][data-f=ticker]', "AAPL"); fill(pg, f'#tWH [data-id={w1}][data-f=shares]', 2)
    fill(pg, f'#tWH [data-id={w1}][data-f=price]', 200); fill(pg, f'#tWH [data-id={w1}][data-f=costKRW]', 500000); E(0).click()
    E(1).click(); pg.click("#bAddWK"); pg.wait_for_timeout(150); w2=ev("DB.holdings[DB.holdings.length-1].id")
    fill(pg, f'#tWK [data-id={w2}][data-f=ticker]', "카카오"); fill(pg, f'#tWK [data-id={w2}][data-f=shares]', 10)
    fill(pg, f'#tWK [data-id={w2}][data-f=price]', 40000); fill(pg, f'#tWK [data-id={w2}][data-f=avgKRW]', 50000); E(1).click()
    E(2).click(); pg.click("#bAddW"); pg.wait_for_timeout(150); w3=ev("DB.assets[DB.assets.length-1].id")
    fill(pg, f'#tW [data-id={w3}][data-f=amount]', 300); E(2).click(); pg.wait_for_timeout(300)
    ok("와이프 항목 소유자", ev(f"DB.holdings.find(x=>x.id==='{w1}').owner==='spouse' && DB.holdings.find(x=>x.id==='{w2}').market==='KR' && DB.assets.find(x=>x.id==='{w3}').owner==='spouse'"))
    sp=ev("ownerTotals(DB).spouse.assets"); exp=2*200*1327.5/1e4+40+300
    ok("와이프 합계 = AAPL 53.1 + 카카오 40 + 청약 300", abs(sp-exp)<1e-6, sp)
    ok("와이프 탭 요약 393만원", pg.locator("#wTot").inner_text().startswith("393"), pg.locator("#wTot").inner_text())
    fill(pg, "#taxRealizedW", 3000000); pg.wait_for_timeout(200)
    ok("와이프 양도세 (300만−250만)×22% = 110,000원", pg.locator("#wTax").inner_text()=="110,000원", pg.locator("#wTax").inner_text())
    ok("내 양도세는 그대로", pg.evaluate("DB.tax.realized")==5732933)
    # 가족 합계
    t=ev("totals(DB)"); o=ev("ownerTotals(DB)")
    ok("가족 = 나 + 와이프", abs(o["me"]["net"]+o["spouse"]["net"]-t["net"])<1e-6, t["net"])
    ok("가족 순자산 증가분 = 국내 54 + 와이프 393.1", abs(t["net"]-net0-(54+exp))<1e-6, t["net"]-net0)
    ok("달러 노출은 미국주식만", abs(ev("metrics(DB,0).usdAmount") - (ev("holdingsManwon(DB.holdings.filter(h=>h.market!=='KR'),DB.fx)") + 0))<1e-6)
    pg.click('button[data-p="p1"]'); pg.wait_for_timeout(200)
    ok("현황 상단에 나·와이프 표시", "와이프" in pg.locator("#kNetS").inner_text(), pg.locator("#kNetS").inner_text())
    ok("현황 자산에 와이프 줄", pg.locator('#tA [data-hold=spouse]').count()==1 and pg.locator('#tA [data-hold=meKR]').count()==1)
    ok("총자산(가족) 줄 = 상단 총자산", pg.locator('#tA [data-total=assets]').inner_text().replace(" ","") in pg.locator("#kAst").inner_text().replace(" ",""), pg.locator('#tA [data-total=assets]').inner_text())
    if shots: pg.screenshot(path=shots+"/s_p1.png")
    # 편집 범위 분리: 내 미국 편집 중 + 와이프 미국 추가 후 취소 → 내 편집은 살아 있음
    pg.click('button[data-p="p2"]'); eH=pg.locator('#p2 [data-edit]').nth(0); eH.click()
    fill(pg, '#tH [data-id=h1][data-f=shares]', 99)
    pg.click('button[data-p="p6"]'); E(0).click(); pg.click("#bAddWH"); pg.locator('#p6 [data-edcancel]').nth(0).click(); pg.wait_for_timeout(200)
    ok("와이프 취소: 와이프 추가만 취소", ev("DB.holdings.filter(h=>h.owner==='spouse'&&h.market==='US').length")==1)
    ok("와이프 취소해도 내 미국 편집 유지", ev("DB.holdings.find(h=>h.id==='h1').shares")==99)
    pg.click('button[data-p="p2"]'); eH.click(); pg.wait_for_timeout(300)
    ok("내 미국 저장 반영", ev("SYNC.loadLocal().holdings.find(h=>h.id==='h1').shares")==99)
    if shots:
      pg.click('button[data-p="p6"]'); pg.wait_for_timeout(300); pg.evaluate("window.scrollTo(0,0)"); pg.screenshot(path=shots+"/s_p6.png", full_page=True)
    # 재시작 후 유지
    pg.reload(); pg.wait_for_timeout(800)
    ok("새로고침 후 유지", ev("DB.holdings.some(h=>h.market==='KR'&&h.owner==='spouse') && DB.tax.spouseRealized===3000000"))
    b.close()
finally: srv.terminate()
print("pageerrors", errs); print(f"{n}건 중 실패 {bad}")
