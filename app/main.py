from fastapi import FastAPI, Depends, HTTPException, Request, Form, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, ForeignKey, Boolean, func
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

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./clinica.db")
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

class Clinica(Base):
    __tablename__ = "clinicas"
    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String)
    endereco = Column(Text, nullable=True)
    telefone = Column(String, nullable=True)
    pacientes = relationship("Paciente", back_populates="clinica")
    medicos = relationship("Medico", back_populates="clinica")

class Seguradora(Base):
    __tablename__ = "seguradoras"
    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String, unique=True)
    telefone = Column(String, nullable=True)
    email = Column(String, nullable=True)

class Paciente(Base):
    __tablename__ = "pacientes"
    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String, index=True)
    telefone = Column(String)
    email = Column(String, nullable=True)
    data_nascimento = Column(String, nullable=True)
    nif = Column(String, nullable=True)
    endereco = Column(Text, nullable=True)
    tipo_cliente = Column(String, default="particular")  # particular, coletivo, segurado
    seguradora_id = Column(Integer, ForeignKey("seguradoras.id"), nullable=True)
    numero_apolice = Column(String, nullable=True)
    numero_segurado = Column(String, nullable=True)
    clinica_id = Column(Integer, ForeignKey("clinicas.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    consultas = relationship("Consulta", back_populates="paciente")
    prontuarios = relationship("Prontuario", back_populates="paciente")
    clinica = relationship("Clinica", back_populates="pacientes")
    seguradora = relationship("Seguradora")

class Medico(Base):
    __tablename__ = "medicos"
    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String)
    especialidade = Column(String)
    clinica_id = Column(Integer, ForeignKey("clinicas.id"), nullable=True)
    consultas = relationship("Consulta", back_populates="medico")
    clinica = relationship("Clinica", back_populates="medicos")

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

class Fatura(Base):
    __tablename__ = "faturas"
    id = Column(Integer, primary_key=True, index=True)
    numero = Column(String, unique=True, index=True)
    paciente_id = Column(Integer, ForeignKey("pacientes.id"))
    consulta_id = Column(Integer, ForeignKey("consultas.id"), nullable=True)
    data_emissao = Column(DateTime, default=datetime.utcnow)
    valor_total = Column(String)
    iva = Column(String, default="14%")
    descricao = Column(Text)
    status = Column(String, default="emitida")
    atcud = Column(String, nullable=True)
    qr_code = Column(String, nullable=True)
    paciente = relationship("Paciente")
    consulta = relationship("Consulta")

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
    anexo = Column(String, nullable=True)  # caminho do ficheiro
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
    consultas_pendentes = db.query(Consulta).filter(Consulta.status == "agendada").count()
    ultimas_consultas = db.query(Consulta).order_by(Consulta.data_hora.desc()).limit(5).all()
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "user": user,
            "total_pacientes": total_pacientes,
            "total_consultas": total_consultas,
            "consultas_hoje": consultas_hoje,
            "consultas_pendentes": consultas_pendentes,
            "ultimas_consultas": ultimas_consultas
        }
    )

@app.get("/relatorios", response_class=HTMLResponse)
async def relatorios(request: Request, db: Session = Depends(get_db), user: User = Depends(require_login)):
    total_pacientes = db.query(Paciente).count()
    total_consultas = db.query(Consulta).count()
    por_tipo = db.query(Paciente.tipo_cliente, func.count(Paciente.id)).group_by(Paciente.tipo_cliente).all()
    consultas_por_status = db.query(Consulta.status, func.count(Consulta.id)).group_by(Consulta.status).all()
    return templates.TemplateResponse(
        request=request,
        name="relatorios.html",
        context={
            "user": user,
            "total_pacientes": total_pacientes,
            "total_consultas": total_consultas,
            "por_tipo": por_tipo,
            "consultas_por_status": consultas_por_status
        }
    )

