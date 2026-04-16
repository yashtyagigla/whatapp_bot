def text_message(to, body):
    return {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": body}
    }

def button_message(to, body, buttons):
    return {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {"text": body},
            "action": {"buttons": buttons}
        }
    }

def send_country_list(to, countries, page, total, send_whatsapp):
    rows = []

    for c in countries:
        rows.append({
            "id": c["country"],
            "title": c["country"]
        })

    if page > 1:
        rows.append({
            "id": "BACK",
            "title": "⬅ Back"
        })

    if page * 8 < total:
        rows.append({
            "id": "NEXT",
            "title": "Next ➡"
        })

    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "interactive",
        "interactive": {
            "type": "list",
            "body": {"text": "🌍 Select Country:"},
            "action": {
                "button": "Choose",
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