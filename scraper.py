#!/usr/bin/env python3
"""Copel Bill Scraper — extracts invoice data from Troca de Titularidade portal.

Usage:
    python scraper.py --range 1-100      # Scrape UC entries 1 through 100
    python scraper.py --range 101-200    # Scrape UC entries 101 through 200
    python scraper.py                    # Scrape all entries

Each invocation writes to its own CSV file (e.g., output_1_100.csv).
Data is flushed after each UC, so nothing is lost on failure.
"""

import argparse
import csv
import logging
import sys
import time
import re

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    ElementClickInterceptedException,
    StaleElementReferenceException,
)
from webdriver_manager.chrome import ChromeDriverManager

URL = "https://www.copel.com/site/copel-distribuicao/troca-de-titularidade/"
MODAL_ID = "dialogDocumentoPagador"
SHORT_WAIT = 10

CSV_COLUMNS = [
    "uc_number", "uc_full", "address", "endereco_full",
    "N° da fatura", "Situação", "Referência", "Vencimento",
    "Dias em atraso", "Valor", "linha_digitavel",
]


def setup_logging(label):
    logger = logging.getLogger("copel")
    logger.setLevel(logging.DEBUG)
    fh = logging.FileHandler(f"scraper_{label}.log", mode="w", encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S")
    fh.setFormatter(fmt)
    ch.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(fh)
    logger.addHandler(ch)
    return logger


def create_driver():
    opts = Options()
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--window-size=1920,1080")
    opts.add_argument("--lang=pt-BR")
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=opts)


def safe_click(driver, el):
    try:
        el.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", el)


def ensure_iframe(driver):
    try:
        driver.switch_to.default_content()
        for iframe in driver.find_elements(By.TAG_NAME, "iframe"):
            src = iframe.get_attribute("src") or ""
            if ("paveweb" in src or "trocaTitularidade" in src) and iframe.is_displayed():
                driver.switch_to.frame(iframe)
                return True
    except Exception:
        pass
    return False


def parse_header(text):
    parts = text.split(" - ", 1)
    return parts[0].strip(), (parts[1].strip() if len(parts) > 1 else "")


def extract_modal(driver, log):
    data = {}
    try:
        modal = WebDriverWait(driver, SHORT_WAIT).until(
            EC.visibility_of_element_located((By.ID, MODAL_ID))
        )
    except TimeoutException:
        log.warning("              Modal did not appear")
        return data

    lines = modal.text.split("\n")
    for idx, line in enumerate(lines):
        s = line.strip()
        if s == "Unidade Consumidora:" and idx + 1 < len(lines) and "uc_full" not in data:
            data["uc_full"] = lines[idx + 1].strip()
        elif s == "Endereço:" and idx + 1 < len(lines) and "endereco_full" not in data:
            data["endereco_full"] = lines[idx + 1].strip()
        elif "Linha Digitável:" in s and idx + 1 < len(lines) and "linha_digitavel" not in data:
            data["linha_digitavel"] = lines[idx + 1].strip()

    if "linha_digitavel" not in data:
        match = re.search(r"Linha Digit[áa]vel:\s*\n?\s*([\d.\s]+)", modal.text)
        if match:
            data["linha_digitavel"] = match.group(1).strip()

    # Close modal — X button only (j_idt226 is Print!)
    try:
        modal_el = driver.find_element(By.ID, MODAL_ID)
        close_x = modal_el.find_element(By.CSS_SELECTOR, "a.ui-dialog-titlebar-close")
        safe_click(driver, close_x)
    except Exception:
        driver.execute_script(
            f"var m=document.getElementById('{MODAL_ID}'); if(m) m.style.display='none';"
            "if(document.querySelector('.ui-widget-overlay')) "
            "document.querySelector('.ui-widget-overlay').style.display='none';"
        )
    time.sleep(1)
    return data


