# Caller ID – Customer Identification System

## 1. Project Overview

The Caller ID Customer Identification System is a web-based application designed to identify customers using their phone numbers.

The system receives incoming WhatsApp messages through the Meta WhatsApp Cloud API, extracts the sender's phone number, and checks whether the customer exists in the PostgreSQL database.

If the customer already exists, the system displays the customer's profile.

If the customer is new, the system allows the user to register the customer and save their information in the database.

The React dashboard displays incoming WhatsApp messages and customer information.

### Main Objectives

- Identify existing customers using their phone numbers.
- Detect new customers automatically.
- Retrieve customer information from PostgreSQL.
- Register new customers.
- Receive WhatsApp messages using Meta Webhooks.
- Display customer information in a React dashboard.
- Provide a manual phone number identification feature.

---

## 2. Technologies Used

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
- ngrok

---

## 3. Project Architecture

The application contains three main components:

1. React frontend – Displays the customer dashboard.
2. FastAPI backend – Processes incoming messages and customer identification.
3. PostgreSQL database – Stores customer information.

### Application Workflow

**Incoming WhatsApp Message**

1. A WhatsApp message arrives through Meta.
2. Meta sends a webhook notification to the configured callback URL.
3. ngrok forwards the notification to the local FastAPI backend.
4. FastAPI extracts the sender's phone number and message.
5. The backend searches PostgreSQL for the sender's phone number.
6. If the customer exists, the backend retrieves the customer profile.
7. If the customer does not exist, the backend identifies the sender as a new customer.
8. FastAPI stores the latest message event in memory.
9. React periodically requests the latest event from FastAPI.
10. The dashboard displays the message and customer information.

---

## 4. Project Folder Structure

```text
caller_id_project/
│
├── venv/
│
├── main.py
├── .env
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
| App.jsx | React dashboard and frontend logic |
| App.css | Dashboard styling |
| main.jsx | React application entry point |
| package.json | Frontend dependencies |
| vite.config.js | Vite configuration |

---

## 5. Database Design

Database name:

`Mechien_task`

Table name:

`customers`

### Customers Table

| Column | Data Type | Description |
|---|---|---|
| customer_id | SERIAL PRIMARY KEY | Unique customer ID |
| name | VARCHAR(100) | Customer name |
| phone_number | VARCHAR(20) | Customer phone number |
| email | VARCHAR(150) | Customer email |
| created_at | TIMESTAMP | Registration date |
| location | VARCHAR(150) | Customer location |
| lead_source | VARCHAR(100) | Customer source |

### SQL Table Creation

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

### Sample Customer Data

```sql
INSERT INTO customers
(name, phone_number, email, location, lead_source)
VALUES
(
    'John Smith',
    '+14075550101',
    'john@example.com',
    'Florida',
    'Website'
);
```

### Retrieve Customer Information

```sql
SELECT *
FROM customers;
```

### Search Customer by Phone Number

```sql
SELECT *
FROM customers
WHERE regexp_replace(
    phone_number,
    '[^0-9]',
    '',
    'g'
) = '14075550101';
```

---

## 6. Backend Setup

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
```

**Security:** Never publish your actual database password, Meta access token, or other private credentials. Do not upload `.env` to GitHub.

### Step 5: Start the Backend

```cmd
uvicorn main:app --reload --host 127.0.0.1 --port 8001
```

Backend URL:

http://127.0.0.1:8001

FastAPI documentation:

http://127.0.0.1:8001/docs

---

## 7. Frontend Setup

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

Frontend URL:

http://localhost:5173

### Backend API Configuration

In `App.jsx`:

```javascript
const API_URL = "http://127.0.0.1:8001";
```

The React frontend communicates with the FastAPI backend using Axios.

The dashboard periodically requests the latest WhatsApp event using:

```javascript
axios.get(
    `${API_URL}/latest-whatsapp-event`
);
```

The current frontend polling interval is three seconds.

---

## 8. API Endpoints

The FastAPI backend provides the following endpoints.

### 1. GET /

Checks whether the backend application is running.

### 2. POST /incoming-call

Accepts a phone number and searches for the corresponding customer in PostgreSQL.

Purpose:
- Identify existing customers.
- Return customer information.
- Report when a customer is not found.

### 3. POST /register-customer

Registers a new customer in PostgreSQL.

Customer information includes:
- Name
- Phone number
- Email
- Location
- Lead source

### 4. POST /send-whatsapp-test

Sends a WhatsApp test message using the Meta WhatsApp Cloud API.

### 5. GET /webhook

Used by Meta to verify the webhook callback URL and verification token.

### 6. POST /webhook

Receives incoming WhatsApp webhook notifications.

Main responsibilities:
- Extract sender phone number.
- Extract message type and text.
- Search PostgreSQL.
- Identify existing or new customers.
- Store the latest event for the React dashboard.

### 7. GET /latest-whatsapp-event

Returns the latest WhatsApp event received by the backend.

Example response:

```json
{
  "event": {
    "phone_number": "16315551181",
    "message": "Hello",
    "message_type": "text",
    "status": "existing_customer",
    "customer": {
      "customer_id": 13,
      "name": "Jaseela Noushad",
      "phone_number": "16315551181"
    }
  }
}
```

The actual response includes the available customer fields.

---

## 9. WhatsApp Integration

The application uses the Meta WhatsApp Cloud API and Webhooks.

### Webhook Configuration

Callback URL:

```text
https://YOUR_NGROK_DOMAIN/webhook
```

Verify token:

```text
YOUR_CONFIGURED_VERIFY_TOKEN
```

Webhook field:

```text
messages
```

