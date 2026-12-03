# MASTER PROJECT DEVELOPMENT PROMPT
# GARAGECONNECT AI — MULTI-AGENT GARAGE MANAGEMENT SYSTEM

Act as a senior Python developer, AI engineer, multi-agent system architect, database engineer, and software developer.

Build a complete, functional AI-powered garage management system called **GarageConnect AI**.

I want a fully integrated Python-based application with LangGraph multi-agent architecture, ChromaDB database, Pydantic validation, and Telegram chatbot integration.

Do not create a React frontend, website, Streamlit dashboard, or any other graphical user interface.

The system should focus on the AI agents, backend business logic, database operations, customer interactions, and garage management workflows.

Deliver the complete source code, setup instructions, and downloadable ZIP file.

---

# 1. PROJECT OVERVIEW

**Project Name:** GarageConnect AI

**Project Type:** AI-powered Garage Management and Customer Assistance System.

**Business Model:** One independent automobile garage.

This is NOT a multi-garage marketplace.

### Main objective

Develop an AI-powered system that helps a garage owner manage daily garage operations and customer communication.

The system should:

- Handle customer enquiries.
- Provide garage service information.
- Provide service prices from the database.
- Check spare-parts availability.
- Accept appointment requests.
- Obtain owner approval for bookings.
- Manage customers and vehicles.
- Track repair progress.
- Manage spare-parts inventory.
- Generate quotations.
- Generate invoices.
- Track revenue.
- Analyze garage business performance.
- Reduce repetitive administrative work.
- Improve customer satisfaction.

### Main interface

Use a Telegram chatbot as the customer-facing interface.

The backend must run independently and expose APIs for future integrations, but do not build a website or graphical dashboard.

---

# 2. TECHNOLOGY STACK

Use the following technologies:

### Programming Language
- Python 3.11

### Agent Framework
- LangGraph
- LangChain where necessary

### LLM
- Groq API
- Configurable Groq model
- Tool calling and structured responses

### Database
- ChromaDB
- Persistent ChromaDB storage

### Data Validation
- Pydantic v2

### Backend
- FastAPI
- Uvicorn

### Customer Communication
- python-telegram-bot

### Data Processing
- Pandas

### Configuration
- Python-dotenv

### Logging
- Python logging module

Important:
- Do not use SQLite.
- Do not use React.
- Do not use Streamlit.
- Do not build a website.
- Do not build a graphical dashboard.
- ChromaDB must be the primary database.

---

# 3. SYSTEM ARCHITECTURE

Implement this architecture:

Telegram Customer
       |
       |
Telegram Bot
       |
       |
LangGraph Supervisor
       |
       |----------------------------
       |             |              |
 Customer       Booking         Inventory
 Support        Agent            Agent
       |             |              |
       |---------- Service ----------|
                     Agent
                       |
                Owner Approval
                     Agent
                       |
                 Operations
                     Agent
                       |
               Business Intelligence
                     Agent
                       |
                 Business Tools
                       |
                    ChromaDB

FastAPI provides backend endpoints and connects the system to future integrations.

All agents must use shared business tools and the same ChromaDB database.

---

# 4. MULTI-AGENT ARCHITECTURE

Implement a modular multi-agent system using LangGraph.

Create the following agents.

## A. Supervisor Agent

Responsibilities:

- Receive incoming customer messages.
- Understand user intent.
- Classify customer requests.
- Route requests to the appropriate specialist agent.
- Coordinate agent execution.
- Manage conversation state.
- Handle errors and fallback responses.
- Return structured responses.
- Prevent unauthorized business actions.

## B. Customer Support Agent

Responsibilities:

- Answer customer enquiries.
- Explain garage services.
- Provide business hours.
- Answer frequently asked questions.
- Retrieve information from ChromaDB.
- Explain garage policies.
- Handle general customer conversations.

## C. Booking Agent

Responsibilities:

- Collect customer information.
- Collect vehicle details.
- Identify requested service.
- Collect preferred appointment date.
- Collect preferred appointment time.
- Check scheduling constraints.
- Create pending booking requests.
- Retrieve appointment status.
- Handle booking enquiries.

All new appointments must have Pending status.

The AI must never independently confirm an appointment.

## D. Inventory Agent

Responsibilities:

- Search spare parts.
- Check current stock.
- Identify low-stock items.
- Display reorder requirements.
- Update inventory through authorized operations.
- Generate inventory alerts.

Never invent stock quantities or part availability.

## E. Service Agent

Responsibilities:

- Display available services.
- Retrieve actual service prices.
- Explain service descriptions.
- Display estimated service duration.
- Prepare preliminary quotations.

Never invent service prices.

## F. Owner Approval Agent

Responsibilities:

