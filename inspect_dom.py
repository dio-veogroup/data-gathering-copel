#!/usr/bin/env python3
"""Quick DOM inspector — dumps all form elements at each step."""

import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager

URL = "https://www.copel.com/site/copel-distribuicao/troca-de-titularidade/"


def create_driver():
    opts = Options()
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--window-size=1920,1080")
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=opts)


def dump_inputs(driver, label):
    print(f"\n{'='*60}")
    print(f"  DOM DUMP: {label}")
    print(f"{'='*60}")

    # Check for iframes
    iframes = driver.find_elements(By.TAG_NAME, "iframe")
    print(f"\n  Iframes found: {len(iframes)}")
    for i, iframe in enumerate(iframes):
        src = iframe.get_attribute("src") or "(no src)"
        displayed = iframe.is_displayed()
        print(f"    [{i}] src={src[:80]}  displayed={displayed}")

    # All inputs
    inputs = driver.find_elements(By.TAG_NAME, "input")
    print(f"\n  Inputs found: {len(inputs)}")
    for inp in inputs:
        iid = inp.get_attribute("id") or ""
        name = inp.get_attribute("name") or ""
        itype = inp.get_attribute("type") or ""
        val = inp.get_attribute("value") or ""
        displayed = inp.is_displayed()
        enabled = inp.is_enabled()
        placeholder = inp.get_attribute("placeholder") or ""
        print(f"    id={iid:40s} name={name:40s} type={itype:10s} displayed={displayed} enabled={enabled} placeholder={placeholder:20s} value={val[:30]}")

    # All buttons
    buttons = driver.find_elements(By.CSS_SELECTOR, "button, input[type='submit'], a.btn, a[class*='btn']")
    print(f"\n  Buttons found: {len(buttons)}")
    for btn in buttons:
        bid = btn.get_attribute("id") or ""
        text = btn.text.strip()[:40]
        displayed = btn.is_displayed()
        print(f"    id={bid:40s} text={text:40s} displayed={displayed}")

    # All labels
    labels = driver.find_elements(By.TAG_NAME, "label")
    print(f"\n  Labels found: {len(labels)}")
    for lbl in labels:
        lid = lbl.get_attribute("for") or ""
        text = lbl.text.strip()[:50]
        displayed = lbl.is_displayed()
        if displayed and text:
            print(f"    for={lid:40s} text={text}")

    # All select elements
    selects = driver.find_elements(By.TAG_NAME, "select")
    print(f"\n  Selects found: {len(selects)}")
    for sel in selects:
        sid = sel.get_attribute("id") or ""
        name = sel.get_attribute("name") or ""
        displayed = sel.is_displayed()
        print(f"    id={sid:40s} name={name:40s} displayed={displayed}")

    # Radio buttons specifically
    radios = driver.find_elements(By.CSS_SELECTOR, "input[type='radio']")
    print(f"\n  Radio buttons found: {len(radios)}")
    for r in radios:
        rid = r.get_attribute("id") or ""
        name = r.get_attribute("name") or ""
        val = r.get_attribute("value") or ""
        checked = r.is_selected()
        displayed = r.is_displayed()
        print(f"    id={rid:40s} name={name:30s} value={val:15s} checked={checked} displayed={displayed}")

    print(f"{'='*60}\n")


def main():
    driver = create_driver()

    print("[1] Navigating...")
    driver.get(URL)
    time.sleep(5)

    # Check iframe situation
    iframes = driver.find_elements(By.TAG_NAME, "iframe")
    in_iframe = False
    for iframe in iframes:
        src = iframe.get_attribute("src") or ""
        if ("paveweb" in src or "trocaTitularidade" in src) and iframe.is_displayed():
            print(f"[*] Switching to iframe: {src[:80]}")
            driver.switch_to.frame(iframe)
            in_iframe = True
            break

    dump_inputs(driver, "STEP 1: CAPTCHA PAGE")

    input("\n>>> Solve captcha + click Avançar, then press ENTER: ")

    if in_iframe:
        driver.switch_to.default_content()
        time.sleep(1)
        for iframe in driver.find_elements(By.TAG_NAME, "iframe"):
            src = iframe.get_attribute("src") or ""
            if ("paveweb" in src or "trocaTitularidade" in src) and iframe.is_displayed():
                driver.switch_to.frame(iframe)
                break

    time.sleep(2)
    dump_inputs(driver, "STEP 2: TERMS PAGE")

    input("\n>>> Click Avançar on terms page, then press ENTER: ")

    if in_iframe:
        driver.switch_to.default_content()
        time.sleep(1)
        for iframe in driver.find_elements(By.TAG_NAME, "iframe"):
            src = iframe.get_attribute("src") or ""
            if ("paveweb" in src or "trocaTitularidade" in src) and iframe.is_displayed():
                driver.switch_to.frame(iframe)
                break

    time.sleep(2)
    dump_inputs(driver, "STEP 3: FORM 1 - INFORMAÇÕES DO SOLICITANTE")

    input("\n>>> Fill form 1 + click Avançar, then press ENTER: ")

    if in_iframe:
        driver.switch_to.default_content()
        time.sleep(1)
        for iframe in driver.find_elements(By.TAG_NAME, "iframe"):
            src = iframe.get_attribute("src") or ""
            if ("paveweb" in src or "trocaTitularidade" in src) and iframe.is_displayed():
                driver.switch_to.frame(iframe)
                break

    time.sleep(2)
    dump_inputs(driver, "STEP 4: FORM 2 - BEFORE SELECTING JURÍDICA")

    input("\n>>> Select 'Jurídica' in the browser, then press ENTER: ")
    time.sleep(3)
    dump_inputs(driver, "STEP 4b: FORM 2 - AFTER SELECTING JURÍDICA")

    input("\n>>> Fill CNPJ fields + select Isento + click Avançar, then press ENTER: ")

    if in_iframe:
        driver.switch_to.default_content()
        time.sleep(1)
        for iframe in driver.find_elements(By.TAG_NAME, "iframe"):
            src = iframe.get_attribute("src") or ""
            if ("paveweb" in src or "trocaTitularidade" in src) and iframe.is_displayed():
                driver.switch_to.frame(iframe)
                break

    time.sleep(5)
    dump_inputs(driver, "STEP 5: BILLS LIST PAGE")
    dump_structure(driver, "STEP 5: BILLS LIST - STRUCTURE")

    input("\n>>> Expand ONE bill row (click on it), then press ENTER: ")
    time.sleep(2)
    dump_structure(driver, "STEP 6: EXPANDED BILL")

    input("\n>>> Click the barcode/action button on an invoice, then press ENTER: ")
    time.sleep(2)
    dump_structure(driver, "STEP 7: BARCODE MODAL")

    input("\n>>> Press ENTER to close: ")
    driver.quit()


