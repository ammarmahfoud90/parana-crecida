"""Smoke test the public confidence section using a local or deployed site."""
import os
import shutil
from playwright.sync_api import sync_playwright

base = os.environ["BASE_URL"].rstrip("/") + "/"
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which("google-chrome"))
    for width in (390, 1300):
        page = browser.new_page(viewport={"width":width,"height":900}, locale="es-AR")
        page.set_default_timeout(15000)
        page.goto(base+"index.html", wait_until="domcontentloaded")
        link = page.locator('.hero-actions a[href="flood.html#confianza"]')
        link.wait_for()
        page.screenshot(path=f"home-{width}.png")
        link.click()
        page.locator("#qcRows tr").first.wait_for()
        page.wait_for_function("document.querySelector('#qcRaster').naturalWidth>0")
        section = page.locator("#confianza")
        section.screenshot(path=f"confidence-{width}.png")
        assert section.evaluate("e=>e.scrollWidth<=e.clientWidth+1")
        assert page.locator("#qcRows tr").count()==3
        dates = page.locator("#qcDate option").evaluate_all("els=>els.map(e=>e.value)")
        assert len(dates)==6
        for day in dates:
            page.select_option("#qcDate", day)
            page.wait_for_function("""day=>{
                const img=document.getElementById('qcRaster');
                return img.src.includes(day) && img.complete && img.naturalWidth>0;
            }""",arg=day)
            assert day in page.locator("#qcTif").get_attribute("href")
            assert page.locator("#qcError").is_hidden()
        page.locator("button[data-lang=en]").first.click()
        page.wait_for_function("document.querySelector('#qcRows').textContent.includes('High')")
        print("Verified",width,"px, six maps, downloads and ES/EN")
        page.close()
    browser.close()
