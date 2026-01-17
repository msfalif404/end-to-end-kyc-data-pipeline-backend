# KYC Backend API (FRONTEND PART: [KYC Frontend](https://github.com/msfalif404/end-to-end-kyc-data-pipeline-frontend))

A high-performance FastAPI backend for the End-to-End KYC Data Pipeline. This system handles the core identity verification logic, including Optical Character Recognition (OCR), Face Matching, Liveness/Quality checks, and Data Persistence.

## Tech Stack

- **Framework:** [FastAPI](https://fastapi.tiangolo.com/) (Python 3.10+)
- **Server:** [Uvicorn](https://www.uvicorn.org/) (ASGI)
- **Database:** PostgreSQL with [SQLAlchemy](https://www.sqlalchemy.org/) (AsyncPG driver)
- **Computer Vision & ML:**
  - [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR): For extracting text from ID Cards.
  - [DeepFace](https://github.com/serengil/deepface): For Face Verification (Selfie vs ID Card).
  - [OpenCV](https://opencv.org/): For blur detection and image preprocessing.
- **Validation:** [Pydantic](https://docs.pydantic.dev/)

## Folder Structure

The application logic is located in `app/`:

- **`api/`**: API Route definitions and controllers (endpoints).
- **`core/`**: Core configuration, database connection setup, and ML model loading (Singleton patterns).
- **`models/`**: SQLAlchemy ORM models representing database tables (`kyc_applications`, `kyc_extracted_data`).
- **`repositories/`**: Data Access Layer (DAL) to abstract database queries from business logic.
- **`schemas/`**: Pydantic models for request/response serialization and validation.
- **`services/`**: Core business logic:
  - `ocr_service.py`: Handles text extraction from ID cards.
  - `risk_service.py`: Checks for image quality (blur) and fraud indicators.
  - `face_service.py`: Handles face detection and verification.
  - `kyc_workflow_service.py`: Orchestrates the entire KYC flow.
- **`uploads/`**: Local storage for uploaded ID cards and selfies (temporary storage).

## API Documentation

The backend exposes a RESTful API. Interactive documentation (Swagger UI) is available at `/docs` when running the server.

### Endpoints

#### `POST /api/v1/kyc/init`
Initialize or resume a KYC session.
- **Body**: `{ "email": "user@example.com" }`
- **Response**: Session ID and current status.

#### `POST /api/v1/kyc/{session_id}/id-card`
Upload and process the ID Card.
- **Form Data**: `file` (Image)
- **Process**: 
  1. Checks for Blur and visual quality.
  2. Extracts OCR data (Name, ID, etc.).
  3. Detects and crops the face from the ID Card.
- **Response**: Extracted OCR data and verification status.

#### `POST /api/v1/kyc/{session_id}/selfie`
Upload Selfie and perform face verification.
- **Form Data**: `file` (Image)
- **Process**: 
  1. Verifies the Selfie against the Cropped Face from the uploaded ID Card.
- **Response**: Verification result (Success/Ratio) and similarity score.

#### `GET /api/v1/kyc/{session_id}/status`
Get the current status of an application.
- **Response**: Full application details object.

## Setup & Run

1. Create a virtual environment and activate it:
   ```bash
   python -m venv venv
   # Windows: venv\Scripts\activate
   # Mac/Linux: source venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Set up Environment Variables (.env):
   ```env
   POSTGRES_USER=postgres
   POSTGRES_PASSWORD=yourpassword
   POSTGRES_DB=kyc_db
   ```
4. Run the server:
   ```bash
   uvicorn app.main:app --reload
   ```

## Future Works / Improvements

- **Cloud Storage**: Replace local `uploads/` with AWS S3 or Google Cloud Storage integration.
- **Async Processing**: Offload heavy OCR/Face tasks to a task queue (Celery/Redis) for better scalability under load.
- **Dockerization**: Full `Dockerfile` and `docker-compose.yml` for easy deployment.
- **Security**: Implement proper JWT Authentication and API Key protection.
- **Caching**: specific OCR types or frequent requests using Redis.
