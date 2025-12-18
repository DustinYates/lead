# Email-Based Lead Detection System

A GCP-based system that helps business owners quickly find and respond to "looking for X" requests from forwarded emails using AI classification and mobile notifications.

## Architecture

- **Backend API** (Python/FastAPI) - REST API for lead management
- **Email Ingestion Service** - Polls Gmail API and processes new emails
- **LLM Classification** (Google Gemini) - Extracts lead intent and structured data
- **Database** (Cloud SQL PostgreSQL) - Stores leads, messages, notifications
- **Notification Service** (Firebase Cloud Messaging) - Push notifications for high-priority leads
- **Mobile App** (React Native/Expo) - Owner dashboard for viewing and responding to leads

## Features

- Automatic email ingestion from Gmail inbox
- AI-powered lead classification using Gemini
- Lead scoring and prioritization
- Push notifications for high-priority leads
- Mobile app for viewing and responding to leads
- Email responses or copy/paste responses for comment-only leads
- Feedback mechanism to improve classification accuracy

## Prerequisites

- Python 3.11+
- Node.js 18+ and npm
- GCP account with billing enabled
- Gmail API credentials (OAuth 2.0)
- Google Gemini API key
- Firebase project for push notifications

## Setup

### 1. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your credentials:
# - GMAIL_CLIENT_ID, GMAIL_CLIENT_SECRET, GMAIL_REFRESH_TOKEN
# - GEMINI_API_KEY
# - DATABASE_URL
# - FCM_SERVER_KEY (optional for testing)

# Initialize database
python -c "from app.db.session import init_db; init_db()"
```

### 2. Gmail API Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing
3. Enable Gmail API
4. Create OAuth 2.0 credentials (Desktop app or Web application)
5. Authorize the application and obtain refresh token
6. Set credentials in `.env` file

### 3. Database Setup

For local development:
```bash
# Install PostgreSQL
# Create database
createdb leaddb

# Update DATABASE_URL in .env:
DATABASE_URL=postgresql://user:password@localhost:5432/leaddb
```

For GCP Cloud SQL, see Infrastructure section below.

### 4. Mobile App Setup

```bash
cd mobile

# Install dependencies
npm install

# Start Expo development server
npm start

# For iOS simulator
npm run ios

# For Android emulator
npm run android
```

Update API URL in `mobile/src/services/api.ts`:
```typescript
const API_BASE_URL = 'http://your-api-url';
```

### 5. Running Locally

**Start API server:**
```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Start email polling worker:**
```bash
cd backend
python -m workers.email_poller
```

The worker will poll Gmail every 60 seconds (configurable via `EMAIL_POLL_INTERVAL`).

## Infrastructure Deployment (GCP)

### Prerequisites

- Terraform >= 1.0
- gcloud CLI configured with appropriate permissions
- GCP project with billing enabled

### Deploy Infrastructure

```bash
cd infrastructure/terraform

# Initialize Terraform
terraform init

# Set variables
export TF_VAR_project_id=your-gcp-project-id
export TF_VAR_region=us-central1
export TF_VAR_environment=dev

# Review plan
terraform plan

# Apply infrastructure
terraform apply
```

### Configure Secrets

After infrastructure is created, add secrets to Secret Manager:

```bash
# Gemini API key
echo -n "your-gemini-api-key" | gcloud secrets create gemini-api-key-dev --data-file=-

# Gmail credentials
echo -n "your-gmail-client-id" | gcloud secrets create gmail-client-id-dev --data-file=-
echo -n "your-gmail-client-secret" | gcloud secrets create gmail-client-secret-dev --data-file=-
echo -n "your-gmail-refresh-token" | gcloud secrets create gmail-refresh-token-dev --data-file=-
```

### Deploy Application

Build and push Docker images:

```bash
# Build and push API image
gcloud builds submit --config=infrastructure/cloudbuild.yaml

# Or manually:
docker build -t gcr.io/PROJECT_ID/lead-api:latest -f backend/Dockerfile backend
docker push gcr.io/PROJECT_ID/lead-api:latest

docker build -t gcr.io/PROJECT_ID/lead-worker:latest -f backend/Dockerfile.worker backend
docker push gcr.io/PROJECT_ID/lead-worker:latest
```

Deploy to Cloud Run:

```bash
# API
gcloud run deploy lead-api-dev \
  --image gcr.io/PROJECT_ID/lead-api:latest \
  --region us-central1 \
  --platform managed \
  --allow-unauthenticated

# Worker
gcloud run deploy lead-worker-dev \
  --image gcr.io/PROJECT_ID/lead-worker:latest \
  --region us-central1 \
  --platform managed
```

## Usage

### Forwarding Emails

Set up email forwarding to `leads@yourdomain.com` (or configured email address):
- Manual forwarding from community groups
- Auto-forwarding rules in email client
- Platform-specific forwarding (if supported)

### Mobile App

1. Open the mobile app
2. Grant notification permissions when prompted
3. View leads in the list
4. Tap a lead to see details
5. Respond using quick replies or custom text
6. Mark incorrect classifications as "Not a Lead" for feedback

### API Endpoints

- `GET /api/leads` - List leads with filters
- `GET /api/leads/{id}` - Get lead details
- `POST /api/leads/{id}/respond` - Send response
- `POST /api/leads/{id}/feedback` - Submit feedback
- `GET /api/health` - Health check

See API documentation at `/docs` when running the server.

## Configuration

Key environment variables:

- `GMAIL_CLIENT_ID`, `GMAIL_CLIENT_SECRET`, `GMAIL_REFRESH_TOKEN` - Gmail API credentials
- `GEMINI_API_KEY` - Google Gemini API key
- `DATABASE_URL` - PostgreSQL connection string
- `FCM_SERVER_KEY` - Firebase Cloud Messaging server key
- `LEAD_SCORE_THRESHOLD` - Minimum score for notifications (default: 0.7)
- `EMAIL_POLL_INTERVAL` - Polling interval in seconds (default: 60)

## Development

### Running Tests

```bash
cd backend
pytest
```

### Code Structure

```
backend/
  app/
    models/          # SQLAlchemy database models
    schemas/         # Pydantic schemas for API
    services/        # Business logic services
    api/routes/      # FastAPI route handlers
    db/              # Database session management
    utils/           # Utility functions
  workers/           # Background workers
mobile/
  src/
    screens/         # React Native screens
    components/      # Reusable components
    services/        # API client and services
    navigation/      # Navigation setup
infrastructure/
  terraform/         # Infrastructure as code
```

## Phase 1 Improvements (Future)

- Threading detection for email conversations
- Category dictionaries and negative intent filters
- Response suggestion using business profile
- Human feedback loop to improve prompts

## Phase 2 Enhancements (Future)

- Web form ingestion
- SMS integration (Twilio)
- Additional email aliases routing
- CRM integrations

## License

[Your License Here]

## Support

For issues or questions, please open an issue in the repository.

