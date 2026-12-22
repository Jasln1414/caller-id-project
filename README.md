# Caller ID – Customer Identification & Sales History System

## 1. Project Overview

The Caller ID Customer Identification System is a web-based application designed to help sales employees identify customers and understand their previous interactions.

The system uses customer phone numbers to search for records in a PostgreSQL database.

When an existing customer contacts the sales team, the system should display the customer's profile, location, acquisition pipeline, and previous call history.

If the phone number is not found, the system identifies the caller as a NEW CUSTOMER and allows the employee to register them.

The project also includes WhatsApp integration through the Meta WhatsApp Cloud API.

### Main Objectives

- Identify existing customers using their phone numbers.
- Detect new customers.
- Retrieve customer information from PostgreSQL.
- Register new customers.
- Display customer location and acquisition pipeline.
- Maintain incoming and outgoing call history.
- Track which employee handled each call.
- Display customer information through a dashboard.
- Receive WhatsApp messages using Meta Webhooks.
- Implement an automatic incoming-call popup.
- Integrate with an actual phone/VoIP system.

---

## 2. Interview Task Requirements

The interviewer described a sales customer identification system.

When a customer calls the sales team, the employee should immediately understand who is calling and their previous history.

### Existing Customer Information

The system should display:

- Customer ID
- Customer name
- Phone number
- Email
- Location
- Father's name
- Mother's name
- Acquisition pipeline
- Total incoming calls
- Total outgoing calls
- Employee who handled each call
- Call date and duration
- Previous conversation notes

### New Customer

If the phone number does not exist in PostgreSQL:

- Display NEW CUSTOMER.
- Allow the employee to register the customer.
- Save the information in the database.

### Acquisition Pipelines

The system should support four pipelines:

1. Webinar Pipeline
2. Seminar Pipeline
3. Meta Ads Pipeline
4. College Admissions Pipeline

The acquisition pipeline represents the original source through which the customer came to the organization.

### Automatic Incoming Call Popup

When a customer calls:

1. Receive the incoming call event.
2. Extract the caller's phone number.
3. Search the customer database.
4. Identify whether the customer is new or existing.
5. Retrieve the customer's information and call history.
6. Display the information automatically on the sales employee's screen.

The target is to display the information within approximately one second.

---

## 3. Technologies Used

### Frontend

- React.js
- JavaScript
- Vite
- Axios
- CSS

### Backend

- Python
- FastAPI
- Uvicorn
- Psycopg 3
- Python-dotenv

### Database

- PostgreSQL

### Third-Party Integration

- Meta WhatsApp Cloud API
- Meta Webhooks
- Twilio Programmable Voice
- ngrok

### Potential Future Integrations

- Additional telephony providers
- Optional AI customer conversation summaries

---

## 4. Project Architecture

The project contains three main components:

1. React frontend – Displays the customer dashboard.
2. FastAPI backend – Handles customer identification, registration, and call history.
3. PostgreSQL database – Stores customer information and call records.

### Customer Identification Workflow

Customer phone number
↓
FastAPI backend
↓
PostgreSQL customer lookup
↓
Existing customer OR New customer
↓
Retrieve customer details and call history
↓
Display information on React dashboard

### WhatsApp Workflow

1. A WhatsApp message arrives through Meta.
2. Meta sends a webhook notification.
3. ngrok forwards the notification to the local FastAPI backend.
4. FastAPI extracts the sender's phone number and message.
5. The backend searches PostgreSQL.
6. The backend identifies an existing or new customer.
7. The latest WhatsApp event is made available to React.
8. React periodically checks for the latest event.
9. The dashboard displays the WhatsApp information.

### Twilio Incoming Voice Call Workflow

1. A customer calls the configured Twilio number.
2. Twilio sends the call event to the FastAPI voice webhook.
3. FastAPI validates the webhook signature and identifies the caller.
4. The dashboard displays a live-call popup while the call is forwarded to the employee.
5. After forwarding ends, FastAPI records the call in PostgreSQL.

**Important:** Twilio incoming-call handling supports calls routed through a
configured Twilio number. It does not independently detect ordinary cellular
calls to a personal SIM, and WhatsApp webhooks do not report voice calls.

---

## 5. Project Folder Structure

```text
caller_id_project/
│
├── venv/
│
├── main.py
├── .env
├── .gitignore
│
└── frontend/
    │
    ├── node_modules/
    ├── package.json
    ├── package-lock.json
    ├── vite.config.js
    │
    └── src/
        ├── App.jsx
        ├── App.css
        ├── main.jsx
        ├── index.css
        │
        └── assets/
```

### Important Files

