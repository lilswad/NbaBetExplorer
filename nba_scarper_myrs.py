import time
import pandas as pd
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException

# ── Seasons to scrape ────────────────────────────────────────────────────────
SEASONS = [
    ("2025-2026", "https://www.betexplorer.com/basketball/usa/nba/results/?stage=MHnOejlI&month=all"),
    ("2024-2025", "https://www.betexplorer.com/basketball/usa/nba-2024-2025/results/?stage=nRrQOhwm&month=all"),
    ("2023-2024", "https://www.betexplorer.com/basketball/usa/nba-2023-2024/results/?stage=4CS5kbsl&month=all"),
    ("2022-2023", "https://www.betexplorer.com/basketball/usa/nba-2022-2023/results/?stage=CpvDJmdj&month=all"),
]
# ─────────────────────────────────────────────────────────────────────────────


class BetExplorerPreciseScraper:
    def __init__(self):
        print("Initializing Chrome browser...")
        options = uc.ChromeOptions()
        options.add_argument("--start-maximized")
        self.driver = uc.Chrome(options=options)
        self.wait = WebDriverWait(self.driver, 20)

    def scrape_nba(self, url, season_label):
        print(f"\n{'='*55}")
        print(f"  Scraping season: {season_label}")
        print(f"  URL: {url}")
        print(f"{'='*55}")

        self.driver.get(url)
        matches_data = []

        try:
            print("  Waiting 8 seconds for Cloudflare verification...")
            time.sleep(8)

            print("  Locating the match table...")
            self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "td.h-text-left")))

            rows = self.driver.find_elements(By.TAG_NAME, "tr")
            print(f"  Found {len(rows)} total rows. Filtering valid matches...")

            for row in rows:
                try:
                    team_cell = row.find_element(By.CSS_SELECTOR, "td.h-text-left")
                    teams = team_cell.text.strip()
                    if not teams:
                        continue

                    score    = row.find_element(By.CSS_SELECTOR, "td.h-text-center").text.strip()
                    date_val = row.find_element(By.CSS_SELECTOR, "td.h-text-right").text.strip()

                    odds_cells = row.find_elements(By.CSS_SELECTOR, "td[class*='table-main__odds']")
                    odd_1 = odds_cells[0].text.strip() if len(odds_cells) > 0 else "N/A"
                    odd_2 = odds_cells[1].text.strip() if len(odds_cells) > 1 else "N/A"

                    matches_data.append({
                        'Season': season_label,
                        'Date':   date_val,
                        'Match':  teams,
                        'Score':  score,
                        'Odds_1': odd_1,
                        'Odds_2': odd_2
                    })

                except NoSuchElementException:
                    continue
                except Exception as row_error:
                    print(f"  Unexpected error on a row: {row_error}")
                    continue

        except Exception as main_error:
            print(f"  CRITICAL ERROR during extraction: {main_error}")

        print(f"  -> Collected {len(matches_data)} matches.")
        return matches_data

    def close(self):
        print("\nCleaning up browser process...")
        try:
            self.driver.quit()
            del self.driver
        except Exception:
            pass


if __name__ == "__main__":
    scraper = BetExplorerPreciseScraper()
    all_results = []

    for label, url in SEASONS:
        season_data = scraper.scrape_nba(url, season_label=label)
        all_results.extend(season_data)

        # Save individual season CSV
        if season_data:
            fname = f"nba_{label}.csv"
            pd.DataFrame(season_data).to_csv(fname, index=False)
            print(f"  Saved -> {fname}")
        else:
            print(f"  WARNING: No data collected for {label}.")

    # Save one combined CSV with all seasons
    print(f"\n{'='*55}")
    if all_results:
        combined_fname = "nba_all_seasons.csv"
        pd.DataFrame(all_results).to_csv(combined_fname, index=False)
        print(f"SUCCESS: {len(all_results)} total rows saved -> {combined_fname}")
    else:
        print("FAILED: No data was collected across any season.")

    scraper.close()
    print("Script finished.")