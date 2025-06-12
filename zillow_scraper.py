import os
import json
import random
import logging
import requests
from datetime import datetime
from selenium import webdriver
from urllib.parse import urlparse
from pexecute.thread import ThreadLoom
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from logging.handlers import RotatingFileHandler
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support import expected_conditions as EC

folder_name_log = "zillow_logging_files"
os.makedirs(folder_name_log, exist_ok=True)
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s %(levelname)-8s %(name)-15s %(message)s %(lineno)d",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        RotatingFileHandler(
            filename=f"{folder_name_log}/zillow.log",
            maxBytes=100 * 1024 * 1024,
            backupCount=100,
            encoding="utf-8"
        )
    ]
)

def divide_list(lst, n):

    sublist_length = len(lst) // n

    num_larger_sublists = len(lst) % n

    start = 0
    end = sublist_length

    sublists = []

    for i in range(n):
        if i < num_larger_sublists:
            end += 1

        sublists.append(lst[start:end])
        start = end
        end += sublist_length

    return sublists

ADSPOWER_BASE_URL = "http://local.adspower.net:50325"

class AdsPowerManager:
    def __init__(self, base_url=ADSPOWER_BASE_URL):
        self.base_url = base_url
        # self.proxies = proxies  
        self.proxy_index = 0  
        self.proxy = None
        self.rotate_proxies()

    def rotate_proxies(self):
        # self.proxy = self.proxies[self.proxy_index]
        # self.proxy_index = (self.proxy_index + 1) % len(self.proxies)   
     
        self.proxy_settings = {
            "proxy_user": "user-sl22003-sessionduration-60-country-us-zip-92675",
            "proxy_password": "8dd1Qxls0s3tpyUNoF",
            "proxy_soft": "other",
            "proxy_type": "http",
            "proxy_host": "us.decodo.com",
            "proxy_port": 10001
            }
        # self.proxy_settings = {
        #     "proxy_user": "gDzLw7VFbjfqJQoG",
        #     "proxy_password": "wifi;us;;california;san+juan+capistrano",
        #     "proxy_soft": "other",
        #     "proxy_type": "http",
        #     "proxy_host": "proxy.soax.com",
        #     "proxy_port": 9000
        #     }

    def create_profile(self):
        self.rotate_proxies()

        PROFILE_CREATION_PAYLOAD = {
            "name": "Zillow_work",
            "group_id": "0",
            "user_proxy_config": self.proxy_settings,
            "fingerprint_config": {
                "automatic_timezone": "1",
                "language": ["en-US"],
                "page_language": "en-US",
                "flash": "block",
                "webrtc": "disabled",
                "language_switch": "1",
                "page_language_switch": "1",
                "canvas": "1",
                "webgl_image": "1",
                "audio": "1",
                "media_devices": "1",
                "client_rects": "1",
                "webgl": "2",
                "webgl_config": {"unmasked_vendor": "Google Inc. (Intel Inc.)", "unmasked_renderer": "ANGLE (Intel, Intel HD Graphics 5000 OpenGL Engine, OpenGL 4.1)", "webgpu": { "webgpu_switch": "1" }}, 
                "ua": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36(KHTML, like Gecko) Chrome/81.0.4044.113 Safari/537.36"
            }
        }

        url = f"{self.base_url}/api/v1/user/create"
        payload = PROFILE_CREATION_PAYLOAD
        try:
            response = requests.post(url, json=payload)
            print(response.text)
            logging.debug(f"AdsPower Profile Creation {response.status_code}")
            response.raise_for_status()
        except Exception as err:
            logging.debug(f"line # ", exc_info=True)    
        return response.json()["data"]["id"]

    def get_ws_endpoint(self, profile_id):
        url = f"{self.base_url}/api/v1/browser/start?user_id={profile_id}&ip_tab=0&open_tabs=1&clear_cache_after_closing=1&launch_args=[%22--ignore-certificate-errors%22]"
        response = requests.get(url=url)
        response.raise_for_status()
        data = response.json()
        ws_endpoint = data["data"]["ws"]["selenium"]
        webdriver_path = data["data"]["webdriver"]

        return ws_endpoint, webdriver_path

    def close_browser(self, profile_id):
        url = f"{self.base_url}/api/v1/browser/stop?user_id={profile_id}"
        try:
            response = requests.get(url)
            logging.debug(f"AdsPower Browser Close {response.status_code}")
            response.raise_for_status()
        except Exception as err:
            logging.debug(f"line # ", exc_info=True)    

    def delete_profile(self, profile_id):
        url = f"{self.base_url}/api/v1/user/delete"
        payload = {"user_ids": [profile_id]}
        try:
            response = requests.post(url, json=payload)
            logging.debug(f"AdsPower Profile Deletion {response.status_code}")
            response.raise_for_status()
            logging.debug(response.json())
        except Exception as err:
            logging.debug(f"line # ", exc_info=True)    

    def get_url(self, driver, urls, idx):

        global skip_urls, page_refresh_count

        page_refresh_limit = 0
        folder_name_html = "zillow_product_html_10"
        os.makedirs(folder_name_html, exist_ok=True)

        def chunk_list(lst, size):
            for i in range(0, len(lst), size):
                yield lst[i:i + size]
        chunk_count = 40
        for batch_idx, url_batch in enumerate(chunk_list(urls, chunk_count)):
            js_urls = json.dumps(url_batch)
            # print(" ".join(js_urls))
            # exit()

            try:
                html_list = driver.execute_script(f"""
                const urls = {js_urls};
                const concurrency = 3;  // adjust as needed (3 is safe)

                function fetchWithTimeout(url) {{
                    return new Promise((resolve) => {{
                        const timer = setTimeout(() => {{
                            console.warn("Timeout:", url);
                            resolve("");
                        }}, 100000);

                        fetch(url, {{
                            headers: {{
                            'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                            'accept-language': 'en-US,en;q=0.9',
                            'priority': 'u=0, i',
                            'sec-ch-ua': '"Not)A;Brand";v="8", "Chromium";v="138", "Google Chrome";v="138"',
                            'sec-ch-ua-mobile': '?0',
                            'sec-ch-ua-platform': '"Windows"',
                            'sec-fetch-dest': 'document',
                            'sec-fetch-mode': 'navigate',
                            'sec-fetch-site': 'none',
                            'sec-fetch-user': '?1',
                            'upgrade-insecure-requests': '1',
                            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36',
                            'cookie': `zjs_user_id_type=%22encoded_zuid%22; zguid=24|%243f5bdee9-d035-43ca-b96a-0095c99860e7; _ga=GA1.2.1528462373.1753892967; _gid=GA1.2.207114471.1753892967; zjs_anonymous_id=%223f5bdee9-d035-43ca-b96a-0095c99860e7%22; zjs_user_id=null; zg_anonymous_id=%2233c067b2-7514-436a-8443-c30e8e5727d4%22; AWSALB=S5xV2WVcYOw7YoewsD7kes+ns/0Ws+hDeFT92htmpoRveDitzHoPzdtrQoBxGxmp+jufb8ZCprhd8XhWaceaM81YVnwxoha6kIpQCYrNq7WsPHq7fRXxNG7DciL6; AWSALBCORS=S5xV2WVcYOw7YoewsD7kes+ns/0Ws+hDeFT92htmpoRveDitzHoPzdtrQoBxGxmp+jufb8ZCprhd8XhWaceaM81YVnwxoha6kIpQCYrNq7WsPHq7fRXxNG7DciL6; search=6|1756484977191%7Crect%3D34.12835947063964%2C-118.14578659179688%2C33.98443373597843%2C-118.35727340820313%26rid%3D12447%26disp%3Dmap%26mdm%3Dauto%26p%3D1%26listPriceActive%3D1%26fs%3D0%26fr%3D0%26mmm%3D0%26rs%3D1%26singlestory%3D0%26housing-connector%3D0%26parking-spots%3Dnull-%26abo%3D0%26garage%3D0%26pool%3D0%26ac%3D0%26waterfront%3D0%26finished%3D0%26unfinished%3D0%26cityview%3D0%26mountainview%3D0%26parkview%3D0%26waterview%3D0%26hoadata%3D1%26zillow-owned%3D0%263dhome%3D0%26showcase%3D0%26featuredMultiFamilyBuilding%3D0%26onlyRentalStudentHousingType%3D0%26onlyRentalIncomeRestrictedHousingType%3D0%26onlyRentalMilitaryHousingType%3D0%26onlyRentalDisabledHousingType%3D0%26onlyRentalSeniorHousingType%3D0%26commuteMode%3Ddriving%26commuteTimeOfDay%3Dnow%09%0912447%09%7B%22isList%22%3Atrue%2C%22isMap%22%3Atrue%7D%09%09%09%09%09; _gcl_au=1.1.2136264424.1753892978`
                            }}
                        }})
                        .then(r => r.text())
                        .then(data => {{
                            clearTimeout(timer);
                            console.log("Success:", url);
                            resolve(data);
                        }})
                        .catch((e) => {{
                            clearTimeout(timer);
                            console.error("Fetch failed:", url, e.message);
                            resolve("");
                        }});
                    }});
                }}

                async function fetchInBatches(urlList, batchSize) {{
                    const results = [];
                    for (let i = 0; i < urlList.length; i += batchSize) {{
                        const batch = urlList.slice(i, i + batchSize);
                        const batchResults = await Promise.all(batch.map(fetchWithTimeout));
                        results.push(...batchResults);
                    }}
                    return results;
                }}

                return fetchInBatches(urls, concurrency);
                """)
            except Exception as e:
                print(f"JavaScript execution failed in batch {batch_idx}: {e}")
                logging.debug(f"JavaScript execution failed in batch {batch_idx}: {e}")
                continue

            for html, url in zip(html_list, url_batch):
                try:
                    url_zpid = url.rstrip('/').split('/')[-1].replace("_zpid", "")
                    file_path = os.path.join(folder_name_html, f"{url_zpid}.html")
                    if html:
                        with open(file_path, "w", encoding="utf-8") as f:
                            f.write(html)
                        print(f"HTML saved: {url_zpid}.html")
                        
                    else:
                        skip_urls.append(url)
                        with open("zillow_skip_urls.json", 'w', encoding='utf-8') as j:
                            json.dump(skip_urls, j, indent=4)
                        print(f"Failed to fetch HTML for: {url_zpid}")
                        logging.debug(f"Failed to fetch HTML for: {url_zpid}")
                except Exception as e:

                    print(f"Error processing URL {url}: {e}")
                    logging.debug(f"Error processing URL {url}: {e}")
            page_refresh_limit += chunk_count
            if page_refresh_limit >= 800:
                driver.refresh()
                try:
                    WebDriverWait(driver, 300).until(
                        lambda d: d.execute_script('return document.readyState') == 'complete'
                    )
                except:
                    logging.debug("Timeout while waiting for page to load after refresh")

                folder_name_ss = "zillow refresh page image"
                os.makedirs(folder_name_ss, exist_ok=True)

                screenshot_path = os.path.join(folder_name_ss, f"zillow_page_{page_refresh_count}.png")
                driver.save_screenshot(screenshot_path)
                page_refresh_limit = 0
                page_refresh_count += 1

    def main(self, profile_id, product_urls):
        # profile_id = self.create_profile()
        ws_endpoint, webdriver_path = self.get_ws_endpoint(profile_id)

        service = Service(executable_path=webdriver_path)
        options = webdriver.ChromeOptions()
        options.add_experimental_option("debuggerAddress", ws_endpoint)

        driver = webdriver.Chrome(service=service, options=options)
        driver.get("https://www.zillow.com")
        driver.set_script_timeout(120)
        # WebDriverWait(driver, 60).until(
        #     lambda d: d.execute_script('return document.readyState') == 'complete'
        # )
        number_of_threads = 1
        sub_lists = divide_list(product_urls, number_of_threads)
        loom = ThreadLoom(max_runner_cap=number_of_threads)

        for idx, urls in enumerate(sub_lists):
            loom.add_function(self.get_url, [driver, urls, idx])

        loom.execute()

        # self.get_url(driver, urls)

        self.close_browser(profile_id)

        # self.delete_profile(profile_id)

if __name__ == "__main__":
    
    start_time = datetime.now()
    logging.debug(f"Script started at: {start_time}")
    with open("zillow_product_urls.json", 'r', encoding='utf-8') as j:
        product_urls = json.loads(j.read())
    
    # profile_id = ""
    # ads_power = AdsPowerManager()
    # profile_id = ads_power.create_profile()
    # ads_power.main(profile_id, urls)
    skip_urls = []
    page_refresh_count = 0
    
    profile_id = ""
    if os.path.exists("setting.json"):
        with open("setting.json", encoding="utf-8") as f:
            profile_id = json.load(f)
    ads_power = AdsPowerManager()
    if not profile_id:
        profile_id = ads_power.create_profile()
        with open("setting.json", "w", encoding="utf-8") as f:
            json.dump(profile_id, f, ensure_ascii=False, indent=4)
    ads_power.main(profile_id, product_urls)
    end_time = datetime.now()
    logging.debug(f"Script completed at: {end_time}")
    duration = end_time - start_time
    logging.debug(f"Total duration: {duration}")

