from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import asyncio
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone

import resend


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Resend config
RESEND_API_KEY = os.environ.get('RESEND_API_KEY', '').strip()
SENDER_EMAIL = os.environ.get('SENDER_EMAIL', 'onboarding@resend.dev')
CONTACT_RECIPIENT_EMAIL = os.environ.get('CONTACT_RECIPIENT_EMAIL', 'subharuphazra76@gmail.com')
if RESEND_API_KEY:
    resend.api_key = RESEND_API_KEY

app = FastAPI()
api_router = APIRouter(prefix="/api")


# ---------------- Models ----------------
class StatusCheck(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class StatusCheckCreate(BaseModel):
    client_name: str


class ContactSubmissionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    subject: Optional[str] = Field(default=None, max_length=200)
    message: str = Field(min_length=1, max_length=5000)


class ContactSubmission(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    email: str
    subject: Optional[str] = None
    message: str
    email_sent: bool = False
    email_id: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# ---------------- Helpers ----------------
def build_email_html(payload: ContactSubmissionCreate) -> str:
    safe_msg = (payload.message or "").replace("\n", "<br/>")
    subject_line = payload.subject or "New enquiry from Dove Infotech website"
    return f"""
    <table width="100%" cellpadding="0" cellspacing="0" style="background:#050A08;padding:40px 0;font-family:Arial,Helvetica,sans-serif;">
      <tr>
        <td align="center">
          <table width="560" cellpadding="0" cellspacing="0" style="background:#09120E;border:1px solid rgba(0,208,132,0.25);border-radius:16px;padding:32px;color:#F8FAFC;">
            <tr>
              <td style="padding-bottom:8px;font-size:12px;letter-spacing:3px;color:#00D084;text-transform:uppercase;">
                Dove Infotech &mdash; New enquiry
              </td>
            </tr>
            <tr>
              <td style="padding-bottom:24px;font-size:22px;font-weight:700;color:#F8FAFC;">
                {subject_line}
              </td>
            </tr>
            <tr>
              <td style="padding:16px 0;border-top:1px solid rgba(255,255,255,0.08);color:#94A3B8;font-size:13px;">
                <strong style="color:#F8FAFC;">Name:</strong> {payload.name}<br/>
                <strong style="color:#F8FAFC;">Email:</strong> {payload.email}
              </td>
            </tr>
            <tr>
              <td style="padding:16px 0;border-top:1px solid rgba(255,255,255,0.08);color:#F8FAFC;font-size:15px;line-height:1.6;">
                {safe_msg}
              </td>
            </tr>
            <tr>
              <td style="padding-top:24px;border-top:1px solid rgba(255,255,255,0.08);color:#475569;font-size:11px;">
                Sent from doveinfotech.com contact form
              </td>
            </tr>
          </table>
        </td>
      </tr>
    </table>
    """


# ---------------- Routes ----------------
@api_router.get("/")
async def root():
    return {"message": "Dove Infotech API — online"}


@api_router.get("/health")
async def health():
    return {
        "status": "ok",
        "email_configured": bool(RESEND_API_KEY),
    }


@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(payload: StatusCheckCreate):
    status_obj = StatusCheck(**payload.model_dump())
    doc = status_obj.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    await db.status_checks.insert_one(doc)
    return status_obj


@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    status_checks = await db.status_checks.find({}, {"_id": 0}).to_list(1000)
    for check in status_checks:
        if isinstance(check['timestamp'], str):
            check['timestamp'] = datetime.fromisoformat(check['timestamp'])
    return status_checks


@api_router.post("/contact")
async def create_contact(payload: ContactSubmissionCreate):
    submission = ContactSubmission(
        name=payload.name.strip(),
        email=payload.email.lower().strip(),
        subject=(payload.subject or "").strip() or None,
        message=payload.message.strip(),
    )

    # Attempt to send email if Resend is configured
    email_error: Optional[str] = None
    if RESEND_API_KEY:
        try:
            params = {
                "from": f"Dove Infotech <{SENDER_EMAIL}>",
                "to": [CONTACT_RECIPIENT_EMAIL],
                "reply_to": submission.email,
                "subject": submission.subject or f"New enquiry from {submission.name}",
                "html": build_email_html(payload),
            }
            result = await asyncio.to_thread(resend.Emails.send, params)
            submission.email_sent = True
            submission.email_id = (result or {}).get("id")
        except Exception as e:
            email_error = str(e)
            logger.error(f"Resend send failed: {email_error}")

    # Always persist submission
    doc = submission.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.contact_submissions.insert_one(doc)

    return {
        "status": "ok",
        "id": submission.id,
        "email_sent": submission.email_sent,
        "message": (
            "Thanks — we'll be in touch shortly."
            if submission.email_sent or not RESEND_API_KEY
            else f"Received, but email delivery failed: {email_error}"
        ),
    }


# Register router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