| File | Purpose |
|---|---|
| main.py | FastAPI backend |
| .env | Database and Meta credentials |
| .gitignore | Files excluded from Git |
| App.jsx | React dashboard and application logic |
| App.css | Dashboard styling |
| main.jsx | React application entry point |
| package.json | Frontend dependencies |
| vite.config.js | Vite configuration |

---

## 6. Database Design

Database name:

`Mechien_task`

### Customers Table

The existing customers table contains:

| Column | Data Type | Description |
|---|---|---|
| customer_id | SERIAL PRIMARY KEY | Unique customer ID |
| name | VARCHAR(100) | Customer name |
| phone_number | VARCHAR(20) | Customer phone number |
| email | VARCHAR(150) | Customer email |
| created_at | TIMESTAMP | Registration date |
| location | VARCHAR(150) | Customer location |
| lead_source | VARCHAR(100) | Acquisition pipeline/source |

### Existing SQL Table Creation

```sql
CREATE TABLE IF NOT EXISTS customers (
    customer_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    phone_number VARCHAR(20) UNIQUE NOT NULL,
    email VARCHAR(150),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

ALTER TABLE customers
ADD COLUMN IF NOT EXISTS location VARCHAR(150);

ALTER TABLE customers
ADD COLUMN IF NOT EXISTS lead_source VARCHAR(100);
```

### Call History Table

The call_history table has been created successfully.

```sql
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
```

### Pending Database Improvements

The following customer fields still need to be added:

- father_name
- mother_name

The call history implementation should also provide accurate total incoming and outgoing call counts.

---

## 7. Backend Setup

### Step 1: Open the Project

```cmd
cd C:\Users\jasee\OneDrive\Desktop\Caller_id\caller_id_project
```

### Step 2: Activate Virtual Environment

```cmd
venv\Scripts\activate
```

### Step 3: Install Dependencies

```cmd
pip install fastapi uvicorn psycopg[binary] python-dotenv
```

### Step 4: Configure Environment Variables

Create a `.env` file in the project root.

```env
DATABASE_URL=your_postgresql_connection_string

WHATSAPP_ACCESS_TOKEN=your_meta_access_token

WHATSAPP_PHONE_NUMBER_ID=your_phone_number_id

WHATSAPP_BUSINESS_ACCOUNT_ID=your_business_account_id

WHATSAPP_VERIFY_TOKEN=your_webhook_verify_token

WHATSAPP_APP_SECRET=your_meta_app_secret

TWILIO_AUTH_TOKEN=your_twilio_auth_token
TWILIO_PUBLIC_BASE_URL=https://your-public-https-host
TWILIO_FORWARD_TO=+15551234567
TWILIO_EMPLOYEE_NAME=Employee
```

Never upload actual credentials to GitHub.

### Step 5: Start Backend

```cmd
uvicorn main:app --reload --host 127.0.0.1 --port 8001
```

Backend:

http://127.0.0.1:8001

FastAPI documentation:

http://127.0.0.1:8001/docs

---

## 8. Frontend Setup

Open a second terminal.

### Step 1: Navigate to Frontend

```cmd
cd C:\Users\jasee\OneDrive\Desktop\Caller_id\caller_id_project\frontend
```

### Step 2: Install Dependencies

```cmd
npm install
```

### Step 3: Start React

```cmd
npm run dev
```

Frontend:

http://localhost:5173

### Backend API Configuration

In App.jsx:

```javascript
const API_URL = "http://127.0.0.1:8001";
```

The frontend communicates with FastAPI using Axios.

---

## 9. Backend API Endpoints

### GET /

Checks whether the backend is running.

### POST /incoming-call

Accepts a phone number and searches for the customer.

For an existing customer, the current implementation returns:

- Customer information
- Customer ID
- Name
- Phone number
- Email
- Location
- Lead source
- Available recent call history

For a new customer, it returns a new-customer status.

### POST /register-customer

Registers a new customer.

Current registration fields:

- Name
- Phone number
- Email
- Location
- Lead source

Father's name and mother's name are pending additions.

### POST /record-call

Records an incoming or outgoing call.

Current call information includes:

- Phone number
- Call type
- Employee name
- Duration
- Notes
- Customer ID, when available

### GET /customer-call-history/{customer_id}

Retrieves the customer's available call history.

The current implementation retrieves the latest 20 records. A separate total count for all historical calls is still required.

### POST /send-whatsapp-test

Sends a WhatsApp test message through Meta's Cloud API.

### POST /webhook

Receives WhatsApp webhook notifications.

Main responsibilities:

- Extract sender phone number.
- Extract message information.
- Identify existing or new customers.
- Make the latest event available to the frontend.

