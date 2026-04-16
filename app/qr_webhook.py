# # from fastapi import FastAPI, Request
# # import httpx
# # import os
# # from dotenv import load_dotenv

# # load_dotenv()

# # app = FastAPI()

# # WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN")
# # PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")

# # GRAPH_URL = f"https://graph.facebook.com/v18.0/{PHONE_NUMBER_ID}/messages"

# # @app.post("/webhook/qr-received-whatsapp")
# # async def receive_qr(request: Request):
# #     data = await request.json()
# #     print("🔥 QR WEBHOOK RECEIVED:", data)

# #     user_id = data.get("userId")
# #     qr_url = data.get("qrImageUrl")
# #     order_id = data.get("orderId")
# #     iccid = data.get("iccid")

# #     if not user_id or not qr_url:
# #         return {"status": "invalid payload"}

# #     headers = {
# #         "Authorization": f"Bearer {WHATSAPP_TOKEN}",
# #         "Content-Type": "application/json"
# #     }

# #     async with httpx.AsyncClient() as client:
# #         response = await client.post(
# #             GRAPH_URL,
# #             headers=headers,
# #             json={
# #                 "messaging_product": "whatsapp",
# #                 "to": user_id,
# #                 "type": "image",
# #                 "image": {
# #                     "link": qr_url,
# #                     "caption": f"""🎉 eSIM Activated Successfully!

# # 📦 Order ID: {order_id}
# # 📱 ICCID: {iccid}

# # Scan the QR to install your eSIM."""
# #                 }
# #             }
# #         )

# #         print("GRAPH STATUS:", response.status_code)
# #         print("GRAPH RESPONSE:", response.text)

# #     return {"status": "QR sent successfully"}

# from fastapi import FastAPI, Request, HTTPException
# import httpx
# import json
# import os

# app = FastAPI()

# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# TOKEN_FILE = os.path.join(BASE_DIR, "token.json")


# # ✅ Helper: Save token to file
# def save_token(token: str, phone_number_id: str):
#     data = {
#         "token": token,
#         "phone_number_id": phone_number_id
#     }
#     with open(TOKEN_FILE, "w") as f:
#         json.dump(data, f)


# # ✅ Helper: Load token from file
# def load_token():
#     if not os.path.exists(TOKEN_FILE):
#         return None, None

#     with open(TOKEN_FILE, "r") as f:
#         data = json.load(f)

#     return data.get("token"), data.get("phone_number_id")


# # ✅ 1️⃣ Route to Save WhatsApp Config
# @app.post("/set-whatsapp-config")
# async def set_whatsapp_config(request: Request):
#     data = await request.json()

#     token = data.get("token")
#     phone_number_id = data.get("phone_number_id")

#     if not token or not phone_number_id:
#         raise HTTPException(
#             status_code=400,
#             detail="token and phone_number_id required"
#         )

#     save_token(token, phone_number_id)

#     return {"status": "WhatsApp config saved in token.json"}


# # ✅ 2️⃣ QR Webhook
# @app.post("/webhook/qr-received-whatsapp")
# async def receive_qr(request: Request):

#     token, phone_number_id = load_token()
#     print(token,phone_number_id,"tes")

#     # # ✅ LOCAL TEST MODE (no WhatsApp required)
#     # if not token or not phone_number_id:
#     #     print("⚠ Running in LOCAL TEST MODE")

#     #     data = await request.json()

#     #     return {
#     #         "status": "test mode success",
#     #         "message": "WhatsApp config not set, but API working",
#     #         "data": data
#     #     }
#     if not token or not phone_number_id:
#         raise HTTPException(
#             status_code=400,
#             detail="WhatsApp config not set"
#         )

#     data = await request.json()
#     print("🔥 QR WEBHOOK RECEIVED:", data)

#     user_id = data.get("userId")
#     qr_url = data.get("qrImageUrl")
#     order_id = data.get("orderId")
#     iccid = data.get("iccid")

#     if not user_id or not qr_url:
#         raise HTTPException(status_code=400, detail="Invalid payload")

#     GRAPH_URL = f"https://graph.facebook.com/v18.0/{phone_number_id}/messages"

#     headers = {
#         "Authorization": f"Bearer {token}",
#         "Content-Type": "application/json"
#     }


