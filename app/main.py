# # # # from fastapi import FastAPI, Request, Response
# # # # from dotenv import load_dotenv
# # # # import os
# # # # import requests
# # # # import re
# # # # from app.real_services import paginate
# # # # from app.message_builder import send_country_list

import token
from fastapi import FastAPI, Request, Response
from dotenv import load_dotenv
import os
import requests
import re
import time

from app.session_store import get_session
from app.real_services import (
    search_countries,
    get_data_sizes_by_package,
    get_price_for_plan,
    get_plan_id,
    send_country_list,
    send_package_list,
    send_data_plan_list,
    paginate
)

load_dotenv()
app = FastAPI()

VERIFY_TOKEN = os.getenv("VERIFY_TOKEN")
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")

AUTH_API = os.getenv("AUTH_API_URL")
PURCHASE_API = os.getenv("PURCHASE_API_URL")
PASSPORT_API = os.getenv("PASSPORT_API_URL")
PARTNER_API = os.getenv("PARTNER_API_URL")
AFFILIATION_API = os.getenv("AFFILIATION_API_URL")

GRAPH_URL = f"https://graph.facebook.com/v24.0/{PHONE_NUMBER_ID}/messages"

import subprocess
import time
import requests

NGROK_PORT = 8001


def start_ngrok():
    # Kill existing ngrok (avoid ERR_NGROK_334)
    subprocess.call(["pkill", "ngrok"])

    # Start ngrok
    subprocess.Popen(
        ["ngrok", "http", str(NGROK_PORT)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.STDOUT
    )

    # Wait for ngrok to boot
    time.sleep(2)

    # Get public URL
    try:
        res = requests.get("http://127.0.0.1:4040/api/tunnels")
        url = res.json()["tunnels"][0]["public_url"]
        print(f"🚀 NGROK URL: {url}")
    except Exception as e:
        print("❌ Failed to get ngrok URL:", e)
        
        
def normalize_name(name):
    if not name:
        return ""
    return re.sub(r"\s+", "", name).lower()

async def receive_partner_submit(user_id, session):

    try:
        payload = {
            "vendorName": session["vendorName"],
            "vendorAddress": "N/A",
            "country": session["country"],
            "contactPersonName": session["contactPersonName"],
            "email": session["email"],
            "mobileNumber": session["mobile"],
            "companyWeblink": session["companyWeblink"],
            "remark": "From WhatsApp Bot",
            "vendorType": session["vendorType"],
            # "entityType": session.get("entityType"),
            # "affiliateType": session.get("affiliateType")
        }
        # optional fields only if exist
        if session.get("entityType"):
            payload["entityType"] = session["entityType"]

        if session.get("affiliateTypeId"):
            payload["affiliateType"] = session["affiliateTypeId"]

        print("🔥 FINAL PAYLOAD:", payload)

        res = requests.post(PARTNER_API, data=payload)

        print("🔥 API STATUS:", res.status_code)
        print("🔥 API RESPONSE:", res.text)

        api_response_text = res.text.lower()
        if "already applied" in api_response_text:
            send_text(user_id,
                "✅ You have already applied.\n\nPlease wait for verification."
            )
        elif res.status_code in [200, 201] and "success" in api_response_text:
            send_text(user_id,
                "✅ *Partner Registered Successfully!*\n\nOur team will contact you soon 🤝"
            )
        else:
            send_text(user_id, "❌ Submission failed. Please try again.")

    except Exception as e:
        print("❌ ERROR:", e)
        send_text(user_id, "❌ Something went wrong.")

    # 🔁 RESET
    session.clear()
    session["step"] = "main_menu"

    send_text(user_id,
        "🔄 What would you like to do next?\n\n"
        "1️⃣ Buy New eSIM\n"
        "2️⃣ Check Data Usage\n"
        "3️⃣ Business Partner"
    )

    return {"status": "done"}

# =====================================================
# SEND MESSAGE
# =====================================================
def send_whatsapp(payload):
    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json"
    }
    # response = requests.post(GRAPH_URL, json=payload, headers=headers)
    t = time.time()
    response = requests.post(GRAPH_URL, json=payload, headers=headers)
    print("⏱ WhatsApp Send:", round(time.time() - t, 3), "sec")

    print("📤 STATUS:", response.status_code)
    print("📤 RESPONSE:", response.text)
    return response