- Receive pending booking requests.
- Prepare approval information for the owner.
- Handle approval or rejection.
- Record approval decisions.
- Request approval for consequential operations.
- Prevent unauthorized appointment confirmation.

Owner approval must happen through a secure owner-controlled workflow, not through customer messages.

## G. Operations Agent

Responsibilities:

- Manage approved appointments.
- Create work orders.
- Assign mechanics.
- Track repair progress.
- Update repair status.
- Manage quotations.
- Generate invoices.
- Notify customers about updates.

## H. Retention and Business Intelligence Agent

Responsibilities:

- Identify returning customers.
- Suggest maintenance reminders.
- Analyze revenue.
- Analyze booking conversion.
- Identify popular services.
- Identify missed enquiries.
- Generate business improvement suggestions.
- Analyze garage performance.

Keep each agent in a separate module.

---

# 5. PYDANTIC MODELS

Create a separate `schemas.py`.

Define Pydantic models for:

- Customer
- Vehicle
- Service
- Appointment
- BookingRequest
- InventoryItem
- Mechanic
- WorkOrder
- Quotation
- Invoice
- OwnerApproval
- AgentDecision
- ChatMessage
- Notification

Requirements:

- Use Pydantic v2.
- Validate required fields.
- Validate email and phone fields.
- Validate monetary values.
- Validate dates and times.
- Use enums or Literal types for statuses.
- Use optional fields where appropriate.
- Add custom validators where necessary.
- Use `model_dump()` for serialization.

All agent tools and database operations must use these models.

---

# 6. CHROMADB DATABASE

Create a centralized `db.py`.

Use:

`chromadb.PersistentClient`

Persistent storage location:

`data/chroma/`

Create separate collections:

1. customers
2. vehicles
3. services
4. appointments
5. inventory
6. mechanics
7. work_orders
8. quotations
9. invoices
10. service_history
11. customer_conversations
12. notifications

### Database functionality

Implement reusable functions:

- `init_db()`
- `seed_demo_data()`
- `add_record()`
- `get_record()`
- `get_records()`
- `update_record()`
- `delete_record()`
- `search_records()`
- `count_records()`
- `get_dashboard_metrics()`

Requirements:

- Use persistent storage.
- Store complete entity data as JSON documents.
- Store searchable scalar values as metadata.
- Use unique record IDs.
- Maintain references between related entities.
- Validate references at the application level.
- Handle missing records safely.
- Prevent accidental duplicate demo data.
- Support filtered retrieval.
- Support semantic search where useful.

Do not use SQLite or SQL as the primary database.

Do not pretend ChromaDB supports relational transactions or foreign-key enforcement.

Document the limitations of ChromaDB and the potential future need for PostgreSQL for stronger transactional financial operations.

---

# 7. BUSINESS TOOLS

Create a centralized `tools.py`.

Implement database-backed business tools for agents.

Required tools:

### Customer Tools
- Add customer.
- Search customer.
- Retrieve customer.
- Update customer.
- Retrieve customer history.

### Vehicle Tools
- Register vehicle.
- Search vehicle.
- Retrieve vehicle.
- Retrieve vehicle service history.

### Booking Tools
- Create appointment request.
- Check appointment constraints.
- Retrieve appointment.
- Retrieve customer appointments.
- Update appointment status.
- Approve appointment.
- Reject appointment.

### Inventory Tools
- Search spare parts.
- Check stock.
- Update stock.
- Identify low-stock items.
- Generate reorder alerts.

### Service Tools
- Retrieve services.
- Retrieve service prices.
- Retrieve service duration.
- Create preliminary quotation.

### Operations Tools
- Create work order.
- Assign mechanic.
- Update work progress.
- Record repair notes.
- Complete work order.

### Financial Tools
- Generate quotation.
- Approve quotation.
- Generate invoice.
- Record payment.
- Retrieve revenue information.

### Notification Tools
- Send Telegram notification.
- Notify owner of pending approvals.
- Notify customer of booking decisions.
- Notify customer of repair progress.

All tools must use actual ChromaDB data.

Never return invented database results.

---

# 8. TELEGRAM CHATBOT

Create `bot.py`.

Use `python-telegram-bot`.

Implement:

- `/start`
- `/help`
- Customer welcome message.
- Natural-language conversation.
- Service enquiries.
- Price enquiries.
- Spare-parts enquiries.
- Booking requests.
- Appointment status.
- Repair progress.
- Customer notifications.

### Example interaction

Customer:

"How much does general servicing cost?"

System:

1. Supervisor identifies service enquiry.
2. Routes to Service Agent.
3. Service Agent retrieves the price from ChromaDB.
4. Returns the actual stored price.

Customer:

"I want to book an oil change tomorrow."

System:

