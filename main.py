
import os
import psycopg
import json
import urllib.request
import urllib.error
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from starlette.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from fastapi import Request
from fastapi.responses import PlainTextResponse


load_dotenv()

WHATSAPP_ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")
WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
WHATSAPP_BUSINESS_ACCOUNT_ID = os.getenv("WHATSAPP_BUSINESS_ACCOUNT_ID")
WHATSAPP_VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN")
print("WHATSAPP VERIFY TOKEN LOADED:", bool(WHATSAPP_VERIFY_TOKEN))

app = FastAPI(title="Caller ID Customer Identification API")
latest_whatsapp_event = None

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class IncomingCall(BaseModel):
    phone_number: str


class CustomerRegistration(BaseModel):
    name: str
    phone_number: str
    email: str | None = None
    location: str
    lead_source: str


@app.get("/")
def home():
    return {"message": "Caller ID API is running"}


@app.post("/incoming-call")
def identify_customer(call: IncomingCall):

    phone_number = call.phone_number.strip()
    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise HTTPException(status_code=500, detail="Database URL is missing")

    try:
        with psycopg.connect(database_url) as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT customer_id, name, phone_number, email,
                           location, lead_source
                    FROM customers
                    WHERE phone_number = %s
                    """,
                    (phone_number,)
                )
                customer = cursor.fetchone()

        if customer:
            return {
                "status": "existing_customer",
                "customer": {
                    "customer_id": customer[0],
                    "name": customer[1],
                    "phone_number": customer[2],
                    "email": customer[3],
                    "location": customer[4],
                    "lead_source": customer[5]
                }
            }

        return {
            "status": "new_customer",
            "message": "Customer not found"
        }

    except psycopg.Error as e:
        print("DATABASE ERROR:", repr(e))
        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )


@app.post("/register-customer")
def register_customer(customer: CustomerRegistration):

    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise HTTPException(
            status_code=500,
            detail="Database URL is missing"
        )

    name = customer.name.strip()
    phone_number = customer.phone_number.strip()
    location = customer.location.strip()
    lead_source = customer.lead_source.strip()
    email = customer.email.strip() if customer.email else None

    if not name or not phone_number or not location or not lead_source:
        raise HTTPException(
            status_code=400,
            detail="Please fill in all required fields"
        )

    try:
        with psycopg.connect(database_url) as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO customers
                        (name, phone_number, email, location, lead_source)
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING customer_id, name, phone_number,
                              email, location, lead_source
                    """,
                    (name, phone_number, email, location, lead_source)
                )

                new_customer = cursor.fetchone()

        return {
            "status": "success",
            "message": "Customer registered successfully",
            "customer": {
                "customer_id": new_customer[0],
                "name": new_customer[1],
                "phone_number": new_customer[2],
                "email": new_customer[3],
                "location": new_customer[4],
                "lead_source": new_customer[5]
            }
        }

    except psycopg.errors.UniqueViolation:
        raise HTTPException(
            status_code=409,
            detail="This phone number is already registered"
        )

    except psycopg.Error as e:
        print("DATABASE ERROR:", repr(e))
        raise HTTPException(
            status_code=500,
            detail="Customer registration failed"
        )

class WhatsAppTestMessage(BaseModel):
    recipient_phone: str


@app.post("/send-whatsapp-test")
def send_whatsapp_test(data: WhatsAppTestMessage):

    if not WHATSAPP_ACCESS_TOKEN or not WHATSAPP_PHONE_NUMBER_ID:
        raise HTTPException(
            status_code=500,
            detail="WhatsApp credentials are missing"
        )

    url = (
        f"https://graph.facebook.com/v27.0/"
        f"{WHATSAPP_PHONE_NUMBER_ID}/messages"
    )

    payload = {
        "messaging_product": "whatsapp",
        "to": data.recipient_phone,
        "type": "template",
        "template": {
            "name": "hello_world",
            "language": {
                "code": "en_US"
            }
        }
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            result = json.loads(response.read().decode("utf-8"))

        return {
            "success": True,
            "message": "WhatsApp message sent successfully",
            "data": result
        }

    except urllib.error.HTTPError as error:
        error_data = error.read().decode("utf-8")
        raise HTTPException(
            status_code=error.code,
            detail=error_data
        )

    except urllib.error.URLError as error:
        raise HTTPException(
            status_code=500,
            detail=str(error.reason)
        )



@app.post("/webhook")
async def receive_whatsapp_message(request: Request):
    global latest_whatsapp_event

    data = await request.json()

    print("\n========== WHATSAPP WEBHOOK ==========")

    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        return {"success": False, "message": "Database URL is missing"}

    try:
        with psycopg.connect(database_url) as conn:
            with conn.cursor() as cursor:

                for entry in data.get("entry", []):
                    for change in entry.get("changes", []):

                        if change.get("field") != "messages":
                            continue

                        value = change.get("value", {})

                        for message in value.get("messages", []):

                            phone_number = message.get("from")
                            message_type = message.get("type")
                            message_text = ""

                            if message_type == "text":
                                message_text = message.get(
                                    "text", {}
                                ).get("body", "")

                            if not phone_number:
                                continue

                            cursor.execute(
                                """
                                SELECT customer_id, name, phone_number,
                                       email, location, lead_source
                                FROM customers
                                WHERE regexp_replace(
                                    phone_number, '[^0-9]', '', 'g'
                                ) = %s
                                """,
                                (phone_number,)
                            )

                            customer = cursor.fetchone()

                            if customer:
                                customer_data = {
                                    "customer_id": customer[0],
                                    "name": customer[1],
                                    "phone_number": customer[2],
                                    "email": customer[3],
                                    "location": customer[4],
                                    "lead_source": customer[5]
                                }

                                status = "existing_customer"

                                print("EXISTING CUSTOMER:", customer[1])

                            else:
                                customer_data = None
                                status = "new_customer"

                                print("NEW CUSTOMER - NOT FOUND")

                            latest_whatsapp_event = {
                                "phone_number": phone_number,
                                "message": message_text,
                                "message_type": message_type,
                                "status": status,
                                "customer": customer_data
                            }

                            print("Incoming number:", phone_number)
                            print("Message:", message_text)

    except psycopg.Error as error:
        print("DATABASE ERROR:", repr(error))
        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )

    print("======================================\n")

    return {"success": True}


@app.get("/latest-whatsapp-event")
def get_latest_whatsapp_event():
    return {
        "event": latest_whatsapp_event
    }