def send_text(to, message):
    send_whatsapp({
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": message}
    })


# =====================================================
# MASK FUNCTIONS
# =====================================================
def mask_email(email):
    try:
        name, domain = email.split("@")
        if len(name) <= 2:
            return name[0] + "***@" + domain
        return name[0] + "***" + name[-1] + "@" + domain
    except:
        return email


def mask_mobile(mobile):
    if len(mobile) >= 4:
        return mobile[:2] + "******" + mobile[-2:]
    return mobile


# =====================================================
# VERIFY WEBHOOK
# =====================================================
@app.get("/webhook/whatsapp")
async def verify(request: Request):
    print("hllo")
    if (
        request.query_params.get("hub.mode") == "subscribe"
        and request.query_params.get("hub.verify_token") == VERIFY_TOKEN
    ):
        return Response(
            content=request.query_params.get("hub.challenge"),
            media_type="text/plain"
        )
    return Response(content="Verification failed", status_code=403)


# =====================================================
# RECEIVE MESSAGE
# =====================================================

@app.post("/webhook/whatsapp")
async def receive(request: Request):
    start_time = time.time()
    timings = {}

    timings["webhook_received"] = start_time

    data = await request.json()
    print("🔥 INCOMING:", data)

    timings["json_parsed"] = time.time()

    try:
        # message = data["entry"][0]["changes"][0]["value"]["messages"][0]
        value = data["entry"][0]["changes"][0]["value"]

        # 🔥 Ignore status updates (sent/delivered/read)
        if "messages" not in value:
            return {"status": "status_update_ignored"}

        message = value["messages"][0]
        user_id = message["from"]
        session = get_session(user_id)
        message_id = message["id"]

        timings["message_extracted"] = time.time()

        if message.get("type") == "text":
            text = message["text"]["body"].strip()

        elif message.get("type") == "interactive":
            interactive = message["interactive"]
            if interactive["type"] == "list_reply":
                text = interactive["list_reply"]["id"]
            elif interactive["type"] == "button_reply":
                text = interactive["button_reply"]["id"]
            else:
                # session["processing"] = False
                return {"status": "ignored"}
            
        elif message.get("type") == "document":
            document = message["document"]
            media_id = document.get("id")

            session["document_id"] = media_id
            text = "DOCUMENT_UPLOADED"
        else:
            # session["processing"] = False
            return {"status": "ignored"}
    
    except:
        # session["processing"] = False
        return {"status": "no_message"}
    
    # session = get_session(user_id)


    # ===============================
    # 🔒 STRICT STEP LOCK
    # ===============================
    current_step = session.get("step")

    # If step just changed within 1 second, ignore extra messages
    current_time = time.time()
    last_step_time = session.get("last_step_time", 0)

    if current_time - last_step_time < 1:
        print("⚠ Rapid message ignored")
        return {"status": "rapid_ignored"}

    session["last_step_time"] = current_time

    # ===============================
    # ⏱ RATE LIMIT (1 second)
    # ===============================
    current_time = time.time()
    last_time = session.get("last_time", 0)

    if current_time - last_time < 1:
        # session["processing"] = False
        return {"status": "rate_limited"}

    session["last_time"] = current_time

    # 🔥 Duplicate delivery protection
    if session.get("last_message_id") == message_id:
        print("⚠ Duplicate message ignored")
        # session["processing"] = False
        return {"status": "duplicate_ignored"}

    session["last_message_id"] = message_id
    session["mobile"] = user_id[-10:]
    session["userId"] = user_id[-10:]

    step = session.get("step")
    print("STEP:", step, "| INPUT:", text)


    if step == "confirmation":

      if text == "CANCEL_ORDER":
          # send_text(user_id, "❌ Order Cancelled.\n\nType *Hi* to start again.")
          send_text(user_id, """
        ❌ *Order Cancelled Successfully*

          No charges were made.

          Type *Hi* to start again anytime.
          """)
          session.clear()
          return {"status": "cancelled"}

      if text == "CONFIRM_ORDER":
          payment_url = session.get("payment_url")

          if not payment_url:
              send_text(user_id, "❌ Payment link expired. Please start again.")
              session.clear()
              return {"status": "no_payment_url"}

          send_text(user_id, f"💳 Complete Payment Here:\n{payment_url}")
          session["step"] = "done"
          return {"status": "payment_link_sent"}

      return {"status": "ignored"}

    # =====================================================
    # START
    # =====================================================
    
    if text.lower().strip() == "hi" or text.lower().strip() == "start":
        session.clear()
        session["step"] = "main_menu"

        send_text(user_id,
            "👋 *Welcome to eSimNowAI*\n\n"
            "What would you like to do?\n\n"
            "1️⃣ Buy New eSIM\n"
            "2️⃣ Check Data Usage\n"
            "3️⃣ Business Partner\n\n"
            "Reply with option number 👇"
        )

        return {"status": "menu"}

    if not step:
        send_text(user_id, "⚠ Please type *Hi* to start new order.")
        # session["processing"] = False
        return {"status": "no_session"}

    if step == "main_menu":

        if text in ["1", "buy", "buy esim"]:
            session["step"] = "full_name"

            send_text(user_id,
                "✍️ Enter *Full Name* (as on Passport)"
            )
            return {"status": "buy_flow"}

        elif text in ["2", "usage", "check usage"]:
            session["step"] = "usage_iccid"

            send_text(user_id,
                "📊 Enter your *ICCID Number*\n\nExample:\n89103000010030xxxxxx"
            )
            return {"status": "usage_flow"}
        
        elif text in ["3", "partner", "business"]:
            session["step"] = "partner_menu"

            payload = {
                "messaging_product": "whatsapp",
                "to": user_id,
                "type": "interactive",
                "interactive": {
                    "type": "list",
                    "body": {
                        "text": "🤝 *Choose Partnership Type*"
                    },
                    "action": {
                        "button": "Select Option",
                        "sections": [
                            {
                                "title": "Partner Options",
                                "rows": [
                                    {
                                        "id": "TRAVEL_AGENT",
                                        "title": "Travel Agent"
                                    },
                                    {
                                        "id": "B2B_API",
                                        "title": "B2B API / White Label"
                                    },
                                    {
                                        "id": "AFFILIATE",
                                        "title": "Social Media Partner"
                                    }
                                ]
                            }
                        ]
                    }
                }
            }

            send_whatsapp(payload)

            return {"status": "partner_menu"}

        else:
            send_text(user_id, "❌ Please select valid option (1, 2 or 3)")
            return {"status": "invalid_menu"}

        
    # =====================================================
    # DATA USAGE CHECK
    # =====================================================

    if step == "usage_iccid":

        iccid = text.strip()

        send_text(user_id, "⏳ Fetching usage...")

        try:
            usage_res = requests.get(
                f"https://apiesim.connectingit.in/api/order/get-usage-by-iccid/{iccid}",
                timeout=15
            )

            data = usage_res.json()

            if usage_res.status_code != 200 or "data" not in data:
                send_text(user_id, "❌ Invalid ICCID or no data found.")
                return {"status": "usage_failed"}

            product = data["data"]["product"]
            usage = data["data"]["used"]

            message = f"""
    📊 *Data Usage Details*

    📦 Plan: {product.get("name")}
    📶 Total Data: {product.get("data")}
    📅 Validity: {product.get("validity")}

    📱 ICCID: {product.get("iccId")}
    📆 Purchased On: {product.get("purchasedOn")}

    ━━━━━━━━━━━━━━━

    📉 Used Data: {usage.get("usedData")} GB
    📌 Status: {usage.get("status")}

    ━━━━━━━━━━━━━━━
    """

            # ✅ Correct variable
            send_text(user_id, message.strip())

            # ✅ Back to menu
            session["step"] = "main_menu"

            send_text(user_id,
                "🔄 What would you like to do next?\n\n"
                "1️⃣ Buy New eSIM\n"
                "2️⃣ Check Data Usage\n"
                "3️⃣ Business Partner"
            )

            return {"status": "usage_success"}

        except Exception as e:
            print("USAGE ERROR:", e)
            send_text(user_id, "❌ Error fetching usage.")
            return {"status": "usage_error"}


    if step == "partner_menu":

        if text == "TRAVEL_AGENT":
            session["vendorType"] = "Agent"
            session["step"] = "partner_name"

            send_text(user_id, "👤 Enter your *Full Name*:")
            return {"status": "ask_name"}

        elif text == "B2B_API":
            # ❌ Yaha vendorType set mat karo
            session["step"] = "b2b_type_select"

            payload = {
                "messaging_product": "whatsapp",
                "to": user_id,
                "type": "interactive",
                "interactive": {
                    "type": "list",
                    "body": {
                        "text": "📊 *I am interested in:*"
                    },
                    "action": {
                        "button": "Select Option",
                        "sections": [
                            {
                                "title": "B2B Options",
                                "rows": [
                                    {
                                        "id": "API_INTEGRATION",
                                        "title": "API Integration"
                                    },
                                    {
                                        "id": "WHITE_LABEL",
                                        "title": "White Label Store"
                                    }
                                ]
                            }
                        ]
                    }
                }
            }

            send_whatsapp(payload)
            return {"status": "b2b_menu"}

        

        elif text == "AFFILIATE":
            session["vendorType"] = "Social Media Partner"
            session["step"] = "register_as"

            payload = {
                "messaging_product": "whatsapp",
                "to": user_id,
                "type": "interactive",
                "interactive": {
                    "type": "list",
                    "body": {
                        "text": "*🧾 Register as:*"
                    },
                    "action": {
                        "button": "Select",
                        "sections": [
                            {
                                "title": "Choose Type",
                                "rows": [
                                    {"id": "INDIVIDUAL", "title": "Individual"},
                                    {"id": "COMPANY", "title": "Company"}
                                ]
                            }
                        ]
                    }
                }
            }

            send_whatsapp(payload)
            return {"status": "register_type"}

        else:
            send_text(user_id, "❌ Please select valid option")
            return {"status": "invalid"}

        

    # ===============================
    # B2B SUB TYPE SELECT
    # ===============================
    if step == "b2b_type_select":

        mapping = {
            "API_INTEGRATION": "B2B API",
            "WHITE_LABEL": "B2B White Label"
        }

        if text not in mapping:
            send_text(user_id, "❌ Please select valid option")
            return {"status": "invalid"}

        # ✅ FINAL vendorType yahi set hoga
        session["vendorType"] = mapping[text]

        session["step"] = "partner_name"

        send_text(user_id, "👤 Enter your *Full Name*:")
        return {"status": "ask_name"}
    
    # ===============================
    # register_a
    # ===============================

    if step == "register_as":

        mapping = {
            "INDIVIDUAL": "Individual",
            "COMPANY": "Company"
        }

        if text not in mapping:
            send_text(user_id, "❌ Please select valid option")
            return {"status": "invalid"}

        session["entityType"] = mapping[text]

        session["step"] = "partner_name"

        send_text(user_id, "👤 Enter your *Full Name*:")
        return {"status": "ask_name"}

    # ===============================
    # NAME
    # ===============================
    if step == "partner_name":
        session["contactPersonName"] = text
        session["step"] = "partner_email"

        send_text(user_id, "📧 Enter your *Email*:")
        return {"status": "ask_email"}


    # ===============================
    # EMAIL
    # ===============================
    if step == "partner_email":
        session["email"] = text
        session["step"] = "partner_company"

        send_text(user_id, "🏢 Enter *Business / Company Name*:")
        return {"status": "ask_company"}


    # ===============================
    # COMPANY
    # ===============================
    if step == "partner_company":
        session["vendorName"] = text
        session["step"] = "partner_country"

        send_text(user_id, "🌍 Enter *Country*:")
        return {"status": "ask_country"}

    
    # ===============================
    # COUNTRY PAGINATION
    # ===============================
    if step == "partner_country_select" and text == "NEXT":
        session["country_page"] = session.get("country_page", 1) + 1

        results = session.get("partner_country_results", [])
        paginated, total = paginate(results, session["country_page"])

        send_country_list(user_id, paginated, session["country_page"], total, send_whatsapp)

        return {"status": "country_next"}


    if step == "partner_country_select" and text == "BACK":
        session["country_page"] = max(1, session.get("country_page", 1) - 1)

        results = session.get("partner_country_results", [])
        paginated, total = paginate(results, session["country_page"])

        send_country_list(user_id, paginated, session["country_page"], total, send_whatsapp)

        return {"status": "country_back"}
    
    if step == "partner_country":

        results = search_countries(text)

        if not results:
            send_text(user_id, "❌ Country not found. Please type again.")
            return {"status": "invalid"}

        session["partner_country_results"] = results
        session["country_page"] = 1 
        session["step"] = "partner_country_select"

        paginated, total = paginate(results, 1)

        send_country_list(user_id, paginated, 1, total, send_whatsapp)

        return {"status": "country_list"}

    # ===============================
    # COUNTRY SELECT (👉 ADD THIS HERE)
    # ===============================
    if step == "partner_country_select":

        results = session.get("partner_country_results", [])

        selected = None
        for c in results:
            if c["name"] == text:
                selected = c["name"]
                break

        if not selected:
            send_text(user_id, "❌ Please select country from list.")
            return {"status": "invalid"}

        session["country"] = selected
        session["step"] = "partner_website"

        send_text(user_id, "🌐 Enter *Website* (or type *skip*):")

        return {"status": "country_selected"}


    # ===============================
    # WEBSITE
    # ===============================

    if step == "partner_website":
        session["companyWeblink"] = text if text.lower() != "skip" else "N/A"

        # ✅ ONLY FOR AFFILIATE
        if session.get("vendorType") == "Social Media Partner":

            try:
                res = requests.get(AFFILIATION_API, timeout=10)
                data = res.json().get("data", [])

                session["affiliation_list"] = data

                rows = []
                for item in data:
                    title = str(item.get("affiliation_type", "")).strip()
                    row_id = str(item.get("affiliation_type_id", "")).strip()

                    if not title or not row_id:
                        continue

                    rows.append({
                        "id": row_id[:50],
                        "title": title[:24]
                    })

                rows = rows[:10]

                payload = {
                    "messaging_product": "whatsapp",
                    "to": user_id,
                    "type": "interactive",
                    "interactive": {
                        "type": "list",
                        "body": {
                            "text": "📊 *Select Partnership Category*"
                        },
                        "action": {
                            "button": "Select",
                            "sections": [
                                {
                                    "title": "Affiliate Options",
                                    "rows": rows
                                }
                            ]
                        }
                    }
                }

                session["step"] = "affiliate_select"
                send_whatsapp(payload)

                return {"status": "affiliate_menu"}

            except Exception as e:
                print("AFFILIATION ERROR:", e)
                send_text(user_id, "❌ Failed to load affiliate types")
                return {"status": "error"}

        # ✅ FOR TRAVEL AGENT + B2B → DIRECT SUBMIT
        else:
            send_text(user_id, "⏳ Submitting your request...")

            try:
                payload = {
                    "vendorName": session["vendorName"],
                    "vendorAddress": "N/A",
                    "country": session["country"],
                    "contactPersonName": session["contactPersonName"],
                    "email": session["email"],
                    "mobileNumber": session["mobile"],
                    "companyWeblink": session["companyWeblink"],
                    "remark": "From WhatsApp Bot",
                    "vendorType": session["vendorType"]
                }

                print("🔥 FINAL PAYLOAD:", payload)

                res = requests.post(PARTNER_API, data=payload)
                api_response_text = res.text.lower()

                if "already applied" in api_response_text:
                    send_text(user_id,
                        "✅ You have already applied.\nPlease wait for verification."
                    )

                elif res.status_code in [200, 201] and "success" in api_response_text:
                    send_text(user_id,
                        "✅ *Partner Registered Successfully!*\n\nOur team will contact you soon 🤝"
                    )

                else:
                    send_text(user_id, "❌ Submission failed.")

            except Exception as e:
                print("ERROR:", e)
                send_text(user_id, "❌ Something went wrong.")

            # 🔁 BACK TO MENU
            session.clear()
            session["step"] = "main_menu"

            send_text(user_id,
                "🔄 What would you like to do next?\n\n"
                "1️⃣ Buy New eSIM\n"
                "2️⃣ Check Data Usage\n"
                "3️⃣ Business Partner"
            )

            return {"status": "partner_done"}

    # ===============================
    # AFFILIATE TYPE SELECT
    # ===============================
    if step == "affiliate_select":

        affiliate_list = session.get("affiliation_list", [])

        selected = None

        for item in affiliate_list:
            if str(item.get("affiliation_type_id")) == text:
                selected = item.get("affiliation_type")

                session["partnerCategoryId"] = text

                break

        if not selected:
            send_text(user_id, "❌ Please select valid affiliate type")
            return {"status": "invalid"}

        # ✅ SAVE VALUE
        session["partnerCategory"] = selected

        print("✅ SELECTED PARTNER CATEGORY:", selected)  # DEBUG

        # 👉 NEXT STEP
        # session["step"] = "partner_submit"

        send_text(user_id, "⏳ Submitting your request...")

        # 🔥 DIRECT CALL (IMPORTANT)
        return await receive_partner_submit(user_id, session)
    # =====================================================
    # FULL NAME
    # =====================================================
    if step == "full_name":
        if not re.fullmatch(r"[A-Za-z ]{3,}", text):
            send_text(user_id, "❌ Invalid Full Name.")
            return {"status": "invalid"}

        session["fullName"] = text.strip()
        session["step"] = "email"

        send_text(user_id, "📧 Enter *Gmail:*")
        session["waiting_for_input"] = True
        return {"status": "ok"}

    # =====================================================
    # EMAIL
    # =====================================================
    if step == "email":
        if not re.fullmatch(r"^[a-zA-Z0-9._%+-]+@gmail\.com$", text):
            send_text(user_id, "❌ Enter valid Gmail.")
            # session["processing"] = False
            return {"status": "invalid"}

        session["email"] = text
        session["step"] = "country_search"
        send_text(user_id, "🌍 Type *Country Name:*")
        session["waiting_for_input"] = True
        # session["processing"] = False
        return {"status": "ok"}

    # =====================================================
    # COUNTRY SEARCH
    # =====================================================
    if step == "country_search":
        # results = search_countries(text)

        t = time.time()
        results = search_countries(text)
        timings["country_search"] = time.time()
        print("⏱ Country Search:", round(time.time() - t, 3), "sec")

        if not results:
            send_text(user_id, "❌ *Country not found.*\n\n🌍 Please type country name again:")
            # session["processing"] = False
            return {"status": "invalid"}

        session["country_results"] = results
        session["step"] = "country_select"

        paginated, total = paginate(results, 1)
        send_country_list(user_id, paginated, 1, total, send_whatsapp)
        session["waiting_for_input"] = True
        # session["processing"] = False
        return {"status": "ok"}

    # =====================================================
    # COUNTRY SELECT
    # =====================================================
    if step == "country_select":
        results = session.get("country_results", [])

        selected = None
        for c in results:
            if c["name"] == text:
                selected = c["name"]
                break

        if not selected:
            send_text(user_id, "❌ Please select country from list.")
            # session["processing"] = False
            return {"status": "invalid"}

        session["country"] = selected
        session["step"] = "package_select"
        send_package_list(user_id, send_whatsapp)
        session["waiting_for_input"] = True
        # session["processing"] = False
        return {"status": "ok"}

    # =====================================================
    # PACKAGE SELECT
    # =====================================================
    if step == "package_select":
        if text not in ["Minimal", "Medium", "Heavy"]:
            send_text(user_id, "❌ Select valid package.")
            # session["processing"] = False
            return {"status": "invalid"}

        session["package"] = text
        session["step"] = "data_select"

        # plans = get_data_sizes_by_package(session["country"], text)

        t = time.time()
        plans = get_data_sizes_by_package(session["country"], text)
        timings["plan_fetch"] = time.time()
        print("⏱ Plan Fetch:", round(time.time() - t, 3), "sec")

        session["data_options"] = plans
        session["data_page"] = 1
        # send_data_plan_list(user_id, session)
        # send_text(user_id, "📦 Select Plan:\n\n" + "\n".join(plans))
        send_data_plan_list(user_id, session, send_whatsapp)
        session["waiting_for_input"] = True
        # session["processing"] = False
        return {"status": "ok"}


    # Pagination Handling
    if text == "DATA_NEXT":
        session["data_page"] = session.get("data_page", 1) + 1
        send_data_plan_list(user_id, session, send_whatsapp)
        return {"status": "page_next"}

    if text == "DATA_BACK":
        session["data_page"] = max(1, session.get("data_page", 1) - 1)
        send_data_plan_list(user_id, session, send_whatsapp)
        return {"status": "page_back"}

    # =====================================================
    # DATA SELECT
    # =====================================================
    if step == "data_select":
        plans = session.get("data_options", [])

        if text not in plans:
            send_text(user_id, "❌ Select valid plan.")
            # session["processing"] = False
            return {"status": "invalid"}

        session["data"] = text
        session["step"] = "passport_no"
        send_text(user_id, "🛂 Enter *file Number(last page):*\n\n eg:GZ1212121212121")
        session["waiting_for_input"] = True
        # session["processing"] = False
        return {"status": "ok"}

    # =====================================================
    # PASSPORT NUMBER
    # =====================================================
    if step == "passport_no":
        session["passport"] = text.upper()
        session["step"] = "passport_dob"
        send_text(user_id, "📅 Enter *DOB* (YYYY-MM-DD):")
        session["waiting_for_input"] = True
        # session["processing"] = False
        return {"status": "ok"}

    # =====================================================
    # DOB + VERIFY + AUTH + PURCHASE
    # =====================================================
    if step == "passport_dob":

        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
            send_text(user_id, "❌ Invalid DOB format.")
            # session["processing"] = False
            return {"status": "invalid"}

        session["dob"] = text

        passport_res = requests.post(
            PASSPORT_API,
            json={
                "fileNumber": session["passport"],
                "dob": session["dob"]
            },
            timeout=15
        )

        try:
            passport_data = passport_res.json()
            print("PASSPORT RESPONSE:", passport_data)
        except:
            send_text(user_id, "❌ Passport verification error.")
            session["step"] = "passport_no"
            return {"status": "passport_error"}

        passport_info = passport_data.get("data")

        if passport_res.status_code != 200 or not passport_info:
            send_text(user_id, "❌ Passport verification failed.")
            session["step"] = "passport_no"
            return {"status": "passport_invalid"}

        if passport_info.get("status") != "VALID" or not passport_info.get("isVerified"):
            send_text(user_id, "❌ Passport not valid.")
            session["step"] = "passport_no"
            return {"status": "passport_invalid"}
        

        passport_name = passport_info.get("name", "")
        passport_dob = passport_info.get("dob", "").split("T")[0]

        user_name = session.get("fullName", "")
        user_dob = session.get("dob", "")

        passport_name_norm = normalize_name(passport_name)
        user_name_norm = normalize_name(user_name)

        if passport_name_norm != user_name_norm or passport_dob != user_dob:
            send_text(
                user_id,
                "❌ Verification Failed!\n\n"
                "Name or DOB does not match passport records."
            )
            session.clear()
            return {"status": "kyc_failed"}

        name_parts = session["fullName"].split(" ", 1)

        first_name = name_parts[0]
        last_name = name_parts[1] if len(name_parts) > 1 else ""

        # -------- AUTH --------
        auth_res = requests.post(
            AUTH_API,
            json={
                "userId": session["userId"],
                # "firstName": session["firstName"],
                # "lastName": session["lastName"],
                "firstName": first_name,
                "lastName": last_name,
                "email": session["email"],
                "mobile": session["mobile"],
                "platform": "whatsapp"
            },
            timeout=15
        )

        if auth_res.status_code != 200:
            send_text(user_id, "❌ Authentication failed.")
            session.clear()
            # session["processing"] = False
            return {"status": "auth_failed"}

        token = auth_res.json()["data"]["accessToken"]

        # -------- PURCHASE --------
        plan_id = get_plan_id(session["country"], session["data"])

        print("PLAN ID:", plan_id)
        print("TOKEN:", token)

        purchase_res = requests.post(
            PURCHASE_API,
            json={
                "planId": plan_id,
                "platform": "whatsapp",
                "mobile": session["mobile"],
                "email": session["email"]
            },
            headers={"Authorization": f"Bearer {token}"},
            timeout=20
        )
        print("PURCHASE STATUS CODE:", purchase_res.status_code)
        print("PURCHASE RAW RESPONSE:", purchase_res.text)
        
        if purchase_res.status_code != 200:
            send_text(user_id, "❌ Purchase failed.")
            session.clear()
            # session["processing"] = False
            return {"status": "purchase_failed"}

        payment_url = purchase_res.text.strip()
        session["payment_url"] = payment_url


        # -------- SUMMARY --------
        price = get_price_for_plan(session["country"], session["data"])
        formatted_price = format(price, ",.2f") if price else "0.00"

        # Masked details
        masked_email = mask_email(session["email"])
        masked_mobile = mask_mobile(session["mobile"])

        summary_text = f"""
        ━━━━━━━━━━━━━━━
        🧾 *Order Preview*

        📦 {session["data"]}
        🌍 {session["country"]}
        💰 ₹ {formatted_price}

        ━━━━━━━━━━━━━━━

        👤 {session["fullName"].title()}
        📧 {masked_email}
        📱 {masked_mobile}

        ━━━━━━━━━━━━━━━
        ⚡ Instant Activation
        🌐 Secure Payment
        ━━━━━━━━━━━━━━━
        """

        # Send Interactive Buttons
        payload = {
          "messaging_product": "whatsapp",
          "to": user_id,
          "type": "interactive",
          "interactive": {
              "type": "button",
              "body": {
                  "text": summary_text.strip()
              },
              "action": {
                  "buttons": [
                      {
                          "type": "reply",
                          "reply": {
                              "id": "CONFIRM_ORDER",
                              "title": "💳 Pay Now"
                          }
                      },
                      {
                          "type": "reply",
                          "reply": {
                              "id": "CANCEL_ORDER",
                              "title": "❌ Cancel"
                          }
                      }
                  ]
              }
          }
      }
        send_whatsapp(payload)

        session["step"] = "confirmation"

        return {"status": "awaiting_confirmation"}
    
    return {"status": "ignored"}



@app.on_event("startup")
async def startup_event():
    start_ngrok()