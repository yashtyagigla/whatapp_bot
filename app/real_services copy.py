# # import requests
# # import json
# # import os
# # import time
# # from dotenv import load_dotenv

# # load_dotenv() 

# # # ================= CONFIG =================
# # PRODUCT_API = os.getenv("PRODUCT_API_URL")
# # print("PRODUCT_API =", PRODUCT_API)
# # CACHE_FILE = "products_cache.json"
# # CACHE_EXPIRY_HOURS = 24

# # PACKAGE_RANGES = {
# #     "Minimal": (1, 4.99),
# #     "Medium": (5, 19.99),
# #     "Heavy": (20, 9999)  # includes Unlimited
# # }

# # # ================= CACHE =================
# # def load_products():
# #     if os.path.exists(CACHE_FILE):
# #         age = (time.time() - os.path.getmtime(CACHE_FILE)) / 3600
# #         if age < CACHE_EXPIRY_HOURS:
# #             with open(CACHE_FILE) as f:
# #                 print(f"[CACHE] Products loaded ({age:.2f} hrs old)")
# #                 return json.load(f)

# #     print("[LIVE] Fetching products from API...")
# #     r = requests.get(PRODUCT_API, timeout=60)
# #     r.raise_for_status()

# #     data = r.json().get("data", [])

# #     with open(CACHE_FILE, "w") as f:
# #         json.dump(data, f)

# #     print(f"[CACHE] Saved {len(data)} products")
# #     return data


# # # ================= COUNTRIES =================
# # def get_all_countries():
# #     products = load_products()
# #     countries = {}

# #     # for p in products:
# #     #     for c in p.get("countries", []):
# #     #         name = c.get("countryName")
# #     #         code = c.get("countryCode")

# #     #         if not name:
# #     #             continue

# #     #         if name not in countries:
# #     #             flag = (
# #     #                 chr(127397 + ord(code[0])) + chr(127397 + ord(code[1]))
# #     #                 if isinstance(code, str) and len(code) == 2
# #     #                 else "🌍"
# #     #             )

# #     #             countries[name] = {
# #     #                 "name": name,
# #     #                 "code": code,
# #     #                 "flag": flag
# #     #             }

# #     for p in products:
# #         countries_list = p.get("countries") or []

# #         for c in countries_list:
# #             if not isinstance(c, dict):
# #                 continue  # skip null or invalid entries

# #             name = c.get("countryName")
# #             code = c.get("countryCode")

# #             if not name:
# #                 continue

# #             if name not in countries:
# #                 flag = (
# #                     chr(127397 + ord(code[0])) + chr(127397 + ord(code[1]))
# #                     if isinstance(code, str) and len(code) == 2
# #                     else "🌍"
# #                 )

# #                 countries[name] = {
# #                     "name": name,
# #                     "code": code,
# #                     "flag": flag
# #                 }

# #     return sorted(countries.values(), key=lambda x: x["name"])


# # def search_countries(query):
# #     query = query.lower().strip()
# #     results = []

# #     for c in get_all_countries():
# #         name = c.get("name", "").lower()   # ✅ FIXED KEY

# #         if query in name:
# #             results.append(c)

# #     return sorted(results, key=lambda x: x.get("name", ""))

# # def paginate(items, page=1, per_page=8):
# #     total = len(items)

# #     if page < 1:
# #         page = 1

# #     start = (page - 1) * per_page
# #     end = start + per_page

# #     return items[start:end], total
# # # ================= PACKAGES =================
# # def get_data_packages():
# #     return [
# #         "Minimal (1GB - 4GB)",
# #         "Medium (5GB - 19GB)",
# #         "Heavy (20GB - Unlimited)"
# #     ]


# # # ================= PLANS =================
# # def get_plans_by_country(country):
# #     products = load_products()
# #     country = country.lower()

# #     plans = []
# #     for p in products:
# #         for c in p.get("countries", []):
# #             if country in c.get("countryName", "").lower():
# #                 plans.append(p)
# #                 break

# #     return plans


# # def get_data_sizes_by_package(country, package_type):
# #     plans = get_plans_by_country(country)
# #     min_gb, max_gb = PACKAGE_RANGES.get(package_type, (0, 9999))

# #     results = set()

# #     for p in plans:
# #         data_val = str(p.get("data", "")).strip().lower()
# #         validity = p.get("validity")

# #         if package_type == "Heavy" and data_val in ["0", "unlimited"]:
# #             results.add(f"Unlimited Data 🌐 — {validity} Days")
# #             continue