1. Supervisor identifies booking intent.
2. Booking Agent collects customer details.
3. Collects vehicle information.
4. Checks scheduling constraints.
5. Creates a Pending appointment.
6. Sends approval request to owner.
7. Waits for owner decision.

Owner:

Approves the appointment through a secure owner workflow.

System:

1. Updates appointment status.
2. Records the approval.
3. Sends confirmation to customer through Telegram.

The customer must never be able to approve their own appointment.

---

# 9. OWNER APPROVAL WORKFLOW

Implement a secure owner approval process.

Since there is no graphical dashboard, provide owner controls through:

- Secure Telegram owner commands.
- FastAPI owner endpoints.
- Optional owner-only approval notifications.

Example owner commands:

- `/pending`
- `/approve APPOINTMENT_ID`
- `/reject APPOINTMENT_ID`
- `/appointments`
- `/inventory`
- `/lowstock`
- `/revenue`

Requirements:

- Verify the Telegram owner ID.
- Never trust customer-provided owner commands.
- Protect owner-only actions.
- Record every approval decision.
- Validate appointment IDs.
- Prevent duplicate approvals.
- Do not expose sensitive business information to ordinary customers.

Store the owner Telegram ID securely in environment configuration.

The system must never treat a normal customer's message as owner authorization.

---

# 10. FASTAPI BACKEND

Create a FastAPI backend.

Main file:

`main.py`

Use modular API routers.

### Authentication

- POST `/api/auth/login`
- POST `/api/auth/logout`
- GET `/api/auth/me`

### Customers

- GET `/api/customers`
- POST `/api/customers`
- GET `/api/customers/{customer_id}`
- PUT `/api/customers/{customer_id}`
- DELETE `/api/customers/{customer_id}`

### Vehicles

- GET `/api/vehicles`
- POST `/api/vehicles`
- GET `/api/vehicles/{vehicle_id}`
- PUT `/api/vehicles/{vehicle_id}`
- DELETE `/api/vehicles/{vehicle_id}`

### Appointments

- GET `/api/appointments`
- POST `/api/appointments`
- GET `/api/appointments/{appointment_id}`
- PUT `/api/appointments/{appointment_id}`
- POST `/api/appointments/{appointment_id}/approve`
- POST `/api/appointments/{appointment_id}/reject`

### Inventory

- GET `/api/inventory`
- POST `/api/inventory`
- PUT `/api/inventory/{item_id}`
- DELETE `/api/inventory/{item_id}`
- GET `/api/inventory/low-stock`

### Services

- GET `/api/services`
- POST `/api/services`
- PUT `/api/services/{service_id}`
- DELETE `/api/services/{service_id}`

### Mechanics

- GET `/api/mechanics`
- POST `/api/mechanics`
- PUT `/api/mechanics/{mechanic_id}`
- DELETE `/api/mechanics/{mechanic_id}`

### Work Orders

- GET `/api/work-orders`
- POST `/api/work-orders`
- PUT `/api/work-orders/{work_order_id}`

### Quotations and Invoices

- GET `/api/quotations`
- POST `/api/quotations`
- POST `/api/quotations/{quotation_id}/approve`
- GET `/api/invoices`
- POST `/api/invoices`
- PUT `/api/invoices/{invoice_id}`

### AI Assistant

- POST `/api/assistant/chat`
- GET `/api/assistant/history`

### Analytics

- GET `/api/analytics/revenue`
- GET `/api/analytics/services`
- GET `/api/analytics/customers`
- GET `/api/analytics/inventory`

Use appropriate authentication, authorization, Pydantic response models, HTTP status codes, and exception handling.

Do not expose owner-only endpoints to unauthenticated users.

---

# 11. LOGGING SYSTEM

Create `logging_config.py`.

Important: I do NOT want a separate log file.

Use console-only logging.

Track:

- Customer interactions.
- Telegram commands.
- Supervisor routing.
- Agent execution.
- Tool execution.
- API requests.
- Database operations.
- Booking requests.
- Owner approvals.
- Inventory changes.
- Errors and exceptions.

Never log:

- API keys.
- Passwords.
- Telegram bot tokens.
- Sensitive payment information.

Do not create `garageconnect.log` or any other log file.

---

# 12. CONFIGURATION AND SECURITY

Create `config.py`.

Create `.env.example` with:

```env
GROQ_API_KEY=
GROQ_MODEL=
TELEGRAM_BOT_TOKEN=
OWNER_TELEGRAM_ID=
OWNER_USERNAME=
OWNER_PASSWORD_HASH=
SECRET_KEY=
```

Requirements:

- Never hardcode API keys.
- Never commit `.env`.
- Hash owner passwords.
- Verify owner Telegram ID.
- Validate API requests.
- Protect sensitive information.
- Separate customer and owner permissions.
- Use secure authentication.
- Handle missing API credentials gracefully.

---

# 13. DEMO DATA

