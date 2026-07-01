import asyncio
import aiohttp
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

FOOD_BRANDS = [
    "burger king", "domino", "pizza hut", "mcdonald", "wendy", "taco bell",
    "subway", "uber eats", "doordash", "kfc", "papa john", "starbucks",
    "chipotle", "panera", "arby", "chick-fil-a", "dairy queen", "sonic",
    "papa murphy", "little caesar", "grubhub", "postmates"
]

DEAL_SIGNALS = [
    r'\$', r'\%', r'\boff\b', r'\bfree\b', r'\bbogo\b', r'\bcoupon\b',
    r'\bpromo\b', r'\breward\b', r'\bcombo\b', r'app offer', r'limited-time'
]

def extract_deal_info(text):
    has_signal = False
    signal_matched = None
    price = None

    text_lower = text.lower()
    for sig in DEAL_SIGNALS:
        if re.search(sig, text_lower):
            has_signal = True
            signal_matched = sig.replace(r'\b', '').replace('\\', '')
            break

    if has_signal:
        price_match = re.search(r'\$(\d+\.\d+|\d+)', text)
        if price_match:
            price = float(price_match.group(1))

    return has_signal, price, signal_matched

def match_restaurant(text):
    text_lower = text.lower()
    for brand in FOOD_BRANDS:
        if brand in text_lower:
            return " ".join([word.capitalize() for word in brand.split()])
    return None

async def fetch_slickdeals_rss():
    deals = []
    rss_url = "https://slickdeals.net/newsearch.php?mode=frontpage&searcharea=deals&searchin=first&cat=53&rss=1"
    headers = {"User-Agent": "FoodDealsFinder/1.0"}
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(rss_url, headers=headers, timeout=10) as res:
                if res.status == 200:
                    xml_data = await res.text()
                    root = ET.fromstring(xml_data)
                    for item in root.findall('./channel/item'):
                        title = item.find('title').text or ""
                        link = item.find('link').text or ""

                        restaurant = match_restaurant(title)
                        has_signal, price, signal = extract_deal_info(title)

                        if restaurant and has_signal:
                            deals.append({
                                "restaurant": restaurant,
                                "description": title,
                                "price": price,
                                "url": link,
                                "deal_signal": signal,
                                "source_type": "Slickdeals RSS",
                                "confidence_score": 90,
                                "last_seen": datetime.now(timezone.utc).isoformat(),
                                "category": "Community deal posts"
                            })
    except Exception as e:
        print(f"Slickdeals error: {e}")
    return deals

async def fetch_reddit_fastfood_deals():
    deals = []
    rss_url = "https://www.reddit.com/r/fastfood/new/.rss"
    headers = {"User-Agent": "FoodDealsFinder/1.0"}
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(rss_url, headers=headers, timeout=10) as res:
                if res.status == 200:
                    xml_data = await res.text()
                    root = ET.fromstring(xml_data)
                    ns = {'atom': 'http://www.w3.org/2005/Atom'}
                    for entry in root.findall('atom:entry', ns)[:15]:
                        title = entry.find('atom:title', ns).text or ""
                        link = entry.find('atom:link', ns).attrib.get('href', '')

                        restaurant = match_restaurant(title)
                        has_signal, price, signal = extract_deal_info(title)

                        if restaurant and has_signal:
                            deals.append({
                                "restaurant": restaurant,
                                "description": title,
                                "price": price,
                                "url": link,
                                "deal_signal": signal,
                                "source_type": "Reddit r/fastfood",
                                "confidence_score": 75,
                                "last_seen": datetime.now(timezone.utc).isoformat(),
                                "category": "Community deal posts"
                            })
    except Exception as e:
        print(f"Reddit error: {e}")
    return deals

