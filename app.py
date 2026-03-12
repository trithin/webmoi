import os
import uuid
import subprocess
from pathlib import Path
from datetime import datetime

from fastapi import FastAPI, Depends, Form, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import Column, DateTime, Integer, String, create_engine, select
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from passlib.context import CryptContext
from itsdangerous import URLSafeSerializer, BadSignature

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "webmoi.db"
VOICES_DIR = Path(os.getenv("VOICES_DIR", BASE_DIR / "voices"))
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", BASE_DIR / "generated_audio"))
PIPER_BIN = os.getenv("PIPER_BIN", "piper")
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")

VOICES_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

app = FastAPI(title="Webmoi TTS")
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
signer = URLSafeSerializer(SECRET_KEY, salt="session")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user_optional(request: Request, db: Session = Depends(get_db)) -> User | None:
    cookie = request.cookies.get("session")
    if not cookie:
        return None

    try:
        data = signer.loads(cookie)
    except BadSignature:
        return None

    username = data.get("username")
    user = db.scalar(select(User).where(User.username == username))
    return user


def require_login(user: User | None):
    if user is None:
        return RedirectResponse(url="/login", status_code=302)
    return None


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(raw_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(raw_password, hashed_password)


def find_voices() -> list[dict]:
    voices = []
    for onnx_path in sorted(VOICES_DIR.glob("*.onnx")):
        config_path = onnx_path.with_suffix(".onnx.json")
        if not config_path.exists():
            config_path = onnx_path.with_suffix(".json")

        if config_path.exists():
            voices.append({
                "name": onnx_path.stem,
                "model": str(onnx_path),
                "config": str(config_path),
            })

    return voices


def run_piper_tts(
    text: str,
    model_path: str,
    config_path: str,
    length_scale: float,
    noise_scale: float,
    noise_w: float,
) -> Path:
    output_filename = f"tts_{uuid.uuid4().hex}.wav"
    output_path = OUTPUT_DIR / output_filename

    cmd = [
        PIPER_BIN,
        "--model", model_path,
        "--config", config_path,
        "--output_file", str(output_path),
        "--length_scale", str(length_scale),
        "--noise_scale", str(noise_scale),
        "--noise_w", str(noise_w),
    ]

    try:
        subprocess.run(
            cmd,
            input=text.encode("utf-8"),
            capture_output=True,
            check=True,
        )
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=500,
            detail="Không tìm thấy lệnh 'piper'. Hãy cài Piper và cấu hình biến PIPER_BIN.",
        ) from exc
    except subprocess.CalledProcessError as exc:
        stderr = exc.stderr.decode("utf-8", errors="ignore")
        raise HTTPException(status_code=500, detail=f"Piper lỗi: {stderr}") from exc

    return output_path


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    cookie = request.cookies.get("session")
    if cookie:
        try:
            signer.loads(cookie)
            return RedirectResponse(url="/dashboard", status_code=302)
        except BadSignature:
            pass
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/register", response_class=HTMLResponse)
def register_form(request: Request):
    return templates.TemplateResponse("register.html", {"request": request, "error": None})


@app.post("/register", response_class=HTMLResponse)
def register(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    username = username.strip()
    if len(username) < 3 or len(password) < 6:
        return templates.TemplateResponse(
            "register.html",
            {"request": request, "error": "Username >= 3 ký tự, password >= 6 ký tự."},
            status_code=400,
        )

    existing = db.scalar(select(User).where(User.username == username))
    if existing:
        return templates.TemplateResponse(
            "register.html",
            {"request": request, "error": "Username đã tồn tại."},
            status_code=400,
        )

    user = User(username=username, password_hash=hash_password(password))
    db.add(user)
    db.commit()

    response = RedirectResponse(url="/dashboard", status_code=302)
    response.set_cookie("session", signer.dumps({"username": username}), httponly=True, samesite="lax")
    return response


@app.get("/login", response_class=HTMLResponse)
def login_form(request: Request):
    return templates.TemplateResponse("login.html", {"request": request, "error": None})


@app.post("/login", response_class=HTMLResponse)
def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    user = db.scalar(select(User).where(User.username == username.strip()))
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(
            "login.html",
            {"request": request, "error": "Sai username hoặc password."},
            status_code=400,
        )

    response = RedirectResponse(url="/dashboard", status_code=302)
    response.set_cookie("session", signer.dumps({"username": user.username}), httponly=True, samesite="lax")
    return response


@app.get("/logout")
def logout():
    response = RedirectResponse(url="/", status_code=302)
    response.delete_cookie("session")
    return response


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request, user: User | None = Depends(get_current_user_optional)):
    redirect = require_login(user)
    if redirect:
        return redirect

    voices = find_voices()
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "user": user,
            "voices": voices,
            "error": None,
            "audio_url": None,
        },
    )


@app.post("/synthesize", response_class=HTMLResponse)
def synthesize(
    request: Request,
    text: str = Form(...),
    voice_model: str = Form(...),
    voice_config: str = Form(...),
    length_scale: float = Form(1.0),
    noise_scale: float = Form(0.667),
    noise_w: float = Form(0.8),
    user: User | None = Depends(get_current_user_optional),
):
    redirect = require_login(user)
    if redirect:
        return redirect

    voices = find_voices()
    voice_allowed = any(v["model"] == voice_model and v["config"] == voice_config for v in voices)
    if not voice_allowed:
        return templates.TemplateResponse(
            "dashboard.html",
            {
                "request": request,
                "user": user,
                "voices": voices,
                "error": "Model/config không hợp lệ hoặc chưa có trong thư mục voices/.",
                "audio_url": None,
            },
            status_code=400,
        )

    if not text.strip():
        return templates.TemplateResponse(
            "dashboard.html",
            {
                "request": request,
                "user": user,
                "voices": voices,
                "error": "Bạn phải nhập nội dung text.",
                "audio_url": None,
            },
            status_code=400,
        )

    audio_path = run_piper_tts(
        text=text,
        model_path=voice_model,
        config_path=voice_config,
        length_scale=length_scale,
        noise_scale=noise_scale,
        noise_w=noise_w,
    )

    audio_url = f"/audio/{audio_path.name}"
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "user": user,
            "voices": voices,
            "error": None,
            "audio_url": audio_url,
        },
    )


@app.get("/audio/{filename}")
def get_audio(filename: str, user: User | None = Depends(get_current_user_optional)):
    redirect = require_login(user)
    if redirect:
        return redirect

    file_path = OUTPUT_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File không tồn tại")
    return FileResponse(path=file_path, media_type="audio/wav", filename=filename)