# #         if data_val.replace(".", "", 1).isdigit():
# #             gb = float(data_val)
# #             if min_gb <= gb < max_gb:
# #                 results.add(f"{int(gb)}GB — {validity} Days")

# #     return sorted(
# #         results,
# #         key=lambda x: 9999 if "Unlimited" in x else int(x.split("GB")[0])
# #     )


# # # ================= PRICE =================
# # def get_price_for_plan(country, data_size):
# #     plans = get_plans_by_country(country)
# #     label = data_size.lower()

# #     is_unlimited = "unlimited" in label

# #     gb_value = None
# #     if "gb" in label:
# #         try:
# #             gb_value = float(label.split("gb")[0].strip())
# #         except:
# #             pass

# #     validity_value = None
# #     for part in label.split():
# #         if part.isdigit():
# #             validity_value = part
# #             break

# #     for p in plans:
# #         price = p.get("finalAmount")
# #         plan_data = str(p.get("data", "")).lower()
# #         plan_validity = str(p.get("validity", ""))

# #         if is_unlimited and plan_data in ["0", "unlimited"]:
# #             return price

# #         try:
# #             if (
# #                 gb_value is not None
# #                 and float(plan_data) == gb_value
# #                 and (not validity_value or plan_validity == validity_value)
# #             ):
# #                 return price
# #         except:
# #             continue

# #     return None


# # # ================= PLAN ID =================
# # def get_plan_id(country, data_label):
# #     products = load_products()
# #     label = data_label.lower()

# #     gb_value = None
# #     days_value = None

# #     if "gb" in label:
# #         try:
# #             gb_value = int(label.split("gb")[0].strip())
# #         except:
# #             pass

# #     for part in label.split():
# #         if part.isdigit():
# #             days_value = part
# #             break

# #     for p in products:
# #         for c in p.get("countries", []):
# #             if c.get("countryName", "").lower() != country.lower():
# #                 continue

# #             plan_data = str(p.get("data", "")).strip()
# #             plan_validity = str(p.get("validity", "")).strip()

# #             if "unlimited" in label and plan_data in ["0", "unlimited"]:
# #                 return p.get("livePlanId")

# #             try:
# #                 if (
# #                     gb_value is not None
# #                     and int(float(plan_data)) == gb_value
# #                     and (not days_value or plan_validity == days_value)
# #                 ):
# #                     return p.get("livePlanId")
# #             except:
# #                 continue

# #     return None

# # # ================= PACKAGE LIST (WHATSAPP UI) =================
# # def send_package_list(to, send_whatsapp):
# #     rows = [
# #         {"id": "Minimal", "title": "Minimal (1GB - 4GB)"},
# #         {"id": "Medium", "title": "Medium (5GB - 19GB)"},
# #         {"id": "Heavy", "title": "Heavy (20GB - Unlimited)"}
# #     ]

# #     payload = {
# #         "messaging_product": "whatsapp",
# #         "to": to,
# #         "type": "interactive",
# #         "interactive": {
# #             "type": "list",
# #             "body": {"text": "📦 Select Package:"},
# #             "action": {
# #                 "button": "Choose Package",
# #                 "sections": [
# #                     {
# #                         "title": "Available Packages",
# #                         "rows": rows
# #                     }
# #                 ]
# #             }
# #         }
# #     }

# #     send_whatsapp(payload)


# # def send_country_list(to, countries, send_whatsapp):
# #     rows = []

# #     for c in countries[:10]:
# #         rows.append({
# #             "id": c["name"],
# #             "title": f"{c['flag']} {c['name']}"
# #         })

# #     payload = {
# #         "messaging_product": "whatsapp",
# #         "to": to,
# #         "type": "interactive",
# #         "interactive": {
# #             "type": "list",
# #             "body": {"text": "🌍 Select Country:"},
# #             "action": {
# #                 "button": "Choose Country",
# #                 "sections": [
# #                     {
# #                         "title": "Available Countries",
# #                         "rows": rows
# #                     }
# #                 ]
# #             }
# #         }
# #     }

# #     send_whatsapp(payload)


# import requests
# import json
# import os
# import time
# from dotenv import load_dotenv

# load_dotenv()

# # ================= CONFIG =================
# PRODUCT_API = os.getenv("PRODUCT_API_URL")
# CACHE_FILE = "products_cache.json"
# CACHE_EXPIRY_HOURS = 24

