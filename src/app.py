"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

from pathlib import Path
from typing import Dict, Optional
from uuid import uuid4

import os
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

app = FastAPI(
    title="Mergington High School API",
    description="API for viewing and signing up for extracurricular activities",
)

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount(
    "/static",
    StaticFiles(directory=os.path.join(current_dir, "static")),
    name="static",
)

# In-memory activity database
activities = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"],
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"],
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"],
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": ["liam@mergington.edu", "noah@mergington.edu"],
    },
    "Basketball Team": {
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["ava@mergington.edu", "mia@mergington.edu"],
    },
    "Art Club": {
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["amelia@mergington.edu", "harper@mergington.edu"],
    },
    "Drama Club": {
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "participants": ["ella@mergington.edu", "scarlett@mergington.edu"],
    },
    "Math Club": {
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "participants": ["james@mergington.edu", "benjamin@mergington.edu"],
    },
    "Debate Team": {
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "participants": ["charlotte@mergington.edu", "henry@mergington.edu"],
    },
}

# Demo users for authentication and role-based access.
users = {
    "admin": {
        "password": "admin123",
        "role": "admin",
        "email": "admin@mergington.edu",
    },
    "staff": {
        "password": "staff123",
        "role": "staff",
        "email": "staff@mergington.edu",
    },
    "emma": {
        "password": "student123",
        "role": "student",
        "email": "emma@mergington.edu",
    },
    "olivia": {
        "password": "student123",
        "role": "student",
        "email": "olivia@mergington.edu",
    },
}

# Token -> user session data.
sessions: Dict[str, Dict[str, str]] = {}


class LoginRequest(BaseModel):
    username: str
    password: str


class ActivityCreate(BaseModel):
    name: str
    description: str
    schedule: str
    max_participants: int = Field(gt=0)


class ActivityUpdate(BaseModel):
    description: Optional[str] = None
    schedule: Optional[str] = None
    max_participants: Optional[int] = Field(default=None, gt=0)


def _extract_token(authorization: Optional[str]) -> str:
    if not authorization:
        raise HTTPException(status_code=401, detail="Authentication required")

    parts = authorization.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
        raise HTTPException(status_code=401, detail="Invalid authorization header")

    return parts[1].strip()


def get_current_user(authorization: Optional[str] = Header(default=None)):
    token = _extract_token(authorization)
    session_user = sessions.get(token)

    if not session_user:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    return session_user


def require_roles(user: Dict[str, str], allowed_roles):
    if user["role"] not in allowed_roles:
        raise HTTPException(status_code=403, detail="Forbidden for this role")


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.post("/auth/login")
def login(payload: LoginRequest):
    user_record = users.get(payload.username)
    if not user_record or user_record["password"] != payload.password:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    token = str(uuid4())
    session_user = {
        "username": payload.username,
        "role": user_record["role"],
        "email": user_record["email"],
    }
    sessions[token] = session_user

    return {
        "token": token,
        "user": session_user,
    }


@app.get("/auth/me")
def auth_me(current_user=Depends(get_current_user)):
    return current_user


@app.post("/auth/logout")
def logout(
    current_user=Depends(get_current_user),
    authorization: Optional[str] = Header(default=None),
):
    # Remove only the active token from the session table.
    token = _extract_token(authorization)
    sessions.pop(token, None)
    return {"message": f"Logged out {current_user['username']}"}


@app.get("/activities")
def get_activities():
    return activities


@app.post("/activities")
def create_activity(payload: ActivityCreate, current_user=Depends(get_current_user)):
    require_roles(current_user, ["admin", "staff"])

    if payload.name in activities:
        raise HTTPException(status_code=400, detail="Activity already exists")

    activities[payload.name] = {
        "description": payload.description,
        "schedule": payload.schedule,
        "max_participants": payload.max_participants,
        "participants": [],
    }

    return {"message": f"Created activity {payload.name}"}


@app.put("/activities/{activity_name}")
def update_activity(
    activity_name: str,
    payload: ActivityUpdate,
    current_user=Depends(get_current_user),
):
    require_roles(current_user, ["admin", "staff"])

    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    activity = activities[activity_name]

    if payload.max_participants is not None and payload.max_participants < len(
        activity["participants"]
    ):
        raise HTTPException(
            status_code=400,
            detail="max_participants cannot be lower than current participants",
        )

    if payload.description is not None:
        activity["description"] = payload.description
    if payload.schedule is not None:
        activity["schedule"] = payload.schedule
    if payload.max_participants is not None:
        activity["max_participants"] = payload.max_participants

    return {"message": f"Updated activity {activity_name}"}


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(
    activity_name: str,
    email: str,
    current_user=Depends(get_current_user),
):
    """Sign up a student for an activity"""
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Students can only sign up their own account; staff/admin can manage any student.
    if current_user["role"] == "student" and email != current_user["email"]:
        raise HTTPException(
            status_code=403,
            detail="Students can only sign up their own email",
        )

    activity = activities[activity_name]

    if len(activity["participants"]) >= activity["max_participants"]:
        raise HTTPException(status_code=400, detail="Activity is full")

    if email in activity["participants"]:
        raise HTTPException(status_code=400, detail="Student is already signed up")

    activity["participants"].append(email)
    return {"message": f"Signed up {email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(
    activity_name: str,
    email: str,
    current_user=Depends(get_current_user),
):
    """Unregister a student from an activity"""
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Students can only unregister their own account; staff/admin can manage any student.
    if current_user["role"] == "student" and email != current_user["email"]:
        raise HTTPException(
            status_code=403,
            detail="Students can only unregister their own email",
        )

    activity = activities[activity_name]

    if email not in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is not signed up for this activity",
        )

    activity["participants"].remove(email)
    return {"message": f"Unregistered {email} from {activity_name}"}
