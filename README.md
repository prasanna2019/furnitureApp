# FurnitureApp API
REST API for managing **employees** and **customers** in a furniture business context. Built for async I/O, structured logging, and clear error handling.
---
## Features
- **Employees**
  - Register (`POST /employee/signin`) with hashed passwords (**bcrypt**)
  - Update profile (`PUT /employee/{id}/edit`)
- **Customers**
  - Create (`POST /customer/add`) assigned to an employee
  - Update (`PUT /customer/{id}/update`)
  - **Business rule:** an employee may have at most **6** customers; further creates are rejected with a clear error
- **Background jobs**
  - Welcome email queued via **Celery** after a customer is created (`tasks.email_tasks`)
- **Observability**
  - Request **correlation IDs** (`x-correlation-id` header, echoed on responses)
  - **Structlog** JSON-friendly logging
- **Errors**
  - Central FastAPI exception handlers for validation, HTTP, and app-specific errors (`AppError` hierarchy)
---