@app.get("/pacientes", response_class=HTMLResponse)
async def listar_pacientes(request: Request, db: Session = Depends(get_db), user: User = Depends(require_login)):
    pacientes = db.query(Paciente).all()
    seguradoras = db.query(Seguradora).all()
    return templates.TemplateResponse(request=request, name="pacientes.html", context={"user": user, "pacientes": pacientes, "seguradoras": seguradoras})

@app.post("/pacientes")
async def criar_paciente(
    request: Request,
    nome: str = Form(...),
    telefone: str = Form(...),
    email: str = Form(None),
    data_nascimento: str = Form(None),
    nif: str = Form(None),
    endereco: str = Form(None),
    tipo_cliente: str = Form("particular"),
    seguradora_id: int = Form(None),
    numero_apolice: str = Form(None),
    numero_segurado: str = Form(None),
    db: Session = Depends(get_db),
    user: User = Depends(require_login)
):
    paciente = Paciente(
        nome=nome, telefone=telefone, email=email, data_nascimento=data_nascimento,
        nif=nif, endereco=endereco, tipo_cliente=tipo_cliente,
        seguradora_id=seguradora_id if seguradora_id else None,
        numero_apolice=numero_apolice, numero_segurado=numero_segurado
    )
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

@app.get("/faturas", response_class=HTMLResponse)
async def listar_faturas(request: Request, db: Session = Depends(get_db), user: User = Depends(require_login)):
    faturas = db.query(Fatura).order_by(Fatura.data_emissao.desc()).all()
    pacientes = db.query(Paciente).all()
    return templates.TemplateResponse(request=request, name="faturas.html", context={"user": user, "faturas": faturas, "pacientes": pacientes})

@app.post("/faturas")
async def criar_fatura(
    paciente_id: int = Form(...),
    descricao: str = Form(...),
    valor: str = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(require_login)
):
    # Número simples sequencial
    count = db.query(Fatura).count() + 1
    numero = f"FT {datetime.now().year}/{count:06d}"
    fatura = Fatura(
        numero=numero,
        paciente_id=paciente_id,
        descricao=descricao,
        valor_total=valor,
        atcud=gerar_atcud()
    )
    db.add(fatura)
    db.commit()
    return RedirectResponse(url="/faturas", status_code=303)

@app.get("/portal", response_class=HTMLResponse)
async def portal_paciente(request: Request, db: Session = Depends(get_db)):
    medicos = db.query(Medico).all()
    return templates.TemplateResponse(request=request, name="portal.html", context={"medicos": medicos})

@app.post("/portal/marcar")
async def marcar_online(
    nome: str = Form(...),
    telefone: str = Form(...),
    medico_id: int = Form(...),
    data_hora: str = Form(...),
    motivo: str = Form(...),
    db: Session = Depends(get_db)
):
    # Cria paciente se não existir
    paciente = db.query(Paciente).filter(Paciente.telefone == telefone).first()
    if not paciente:
        paciente = Paciente(nome=nome, telefone=telefone, tipo_cliente="particular")
        db.add(paciente)
        db.commit()
        db.refresh(paciente)
    consulta = Consulta(
        paciente_id=paciente.id,
        medico_id=medico_id,
        data_hora=datetime.fromisoformat(data_hora),
        motivo=motivo,
        status="agendada"
    )
    db.add(consulta)
    db.commit()
    return RedirectResponse(url="/portal?sucesso=1", status_code=303)

class Exame(Base):
    __tablename__ = "exames"
    id = Column(Integer, primary_key=True, index=True)
    paciente_id = Column(Integer, ForeignKey("pacientes.id"))
    tipo = Column(String)
    codigo_amostra = Column(String, nullable=True)
    laboratorio_externo = Column(String, nullable=True)  # nome do lab parceiro
    data_pedido = Column(DateTime, default=datetime.utcnow)
    data_resultado = Column(DateTime, nullable=True)
    resultado = Column(Text, nullable=True)
    ficheiro_resultado = Column(String, nullable=True)
    status = Column(String, default="pedido")  # pedido, amostra_recolhida, em_analise, concluido
    paciente = relationship("Paciente")