# PACKAGE_RANGES = {
#     "Minimal": (1, 4.99),
#     "Medium": (5, 19.99),
#     "Heavy": (20, 9999)  # includes Unlimited
# }

# # =====================================================
# # CACHE + LOAD PRODUCTS
# # =====================================================
# def load_products():
#     if not PRODUCT_API:
#         print("❌ PRODUCT_API not set")
#         return []

#     if os.path.exists(CACHE_FILE):
#         age = (time.time() - os.path.getmtime(CACHE_FILE)) / 3600
#         if age < CACHE_EXPIRY_HOURS:
#             with open(CACHE_FILE) as f:
#                 print(f"[CACHE] Loaded ({age:.2f} hrs old)")
#                 return json.load(f)

#     print("[LIVE] Fetching products...")
#     try:
#         r = requests.get(PRODUCT_API, timeout=60)
#         r.raise_for_status()
#         data = r.json().get("data", [])

#         with open(CACHE_FILE, "w") as f:
#             json.dump(data, f)

#         print(f"[CACHE] Saved {len(data)} products")
#         return data
#     except Exception as e:
#         print("❌ Product API Error:", e)
#         return []


# # =====================================================
# # COUNTRIES
# # =====================================================
# def get_all_countries():
#     products = load_products()
#     countries = {}

#     for p in products:
#         for c in p.get("countries") or []:
#             if not isinstance(c, dict):
#                 continue

#             name = c.get("countryName")
#             code = c.get("countryCode")

#             if not name:
#                 continue

#             if name not in countries:
#                 flag = (
#                     chr(127397 + ord(code[0])) + chr(127397 + ord(code[1]))
#                     if isinstance(code, str) and len(code) == 2
#                     else "🌍"
#                 )

#                 countries[name] = {
#                     "name": name,
#                     "code": code,
#                     "flag": flag
#                 }

#     return sorted(countries.values(), key=lambda x: x["name"])


# def search_countries(query):
#     query = query.lower().strip()
#     return [
#         c for c in get_all_countries()
#         if query in c["name"].lower()
#     ]


# # =====================================================
# # WHATSAPP COUNTRY LIST
# # =====================================================
# def send_country_list(to, countries, page, total, send_whatsapp):
#     rows = []

#     for c in countries:
#         rows.append({
#             "id": c["name"],
#             "title": f"{c['flag']} {c['name']}"[:24]
#         })

#     # BACK button
#     if page > 1:
#         rows.append({
#             "id": "BACK",
#             "title": "⬅ Back"
#         })

#     # NEXT button
#     if page * 8 < total:
#         rows.append({
#             "id": "NEXT",
#             "title": "Next ➡"
#         })

#     payload = {
#         "messaging_product": "whatsapp",
#         "to": to,
#         "type": "interactive",
#         "interactive": {
#             "type": "list",
#             "body": {"text": "🌍 Select Country:"},
#             "action": {
#                 "button": "Choose Country",
#                 "sections": [
#                     {
#                         "title": "Available Countries",
#                         "rows": rows
#                     }
#                 ]
#             }
#         }
#     }

#     send_whatsapp(payload)


# # =====================================================
# # PACKAGES
# # =====================================================
# def get_data_packages():
#     return ["Minimal", "Medium", "Heavy"]


# def send_package_list(to, send_whatsapp):

#     rows = [
#         {"id": "Minimal", "title": "Minimal (1GB-4GB)"},
#         {"id": "Medium", "title": "Medium (5GB-19GB)"},
#         {"id": "Heavy", "title": "Heavy (20GB-Unlim)"}
#     ]

#     payload = {
#         "messaging_product": "whatsapp",
#         "to": to,
#         "type": "interactive",
#         "interactive": {
#             "type": "list",
#             "body": {"text": "📦 Select Package:"},
#             "action": {
#                 "button": "Choose Package",
#                 "sections": [
#                     {
#                         "title": "Available Packages",
#                         "rows": rows
#                     }
#                 ]
#             }
#         }
#     }

#     send_whatsapp(payload)


# # =====================================================
# # PLANS BY COUNTRY
# # =====================================================
# def get_plans_by_country(country):
#     products = load_products()
#     country = country.lower()

#     plans = []

#     for p in products:
#         for c in p.get("countries") or []:
#             if country in c.get("countryName", "").lower():
#                 plans.append(p)
#                 break

#     return plans


# def get_data_sizes_by_package(country, package_type):
#     plans = get_plans_by_country(country)
#     min_gb, max_gb = PACKAGE_RANGES.get(package_type, (0, 9999))

#     results = set()