def dump_structure(driver, label):
    """Dump structural elements: accordion, tables, dialogs, divs with roles."""
    print(f"\n{'='*60}")
    print(f"  STRUCTURE DUMP: {label}")
    print(f"{'='*60}")

    # Accordion headers
    for sel_name, sel in [
        ("div.ui-accordion-header", "div.ui-accordion-header"),
        ("h3.ui-accordion-header", "h3.ui-accordion-header"),
        ("[role='tab']", "[role='tab']"),
        (".ui-accordion-header", ".ui-accordion-header"),
    ]:
        els = driver.find_elements(By.CSS_SELECTOR, sel)
        if els:
            print(f"\n  Accordion headers ({sel_name}): {len(els)}")
            for i, el in enumerate(els[:5]):  # first 5 only
                eid = el.get_attribute("id") or ""
                cls = el.get_attribute("class") or ""
                text = el.text.strip()[:60]
                displayed = el.is_displayed()
                aria = el.get_attribute("aria-expanded") or ""
                print(f"    [{i}] id={eid:30s} class={cls[:40]:40s} aria-expanded={aria:5s} displayed={displayed} text={text}")
            break

    # Accordion content panels
    for sel_name, sel in [
        ("div.ui-accordion-content", "div.ui-accordion-content"),
        ("[role='tabpanel']", "[role='tabpanel']"),
    ]:
        els = driver.find_elements(By.CSS_SELECTOR, sel)
        if els:
            print(f"\n  Accordion panels ({sel_name}): {len(els)}")
            for i, el in enumerate(els[:5]):
                eid = el.get_attribute("id") or ""
                displayed = el.is_displayed()
                style = el.get_attribute("style") or ""
                text_preview = el.text.strip()[:80] if displayed else "(hidden)"
                print(f"    [{i}] id={eid:30s} displayed={displayed} style={style[:40]:40s} text={text_preview}")
            break

    # Tables
    tables = driver.find_elements(By.TAG_NAME, "table")
    visible_tables = [t for t in tables if t.is_displayed()]
    print(f"\n  Visible tables: {len(visible_tables)}")
    for i, t in enumerate(visible_tables):
        tid = t.get_attribute("id") or ""
        cls = t.get_attribute("class") or ""
        # Get headers
        ths = t.find_elements(By.TAG_NAME, "th")
        th_texts = [th.text.strip() for th in ths if th.text.strip()]
        # Get row count
        trs = t.find_elements(By.TAG_NAME, "tr")
        print(f"    [{i}] id={tid:30s} class={cls[:40]:40s} rows={len(trs)} headers={th_texts}")
        # First data row detail
        if len(trs) > 1:
            tds = trs[1].find_elements(By.TAG_NAME, "td")
            td_texts = [td.text.strip()[:25] for td in tds]
            print(f"         first_row_cells: {td_texts}")
            # Check for clickable elements in last cell (barcode)
            if tds:
                last_td = tds[-1]
                clickables = last_td.find_elements(By.CSS_SELECTOR, "a, button, img, span, [onclick]")
                for c in clickables:
                    cid = c.get_attribute("id") or ""
                    ctag = c.tag_name
                    cls = c.get_attribute("class") or ""
                    onclick = c.get_attribute("onclick") or ""
                    print(f"         barcode_el: tag={ctag} id={cid:30s} class={cls[:30]:30s} onclick={onclick[:50]}")

    # Dialogs / Modals
    for sel_name, sel in [
        ("div.ui-dialog", "div.ui-dialog"),
        ("[role='dialog']", "[role='dialog']"),
        (".ui-dialog", ".ui-dialog"),
    ]:
        els = driver.find_elements(By.CSS_SELECTOR, sel)
        if els:
            print(f"\n  Dialogs ({sel_name}): {len(els)}")
            for i, el in enumerate(els):
                eid = el.get_attribute("id") or ""
                displayed = el.is_displayed()
                text = el.text.strip()[:200] if displayed else "(hidden)"
                # Find close buttons
                close_btns = el.find_elements(By.CSS_SELECTOR, "a.ui-dialog-titlebar-close, button, a[class*='close']")
                close_ids = [b.get_attribute("id") or b.text.strip()[:20] for b in close_btns]
                # Find all spans/labels inside
                spans = el.find_elements(By.CSS_SELECTOR, "span, td, label")
                span_texts = [s.text.strip() for s in spans if s.text.strip() and s.is_displayed()][:15]
                print(f"    [{i}] id={eid:30s} displayed={displayed}")
                print(f"         close_btns={close_ids}")
                print(f"         content_items={span_texts}")
                print(f"         full_text={text}")
            break

    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
