
import os
import psycopg
import json
import base64
import hmac
import hashlib
import re
import urllib.request
import urllib.error
from urllib.parse import parse_qsl, urlsplit
from xml.sax.saxutils import escape, quoteattr
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from starlette.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from fastapi import Request
from fastapi.responses import PlainTextResponse, Response
from typing import Literal


load_dotenv()

WHATSAPP_ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")
WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
WHATSAPP_BUSINESS_ACCOUNT_ID = os.getenv("WHATSAPP_BUSINESS_ACCOUNT_ID")
WHATSAPP_VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN")
WHATSAPP_APP_SECRET = os.getenv("WHATSAPP_APP_SECRET")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_PUBLIC_BASE_URL = os.getenv("TWILIO_PUBLIC_BASE_URL", "").rstrip("/")
TWILIO_FORWARD_TO = os.getenv("TWILIO_FORWARD_TO", "")
TWILIO_EMPLOYEE_NAME = os.getenv("TWILIO_EMPLOYEE_NAME", "")
print("WHATSAPP VERIFY TOKEN LOADED:", bool(WHATSAPP_VERIFY_TOKEN))

app = FastAPI(title="Caller ID Customer Identification API")
latest_whatsapp_event = None
latest_twilio_call = None

PIPELINES = {
    "Webinar Pipeline",
    "Seminar Pipeline",
    "Meta Ads Pipeline",
    "College Admissions Pipeline",
}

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
    father_name: str | None = None
    mother_name: str | None = None


class CallRecord(BaseModel):
    phone_number: str
    call_type: Literal["incoming", "outgoing"]
    employee_name: str
    duration_seconds: int = Field(default=0, ge=0)
    notes: str | None = None


def normalize_phone(phone_number: str) -> str:
    return "".join(character for character in phone_number if character.isdigit())


def is_valid_twilio_signature(
    url: str,
    params: dict[str, list[str]],
    signature: str,
    auth_token: str,
) -> bool:
    signature_payload = url + "".join(
        f"{name}{value}"
        for name in sorted(params)
        for value in sorted(params[name])
    )
    expected_signature = base64.b64encode(
        hmac.new(
            auth_token.encode("utf-8"),
            signature_payload.encode("utf-8"),
            hashlib.sha1,
        ).digest()
    ).decode("ascii")
    return hmac.compare_digest(signature, expected_signature)


def twilio_public_url(path: str) -> str:
    parsed_url = urlsplit(TWILIO_PUBLIC_BASE_URL)
    if (
        not TWILIO_PUBLIC_BASE_URL
        or parsed_url.scheme != "https"
        or not parsed_url.netloc
        or parsed_url.path not in ("", "/")
        or parsed_url.query
        or parsed_url.fragment
    ):
        raise HTTPException(
            status_code=503,
            detail="Twilio public HTTPS base URL is not configured",
        )
    return f"{TWILIO_PUBLIC_BASE_URL}{path}"


async def parse_twilio_form(request: Request) -> dict[str, list[str]]:
    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip()
    if content_type.lower() != "application/x-www-form-urlencoded":
        raise HTTPException(
            status_code=415,
            detail="Twilio webhook must use form-encoded data",
        )

    try:
        body = (await request.body()).decode("utf-8")
    except UnicodeDecodeError as error:
        raise HTTPException(
            status_code=400,
            detail="Twilio webhook body must be UTF-8 encoded",
        ) from error

    params: dict[str, list[str]] = {}
    for name, value in parse_qsl(body, keep_blank_values=True):
        params.setdefault(name, []).append(value)
    return params