#     for p in plans:
#         data_val = str(p.get("data", "")).strip().lower()
#         validity = str(p.get("validity", "")).strip()

#         if package_type == "Heavy" and data_val in ["0", "unlimited"]:
#             results.add(f"Unlimited Data — {validity} Days")
#             continue

#         if data_val.replace(".", "", 1).isdigit():
#             gb = float(data_val)
#             if min_gb <= gb < max_gb:
#                 results.add(f"{int(gb)}GB — {validity} Days")

#     return sorted(
#         results,
#         key=lambda x: 9999 if "Unlimited" in x else int(x.split("GB")[0])
#     )


# # =====================================================
# # PRICE
# # =====================================================
# def get_price_for_plan(country, data_label):
#     plans = get_plans_by_country(country)
#     label = data_label.lower()

#     is_unlimited = "unlimited" in label

#     gb_value = None
#     if "gb" in label:
#         try:
#             gb_value = float(label.split("gb")[0].strip())
#         except:
#             pass

#     days_value = None
#     for part in label.split():
#         if part.isdigit():
#             days_value = part
#             break

#     for p in plans:
#         plan_data = str(p.get("data", "")).lower()
#         plan_validity = str(p.get("validity", ""))

#         if is_unlimited and plan_data in ["0", "unlimited"]:
#             return p.get("finalAmount")

#         try:
#             if (
#                 gb_value is not None
#                 and float(plan_data) == gb_value
#                 and (not days_value or plan_validity == days_value)
#             ):
#                 return p.get("finalAmount")
#         except:
#             continue

#     return None


# # =====================================================
# # PLAN ID
# # =====================================================
# def get_plan_id(country, data_label):
#     products = load_products()
#     label = data_label.lower()

#     gb_value = None
#     days_value = None

#     if "gb" in label:
#         try:
#             gb_value = int(label.split("gb")[0].strip())
#         except:
#             pass

#     for part in label.split():
#         if part.isdigit():
#             days_value = part
#             break

#     for p in products:
#         for c in p.get("countries") or []:
#             if c.get("countryName", "").lower() != country.lower():
#                 continue

#             plan_data = str(p.get("data", "")).strip()
#             plan_validity = str(p.get("validity", "")).strip()

#             if "unlimited" in label and plan_data in ["0", "unlimited"]:
#                 return p.get("livePlanId")

#             try:
#                 if (
#                     gb_value is not None
#                     and int(float(plan_data)) == gb_value
#                     and (not days_value or plan_validity == days_value)
#                 ):
#                     return p.get("livePlanId")
#             except:
#                 continue

#     return None

# # ================= PAGINATION =================
# def paginate(items, page=1, per_page=8):
#     total = len(items)

#     if page < 1:
#         page = 1

#     start = (page - 1) * per_page
#     end = start + per_page

#     return items[start:end], total


import requests
import json
import os
import time
from dotenv import load_dotenv

load_dotenv()

# ================= CONFIG =================
PRODUCT_API = os.getenv("PRODUCT_API_URL")
CACHE_FILE = "products_cache.json"
CACHE_EXPIRY_HOURS = 12

PACKAGE_RANGES = {
    "Minimal": (1, 4.99),
    "Medium": (5, 19.99),
    "Heavy": (20, 9999)
}

# ================= CURRENCY CACHE =================
CURRENCY_API = os.getenv("CURRENCY_API_URL")
CURRENCY_CACHE_FILE = "currency_cache.json"

CURRENCY_CACHE_EXPIRY = 12

# =====================================================
# LOAD PRODUCTS (SAFE)
# =====================================================
def load_products():
    if not PRODUCT_API:
        print("❌ PRODUCT_API not configured")
        return []

    if os.path.exists(CACHE_FILE):
        age = (time.time() - os.path.getmtime(CACHE_FILE)) / 3600
        if age < CACHE_EXPIRY_HOURS:
            try:
                with open(CACHE_FILE) as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        print(f"[CACHE] Loaded ({age:.2f} hrs old)")
                        return data
            except:
                pass

    print("[LIVE] Fetching products...")
    try:
        # headers = {"appName": "esimnow"}
        r = requests.get(PRODUCT_API, timeout=60)
        r.raise_for_status()
        data = r.json().get("data", [])

        if isinstance(data, list):
            with open(CACHE_FILE, "w") as f:
                json.dump(data, f)
            print(f"[CACHE] Saved {len(data)} products")
            return data

    except Exception as e:
        print("❌ Product API Error:", e)

    return []