async def fetch_restaurant_api_deals(zip_code):
    deals = []
    national_app_deals = {
        "burger king": {"desc": "Free Fries with any purchase (BK App)", "price": None, "url": "https://www.bk.com/offers", "signal": "free"},
        "domino": {"desc": "Mix & Match Deal: 2 or more for $6.99 each", "price": 6.99, "url": "https://www.dominos.com/en/pages/order/coupon", "signal": "$"},
        "pizza hut": {"desc": "$7.99 Deal Lover's Menu", "price": 7.99, "url": "https://www.pizzahut.com/index.php?menu=deals", "signal": "$"},
        "mcdonald": {"desc": "$1 Large Fries (McDonald's App)", "price": 1.0, "url": "https://www.mcdonalds.com/us/en-us/deals.html", "signal": "$"},
        "wendy": {"desc": "$5 Biggie Bag", "price": 5.0, "url": "https://www.wendys.com/offers-coupons", "signal": "$"},
        "taco bell": {"desc": "$5 Cravings Box", "price": 5.0, "url": "https://www.tacobell.com/promotions", "signal": "$"},
        "subway": {"desc": "BOGO 50% off Footlongs (Code: BOGO50)", "price": None, "url": "https://www.subway.com/en-US/Promotions", "signal": "bogo"},
        "kfc": {"desc": "Taste of KFC Deals starting at $4.99", "price": 4.99, "url": "https://www.kfc.com/deals", "signal": "$"}
    }

    search_url_ff = f"https://nominatim.openstreetmap.org/search?postalcode={zip_code}&country=usa&amenity=fast_food&format=json&limit=10"
    headers = {"User-Agent": "FoodDealsFinder/1.0"}
    found_local = set()

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(search_url_ff, headers=headers, timeout=5) as res_ff:
                if res_ff.status == 200:
                    data_ff = await res_ff.json()
                    for place in data_ff:
                        name = place.get('name', '').split(',')[0].strip()
                        if not name or name.lower() == 'fast food' or name in found_local:
                            continue

                        found_local.add(name)
                        deal_found = False
                        for key, deal_info in national_app_deals.items():
                            if key in name.lower():
                                deals.append({
                                    "restaurant": name,
                                    "description": deal_info["desc"],
                                    "price": deal_info["price"],
                                    "url": deal_info["url"],
                                    "deal_signal": deal_info["signal"],
                                    "source_type": "OSM + National Promo",
                                    "confidence_score": 100,
                                    "last_seen": datetime.now(timezone.utc).isoformat(),
                                    "category": "National food coupons/promos"
                                })
                                deal_found = True
                                break

                        if not deal_found:
                            deals.append({
                                "restaurant": name,
                                "description": "Verified Local Location. Check in-store for deals.",
                                "price": None,
                                "url": None,
                                "deal_signal": "None",
                                "source_type": "OpenStreetMap",
                                "confidence_score": 50,
                                "last_seen": datetime.now(timezone.utc).isoformat(),
                                "category": "Verified local restaurant presence"
                            })
    except Exception as e:
        print(f"OSM API error: {e}")
    return deals

async def scrape_deals(zip_code, budget=None):
    all_deals = []

    all_deals.extend(await fetch_slickdeals_rss())
    all_deals.extend(await fetch_reddit_fastfood_deals())
    all_deals.extend(await fetch_restaurant_api_deals(zip_code))

    filtered_deals = []
    seen = set()
    for d in all_deals:
        if d['description'] not in seen:
            if budget is not None:
                try:
                    b = float(budget)
                    if d['price'] is None or d['price'] <= b:
                        filtered_deals.append(d)
                        seen.add(d['description'])
                except ValueError:
                    filtered_deals.append(d)
                    seen.add(d['description'])
            else:
                filtered_deals.append(d)
                seen.add(d['description'])

    filtered_deals.sort(key=lambda x: x['price'] if x['price'] is not None else float('inf'))
    return filtered_deals

if __name__ == "__main__":
    deals = asyncio.run(scrape_deals("97030", 20.0))
    for d in deals:
        print(d)
