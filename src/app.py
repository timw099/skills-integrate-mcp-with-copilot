"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

import hashlib
import hmac
import json
import os
import time
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")

SESSION_COOKIE = "teacher_session"
SESSION_LIFETIME_SECONDS = 8 * 60 * 60


class LoginRequest(BaseModel):
    username: str
    password: str


def get_teacher_credentials() -> tuple[dict[str, str], str]:
    configured_accounts = os.getenv("TEACHER_CREDENTIALS")
    secret = os.getenv("SESSION_SECRET")

    try:
        accounts = json.loads(configured_accounts or "")
    except json.JSONDecodeError:
        accounts = None

    if (
        not isinstance(accounts, dict)
        or not accounts
        or any(
            not isinstance(username, str)
            or not username
            or not isinstance(password, str)
            or not password
            for username, password in accounts.items()
        )
        or not secret
        or len(secret.encode("utf-8")) < 32
    ):
        raise HTTPException(
            status_code=503,
            detail="Teacher authentication is not configured",
        )

    return accounts, secret


def create_session_token(secret: str) -> str:
    expires_at = str(int(time.time()) + SESSION_LIFETIME_SECONDS)
    signature = hmac.new(
        secret.encode("utf-8"),
        expires_at.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    return f"{expires_at}.{signature}"


def is_teacher_authenticated(request: Request, secret: str) -> bool:
    token = request.cookies.get(SESSION_COOKIE, "")
    try:
        expires_at, signature = token.split(".", 1)
        if not expires_at.isascii() or not expires_at.isdecimal():
            return False
        if int(expires_at) <= int(time.time()):
            return False
    except (ValueError, TypeError):
        return False

    if len(signature) != 64 or any(
        character not in "0123456789abcdef" for character in signature
    ):
        return False

    expected_signature = hmac.new(
        secret.encode("utf-8"),
        expires_at.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(signature, expected_signature)


def require_teacher(request: Request) -> None:
    _, secret = get_teacher_credentials()
    if not is_teacher_authenticated(request, secret):
        raise HTTPException(status_code=401, detail="Teacher login required")


# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")

# In-memory activity database
activities = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"]
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"]
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"]
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": ["liam@mergington.edu", "noah@mergington.edu"]
    },
    "Basketball Team": {
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["ava@mergington.edu", "mia@mergington.edu"]
    },
    "Art Club": {
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["amelia@mergington.edu", "harper@mergington.edu"]
    },
    "Drama Club": {
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "participants": ["ella@mergington.edu", "scarlett@mergington.edu"]
    },
    "Math Club": {
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "participants": ["james@mergington.edu", "benjamin@mergington.edu"]
    },
    "Debate Team": {
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "participants": ["charlotte@mergington.edu", "henry@mergington.edu"]
    }
}


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/activities")
def get_activities():
    return activities


@app.get("/auth/me")
def get_authentication_status(request: Request):
    try:
        _, secret = get_teacher_credentials()
    except HTTPException:
        return {"authenticated": False}

    return {"authenticated": is_teacher_authenticated(request, secret)}


@app.post("/auth/login")
def login(credentials: LoginRequest, response: Response):
    accounts, secret = get_teacher_credentials()
    expected_password = accounts.get(credentials.username, "")
    password_matches = hmac.compare_digest(
        credentials.password.encode("utf-8"),
        expected_password.encode("utf-8"),
    )

    if credentials.username not in accounts or not password_matches:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    secure_cookie = os.getenv("COOKIE_SECURE", "true").lower() == "true"
    response.set_cookie(
        key=SESSION_COOKIE,
        value=create_session_token(secret),
        max_age=SESSION_LIFETIME_SECONDS,
        httponly=True,
        secure=secure_cookie,
        samesite="strict",
        path="/",
    )
    return {"message": "Logged in successfully"}


@app.post("/auth/logout")
def logout(response: Response):
    secure_cookie = os.getenv("COOKIE_SECURE", "true").lower() == "true"
    response.delete_cookie(
        key=SESSION_COOKIE,
        httponly=True,
        secure=secure_cookie,
        samesite="strict",
        path="/",
    )
    return {"message": "Logged out successfully"}


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(
    activity_name: str,
    email: str,
    _teacher: None = Depends(require_teacher),
):
    """Sign up a student for an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is not already signed up
    if email in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is already signed up"
        )

    # Add student
    activity["participants"].append(email)
    return {"message": f"Signed up {email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(
    activity_name: str,
    email: str,
    _teacher: None = Depends(require_teacher),
):
    """Unregister a student from an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is signed up
    if email not in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is not signed up for this activity"
        )

    # Remove student
    activity["participants"].remove(email)
    return {"message": f"Unregistered {email} from {activity_name}"}