class CsvWriter:
    """Incremental CSV writer — flushes after each row."""

    def __init__(self, path):
        self.path = path
        self.file = open(path, "w", newline="", encoding="utf-8")
        self.writer = csv.DictWriter(self.file, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        self.writer.writeheader()
        self.file.flush()
        self.count = 0

    def write(self, row):
        self.writer.writerow(row)
        self.file.flush()
        self.count += 1

    def close(self):
        self.file.close()


def scrape_bills(driver, log, csv_out, start, end):
    log.info("Scraping bill data...")
    time.sleep(2)

    headers = driver.find_elements(By.CSS_SELECTOR, "div.ui-accordion-header")
    total = len(headers)
    log.info(f"Found {total} UC entries. Processing range {start}-{end}.")

    # Clamp range
    actual_start = max(start - 1, 0)  # convert to 0-indexed
    actual_end = min(end, total)

    for i in range(actual_start, actual_end):
        # Re-fetch to avoid stale refs
        headers = driver.find_elements(By.CSS_SELECTOR, "div.ui-accordion-header")
        panels = driver.find_elements(By.CSS_SELECTOR, "div.ui-accordion-content")

        if i >= len(headers):
            break

        header = headers[i]
        uc, addr = parse_header(header.text.strip())
        log.info(f"  [{i+1}/{total}] UC: {uc} — {addr[:45]}")

        # Expand if needed
        if header.get_attribute("aria-expanded") != "true":
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", header)
            time.sleep(0.3)
            safe_click(driver, header)
            time.sleep(2)
            panels = driver.find_elements(By.CSS_SELECTOR, "div.ui-accordion-content")

        panel = panels[i] if i < len(panels) else None
        if not panel or not panel.is_displayed():
            log.warning(f"    Panel not visible for {uc}")
            csv_out.write({"uc_number": uc, "address": addr})
            continue

        tables = panel.find_elements(By.TAG_NAME, "table")
        if not tables:
            csv_out.write({"uc_number": uc, "address": addr})
            continue

        table = tables[0]
        col_names = [th.text.strip() for th in table.find_elements(By.TAG_NAME, "th") if th.text.strip()]

        trs = table.find_elements(By.CSS_SELECTOR, "tbody tr")
        if not trs:
            trs = table.find_elements(By.TAG_NAME, "tr")[1:]

        for j, tr in enumerate(trs):
            tds = tr.find_elements(By.TAG_NAME, "td")
            if not tds:
                continue

            inv = {"uc_number": uc, "address": addr}
            for k, col in enumerate(col_names):
                if "ções" in col.lower():
                    continue
                if k < len(tds):
                    inv[col] = tds[k].text.strip()

            # Click barcode
            barcode = None
            if tds:
                links = tds[-1].find_elements(By.CSS_SELECTOR, "a.ui-commandlink")
                if links:
                    barcode = links[0]

            if barcode:
                try:
                    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", barcode)
                    time.sleep(0.5)
                    safe_click(driver, barcode)
                    time.sleep(2)
                    modal_data = extract_modal(driver, log)
                    inv.update(modal_data)
                    linha = modal_data.get("linha_digitavel", "")
                    uc_full = modal_data.get("uc_full", "")
                    if linha:
                        log.info(f"    [{j+1}] ✓ UC={uc_full} Linha={linha[:40]}...")
                    else:
                        log.info(f"    [{j+1}] (no linha digitavel)")
                except Exception as e:
                    log.warning(f"    [{j+1}] barcode error: {e}")

            csv_out.write(inv)

        log.info(f"    → {len(trs)} invoice(s)")

        # Collapse row
        try:
            h = driver.find_elements(By.CSS_SELECTOR, "div.ui-accordion-header")
            if i < len(h) and h[i].get_attribute("aria-expanded") == "true":
                safe_click(driver, h[i])
                time.sleep(0.5)
        except Exception:
            pass

    log.info(f"\nTotal: {csv_out.count} invoices written to {csv_out.path}")


def main():
    parser = argparse.ArgumentParser(description="Copel bill scraper")
    parser.add_argument("--range", default=None, help="UC range to scrape, e.g. 1-100")
    args = parser.parse_args()

    if args.range:
        parts = args.range.split("-")
        start, end = int(parts[0]), int(parts[1])
        label = f"{start}_{end}"
    else:
        start, end = 1, 999999
        label = "all"

    output_file = f"output_{label}.csv"
    log = setup_logging(label)
    log.info(f"Range: {start}-{end} | Output: {output_file}")

    driver = create_driver()
    csv_out = None

    try:
        log.info("Opening Copel...")
        driver.get(URL)
        time.sleep(3)

        log.info("")
        log.info("  ┌──────────────────────────────────────────────────────┐")
        log.info("  │  Complete ALL steps manually in the browser:        │")
        log.info("  │                                                      │")
        log.info("  │  1. Solve the reCAPTCHA + click Avançar             │")
        log.info("  │  2. Read terms + click Avançar                      │")
        log.info("  │  3. Fill Form 1 (CPF, Nome, etc.) + click Avançar   │")
        log.info("  │  4. Fill Form 2 (Jurídica, CNPJ, etc.) + Avançar   │")
        log.info("  │  5. Wait for the bills list to load (~30s)          │")
        log.info("  │                                                      │")
        log.info("  │  Once you see the accordion list with bills,        │")
        log.info("  │  press ENTER here and the scraper takes over.       │")
        log.info("  └──────────────────────────────────────────────────────┘")
        input(f"\n  >>> Press ENTER when bills list is visible (scraping {start}-{end}): ")

        ensure_iframe(driver)
        time.sleep(2)

        csv_out = CsvWriter(output_file)
        scrape_bills(driver, log, csv_out, start, end)

        log.info("\n" + "=" * 50)
        log.info("Done!")
        log.info("=" * 50)

    except KeyboardInterrupt:
        log.info("\n[!] Interrupted.")
    except Exception as e:
        log.error(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        try:
            driver.save_screenshot(f"error_{label}.png")
        except Exception:
            pass
    finally:
        if csv_out:
            log.info(f"  {csv_out.count} rows saved to {csv_out.path}")
            csv_out.close()
        input("\nPress ENTER to close browser...")
        driver.quit()


if __name__ == "__main__":
    main()