# =====================================================
# COUNTRIES
# =====================================================
def get_all_countries():
    products = load_products()
    countries = {}

    for p in products:
        if not isinstance(p, dict):
            continue

        for c in p.get("countries") or []:
            if not isinstance(c, dict):
                continue

            name = c.get("countryName")
            code = c.get("countryCode")

            if not name:
                continue

            if name not in countries:
                flag = "🌍"
                if isinstance(code, str) and len(code) == 2:
                    flag = chr(127397 + ord(code[0])) + chr(127397 + ord(code[1]))

                countries[name] = {
                    "name": name,
                    "code": code,
                    "flag": flag
                }

    return sorted(countries.values(), key=lambda x: x["name"])


def search_countries(query):
    query = query.lower().strip()
    return [
        c for c in get_all_countries()
        if query in c["name"].lower()
    ]


# =====================================================
# PAGINATION
# =====================================================
def paginate(items, page=1, per_page=8):
    if not isinstance(items, list):
        return [], 0

    total = len(items)

    if page < 1:
        page = 1

    start = (page - 1) * per_page
    end = start + per_page

    return items[start:end], total


# =====================================================
# WHATSAPP COUNTRY LIST
# =====================================================
def send_country_list(to, countries, page, total, send_whatsapp):
    rows = []

    for c in countries:
        rows.append({
            "id": c["name"],
            "title": f"{c['flag']} {c['name']}"[:24]
        })

    if page > 1:
        rows.append({"id": "BACK", "title": "⬅ Back"})

    if page * 8 < total:
        rows.append({"id": "NEXT", "title": "Next ➡"})

    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "interactive",
        "interactive": {
            "type": "list",
            "body": {"text": "🌍 Select Country:"},
            "action": {
                "button": "Choose Country",
                "sections": [
                    {
                        "title": "Available Countries",
                        "rows": rows
                    }
                ]
            }
        }
    }

    send_whatsapp(payload)


# =====================================================
# PACKAGES
# =====================================================
def get_data_packages():
    return ["Minimal", "Medium", "Heavy"]


def send_package_list(to, send_whatsapp):
    rows = [
        {"id": "Minimal", "title": "Minimal (1GB-4GB)"},
        {"id": "Medium", "title": "Medium (5GB-19GB)"},
        {"id": "Heavy", "title": "Heavy (20GB-Unlim)"}
    ]

    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "interactive",
        "interactive": {
            "type": "list",
            "body": {"text": "📦 Select Package:"},
            "action": {
                "button": "Choose Package",
                "sections": [
                    {
                        "title": "Available Packages",
                        "rows": rows
                    }
                ]
            }
        }
    }

    send_whatsapp(payload)


# =====================================================
# PLANS BY COUNTRY (SAFE)
# =====================================================
def get_plans_by_country(country):
    products = load_products()
    country = country.lower().strip()

    plans = []

    for p in products:
        if not isinstance(p, dict):
            continue

        for c in p.get("countries") or []:
            if not isinstance(c, dict):
                continue

            if country in c.get("countryName", "").lower():
                plans.append(p)
                break

    return plans


# =====================================================
# DATA SIZES
# =====================================================
def get_data_sizes_by_package(country, package_type):
    plans = get_plans_by_country(country)
    min_gb, max_gb = PACKAGE_RANGES.get(package_type, (0, 9999))

    results = set()

    for p in plans:
        data_val = str(p.get("data", "")).strip().lower()
        validity = str(p.get("validity", "")).strip()

        if package_type == "Heavy" and data_val in ["0", "unlimited"]:
            results.add(f"Unlimited Data — {validity} Days")
            continue

        try:
            gb = float(data_val)
            if min_gb <= gb < max_gb:
                results.add(f"{int(gb)}GB — {validity} Days")
        except:
            continue

    return sorted(
        results,
        key=lambda x: 9999 if "Unlimited" in x else int(x.split("GB")[0])
    )


# =====================================================
# PRICE
# =====================================================

