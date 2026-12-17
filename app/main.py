from fastapi import FastAPI, Depends, HTTPException, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from datetime import datetime
import os

DATABASE_URL = "sqlite:///./clinica.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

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
    status = Column(String, default="agendada")  # agendada, realizada, cancelada
    paciente = relationship("Paciente", back_populates="consultas")
    medico = relationship("Medico", back_populates="consultas")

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

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, db: Session = Depends(get_db)):
    total_pacientes = db.query(Paciente).count()
    total_consultas = db.query(Consulta).count()
    consultas_hoje = db.query(Consulta).filter(Consulta.data_hora >= datetime.now().date()).count()
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "total_pacientes": total_pacientes,
            "total_consultas": total_consultas,
            "consultas_hoje": consultas_hoje
        }
    )

@app.get("/pacientes", response_class=HTMLResponse)
async def listar_pacientes(request: Request, db: Session = Depends(get_db)):
    pacientes = db.query(Paciente).all()
    return templates.TemplateResponse(request=request, name="pacientes.html", context={"pacientes": pacientes})

@app.post("/pacientes")
async def criar_paciente(
    nome: str = Form(...),
    telefone: str = Form(...),
    email: str = Form(None),
    data_nascimento: str = Form(None),
    nif: str = Form(None),
    endereco: str = Form(None),
    db: Session = Depends(get_db)
):
    paciente = Paciente(nome=nome, telefone=telefone, email=email, data_nascimento=data_nascimento, nif=nif, endereco=endereco)
    db.add(paciente)
    db.commit()
    return RedirectResponse(url="/pacientes", status_code=303)

@app.get("/agenda", response_class=HTMLResponse)
async def agenda(request: Request, db: Session = Depends(get_db)):
    consultas = db.query(Consulta).order_by(Consulta.data_hora.desc()).all()
    pacientes = db.query(Paciente).all()
    medicos = db.query(Medico).all()
    return templates.TemplateResponse(
        request=request,
        name="agenda.html",
        context={"consultas": consultas, "pacientes": pacientes, "medicos": medicos}
    )

@app.post("/consultas")
async def criar_consulta(
    paciente_id: int = Form(...),
    medico_id: int = Form(...),
    data_hora: str = Form(...),
    motivo: str = Form(...),
    db: Session = Depends(get_db)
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

# Seed some data
@app.on_event("startup")
def seed_data():
    db = SessionLocal()
    if db.query(Medico).count() == 0:
        medicos = [
            Medico(nome="Dr. João Silva", especialidade="Clínica Geral"),
            Medico(nome="Dra. Maria Santos", especialidade="Pediatria"),
            Medico(nome="Dr. Pedro Costa", especialidade="Cardiologia")
        ]
        db.add_all(medicos)
        db.commit()
    db.close()