# #     payload = {
# #         "messaging_product": "whatsapp",
# #         "to": user_id,
# #         "type": "image",
# #         "image": {
# #             "link": qr_url,
# #             "caption": f"""🎉 eSIM Activated Successfully!

# # 📦 Order ID: {order_id}
# # 📱 ICCID: {iccid}

# # Scan the QR to install your eSIM."""
# #         }
# #     }

#     # Detect file type
#     if qr_url.lower().endswith(".pdf"):
#         payload = {
#             "messaging_product": "whatsapp",
#             "to": user_id,
#             "type": "document",
#             "document": {
#                 "link": qr_url,
#                 "filename": "eSIM.pdf",
#                 "caption": f"""🎉 eSIM Activated Successfully!

#     📦 Order ID: {order_id}
#     📱 ICCID: {iccid}

#     Download and install your eSIM."""
#             }
#         }
#     else:
#         payload = {
#             "messaging_product": "whatsapp",
#             "to": user_id,
#             "type": "image",
#             "image": {
#                 "link": qr_url,
#                 "caption": f"""🎉 eSIM Activated Successfully!

#     📦 Order ID: {order_id}
#     📱 ICCID: {iccid}
#     Scan the QR to install your eSIM."""
#             }
#         }
#     print("📤 FINAL PAYLOAD:", payload)

#     async with httpx.AsyncClient(timeout=20.0) as client:
#         response = await client.post(
#             GRAPH_URL,
#             headers=headers,
#             json=payload
#         )

#         print("GRAPH STATUS:", response.status_code)
#         print("GRAPH RESPONSE:", response.text)

#         if response.status_code != 200:
#             raise HTTPException(
#                 status_code=response.status_code,
#                 detail=response.text
#             )

#     return {"status": "QR sent successfully"}

# from fastapi import FastAPI, Request, HTTPException
# import httpx
# import json
# import os
# import requests  # ✅ added

# app = FastAPI()

# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# TOKEN_FILE = os.path.join(BASE_DIR, "token.json")


# # ===============================
# # ✅ Helper: Save token
# # ===============================
# def save_token(token: str, phone_number_id: str):
#     data = {
#         "token": token,
#         "phone_number_id": phone_number_id
#     }
#     with open(TOKEN_FILE, "w") as f:
#         json.dump(data, f)


# # ===============================
# # ✅ Helper: Load token
# # ===============================
# def load_token():
#     if not os.path.exists(TOKEN_FILE):
#         return None, None

#     with open(TOKEN_FILE, "r") as f:
#         data = json.load(f)

#     return data.get("token"), data.get("phone_number_id")


# # ===============================
# # ✅ NEW: Upload media to WhatsApp
# # ===============================
# def upload_media(file_url, token, phone_number_id):
#     try:
#         # Step 1: Download file
#         file_res = requests.get(file_url)

#         if file_res.status_code != 200:
#             raise Exception("Failed to download file")

#         # Step 2: Upload to WhatsApp
#         files = {
#             'file': ('esim.pdf', file_res.content, 'application/pdf')
#         }

#         data = {
#             "messaging_product": "whatsapp"
#         }

#         headers = {
#             "Authorization": f"Bearer {token}"
#         }

#         upload_url = f"https://graph.facebook.com/v18.0/{phone_number_id}/media"

#         res = requests.post(upload_url, headers=headers, files=files, data=data)

#         print("📤 MEDIA UPLOAD RESPONSE:", res.text)

#         return res.json().get("id")

#     except Exception as e:
#         print("❌ MEDIA UPLOAD FAILED:", str(e))
#         return None


# # ===============================
# # ✅ 1️⃣ Save WhatsApp Config
# # ===============================
# @app.post("/set-whatsapp-config")
# async def set_whatsapp_config(request: Request):
#     data = await request.json()

#     token = data.get("token")
#     phone_number_id = data.get("phone_number_id")

#     if not token or not phone_number_id:
#         raise HTTPException(
#             status_code=400,
#             detail="token and phone_number_id required"
#         )

#     save_token(token, phone_number_id)

#     return {"status": "WhatsApp config saved in token.json"}


# # ===============================
# # ✅ 2️⃣ QR Webhook
# # ===============================
# @app.post("/webhook/qr-received-whatsapp")
# async def receive_qr(request: Request):

#     token, phone_number_id = load_token()
#     print(token, phone_number_id, "tes")