### GET /latest-whatsapp-event

Returns the latest WhatsApp event received by the backend.

The current implementation uses in-memory event storage.

**Note:** Verify the GET webhook verification endpoint against the actual backend before claiming Meta webhook verification is fully implemented.

---

## 10. WhatsApp Integration

The application uses Meta WhatsApp Cloud API and Webhooks.

### Webhook Configuration

Callback URL:

```text
https://YOUR_NGROK_DOMAIN/webhook
```

Verify token:

```text
YOUR_CONFIGURED_VERIFY_TOKEN
```

Webhook subscription field:

```text
messages
```

### ngrok Setup

The backend runs locally on port 8001.

Start ngrok:

```cmd
ngrok http 8001
```

Use the HTTPS forwarding address in Meta's webhook configuration.

Keep FastAPI and ngrok running during testing.

---

## Twilio Incoming Voice Calls

The Twilio voice integration identifies callers, displays a live-call popup in
the open dashboard, forwards calls to an employee number, and records the call
when forwarding ends. It does not detect ordinary calls on a personal mobile
number unless those calls are routed to a Twilio number.

Set these values in the local `.env` file:

- `TWILIO_AUTH_TOKEN`: the Auth Token from the Twilio Console.
- `TWILIO_PUBLIC_BASE_URL`: the public HTTPS origin for the backend, without a
  path (for example, `https://example.ngrok-free.app`).
- `TWILIO_FORWARD_TO`: employee phone number in E.164 format, such as
  `+14155550123`.
- `TWILIO_EMPLOYEE_NAME`: optional name shown in call history.

Start a public HTTPS tunnel to the backend:

```cmd
ngrok http 8001
```

In the Twilio phone number's Voice configuration, set the incoming-call webhook
to `https://YOUR_PUBLIC_HOST/twilio/voice` with HTTP POST. The app builds the
forwarding-completion callback URL automatically and validates Twilio webhook
signatures. Keep the dashboard open to receive the popup; it checks for calls
every two seconds.

The database must be configured for customer lookup and call history. Public
tunnels expose the existing API, which has no user authentication; use only
temporary test data and close the tunnel when testing is finished.

---

## 11. React Dashboard Features

The React dashboard includes:

### Customer Identification

- Manual phone number entry.
- Identify Customer button.
- Existing customer profile.
- New customer identification.
- Registration modal.

### Existing Customer Profile

Displays:

- Customer ID
- Name
- Phone number
- Email
- Location
- Acquisition pipeline

### Call History

The current frontend implementation includes a call history display for available records.

It shows:

- Incoming or outgoing call.
- Employee name.
- Call date and time.
- Duration.
- Notes.

### New Customer Registration

The registration form includes:

- Customer name
- Phone number
- Email
- Location
- Acquisition pipeline

### WhatsApp Section

- Latest WhatsApp event.
- Sender phone number.
- Message content.
- Message type.
- Customer identification.

---

## 12. Testing the Application

### Test 1: Existing Customer

Enter a phone number already registered in PostgreSQL.

Expected result:

- Customer is found.
- Existing customer status is returned.
- Customer information appears on the dashboard.

### Test 2: New Customer

Enter a phone number not registered in PostgreSQL.

Expected result:

- Customer is not found.
- NEW CUSTOMER status is returned.
- Registration option appears.

### Test 3: Customer Registration

Register a new customer.

Expected result:

- FastAPI receives the customer information.
- PostgreSQL saves the customer.
- The frontend displays the registered profile.

### Test 4: Record Call

Use the `/record-call` endpoint.

Expected result:

- Incoming or outgoing call is stored.
- Employee name is saved.
- Duration and notes are stored.

### Test 5: Customer Call History

Use:

```text
GET /customer-call-history/{customer_id}
```

Expected result:

- Available previous calls are returned.
- Call information is displayed.

### Test 6: WhatsApp Webhook

Send a test WhatsApp webhook notification.

Expected result:

- FastAPI receives the event.
- Sender number is extracted.
- Customer is identified.
- The latest event becomes available to React.

---

## 13. Current Development Status

| Feature | Status |
|---|---|
| React frontend | Completed |
| FastAPI backend | Completed |
| PostgreSQL connection | Tested |
| Customer registration | Tested |
| Manual phone number identification | Tested |
| Existing customer lookup | Tested |
| New customer identification | Tested |
| Call history table | Created |
| Record call API | Tested |
| Customer call history API | Tested |
| Call history display | Implemented in latest frontend version; pending final UI verification |
| WhatsApp Cloud API integration | Implemented |
| WhatsApp webhook processing | Tested |
| Customer pipeline standardization | In progress |
| Father's name | Completed |
| Mother's name | Completed |
| Total incoming call count | Completed |
| Total outgoing call count | Completed |
| Complete employee-wise call summary | Completed |
| Simulated automatic incoming-call popup | Completed |
| Twilio incoming voice integration | Implemented; live provider verification pending |
| One-second response-time testing | Pending |
| Final interview demonstration | Pending |

