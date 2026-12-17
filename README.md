# Sistema de Gestão de Clínicas

Sistema moderno, escalável e em português para gestão de clínicas de pequeno, médio e grande porte.

## Funcionalidades atuais (MVP)

- Dashboard com estatísticas
- Gestão de Pacientes (cadastro e listagem)
- Agenda de Consultas
- Médicos pré-cadastrados

## Como executar

Recomendado usar ambiente virtual:

```bash
git clone https://github.com/raimundotrader25-bot/clinica-gestao.git
cd clinica-gestao
python -m venv venv
source venv/bin/activate  # No Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Acesse http://localhost:8000

## Próximos passos

- Prontuário eletrónico completo
- Autenticação e roles (admin, médico, receção)
- Multi-clínica / multi-unidade
- Relatórios e exportação
- Integração WhatsApp para lembretes
- Faturação (quando necessário AGT)
- Interface mobile-friendly melhorada
- Open source contributions welcome

## Stack

- FastAPI
- SQLAlchemy + SQLite (fácil migrar para PostgreSQL)
- Tailwind CSS (via CDN)
- Jinja2 templates
