# Fumapo Submission & Clarification Flow API Documentation

This API documentation serves as a guide for front-end developers integrating the complaint submission and AI-assisted clarification flow.

All endpoints are hosted relative to the backend root (e.g., `http://localhost:8000` during local development).
FastAPI automatically generates interactive Swagger UI documentation at:
- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Redoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

## 1. Retrieve Location Details

Prefills the location information when a user scans a physical QR code or selects a device/area from the floor map.

- **Method**: `GET`
- **URL**: `/api/locations/{location_id}`
- **Path Parameters**:
  - `location_id` (string, required): Unique identifier of the location/device (e.g., `LOC-001`).

### Response Example (200 OK)
```json
{
  "id": "LOC-001",
  "facility_name": "HQ Main Office",
  "floor": "4F",
  "area_name": "Workplace Area A",
  "equipment_name": "Main Copier/Scanner"
}
```

### Pre-seeded Mock Locations for Testing
You can use the following IDs to test the API immediately:
- `LOC-001`: HQ Main Office, 4F, Workplace Area A, Main Copier/Scanner
- `LOC-002`: HQ Main Office, 2F, Conference Room Alpha, Projector System
- `LOC-003`: Osaka Branch Office, 1F, Cafeteria Lounge, Vending Machine C
- `LOC-004`: Yokohama Factory, 3F, Inspection Line 2, HVAC Control Panel B
- `LOC-005`: HQ Main Office, B1F, Parking Lot, EV Charger Station 1

---

## 2. Generate Clarifying Question

Analyzes the user's initial one-line complaint (with optional location context) and generates one targeted question with exactly 4 options to narrow down the symptom (using a 5W1H approach).

- **Method**: `POST`
- **URL**: `/api/fuman/questions`
- **Headers**:
  - `Content-Type: application/json`
- **Request Body**:
```json
{
  "raw_text": "コピー機で印刷ができない",
  "location_id": "LOC-001"
}
```

### Response Example (200 OK)
```json
{
  "question": "What is the specific issue with the copier/printer at Main Copier/Scanner?",
  "options": [
    "Paper is jammed inside the main tray or feeder",
    "Toner/ink is empty, or error light is blinking red",
    "Device does not power on (completely unresponsive)",
    "PC fails to send print jobs (connection/network issue)"
  ]
}
```

---

## 3. Submit Final Complaint Details

Saves the complete user complaint to the database, including the raw text, selected answer option, and location identifier. It will automatically generate embeddings and save them inside the database (`fuman_submissions` table) for future clustering/similarity lookups.

- **Method**: `POST`
- **URL**: `/api/fuman/submit`
- **Headers**:
  - `Content-Type: application/json`
- **Request Body**:
```json
{
  "raw_text": "コピー機で印刷ができない",
  "location_id": "LOC-001",
  "user_id": "usr_test_123",
  "question": "What is the specific issue with the copier/printer at Main Copier/Scanner?",
  "selected_option": "Paper is jammed inside the main tray or feeder",
  "source_type": "FUMAPO"
}
```

### Response Example (200 OK)
```json
{
  "status": "success",
  "id": "e5b8a531-923f-42e7-b649-8c652033bc6d",
  "message": "Complaint registered and saved successfully."
}
```
