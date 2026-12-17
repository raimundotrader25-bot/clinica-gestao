from fastapi import FastAPI, Depends, HTTPException, Request, Form, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, ForeignKey, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from datetime import datetime, timedelta
from passlib.context import CryptContext
from jose import jwt
import os

# Config
SECRET_KEY = "clinica-gestao-secret-key-change-in-production-2026"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 1 day

DATABASE_URL = "sqlite:///./clinica.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    nome = Column(String)
    role = Column(String)  # admin, medico, recepcao
    ativo = Column(Boolean, default=True)
    medico_id = Column(Integer, ForeignKey("medicos.id"), nullable=True)

class Paciente(Base):
    __tablename__ = "pacientes"
    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String, index=True)
    telefone = Column(String)
    email = Column(String, nullable=True)
    data_nascimento = Column(String, nullable=True)
    nif = Column(String, nullable=True)
    endereco = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    consultas = relationship("Consulta", back_populates="paciente")
    prontuarios = relationship("Prontuario", back_populates="paciente")

class Medico(Base):
    __tablename__ = "medicos"
    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String)
    especialidade = Column(String)
    consultas = relationship("Consulta", back_populates="medico")

class Consulta(Base):
    __tablename__ = "consultas"
    id = Column(Integer, primary_key=True, index=True)
    paciente_id = Column(Integer, ForeignKey("pacientes.id"))
    medico_id = Column(Integer, ForeignKey("medicos.id"))
    data_hora = Column(DateTime)
    motivo = Column(String)
    notas = Column(Text, nullable=True)
    status = Column(String, default="agendada")
    paciente = relationship("Paciente", back_populates="consultas")
    medico = relationship("Medico", back_populates="consultas")
    prontuario = relationship("Prontuario", back_populates="consulta", uselist=False)

class Prontuario(Base):
    __tablename__ = "prontuarios"
    id = Column(Integer, primary_key=True, index=True)
    paciente_id = Column(Integer, ForeignKey("pacientes.id"))
    consulta_id = Column(Integer, ForeignKey("consultas.id"), nullable=True)
    data = Column(DateTime, default=datetime.utcnow)
    anamnese = Column(Text, nullable=True)
    diagnostico = Column(Text, nullable=True)
    cid10 = Column(String, nullable=True)
    prescricao = Column(Text, nullable=True)
    notas = Column(Text, nullable=True)
    paciente = relationship("Paciente", back_populates="prontuarios")
    consulta = relationship("Consulta", back_populates="prontuario")

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Sistema de Gestão de Clínicas")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def verify_password(plain, hashed):
    return pwd_context.verify(plain, hashed)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("access_token")
    if not token:
        return None
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if username is None:
            return None
        user = db.query(User).filter(User.username == username).first()
        return user
    except:
        return None

def require_login(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        raise HTTPException(status_code=303, headers={"Location": "/login"})
    return user

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse(request=request, name="login.html", context={})

@app.post("/login")
async def login(request: Request, username: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == username).first()
    if not user or not verify_password(password, user.hashed_password):
        return templates.TemplateResponse(request=request, name="login.html", context={"error": "Credenciais inválidas"})
    token = create_access_token({"sub": user.username, "role": user.role})
    response = RedirectResponse(url="/", status_code=303)
    response.set_cookie(key="access_token", value=token, httponly=True)
    return response

@app.get("/logout")
async def logout():
    response = RedirectResponse(url="/login", status_code=303)
    response.delete_cookie("access_token")
    return response

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, db: Session = Depends(get_db), user: User = Depends(require_login)):
    total_pacientes = db.query(Paciente).count()
    total_consultas = db.query(Consulta).count()
    consultas_hoje = db.query(Consulta).filter(Consulta.data_hora >= datetime.now().date()).count()
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "user": user,
            "total_pacientes": total_pacientes,
            "total_consultas": total_consultas,
            "consultas_hoje": consultas_hoje
        }
    )

@app.get("/pacientes", response_class=HTMLResponse)
async def listar_pacientes(request: Request, db: Session = Depends(get_db), user: User = Depends(require_login)):
    pacientes = db.query(Paciente).all()
    return templates.TemplateResponse(request=request, name="pacientes.html", context={"user": user, "pacientes": pacientes})