The callback URL must point to the currently running ngrok tunnel.

### ngrok Setup

The backend runs locally on port 8001.

The ngrok tunnel forwards external webhook requests to the local backend.

Example:

```cmd
ngrok http 8001
```

Use the HTTPS forwarding address generated by ngrok in the Meta webhook configuration.

Keep ngrok and FastAPI running during testing.

---

## 10. Testing the Application

### Test 1: Existing Customer

Use a customer already stored in PostgreSQL.

Example phone number:

```text
14075550101
```

Expected behavior:

- Backend receives the phone number.
- PostgreSQL finds the customer.
- Customer profile is returned.
- Dashboard displays the customer details.

### Test 2: New Customer

Use an unregistered phone number.

Example:

```text
19995550199
```

Expected behavior:

- Backend receives the phone number.
- PostgreSQL does not find a matching customer.
- System identifies the sender as a new customer.
- Dashboard provides the registration option.

### Test 3: Register New Customer

Enter the customer's information in the registration form.

Expected behavior:

- Customer information is submitted to FastAPI.
- Backend saves the customer in PostgreSQL.
- The dashboard displays the registered customer profile.

### Test 4: Identify Registered Customer Again

Send another test message from the same sender number.

Expected behavior:

- Backend searches PostgreSQL again.
- Customer is identified as an existing customer.
- Previously registered customer information is displayed.

### Test 5: Meta Webhook

Send a sample notification using the Meta Developer Dashboard.

Expected behavior:

- Meta sends a webhook notification.
- ngrok forwards it to FastAPI.
- FastAPI processes the message.
- The dashboard receives the latest event.

---

## 11. Local Webhook Testing

The following command simulates an incoming WhatsApp message from John Smith.

```cmd
curl -X POST "http://127.0.0.1:8001/webhook" -H "Content-Type: application/json" -d "{\"object\":\"whatsapp_business_account\",\"entry\":[{\"id\":\"0\",\"changes\":[{\"field\":\"messages\",\"value\":{\"messages\":[{\"from\":\"14075550101\",\"type\":\"text\",\"text\":{\"body\":\"Hello, I need help\"}}]}}]}]}"
```

Expected response:

```json
{
  "success": true
}
```

This tests the local webhook processing logic. It does not send a real WhatsApp message.

---

## 12. React Dashboard Features

The React dashboard contains two main sections.

### Incoming Call Identification

Users can manually enter a phone number and identify the customer.

Features:
- Phone number input.
- Identify Caller button.
- Existing customer profile display.
- New customer registration form.

### WhatsApp Incoming Messages

Displays the latest incoming WhatsApp message.

Information shown:
- Sender phone number.
- Message content.
- Message type.
- Customer identification status.
- Customer profile.
- Registration option for new customers.

---

## 13. Current Project Testing Results

The following scenarios have been successfully tested.

| Test Scenario | Result |
|---|---|
| FastAPI backend startup | Successful |
| React frontend startup | Successful |
| PostgreSQL connection | Successful |
| Manual customer identification | Tested |
| Existing customer lookup | Successful |
| New customer detection | Successful |
| Customer registration | Successful |
| Customer retrieval after registration | Successful |
| Local webhook simulation | Successful |
| Meta dashboard webhook test | Successful |
| React dashboard event display | Successful |
| Existing customer identification after registration | Successful |

### Verified Test Customer

| Field | Value |
|---|---|
| Customer ID | 13 |
| Name | Jaseela Noushad |
| Phone | 16315551181 |
| Location | Madeira Beach |
| Lead Source | WhatsApp |

---

## 14. Important Limitations and Future Improvements

The current implementation is a local development demonstration.

The following improvements are recommended before production deployment:

1. Configure and complete Meta's production requirements and app review where applicable.
2. Configure a production WhatsApp Business phone number.
3. Deploy FastAPI to a publicly accessible HTTPS server.
4. Deploy React to a hosting service.
5. Use a production PostgreSQL database.
6. Replace in-memory latest-event storage with persistent event storage.
7. Add authentication and authorization.
8. Add proper error handling and logging.
9. Add phone number normalization to all customer lookup endpoints.
10. Add support for multiple simultaneous WhatsApp messages.
11. Add message history and customer interaction records.
12. Add webhook signature verification.
13. Add duplicate-message protection using Meta message IDs.
14. Use a background processing system for higher message volumes.

**Important technical distinction:** The current application identifies customers through WhatsApp messages and manual phone number searches. It does not independently detect ordinary incoming cellular calls. Actual cellular caller identification requires an integration with a telephony provider or another supported call-event source.

The current `/latest-whatsapp-event` implementation stores only the latest event in server memory. It is suitable for the present single-server demonstration, not a reliable multi-user production event system.

---

## 15. How to Run the Complete Project

Open two terminals.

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

Use the ngrok HTTPS address in Meta's webhook configuration.

### Application URLs

| Component | URL |
|---|---|
| React Dashboard | http://localhost:5173 |
| FastAPI Backend | http://127.0.0.1:8001 |
| FastAPI Swagger | http://127.0.0.1:8001/docs |
| Latest WhatsApp Event | http://127.0.0.1:8001/latest-whatsapp-event |

---

## 16. Conclusion

The Caller ID Customer Identification System demonstrates how React, FastAPI, PostgreSQL, and the Meta WhatsApp Cloud API can work together to identify customers using their phone numbers.

The application can identify existing customers, detect new customers, register new customers, and display customer information through a web dashboard.

The project demonstrates frontend and backend integration, REST API development, relational database operations, webhook handling, and third-party API integration.

**Project Status:** Core local demonstration workflow successfully tested.