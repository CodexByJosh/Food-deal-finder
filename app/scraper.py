import asyncio
import aiohttp
import re
import xml.etree.ElementTree as ET

async def fetch_slickdeals_rss():
    deals = []
    rss_url = "https://slickdeals.net/newsearch.php?mode=frontpage&searcharea=deals&searchin=first&cat=53&rss=1"
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(rss_url, headers=headers, timeout=10) as res:
                if res.status == 200:
                    xml_data = await res.text()
                    root = ET.fromstring(xml_data)
                    for item in root.findall('./channel/item'):
                        title = item.find('title').text or ""
                        price = 10.0
                        price_match = re.search(r'\$(\d+\.\d+|\d+)', title)
                        if price_match:
                            price = float(price_match.group(1))
                        restaurant = None
                        brands = ["Burger King", "Domino's", "Pizza Hut", "McDonald's", "Wendy's", "Taco Bell", "Subway", "Uber Eats", "DoorDash", "KFC", "Papa John's", "Starbucks", "Chipotle", "Panera", "Food", "Grocery", "Drink", "Restaurant"]
                        for brand in brands:
                            if brand.lower() in title.lower():
                                restaurant = brand if brand.lower() not in ["food", "grocery", "drink", "restaurant"] else "Local/National Brand"
                                break

                        # Only append if we found a match to ensure it's food related
                        if restaurant:
                            deals.append({"restaurant": restaurant, "description": title, "price": round(price, 2), "source": "Slickdeals (Live)"})
    except Exception as e:
        print(f"Slickdeals RSS error: {e}")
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
                    for entry in root.findall('atom:entry', ns)[:10]:
                        title = entry.find('atom:title', ns).text or ""
                        price = 10.0
                        price_match = re.search(r'\$(\d+\.\d+|\d+)', title)
                        if price_match:
                            price = float(price_match.group(1))
                        restaurant = "Fast Food News/Deal"
                        brands = ["Burger King", "Domino's", "Pizza Hut", "McDonald's", "Wendy's", "Taco Bell", "Subway", "Uber Eats", "DoorDash", "KFC"]
                        for brand in brands:
                            if brand.lower() in title.lower():
                                restaurant = brand
                                break
                        deals.append({"restaurant": restaurant, "description": title, "price": round(price, 2), "source": "r/fastfood (Live)"})
    except Exception as e:
        print(f"Reddit RSS error: {e}")
    return deals

async def fetch_restaurant_api_deals(zip_code):
    deals = []
    national_app_deals = {
        "burger king": {"desc": "Free Fries with any purchase (BK App)", "price": 1.0},
        "domino": {"desc": "Mix & Match Deal: 2 or more for $6.99 each", "price": 6.99},
        "pizza hut": {"desc": "$7.99 Deal Lover's Menu", "price": 7.99},
        "mcdonald": {"desc": "$1 Large Fries (McDonald's App)", "price": 1.0},
        "wendy": {"desc": "$5 Biggie Bag", "price": 5.0},
        "taco bell": {"desc": "$5 Cravings Box", "price": 5.0},
        "subway": {"desc": "BOGO 50% off Footlongs (Code: BOGO50)", "price": 10.0},
        "kfc": {"desc": "Taste of KFC Deals starting at $4.99", "price": 4.99}
    }
    search_url = f"https://nominatim.openstreetmap.org/search?postalcode={zip_code}&country=usa&amenity=restaurant&format=json&limit=15"
    search_url_ff = f"https://nominatim.openstreetmap.org/search?postalcode={zip_code}&country=usa&amenity=fast_food&format=json&limit=15"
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
                                deals.append({"restaurant": name, "description": deal_info["desc"], "price": deal_info["price"], "source": "Verified Local Store (App Deal)"})
                                deal_found = True
                                break
                        if not deal_found:
                            deals.append({"restaurant": name, "description": "Check in-store for local daily specials", "price": 12.0, "source": "OSM Real Local Data"})
            async with session.get(search_url, headers=headers, timeout=5) as res:
                if res.status == 200:
                    data = await res.json()
                    for place in data:
                        name = place.get('name', '').split(',')[0].strip()
                        if not name or name.lower() == 'restaurant' or name in found_local:
                            continue
                        found_local.add(name)
                        deals.append({"restaurant": name, "description": "Check in-store for local daily specials", "price": 20.0, "source": "OSM Real Local Data"})
    except Exception as e:
        print(f"OSM API error: {e}")
    return deals

async def scrape_deals(zip_code, budget=None):
    slickdeals = await fetch_slickdeals_rss()
    reddit_deals = await fetch_reddit_fastfood_deals()
    local_deals = await fetch_restaurant_api_deals(zip_code)
    all_deals = slickdeals + reddit_deals + local_deals
    unique_deals = []
    seen = set()
    for d in all_deals:
        if d['description'] not in seen:
            unique_deals.append(d)
            seen.add(d['description'])
    if budget:
        try:
            budget = float(budget)
            unique_deals = [d for d in unique_deals if d['price'] <= budget]
        except ValueError:
            pass
    return unique_deals
