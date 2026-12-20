"""HTTP API for the mobile app. Start with: python api.py

It uses the same services and database as the Streamlit site. Only residents
can sign in here; staff work on the website.
"""
import base64
import binascii
import os
import time
from collections import defaultdict
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from civicsignal import services
from civicsignal.services import ServiceError

MAX_BODY = 12 * 1024 * 1024
MAX_FAILED_LOGINS = 8
LOGIN_WINDOW = 5 * 60  # seconds
HTTP_STATUS = {"sign_in": 401, "wrong_login": 401, "no_access": 403, "staff_account": 403, "not_found": 404,
               "email_taken": 409, "duplicate": 409, "too_many": 429}


@asynccontextmanager
async def lifespan(_):
    services.set_up()
    yield


app = FastAPI(title="CivicSignal API", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
# Phones do not need this. It lets the browser preview of the app (expo start --web) call the API.
app.add_middleware(CORSMiddleware, allow_origin_regex=r"http://localhost:[0-9]+", allow_methods=["*"], allow_headers=["*"])
app.mount("/map", StaticFiles(directory=Path(__file__).parent / "mobile" / "map", html=True))


def problem(status, message, code, reference=None):
    return JSONResponse({"error": message, "code": code, "reference": reference}, status)


@app.middleware("http")
async def limit_body(request: Request, call_next):
    if request.method == "POST":
        length = request.headers.get("content-length", "")
        if not length.isdigit():
            return problem(411, "The request has no length.", "invalid")
        if int(length) > MAX_BODY:
            return problem(413, "The photo is too large.", "bad_photo")
    return await call_next(request)


@app.exception_handler(ServiceError)
async def service_error(_, error):
    return problem(HTTP_STATUS.get(error.code, 400), str(error), error.code, error.reference)


@app.exception_handler(RequestValidationError)
async def validation_error(*_):
    return problem(400, "Some information is missing or not valid.", "invalid")


# ---------- Who is calling ----------

def bearer_token(authorization: Annotated[str, Header()] = ""):
    return authorization.removeprefix("Bearer ").strip()


def optional_user(token: Annotated[str, Depends(bearer_token)]):
    return services.user_for_token(token)


def signed_in_user(user: Annotated[dict | None, Depends(optional_user)]):
    if not user:
        raise ServiceError("Please sign in to continue.", "sign_in")
    return user


Token = Annotated[str, Depends(bearer_token)]
MaybeUser = Annotated[dict | None, Depends(optional_user)]
User = Annotated[dict, Depends(signed_in_user)]

failed_logins = defaultdict(list)  # (address, email) -> times; enough for a single server process


def check_login_limit(key):
    recent = [moment for moment in failed_logins.pop(key, []) if time.monotonic() - moment < LOGIN_WINDOW]
    if recent:
        failed_logins[key] = recent
    if len(recent) >= MAX_FAILED_LOGINS:
        raise ServiceError("Too many attempts. Wait a few minutes and try again.", "too_many")


# ---------- Data ----------

class Login(BaseModel):
    email: str = Field(max_length=190)
    password: str = Field(max_length=200)


class Registration(Login):
    name: str = Field(max_length=120)


class NewReport(BaseModel):
    type: str
    district: str
    latitude: float
    longitude: float
    description: str = Field(max_length=1000)
    urgency: str = "Standard"
    place: str = Field("", max_length=200)
    photo: str | None = None  # base64


def report_json(report):
    return {
        "id": report.id, "type": report.type, "district": report.district, "place": report.place,
        "department": report.department, "urgency": report.urgency, "latitude": report.latitude, "longitude": report.longitude,
        "status": report.status, "sample": report.sample, "description": report.description, "hasPhoto": report.has_photo,
        "createdAt": services.to_text(report.created_at), "updatedAt": services.to_text(report.updated_at),
        "dueAt": services.to_text(report.due_at),
    }


def user_json(user):
    return {"name": user["name"], "email": user["email"]}


# ---------- Routes ----------

@app.get("/api/reports")
def list_reports():
    return {"reports": [report_json(report) for report in services.public_reports()]}


@app.get("/api/reports/{reference}")
def read_report(reference: str, user: MaybeUser):
    return {"report": report_json(services.get_report(reference, user))}


@app.get("/api/reports/{reference}/photo")
def read_photo(reference: str, user: User):
    photo = services.get_photo(reference, user)
    if not photo:
        raise ServiceError("Photo not found.", "not_found")
    return {"photo": "data:image/jpeg;base64," + base64.b64encode(photo).decode()}


@app.get("/api/my-reports")
def my_reports(user: User):
    return {"reports": [report_json(report) for report in services.my_reports(user)]}


@app.post("/api/reports", status_code=201)
def create_report(body: NewReport, user: User):
    details = body.model_dump()
    if encoded := details.pop("photo"):
        try:
            details["photo"] = services.prepare_photo(base64.b64decode(encoded, validate=True))
        except binascii.Error:
            raise ServiceError("That photo could not be read.", "bad_photo") from None
    return {"report": report_json(services.create_report(user, **details))}


@app.post("/api/register", status_code=201)
def register(body: Registration):
    user = services.register(body.name, body.email, body.password)
    return {"token": services.start_session(user), "user": user_json(user)}


@app.post("/api/login")
def login(body: Login, request: Request):
    key = (request.client.host, body.email.strip().lower())
    check_login_limit(key)
    try:
        user = services.authenticate(body.email, body.password)
    except ServiceError:
        failed_logins[key].append(time.monotonic())
        raise
    failed_logins.pop(key, None)
    if user["role"] != "citizen":
        raise ServiceError("Staff accounts work on the CivicSignal website.", "staff_account")
    return {"token": services.start_session(user), "user": user_json(user)}


@app.get("/api/me")
def me(user: User):
    return {"user": user_json(user)}


@app.post("/api/logout")
def logout(user: User, token: Token):
    services.end_session(token, user)
    return {"ok": True}


if __name__ == "__main__":
    import uvicorn

    # 0.0.0.0 lets a phone on the same Wi-Fi reach this computer.
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("API_PORT", 8000)))