---

## 14. Remaining Development Roadmap

### Phase 1 – Complete Customer Database

1. Add father's name.
2. Add mother's name.
3. Update Pydantic models.
4. Update customer registration API.
5. Update customer lookup API.
6. Update React registration form.
7. Update customer profile display.
8. Standardize acquisition pipeline values.

### Phase 2 – Complete Call History

1. Calculate total incoming calls.
2. Calculate total outgoing calls.
3. Display employee-wise call history.
4. Display all required call information.
5. Verify historical counts beyond the latest 20 records.

### Phase 3 – Automatic Popup

1. Implement simulated incoming calls.
2. Automatically identify the customer.
3. Show an existing customer popup.
4. Show a NEW CUSTOMER popup for unknown numbers.
5. Test the popup and response time.

### Phase 4 – Real Phone Integration

1. Identify the company's phone/VoIP provider.
2. Check its API and incoming call event support.
3. Receive actual caller phone numbers.
4. Connect the phone event to FastAPI.
5. Display the customer popup automatically.
6. Test real incoming calls.

### Phase 5 – Final Testing

- Existing customer.
- New customer.
- All four pipelines.
- Incoming calls.
- Outgoing calls.
- Multiple employees.
- Missing customer details.
- Duplicate customer registration.
- Popup behavior.
- Response time.
- Error handling.

### Optional AI Improvement

Use an AI agent to summarize previous customer conversations and help sales employees understand the customer's history quickly.

---

## 15. Git Final Checkup

Before committing the project, check the Git status.

```cmd
git status
```

Check the current branch:

```cmd
git branch
```

Review changes:

```cmd
git diff
```

Check ignored and untracked files:

```cmd
git status --short
```

Make sure `.gitignore` excludes:

- `.env`
- `venv/`
- `node_modules/`
- `__pycache__/`
- Python generated files
- Other sensitive credentials

If the changes are ready:

```cmd
git add .
```

Review staged changes:

```cmd
git status
```

Commit:

```cmd
git commit -m "Update customer identification and call history system"
```

Push to GitHub:

```cmd
git push
```

These commands must be executed and verified; this README does not claim that the final Git checkup has already been completed.

---

## 16. How to Run the Project

### Terminal 1 – Backend

```cmd
cd C:\Users\jasee\OneDrive\Desktop\Caller_id\caller_id_project

venv\Scripts\activate

uvicorn main:app --reload --host 127.0.0.1 --port 8001
```

### Terminal 2 – Frontend

```cmd
cd C:\Users\jasee\OneDrive\Desktop\Caller_id\caller_id_project\frontend

npm run dev
```

### Terminal 3 – ngrok

```cmd
ngrok http 8001
```

### Application URLs

| Component | URL |
|---|---|
| React Dashboard | http://localhost:5173 |
| FastAPI Backend | http://127.0.0.1:8001 |
| FastAPI Swagger | http://127.0.0.1:8001/docs |

---

## 17. Important Technical Limitations

The current project is a local development prototype.

- Manual phone number search alone is not live caller ID integration.
- Twilio caller identification works only for calls routed through the configured
  Twilio number and requires an internet-reachable HTTPS webhook.
- The latest Twilio call event is stored in memory; the call history itself is
  stored in PostgreSQL.
- The app cannot detect calls to a personal SIM unless those calls are routed
  through Twilio.
- WhatsApp messages and ordinary phone calls are different event types.
- Current latest WhatsApp event storage is in memory.
- The call history endpoint currently retrieves a limited number of records.
- Complete total incoming and outgoing call summaries are still pending.
- Father's and mother's names are included in the customer schema.
- The simulated popup remains available for calls not routed through Twilio.

These limitations must be resolved before describing the full interview task as complete.

---

## 18. Project Conclusion

The Caller ID Customer Identification System combines React, FastAPI, PostgreSQL, and Meta WhatsApp Cloud API to identify customers and retrieve their information.

The project supports customer registration, manual customer identification,
Twilio incoming-call identification and forwarding, and PostgreSQL call history.
WhatsApp integration remains optional.

Before production use, configure and test Twilio credentials, secure the API
with authentication, and deploy the webhook behind a stable HTTPS endpoint.

**Current Status: Core prototype implemented. Full interview task in progress.**