@app.get("/laboratorio", response_class=HTMLResponse)
async def laboratorio(request: Request, db: Session = Depends(get_db), user: User = Depends(require_login)):
    exames = db.query(Exame).order_by(Exame.data_pedido.desc()).all()
    pacientes = db.query(Paciente).all()
    return templates.TemplateResponse(request=request, name="laboratorio.html", context={"user": user, "exames": exames, "pacientes": pacientes})

@app.post("/laboratorio")
async def criar_exame(
    paciente_id: int = Form(...),
    tipo: str = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(require_login)
):
    exame = Exame(paciente_id=paciente_id, tipo=tipo)
    db.add(exame)
    db.commit()
    return RedirectResponse(url="/laboratorio", status_code=303)

class Medicamento(Base):
    __tablename__ = "medicamentos"
    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String)
    stock = Column(Integer, default=0)
    preco = Column(String, default="0")

@app.get("/farmacia", response_class=HTMLResponse)
async def farmacia(request: Request, db: Session = Depends(get_db), user: User = Depends(require_login)):
    meds = db.query(Medicamento).all()
    return templates.TemplateResponse(request=request, name="farmacia.html", context={"user": user, "meds": meds})

@app.post("/farmacia")
async def criar_medicamento(
    nome: str = Form(...),
    stock: int = Form(0),
    preco: str = Form("0"),
    db: Session = Depends(get_db),
    user: User = Depends(require_login)
):
    med = Medicamento(nome=nome, stock=stock, preco=preco)
    db.add(med)
    db.commit()
    return RedirectResponse(url="/farmacia", status_code=303)

import requests
from fastapi import BackgroundTasks

LAB_API_URL = os.getenv("LAB_API_URL", "")
LAB_API_KEY = os.getenv("LAB_API_KEY", "")

def enviar_pedido_lab(exame_id: int, db: Session):
    if not LAB_API_URL or not LAB_API_KEY:
        return
    exame = db.query(Exame).filter(Exame.id == exame_id).first()
    if not exame:
        return
    payload = {
        "paciente": exame.paciente.nome,
        "telefone": exame.paciente.telefone,
        "tipo_exame": exame.tipo,
        "codigo_amostra": exame.codigo_amostra or "",
    }
    headers = {"Authorization": f"Bearer {LAB_API_KEY}"}
    try:
        requests.post(f"{LAB_API_URL}/pedidos", json=payload, headers=headers, timeout=30)
        exame.status = "enviado_lab"
        db.commit()
    except Exception:
        pass

@app.post("/laboratorio/{exame_id}/enviar")
async def enviar_exame(exame_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db), user: User = Depends(require_login)):
    background_tasks.add_task(enviar_pedido_lab, exame_id, db)
    return RedirectResponse(url="/laboratorio", status_code=303)

@app.post("/api/laboratorio/resultado")
async def receber_resultado_lab(
    codigo_amostra: str = Form(...),
    resultado: str = Form(...),
    db: Session = Depends(get_db)
):
    """Webhook para o laboratório enviar o resultado de volta."""
    exame = db.query(Exame).filter(Exame.codigo_amostra == codigo_amostra).first()
    if exame:
        exame.resultado = resultado
        exame.status = "concluido"
        exame.data_resultado = datetime.utcnow()
        db.commit()
        return {"sucesso": True}
    return {"sucesso": False, "erro": "Exame não encontrado"}

import httpx

AI_API_URL = os.getenv("AI_API_URL", "https://api.x.ai/v1/chat/completions")
AI_API_KEY = os.getenv("AI_API_KEY", "")