Create realistic demo data for one independent garage.

Include:

- Customers.
- Vehicles.
- Services.
- Inventory.
- Mechanics.
- Appointments.
- Work orders.
- Quotations.
- Invoices.

Use Indian currency (₹).

Clearly label demo records.

Seed demo data only when appropriate.

Do not duplicate demo data every time the application starts.

---

# 14. PROJECT STRUCTURE

Create this modular structure:

GarageConnectAI/
│
├── main.py
├── bot.py
├── team.py
├── agents.py
├── tools.py
├── schemas.py
├── db.py
├── config.py
├── auth.py
├── logging_config.py
│
├── agents/
│   ├── supervisor.py
│   ├── customer_support.py
│   ├── booking.py
│   ├── inventory.py
│   ├── service.py
│   ├── owner_approval.py
│   ├── operations.py
│   └── retention.py
│
├── api/
│   ├── auth.py
│   ├── customers.py
│   ├── vehicles.py
│   ├── appointments.py
│   ├── inventory.py
│   ├── services.py
│   ├── mechanics.py
│   ├── work_orders.py
│   ├── quotations.py
│   ├── invoices.py
│   ├── assistant.py
│   └── analytics.py
│
├── data/
│   └── chroma/
│
├── tests/
│   ├── test_db.py
│   ├── test_schemas.py
│   ├── test_agents.py
│   └── test_api.py
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md

You may improve the structure if necessary, but keep all modules separate and reusable.

---

# 15. TESTING AND QUALITY ASSURANCE

Before packaging:

- Check Python syntax.
- Check imports.
- Test Pydantic models.
- Test ChromaDB initialization.
- Test database CRUD operations.
- Test demo data seeding.
- Test LangGraph compilation.
- Test supervisor routing.
- Test agent tools.
- Test FastAPI endpoints.
- Test authentication.
- Test owner approval workflow.
- Test Telegram bot initialization.
- Test booking workflow.
- Test inventory updates.
- Test invoice calculations.
- Test console-only logging.
- Fix errors before packaging.

If API credentials are unavailable, provide a clearly labelled fallback mode.

Do not claim an external API integration works if it has not been tested with credentials.

---

# 16. SETUP INSTRUCTIONS

Provide complete Windows and Anaconda setup instructions.

### Step 1: Create environment

```bash
conda create -n garageconnect python=3.11 -y
conda activate garageconnect
```

### Step 2: Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Step 3: Configure environment variables

Copy `.env.example` to `.env`.

Add:

- Groq API key.
- Telegram bot token.
- Owner Telegram ID.
- Owner authentication settings.
- Secret key.

### Step 4: Initialize ChromaDB

```bash
python db.py
```

Explain how collections are created and where persistent data is stored.

### Step 5: Start FastAPI

```bash
uvicorn main:app --reload
```

API:

`http://localhost:8000`

API documentation:

`http://localhost:8000/docs`

### Step 6: Start Telegram bot

Open another terminal:

```bash
conda activate garageconnect
python bot.py
```

Explain how to create a Telegram bot using BotFather and configure its token.

---

# 17. FINAL DELIVERABLES

I expect:

1. Complete Python source code.
2. LangGraph multi-agent architecture.
3. ChromaDB persistent database.
4. Pydantic schemas.
5. FastAPI backend.
6. Telegram chatbot.
7. Owner approval system.
8. Customer management.
9. Vehicle management.
10. Appointment management.
11. Inventory management.
12. Service management.
13. Mechanic management.
14. Work order management.
15. Quotations and invoices.
16. Business analytics endpoints.
17. Business tools.
18. Console-only logging.
19. Demo data.
20. Requirements file.
21. Environment example.
22. Git ignore file.
23. Testing files.
24. Complete README.
25. Setup instructions.
26. Complete downloadable ZIP.

The ZIP must contain the complete project folder.

Do not omit `main.py`, `team.py`, `agents.py`, `schemas.py`, `db.py`, or `tools.py`.

Do not provide only conceptual explanations or incomplete snippets.

---

# FINAL INSTRUCTION

Build GarageConnect AI as a complete Python-based multi-agent garage management system.

Prioritize:

- LangGraph agent orchestration.
- Real ChromaDB persistence.
- Pydantic data validation.
- FastAPI backend.
- Telegram chatbot.
- Secure owner approval.
- Real business tools.
- Customer and vehicle management.
- Booking and repair workflows.
- Inventory management.
- Quotations and invoices.
- Reliable error handling.
- Modular code architecture.

**Strict exclusions:**

- No React.
- No website.
- No Streamlit.
- No graphical dashboard.
- No SQLite.
- No multi-garage marketplace.
- No separate log file.

Deliver the complete integrated project as a downloadable ZIP file with clear instructions to install and run it on Windows using Anaconda.
