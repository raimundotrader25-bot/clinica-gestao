# ClínicaGest - Sistema de Gestão de Clínicas

Sistema completo de gestão de clínicas (pacientes, agenda, prontuário, facturação, laboratório, portal do paciente).

## Com Docker (recomendado para Mac e Windows)

```bash
git clone https://github.com/raimundotrader25-bot/clinica-gestao.git
cd clinica-gestao
docker compose up --build
```

Depois abre: http://localhost:8000

Login: **admin** / **admin123**  
Portal: http://localhost:8000/portal

Para parar: `docker compose down`

## Instalação e execução

### Mac / Linux
```bash
git clone https://github.com/raimundotrader25-bot/clinica-gestao.git
cd clinica-gestao
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Windows
```cmd
git clone https://github.com/raimundotrader25-bot/clinica-gestao.git
cd clinica-gestao
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Acesso
- Abre o browser em: http://localhost:8000
- Login: **admin** / **admin123**
- Portal do paciente (marcação online): http://localhost:8000/portal

## Notas
- Na primeira execução é criada a base de dados SQLite (`clinica.db`).
- Se houver erro de colunas, apaga o ficheiro `clinica.db` e volta a correr.
- Identidade visual: branco e vermelho.