@app.post("/prontuario/{prontuario_id}/ia")
async def assistente_ia(prontuario_id: int, db: Session = Depends(get_db), user: User = Depends(require_login)):
    prontuario = db.query(Prontuario).filter(Prontuario.id == prontuario_id).first()
    if not prontuario or not AI_API_KEY:
        return {"erro": "IA não configurada ou prontuário não encontrado"}

    prompt = f"""Analisa este prontuário e gera um resumo clínico breve e recomendações:
Anamnese: {prontuario.anamnese or 'N/A'}
Diagnóstico: {prontuario.diagnostico or 'N/A'}
CID-10: {prontuario.cid10 or 'N/A'}
Prescrição: {prontuario.prescricao or 'N/A'}
Notas: {prontuario.notas or 'N/A'}"""

    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                AI_API_URL,
                headers={"Authorization": f"Bearer {AI_API_KEY}"},
                json={
                    "model": "grok-beta",
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 400
                },
                timeout=30
            )
            if response.status_code == 200:
                data = response.json()
                return {"sugestao_ia": data["choices"][0]["message"]["content"]}
        except Exception:
            pass
    return {"erro": "Falha ao contactar a IA"}

@app.post("/consultas/{consulta_id}/lembrete")
async def enviar_lembrete(
    consulta_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_login)
):
    """Estrutura para enviar lembrete por WhatsApp."""
    consulta = db.query(Consulta).filter(Consulta.id == consulta_id).first()
    if not consulta:
        return {"erro": "Consulta não encontrada"}
    # Placeholder - ligar a Twilio ou WhatsApp Business API
    mensagem = f"Lembrete: Tem consulta marcada para {consulta.data_hora.strftime('%d/%m/%Y às %H:%M')} com {consulta.medico.nome}."
    return {"sucesso": True, "mensagem": mensagem, "telefone": consulta.paciente.telefone}

@app.get("/lembretes", response_class=HTMLResponse)
async def pagina_lembretes(request: Request, db: Session = Depends(get_db), user: User = Depends(require_login)):
    amanha = datetime.utcnow() + timedelta(days=1)
    consultas = db.query(Consulta).filter(
        Consulta.data_hora >= datetime.utcnow(),
        Consulta.data_hora <= amanha,
        Consulta.status == "agendada"
    ).all()
    return templates.TemplateResponse(request=request, name="lembretes.html", context={"user": user, "consultas": consultas})

@app.post("/lembretes/enviar-todos")
async def enviar_todos_lembretes(db: Session = Depends(get_db), user: User = Depends(require_login)):
    amanha = datetime.utcnow() + timedelta(days=1)
    consultas = db.query(Consulta).filter(
        Consulta.data_hora >= datetime.utcnow(),
        Consulta.data_hora <= amanha,
        Consulta.status == "agendada"
    ).all()
    enviados = []
    for c in consultas:
        mensagem = f"Olá {c.paciente.nome}, lembrete da sua consulta em {c.data_hora.strftime('%d/%m/%Y às %H:%M')} com {c.medico.nome}."
        enviados.append({"paciente": c.paciente.nome, "telefone": c.paciente.telefone, "mensagem": mensagem})
    return {"enviados": len(enviados), "detalhes": enviados}

from fastapi.responses import StreamingResponse
import io
import csv

@app.get("/pacientes/export")
async def exportar_pacientes(db: Session = Depends(get_db), user: User = Depends(require_login)):
    pacientes = db.query(Paciente).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Nome", "Telefone", "Email", "Tipo", "Seguradora", "NIF"])
    for p in pacientes:
        writer.writerow([
            p.nome, p.telefone, p.email or "", p.tipo_cliente,
            p.seguradora.nome if p.seguradora else "", p.nif or ""
        ])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=pacientes.csv"}
    )