def get_price_for_plan(country, data_label):
    plans = get_plans_by_country(country)
    label = data_label.lower()

    is_unlimited = "unlimited" in label

    gb_value = None
    days_value = None

    if "gb" in label:
        try:
            gb_value = float(label.split("gb")[0].strip())
        except:
            pass

    for part in label.split():
        if part.isdigit():
            days_value = part
            break

    rate = get_inr_rate()

    if not rate:
        print("❌ INR rate not found")
        return None

    for p in plans:
        plan_data = str(p.get("data", "")).lower()
        plan_validity = str(p.get("validity", ""))

        if is_unlimited and plan_data in ["0", "unlimited"]:
            usd_price = p.get("finalAmount")
            if not usd_price:
                return None
            return round(float(usd_price) * rate, 2)

        try:
            if (
                gb_value is not None
                and float(plan_data) == gb_value
                and (not days_value or plan_validity == days_value)
            ):
                usd_price = p.get("finalAmount")
                if not usd_price:
                    return None
                return round(float(usd_price) * rate, 2)
        except:
            continue

    return None

# def get_price_for_plan(country, data_label):
#     plans = get_plans_by_country(country)
#     label = data_label.lower()

#     is_unlimited = "unlimited" in label

#     gb_value = None
#     days_value = None

#     if "gb" in label:
#         try:
#             gb_value = float(label.split("gb")[0].strip())
#         except:
#             pass

#     for part in label.split():
#         if part.isdigit():
#             days_value = part
#             break

#     for p in plans:
#         plan_data = str(p.get("data", "")).lower()
#         plan_validity = str(p.get("validity", ""))

#         if is_unlimited and plan_data in ["0", "unlimited"]:
#             return p.get("finalAmount")

#         try:
#             if (
#                 gb_value is not None
#                 and float(plan_data) == gb_value
#                 and (not days_value or plan_validity == days_value)
#             ):
#                 return p.get("finalAmount")
#         except:
#             continue

#     return None

# =====================================================
# PLAN ID
# =====================================================
def get_plan_id(country, data_label):
    products = load_products()
    label = data_label.lower()

    gb_value = None
    days_value = None

    if "gb" in label:
        try:
            gb_value = int(label.split("gb")[0].strip())
        except:
            pass

    for part in label.split():
        if part.isdigit():
            days_value = part
            break

    for p in products:
        if not isinstance(p, dict):
            continue

        for c in p.get("countries") or []:
            if not isinstance(c, dict):
                continue

            if c.get("countryName", "").lower() != country.lower():
                continue

            plan_data = str(p.get("data", "")).strip()
            plan_validity = str(p.get("validity", "")).strip()

            if "unlimited" in label and plan_data in ["0", "unlimited"]:
                return p.get("livePlanId")

            try:
                if (
                    gb_value is not None
                    and int(float(plan_data)) == gb_value
                    and (not days_value or plan_validity == days_value)
                ):
                    return p.get("livePlanId")
            except:
                continue

    return None

def get_inr_rate():
    if os.path.exists(CURRENCY_CACHE_FILE):
        age = (time.time() - os.path.getmtime(CURRENCY_CACHE_FILE)) / 3600
        if age < CURRENCY_CACHE_EXPIRY:
            with open(CURRENCY_CACHE_FILE) as f:
                data = json.load(f)
                return data.get("INR")

    try:
        r = requests.get(CURRENCY_API, timeout=20)
        rates = r.json().get("data", [])

        for item in rates:
            if item.get("currencyCode") == "INR":
                rate = float(item.get("rate"))

                with open(CURRENCY_CACHE_FILE, "w") as f:
                    json.dump({"INR": rate}, f)

                return rate
    except Exception as e:
        print("❌ Currency API Error:", e)

    return None


def send_confirmation(to, summary_text, payment_link, send_whatsapp):

    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {
                "text": summary_text
            },
            "action": {
                "buttons": [
                    {
                        "type": "url",
                        "url": payment_link,
                        "title": "💳 Pay Now"
                    },
                    {
                        "type": "reply",
                        "reply": {
                            "id": "CANCEL",
                            "title": "❌ Cancel"
                        }
                    }
                ]
            }
        }
    }

    send_whatsapp(payload)

def send_data_plan_list(user_id, session, send_whatsapp):
    plans = session.get("data_options", [])
    page = session.get("data_page", 1)

    per_page = 8
    start = (page - 1) * per_page
    end = start + per_page
    paginated = plans[start:end]

    rows = []
    for plan in paginated:
        rows.append({
            "id": plan[:200],   # ID max length safety
            "title": plan[:24]
        })

    payload = {
        "messaging_product": "whatsapp",
        "to": user_id,
        "type": "interactive",
        "interactive": {
            "type": "list",
            "body": {"text": "📦 Choose Your Data Plan"},
            "action": {
                "button": "Select Plan",
                "sections": [
                    {
                        "title": "Available Plans",
                        "rows": rows[:10]
                    }
                ]
            }
        }
    }

    send_whatsapp(payload)