def validate_twilio_request(
    request: Request,
    params: dict[str, list[str]],
) -> None:
    if not TWILIO_AUTH_TOKEN:
        raise HTTPException(
            status_code=503,
            detail="Twilio Auth Token is not configured",
        )

    configured_url = twilio_public_url(request.url.path)
    query_string = request.scope.get("query_string", b"").decode("ascii")
    if query_string:
        configured_url = f"{configured_url}?{query_string}"

    signature = request.headers.get("x-twilio-signature", "")
    if not signature or not is_valid_twilio_signature(
        configured_url,
        params,
        signature,
        TWILIO_AUTH_TOKEN,
    ):
        raise HTTPException(status_code=403, detail="Invalid Twilio signature")


def twilio_form_value(params: dict[str, list[str]], name: str) -> str:
    values = params.get(name, [])
    return values[0] if values else ""


def database_url_or_error() -> str:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise HTTPException(status_code=500, detail="Database URL is missing")
    return database_url


def ensure_database_schema():
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        print("DATABASE WARNING: DATABASE_URL is missing")
        return

    try:
        with psycopg.connect(database_url) as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS customers (
                        customer_id SERIAL PRIMARY KEY,
                        name VARCHAR(100) NOT NULL,
                        phone_number VARCHAR(20) UNIQUE NOT NULL,
                        email VARCHAR(150),
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        location VARCHAR(150),
                        lead_source VARCHAR(100)
                    );
                    ALTER TABLE customers
                    ADD COLUMN IF NOT EXISTS father_name VARCHAR(100);
                    ALTER TABLE customers
                    ADD COLUMN IF NOT EXISTS mother_name VARCHAR(100);

                    CREATE TABLE IF NOT EXISTS call_history (
                        call_id SERIAL PRIMARY KEY,
                        customer_id INTEGER REFERENCES customers(customer_id),
                        phone_number VARCHAR(20) NOT NULL,
                        call_type VARCHAR(20) NOT NULL
                            CHECK (call_type IN ('incoming', 'outgoing')),
                        employee_name VARCHAR(100),
                        call_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        duration_seconds INTEGER DEFAULT 0,
                        notes TEXT
                    );
                    ALTER TABLE call_history
                    ADD COLUMN IF NOT EXISTS twilio_call_sid VARCHAR(64);
                    CREATE UNIQUE INDEX IF NOT EXISTS
                        call_history_twilio_call_sid_unique
                    ON call_history (twilio_call_sid)
                    WHERE twilio_call_sid IS NOT NULL;
                    """
                )
    except psycopg.Error as error:
        print("DATABASE SCHEMA WARNING:", repr(error))


@app.on_event("startup")
def initialize_database():
    ensure_database_schema()


@app.get("/")
def home():
    return {"message": "Caller ID API is running"}


@app.post("/incoming-call")
def identify_customer(call: IncomingCall):
    phone_number = normalize_phone(call.phone_number)
    if not phone_number:
        raise HTTPException(status_code=400, detail="Please enter a valid phone number")

    database_url = database_url_or_error()

    try:
        with psycopg.connect(database_url) as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT customer_id, name, phone_number, email,
                           location, lead_source, father_name, mother_name
                    FROM customers
                    WHERE regexp_replace(phone_number, '[^0-9]', '', 'g') = %s
                    """,
                    (phone_number,)
                )
                customer = cursor.fetchone()

        if customer:
            customer_id = customer[0]
            with psycopg.connect(database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT
                            COUNT(*) FILTER (WHERE call_type = 'incoming'),
                            COUNT(*) FILTER (WHERE call_type = 'outgoing'),
                            COALESCE(SUM(duration_seconds), 0)
                        FROM call_history
                        WHERE customer_id = %s
                        """,
                        (customer_id,)
                    )
                    totals = cursor.fetchone()

                    cursor.execute(
                        """
                        SELECT call_id, call_type, employee_name, call_time,
                               duration_seconds, notes
                        FROM call_history
                        WHERE customer_id = %s
                        ORDER BY call_time DESC
                        LIMIT 20
                        """,
                        (customer_id,)
                    )
                    history = cursor.fetchall()

                    cursor.execute(
                        """
                        SELECT employee_name,
                               COUNT(*) FILTER (WHERE call_type = 'incoming'),
                               COUNT(*) FILTER (WHERE call_type = 'outgoing')
                        FROM call_history
                        WHERE customer_id = %s AND employee_name IS NOT NULL
                        GROUP BY employee_name
                        ORDER BY employee_name
                        """,
                        (customer_id,)
                    )
                    employee_summary = cursor.fetchall()

            return {
                "status": "existing_customer",
                "customer": {
                    "customer_id": customer_id,
                    "name": customer[1],
                    "phone_number": customer[2],
                    "email": customer[3],
                    "location": customer[4],
                    "lead_source": customer[5],
                    "father_name": customer[6],
                    "mother_name": customer[7],
                },
                "call_summary": {
                    "total_incoming_calls": totals[0],
                    "total_outgoing_calls": totals[1],
                    "total_duration_seconds": totals[2],
                },
                "call_history": [
                    {
                        "call_id": row[0],
                        "call_type": row[1],
                        "employee_name": row[2],
                        "call_time": row[3].isoformat() if row[3] else None,
                        "duration_seconds": row[4],
                        "notes": row[5],
                    }
                    for row in history
                ],
                "employee_summary": [
                    {
                        "employee_name": row[0],
                        "incoming_calls": row[1],
                        "outgoing_calls": row[2],
                    }
                    for row in employee_summary
                ],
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
    database_url = database_url_or_error()

    name = customer.name.strip()
    phone_number = normalize_phone(customer.phone_number)
    location = customer.location.strip()
    lead_source = customer.lead_source.strip()
    email = customer.email.strip() if customer.email else None
    father_name = customer.father_name.strip() if customer.father_name else None
    mother_name = customer.mother_name.strip() if customer.mother_name else None

    if not name or not phone_number or not location or not lead_source:
        raise HTTPException(
            status_code=400,
            detail="Please fill in all required fields"
        )

    if lead_source not in PIPELINES:
        raise HTTPException(
            status_code=400,
            detail=f"Lead source must be one of: {', '.join(sorted(PIPELINES))}",
        )

    try:
        with psycopg.connect(database_url) as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO customers
                        (name, phone_number, email, location, lead_source,
                         father_name, mother_name)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    RETURNING customer_id, name, phone_number,
                              email, location, lead_source,
                              father_name, mother_name
                    """,
                    (
                        name,
                        phone_number,
                        email,
                        location,
                        lead_source,
                        father_name,
                        mother_name,
                    )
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
                "lead_source": new_customer[5],
                "father_name": new_customer[6],
                "mother_name": new_customer[7],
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


@app.post("/record-call")
def record_call(call: CallRecord):
    phone_number = normalize_phone(call.phone_number)
    employee_name = call.employee_name.strip()

    if not phone_number:
        raise HTTPException(status_code=400, detail="Please enter a valid phone number")
    if not employee_name:
        raise HTTPException(status_code=400, detail="Employee name is required")

    database_url = database_url_or_error()

    try:
        with psycopg.connect(database_url) as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT customer_id
                    FROM customers
                    WHERE regexp_replace(phone_number, '[^0-9]', '', 'g') = %s
                    """,
                    (phone_number,),
                )
                customer = cursor.fetchone()
                customer_id = customer[0] if customer else None

                cursor.execute(
                    """
                    INSERT INTO call_history (
                        customer_id, phone_number, call_type, employee_name,
                        duration_seconds, notes
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING call_id, customer_id, phone_number, call_type,
                              employee_name, call_time, duration_seconds, notes
                    """,
                    (
                        customer_id,
                        phone_number,
                        call.call_type,
                        employee_name,
                        call.duration_seconds,
                        call.notes.strip() if call.notes else None,
                    ),
                )
                record = cursor.fetchone()

        return {
            "status": "success",
            "call": {
                "call_id": record[0],
                "customer_id": record[1],
                "phone_number": record[2],
                "call_type": record[3],
                "employee_name": record[4],
                "call_time": record[5].isoformat() if record[5] else None,
                "duration_seconds": record[6],
                "notes": record[7],
            },
        }
    except psycopg.Error as error:
        print("DATABASE ERROR:", repr(error))
        raise HTTPException(status_code=500, detail="Call recording failed")


@app.get("/customer-call-history/{customer_id}")
def customer_call_history(
    customer_id: int,
    limit: int = Query(default=20, ge=1, le=100),
):
    database_url = database_url_or_error()

    try:
        with psycopg.connect(database_url) as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        COUNT(*) FILTER (WHERE call_type = 'incoming'),
                        COUNT(*) FILTER (WHERE call_type = 'outgoing')
                    FROM call_history
                    WHERE customer_id = %s
                    """,
                    (customer_id,),
                )
                totals = cursor.fetchone()

                cursor.execute(
                    """
                    SELECT call_id, call_type, employee_name, call_time,
                           duration_seconds, notes
                    FROM call_history
                    WHERE customer_id = %s
                    ORDER BY call_time DESC
                    LIMIT %s
                    """,
                    (customer_id, limit),
                )
                history = cursor.fetchall()

                cursor.execute(
                    """
                    SELECT employee_name,
                           COUNT(*) FILTER (WHERE call_type = 'incoming'),
                           COUNT(*) FILTER (WHERE call_type = 'outgoing')
                    FROM call_history
                    WHERE customer_id = %s
                      AND employee_name IS NOT NULL
                    GROUP BY employee_name
                    ORDER BY employee_name
                    """,
                    (customer_id,),
                )
                employee_summary = cursor.fetchall()

        return {
            "customer_id": customer_id,
            "total_incoming_calls": totals[0],
            "total_outgoing_calls": totals[1],
            "history": [
                {
                    "call_id": row[0],
                    "call_type": row[1],
                    "employee_name": row[2],
                    "call_time": row[3].isoformat() if row[3] else None,
                    "duration_seconds": row[4],
                    "notes": row[5],
                }
                for row in history
            ],
            "employee_summary": [
                {
                    "employee_name": row[0],
                    "incoming_calls": row[1],
                    "outgoing_calls": row[2],
                }
                for row in employee_summary
            ],
        }
    except psycopg.Error as error:
        print("DATABASE ERROR:", repr(error))
        raise HTTPException(status_code=500, detail="Call history retrieval failed")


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


@app.post("/twilio/voice")
async def receive_twilio_voice_call(request: Request):
    global latest_twilio_call

    params = await parse_twilio_form(request)
    validate_twilio_request(request, params)

    forward_to = TWILIO_FORWARD_TO.strip()
    if not re.fullmatch(r"\+[1-9]\d{1,14}", forward_to):
        raise HTTPException(
            status_code=503,
            detail="Twilio forwarding number must be configured in E.164 format",
        )

    call_sid = twilio_form_value(params, "CallSid")
    caller_number = twilio_form_value(params, "From") or "Unknown caller"
    if not call_sid:
        raise HTTPException(status_code=400, detail="Twilio CallSid is missing")

    if normalize_phone(caller_number):
        customer_result = identify_customer(
            IncomingCall(phone_number=caller_number)
        )
    else:
        customer_result = {
            "status": "new_customer",
            "message": "Caller ID is unavailable",
        }

    latest_twilio_call = {
        **customer_result,
        "call_sid": call_sid,
        "phone_number": caller_number,
        "call_status": twilio_form_value(params, "CallStatus") or "ringing",
    }

    status_callback_url = twilio_public_url("/twilio/dial-complete")
    twiml = (
        "<Response><Dial "
        f"action={quoteattr(status_callback_url)} "
        'method="POST" timeout="30">'
        f"<Number>{escape(forward_to)}</Number>"
        "</Dial></Response>"
    )
    return Response(content=twiml, media_type="application/xml")


@app.post("/twilio/dial-complete")
async def complete_twilio_dial(request: Request):
    global latest_twilio_call

    params = await parse_twilio_form(request)
    validate_twilio_request(request, params)

    call_sid = twilio_form_value(params, "CallSid")
    caller_number = twilio_form_value(params, "From") or "Unknown caller"
    if not call_sid:
        raise HTTPException(status_code=400, detail="Twilio CallSid is missing")

    try:
        duration_seconds = int(
            twilio_form_value(params, "DialCallDuration") or "0"
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail="Twilio call duration must be an integer",
        ) from error
    if duration_seconds < 0:
        raise HTTPException(
            status_code=400,
            detail="Twilio call duration cannot be negative",
        )

    dial_status = twilio_form_value(params, "DialCallStatus") or "unknown"
    employee_name = TWILIO_EMPLOYEE_NAME.strip() or "Forwarded via Twilio"
    database_url = database_url_or_error()
    normalized_number = normalize_phone(caller_number)

    try:
        with psycopg.connect(database_url) as conn:
            with conn.cursor() as cursor:
                customer_id = None
                if normalized_number:
                    cursor.execute(
                        """
                        SELECT customer_id
                        FROM customers
                        WHERE regexp_replace(phone_number, '[^0-9]', '', 'g') = %s
                        """,
                        (normalized_number,),
                    )
                    customer = cursor.fetchone()
                    customer_id = customer[0] if customer else None

                cursor.execute(
                    """
                    INSERT INTO call_history (
                        customer_id, phone_number, call_type, employee_name,
                        duration_seconds, notes, twilio_call_sid
                    )
                    VALUES (%s, %s, 'incoming', %s, %s, %s, %s)
                    ON CONFLICT (twilio_call_sid)
                        WHERE twilio_call_sid IS NOT NULL
                    DO NOTHING
                    """,
                    (
                        customer_id,
                        caller_number,
                        employee_name,
                        duration_seconds,
                        f"Twilio dial status: {dial_status}",
                        call_sid,
                    ),
                )
    except psycopg.Error as error:
        print("DATABASE ERROR:", repr(error))
        raise HTTPException(
            status_code=500,
            detail="Twilio call recording failed",
        )

    if latest_twilio_call and latest_twilio_call.get("call_sid") == call_sid:
        latest_twilio_call = {
            **latest_twilio_call,
            "dial_status": dial_status,
            "duration_seconds": duration_seconds,
        }

    return Response(content="<Response></Response>", media_type="application/xml")


@app.get("/latest-twilio-call")
def get_latest_twilio_call():
    return {"event": latest_twilio_call}



@app.post("/webhook")
async def receive_whatsapp_message(request: Request):
    global latest_whatsapp_event

    raw_body = await request.body()
    if WHATSAPP_APP_SECRET:
        signature = request.headers.get("x-hub-signature-256", "")
        expected_signature = "sha256=" + hmac.new(
            WHATSAPP_APP_SECRET.encode("utf-8"),
            raw_body,
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(signature, expected_signature):
            raise HTTPException(status_code=403, detail="Invalid webhook signature")

    data = json.loads(raw_body.decode("utf-8"))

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
                                       email, location, lead_source,
                                       father_name, mother_name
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
                                    "lead_source": customer[5],
                                    "father_name": customer[6],
                                    "mother_name": customer[7],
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


@app.get("/webhook")
def verify_whatsapp_webhook(
    request: Request,
):
    verify_token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")
    mode = request.query_params.get("hub.mode")

    if (
        mode == "subscribe"
        and WHATSAPP_VERIFY_TOKEN
        and verify_token == WHATSAPP_VERIFY_TOKEN
        and challenge
    ):
        return PlainTextResponse(challenge)

    raise HTTPException(status_code=403, detail="Webhook verification failed")