@app.post("/faturas/{fatura_id}/agt")
async def enviar_agt(
    fatura_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_login)
):
    """Prepara e envia a factura para a AGT (estrutura pronta)."""
    fatura = db.query(Fatura).filter(Fatura.id == fatura_id).first()
    if not fatura:
        return {"erro": "Factura não encontrada"}

    if fatura.paciente.nif and not validar_nif(fatura.paciente.nif):
        return {"erro": "NIF do cliente inválido (deve ter 10 dígitos)"}

    payload = {
        "documento": "FT",
        "numero": fatura.numero,
        "data_emissao": fatura.data_emissao.isoformat(),
        "nif_emitente": os.getenv("NIF_EMITENTE", "5000000000"),
        "nome_emitente": "ClínicaGest",
        "nif_cliente": fatura.paciente.nif or "",
        "nome_cliente": fatura.paciente.nome,
        "itens": [{"descricao": fatura.descricao, "quantidade": 1, "preco_unitario": float(fatura.valor_total), "iva": 14}],
        "valor_total": float(fatura.valor_total),
        "atcud": fatura.atcud or "AGT-PENDENTE",
        "qr_code": fatura.qr_code or ""
    }

    # Envio real à API da AGT
    agt_url = os.getenv("AGT_API_URL")
    agt_key = os.getenv("AGT_API_KEY")
    if agt_url and agt_key:
        try:
            import requests
            response = requests.post(
                f"{agt_url}/documentos",
                json=payload,
                headers={"Authorization": f"Bearer {agt_key}", "Content-Type": "application/json"},
                timeout=30
            )
            if response.status_code in (200, 201):
                fatura.status = "aceite_agt"
                data = response.json()
                fatura.atcud = data.get("atcud", fatura.atcud)
                fatura.qr_code = data.get("qr_code", fatura.qr_code)
            else:
                fatura.status = "erro_agt"
        except Exception:
            fatura.status = "erro_agt"
    else:
        fatura.status = "enviada_agt"

    db.commit()
    return {"sucesso": True, "payload": payload, "status": fatura.status}
def validar_nif(nif: str) -> bool:
    """Validação de NIF angolano.
    - Empresas: 10 dígitos
    - Pessoas: aceita também formato do BI
    """
    if not nif:
        return False
    nif = nif.strip()
    # NIF de empresa (10 dígitos)
    if nif.isdigit() and len(nif) == 10:
        return True
    # NIF de pessoa singular (formato BI: 9 dígitos + 2 letras + 3 dígitos)
    if len(nif) == 14 and nif[:9].isdigit() and nif[9:11].isalpha() and nif[11:].isdigit():
        return True
    return False

def gerar_atcud() -> str:
    """Gera um ATCUD de exemplo (formato AGT)."""
    from datetime import datetime
    return f"AGT{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
def seed_data():
    db = SessionLocal()
    # Clínica padrão
    if db.query(Clinica).count() == 0:
        clinica = Clinica(nome="Clínica Principal", endereco="Luanda, Angola", telefone="+244 900 000 000")
        db.add(clinica)
        db.commit()
        db.refresh(clinica)
        default_clinica_id = clinica.id
    else:
        default_clinica_id = db.query(Clinica).first().id

    # Médicos
    if db.query(Medico).count() == 0:
        medicos = [
            Medico(nome="Dr. João Silva", especialidade="Clínica Geral", clinica_id=default_clinica_id),
            Medico(nome="Dra. Maria Santos", especialidade="Pediatria", clinica_id=default_clinica_id),
            Medico(nome="Dr. Pedro Costa", especialidade="Cardiologia", clinica_id=default_clinica_id)
        ]
        db.add_all(medicos)
        db.commit()
    # Seguradoras
    if db.query(Seguradora).count() == 0:
        segs = [
            Seguradora(nome="AAA Seguros"),
            Seguradora(nome="ENSUL"),
            Seguradora(nome="Nossa Seguros"),
            Seguradora(nome="Global Seguros")
        ]
        db.add_all(segs)
        db.commit()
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