#     if not token or not phone_number_id:
#         raise HTTPException(
#             status_code=400,
#             detail="WhatsApp config not set"
#         )

#     data = await request.json()
#     print("🔥 QR WEBHOOK RECEIVED:", data)

#     user_id = data.get("userId")
#     qr_url = data.get("qrImageUrl")
#     order_id = data.get("orderId")
#     iccid = data.get("iccid")

#     if not user_id or not qr_url:
#         raise HTTPException(status_code=400, detail="Invalid payload")

#     GRAPH_URL = f"https://graph.facebook.com/v18.0/{phone_number_id}/messages"

#     headers = {
#         "Authorization": f"Bearer {token}",
#         "Content-Type": "application/json"
#     }

#     # ===============================
#     # ✅ FILE TYPE HANDLING
#     # ===============================
#     if qr_url.lower().endswith(".pdf"):

#         print("📥 Processing PDF...")

#         media_id = upload_media(qr_url, token, phone_number_id)

#         if not media_id:
#             print("⚠ Fallback to URL sending")
#             # fallback if upload fails
#             payload = {
#                 "messaging_product": "whatsapp",
#                 "to": user_id,
#                 "type": "text",
#                 "text": {
#                     "body": f"""📥 Your eSIM PDF is ready:

# {qr_url}

# (Order ID: {order_id})"""
#                 }
#             }
#         else:
#             payload = {
#                 "messaging_product": "whatsapp",
#                 "to": user_id,
#                 "type": "document",
#                 "document": {
#                     "id": media_id,
#                     "filename": "eSIM.pdf",
#                     "caption": f"""🎉 eSIM Activated Successfully!

# 📦 Order ID: {order_id}
# 📱 ICCID: {iccid}

# Download and install your eSIM."""
#                 }
#             }

#     else:
#         print("🖼 Sending Image...")

#         payload = {
#             "messaging_product": "whatsapp",
#             "to": user_id,
#             "type": "image",
#             "image": {
#                 "link": qr_url,
#                 "caption": f"""🎉 eSIM Activated Successfully!

# 📦 Order ID: {order_id}
# 📱 ICCID: {iccid}

# Scan the QR to install your eSIM."""
#             }
#         }

#     print("📤 FINAL PAYLOAD:", payload)

#     # ===============================
#     # ✅ SEND MESSAGE
#     # ===============================
#     async with httpx.AsyncClient(timeout=20.0) as client:
#         response = await client.post(
#             GRAPH_URL,
#             headers=headers,
#             json=payload
#         )

#         print("GRAPH STATUS:", response.status_code)
#         print("GRAPH RESPONSE:", response.text)

#         if response.status_code != 200:
#             raise HTTPException(
#                 status_code=response.status_code,
#                 detail=response.text
#             )

#     return {"status": "QR sent successfully"}

from fastapi import FastAPI, Request, HTTPException
import httpx
import json
import os
import requests

app = FastAPI()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TOKEN_FILE = os.path.join(BASE_DIR, "token.json")


# ===============================
# ✅ Helper: Save token
# ===============================
def save_token(token: str, phone_number_id: str):
    data = {
        "token": token,
        "phone_number_id": phone_number_id
    }
    with open(TOKEN_FILE, "w") as f:
        json.dump(data, f)


# ===============================
# ✅ Helper: Load token
# ===============================
def load_token():
    if not os.path.exists(TOKEN_FILE):
        return None, None

    with open(TOKEN_FILE, "r") as f:
        data = json.load(f)

    return data.get("token"), data.get("phone_number_id")


# ===============================
# ✅ Upload media to WhatsApp
# ===============================
def upload_media(file_url, token, phone_number_id):
    try:
        print("\n📥 DOWNLOADING FILE:", file_url)

        file_res = requests.get(file_url)

        print("📥 DOWNLOAD STATUS:", file_res.status_code)
        print("📥 FILE SIZE:", len(file_res.content))

        if file_res.status_code != 200:
            raise Exception("Failed to download file")

        files = {
            'file': ('esim.pdf', file_res.content, 'application/pdf')
        }

        data = {
            "messaging_product": "whatsapp"
        }

        headers = {
            "Authorization": f"Bearer {token}"
        }

        upload_url = f"https://graph.facebook.com/v18.0/{phone_number_id}/media"

        print("🚀 UPLOADING TO WHATSAPP...")

        res = requests.post(upload_url, headers=headers, files=files, data=data)

        print("📤 MEDIA UPLOAD STATUS:", res.status_code)
        print("📤 MEDIA UPLOAD RESPONSE:", res.text)

        media_id = res.json().get("id")
        print("📤 MEDIA ID:", media_id)

        return media_id

    except Exception as e:
        print("❌ MEDIA UPLOAD FAILED:", str(e))
        return None