@app.post("/pacientes")
async def criar_paciente(
    request: Request,
    nome: str = Form(...),
    telefone: str = Form(...),
    email: str = Form(None),
    data_nascimento: str = Form(None),
    nif: str = Form(None),
    endereco: str = Form(None),
    db: Session = Depends(get_db),
    user: User = Depends(require_login)
):
    paciente = Paciente(nome=nome, telefone=telefone, email=email, data_nascimento=data_nascimento, nif=nif, endereco=endereco)
    db.add(paciente)
    db.commit()
    return RedirectResponse(url="/pacientes", status_code=303)

@app.get("/agenda", response_class=HTMLResponse)
async def agenda(request: Request, db: Session = Depends(get_db), user: User = Depends(require_login)):
    consultas = db.query(Consulta).order_by(Consulta.data_hora.desc()).all()
    pacientes = db.query(Paciente).all()
    medicos = db.query(Medico).all()
    return templates.TemplateResponse(
        request=request,
        name="agenda.html",
        context={"user": user, "consultas": consultas, "pacientes": pacientes, "medicos": medicos}
    )

@app.post("/consultas")
async def criar_consulta(
    paciente_id: int = Form(...),
    medico_id: int = Form(...),
    data_hora: str = Form(...),
    motivo: str = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(require_login)
):
    consulta = Consulta(
        paciente_id=paciente_id,
        medico_id=medico_id,
        data_hora=datetime.fromisoformat(data_hora),
        motivo=motivo
    )
    db.add(consulta)
    db.commit()
    return RedirectResponse(url="/agenda", status_code=303)

@app.get("/pacientes/{paciente_id}/prontuario", response_class=HTMLResponse)
async def ver_prontuario(paciente_id: int, request: Request, db: Session = Depends(get_db), user: User = Depends(require_login)):
    paciente = db.query(Paciente).filter(Paciente.id == paciente_id).first()
    if not paciente:
        raise HTTPException(404)
    prontuarios = db.query(Prontuario).filter(Prontuario.paciente_id == paciente_id).order_by(Prontuario.data.desc()).all()
    return templates.TemplateResponse(
        request=request,
        name="prontuario.html",
        context={"user": user, "paciente": paciente, "prontuarios": prontuarios}
    )

@app.post("/pacientes/{paciente_id}/prontuario")
async def criar_prontuario(
    paciente_id: int,
    anamnese: str = Form(None),
    diagnostico: str = Form(None),
    cid10: str = Form(None),
    prescricao: str = Form(None),
    notas: str = Form(None),
    db: Session = Depends(get_db),
    user: User = Depends(require_login)
):
    prontuario = Prontuario(
        paciente_id=paciente_id,
        anamnese=anamnese,
        diagnostico=diagnostico,
        cid10=cid10,
        prescricao=prescricao,
        notas=notas
    )
    db.add(prontuario)
    db.commit()
    return RedirectResponse(url=f"/pacientes/{paciente_id}/prontuario", status_code=303)

@app.get("/utilizadores", response_class=HTMLResponse)
async def listar_utilizadores(request: Request, db: Session = Depends(get_db), user: User = Depends(require_login)):
    if user.role != "admin":
        return RedirectResponse(url="/", status_code=303)
    users = db.query(User).all()
    medicos = db.query(Medico).all()
    return templates.TemplateResponse(request=request, name="utilizadores.html", context={"user": user, "users": users, "medicos": medicos})

@app.post("/utilizadores")
async def criar_utilizador(
    username: str = Form(...),
    password: str = Form(...),
    nome: str = Form(...),
    role: str = Form(...),
    medico_id: int = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_login)
):
    if current_user.role != "admin":
        return RedirectResponse(url="/", status_code=303)
    if db.query(User).filter(User.username == username).first():
        return RedirectResponse(url="/utilizadores?error=exists", status_code=303)
    new_user = User(
        username=username,
        hashed_password=get_password_hash(password),
        nome=nome,
        role=role,
        medico_id=medico_id if medico_id else None
    )
    db.add(new_user)
    db.commit()
    return RedirectResponse(url="/utilizadores", status_code=303)
def seed_data():
    db = SessionLocal()
    # Médicos
    if db.query(Medico).count() == 0:
        medicos = [
            Medico(nome="Dr. João Silva", especialidade="Clínica Geral"),
            Medico(nome="Dra. Maria Santos", especialidade="Pediatria"),
            Medico(nome="Dr. Pedro Costa", especialidade="Cardiologia")
        ]
        db.add_all(medicos)
        db.commit()
    # Admin user
    if db.query(User).filter(User.username == "admin").first() is None:
        admin = User(
            username="admin",
            hashed_password=get_password_hash("admin123"),
            nome="Administrador",
            role="admin"
        )
        db.add(admin)
        db.commit()
    db.close()
