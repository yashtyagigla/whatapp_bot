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
        headers = {"appName": "esimnow"}
        r = requests.get(PRODUCT_API, headers=headers, timeout=60)

        print("STATUS:", r.status_code)

        if r.status_code == 200:
            data = r.json().get("data", [])

            if isinstance(data, list) and data:
                with open(CACHE_FILE, "w") as f:
                    json.dump(data, f)

                print(f"[CACHE] Saved {len(data)} products")
                return data

    except Exception as e:
        print("❌ Product API Error:", e)

    # ✅ If LIVE fails → Try CACHE
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE) as f:
                data = json.load(f)
                if isinstance(data, list):
                    print("[CACHE] Using fallback cache")
                    return data
        except:
            pass

    print("❌ No products available")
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
            "body": {"text": "🌍 *Select Country* 👇"},
            "action": { 
                "button": "Choose Country",
                "sections": [
                    {
                        "title": f"Countries (Pg {page})",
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
        {"id": "Minimal", "title": "🟢 Minimal", "description": "1GB – 4GB | Light Usage"},
    {"id": "Medium", "title": "🟡 Medium", "description": "5GB – 19GB | Regular Use"},
    {"id": "Heavy", "title": "🔴 Heavy", "description": "20GB+ | Power Users"}
    ]

    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "interactive",
        "interactive": {
            "type": "list",
            "body": {"text": "📦 *Choose Data Package*\n\nSelect your usage type:"},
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
                # results.add(f"{int(gb)}GB — {validity} Days")
                gb_display = int(gb) if gb.is_integer() else gb
                results.add(f"{gb_display}GB — {validity} Days")
        except:
            continue

    return sorted(
        results,
        key=lambda x: 9999 if "Unlimited" in x else float(x.split("GB")[0])
    )


# =====================================================
# PRICE
# =====================================================

def get_price_for_plan(country, data_label):
    start = time.time()

    plans = get_plans_by_country(country)

    label = data_label.lower()

    gb_value = None
    days_value = None

    if "gb" in label:
        try:
            gb_value = float(label.split("gb")[0].strip())
        except:
            pass

    for part in label.split():
        if part.isdigit():
            days_value = int(part)
            break

    rate = get_inr_rate()

    if not rate:
        return None

    for p in plans:

        plan_data = str(p.get("data", "")).lower()
        validity = int(p.get("validity", 0))

        # match unlimited
        if "unlimited" in label and (
            plan_data == "unlimited" or "unlimited" in p.get("name","").lower()
        ):
            try:
                usd_price = float(p.get("finalAmount"))
                return round(usd_price * rate, 2)
            except:
                return None

        try:
            if (
                gb_value is not None
                and abs(float(plan_data) - gb_value) < 0.6
                and (not days_value or validity == days_value)
            ):
                usd_price = float(p.get("finalAmount"))
                return round(usd_price * rate, 2)
        except:
            continue
    print("⏱ Price Calc:", round(time.time() - start, 3), "sec")
    return None

# def get_plan_id(country, data_label):
#     start = time.time()
#     products = load_products()

#     country = country.lower().strip()
#     label = data_label.lower().strip()

#     gb_value = None
#     days_value = None

#     if "gb" in label:
#         try:
#             gb_value = float(label.split("gb")[0].strip())
#         except:
#             pass

#     for part in label.split():
#         if part.isdigit():
#             days_value = int(part)
#             break

#     print("Checking Plan For:", country, label)

#     for p in products:
#         if not isinstance(p, dict):
#             continue

#         for c in p.get("countries") or []:
#             if not isinstance(c, dict):
#                 continue

#             if country not in c.get("countryName", "").lower():
#                 continue

#             plan_data = str(p.get("data", "")).strip()
#             plan_validity = str(p.get("validity", "")).strip()

#             # Unlimited case
#             if "unlimited" in label and plan_data in ["0", "unlimited"]:
#                 print("Matched Plan ID:", p.get("livePlanId"))
#                 return p.get("livePlanId")

#             try:
#                 if (
#                     gb_value is not None
#                     and abs(float(plan_data) - gb_value) < 0.6
#                     and (not days_value or int(plan_validity) == int(days_value))
#                 ):
#                     print("Matched Plan ID:", p.get("livePlanId"))
#                     return p.get("livePlanId")
#             except:
#                 continue

#     print("❌ No Matching Plan Found")
#     print("⏱ Plan ID Lookup:", round(time.time() - start, 3), "sec")
#     return None

def get_plan_id(country, data_label):
    start = time.time()
    products = load_products()

    country = country.lower().strip()
    label = data_label.lower().strip()

    gb_value = None
    days_value = None

    # Extract GB
    if "gb" in label:
        try:
            gb_value = float(label.split("gb")[0].strip())
        except:
            pass

    # Extract days
    for part in label.split():
        if part.isdigit():
            days_value = int(part)
            break

    print("Checking Plan For:", country, label)

    for p in products:
        if not isinstance(p, dict):
            continue

        # ✅ STRICT country match
        country_match = any(
            country == c.get("countryName", "").lower().strip()
            for c in p.get("countries") or []
            if isinstance(c, dict)
        )

        if not country_match:
            continue

        plan_data = str(p.get("data", "")).lower().strip()
        plan_validity = str(p.get("validity", "")).strip()

        # =========================
        # ✅ UNLIMITED CASE (FIXED)
        # =========================
        if "unlimited" in label:
            if "unlimited" in plan_data:
                if not days_value or int(plan_validity) == int(days_value):
                    print("✅ Matched Plan ID:", p.get("livePlanId"))
                    return p.get("livePlanId")

        # =========================
        # ✅ GB CASE
        # =========================
        try:
            if (
                gb_value is not None
                and abs(float(plan_data) - gb_value) < 0.6
                and (not days_value or int(plan_validity) == int(days_value))
            ):
                print("✅ Matched Plan ID:", p.get("livePlanId"))
                return p.get("livePlanId")
        except:
            continue

    print("❌ No Matching Plan Found")
    print("⏱ Plan ID Lookup:", round(time.time() - start, 3), "sec")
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
    print("TOTAL PLANS:", len(plans))
    per_page = 8
    total = len(plans)

    start = (page - 1) * per_page
    end = start + per_page
    paginated = plans[start:end]

    rows = []

    for plan in paginated:

        price = get_price_for_plan(session["country"], plan)

        formatted_price = "Price N/A"
        if price:
            formatted_price = f"💰 ₹ {format(price, ',.2f')}"

        # Cleaner Title Format
        # clean_title = (
        #     plan.replace("GB —", "GB •")
        #         .replace("Unlimited Data —", "Unlimited •")
        # )

        clean_title = plan.replace("—", "•")

        rows.append({
            "id": plan[:200],
            "title": clean_title[:24],
            "description": formatted_price
        })

    # ⬅ BACK
    if page > 1:
        rows.append({
            "id": "DATA_BACK",
            "title": "⬅ Previous Page"
        })

    # ➡ NEXT
    if page * per_page < total:
        rows.append({
            "id": "DATA_NEXT",
            "title": "Next Page ➡"
        })

    payload = {
        "messaging_product": "whatsapp",
        "to": user_id,
        "type": "interactive",
        "interactive": {
            "type": "list",
            "body": {
                "text": f"""📦 *Choose Your Data Plan*
🌍 {session['country']}
━━━━━━━━━━━━━━━
Page {page}
"""
            },
            "action": {
                "button": "View Plans",
                "sections": [
                    {
                        "title": "Available Plans",
                        "rows": rows
                    }
                ]
            }
        }
    }

    send_whatsapp(payload)