# ===============================
# ✅ Save WhatsApp Config
# ===============================
@app.post("/set-whatsapp-config")
async def set_whatsapp_config(request: Request):
    data = await request.json()

    token = data.get("token")
    phone_number_id = data.get("phone_number_id")

    if not token or not phone_number_id:
        raise HTTPException(
            status_code=400,
            detail="token and phone_number_id required"
        )

    save_token(token, phone_number_id)

    return {"status": "WhatsApp config saved in token.json"}


# ===============================
# ✅ QR Webhook
# ===============================
@app.post("/webhook/qr-received-whatsapp")
async def receive_qr(request: Request):
    
    print("\n🚀 WEBHOOK HIT STARTED 🚀")  

    # ✅ ADD HERE
    body = await request.body()
    print("📦 RAW BODY:", body)

    # ✅ THEN JSON parse karo
    data = await request.json()
    print("🔥 QR WEBHOOK RECEIVED:", data) 

    token, phone_number_id = load_token()

    print("\n🔑 TOKEN:", token[:20], "...")
    print("📱 PHONE NUMBER ID:", phone_number_id)

    if not token or not phone_number_id:
        raise HTTPException(
            status_code=400,
            detail="WhatsApp config not set"
        )

    data = await request.json()
    print("\n🔥 QR WEBHOOK RECEIVED:", data)

    user_id = data.get("userId")
    qr_url = data.get("qrImageUrl")
    order_id = data.get("orderId")
    iccid = data.get("iccid")

    if not user_id or not qr_url:
        raise HTTPException(status_code=400, detail="Invalid payload")

    GRAPH_URL = f"https://graph.facebook.com/v18.0/{phone_number_id}/messages"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    # ===============================
    # FILE TYPE HANDLING
    # ===============================
    if qr_url.lower().endswith(".pdf"):

        print("\n📄 TYPE: PDF DETECTED")

        media_id = upload_media(qr_url, token, phone_number_id)

        if not media_id:
            print("⚠ MEDIA UPLOAD FAILED → FALLBACK TO TEXT")

            payload = {
                "messaging_product": "whatsapp",
                "to": user_id,
                "type": "text",
                "text": {
                    "body": f"""📥 Your eSIM PDF is ready:

{qr_url}

(Order ID: {order_id})"""
                }
            }

        else:
            payload = {
                "messaging_product": "whatsapp",
                "to": user_id,
                "type": "document",
                "document": {
                    "id": media_id,
                    "filename": "eSIM.pdf",
                    "caption": f"""🎉 eSIM Activated Successfully!

📦 Order ID: {order_id}
📱 ICCID: {iccid}

Download and install your eSIM."""
                }
            }

    else:
        print("\n🖼 TYPE: IMAGE DETECTED")

        payload = {
            "messaging_product": "whatsapp",
            "to": user_id,
            "type": "image",
            "image": {
                "link": qr_url,
                "caption": f"""🎉 eSIM Activated Successfully!

📦 Order ID: {order_id}
📱 ICCID: {iccid}

Scan the QR to install your eSIM."""
            }
        }

    print("\n🚀 SENDING MESSAGE TO WHATSAPP...")
    print("📤 FINAL PAYLOAD:", payload)

    # ===============================
    # SEND MESSAGE
    # ===============================
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.post(
            GRAPH_URL,
            headers=headers,
            json=payload
        )

        print("\n📡 GRAPH STATUS:", response.status_code)
        print("📡 GRAPH RESPONSE:", response.text)

        try:
            print("📡 GRAPH JSON:", response.json())
        except:
            print("⚠ RESPONSE NOT JSON")

        if response.status_code != 200:
            print("❌ WHATSAPP SEND FAILED")
            raise HTTPException(
                status_code=response.status_code,
                detail=response.text
            )

    return {"status": "QR sent successfully"}