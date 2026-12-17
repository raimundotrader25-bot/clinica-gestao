# Sistema de Gestão de Clínicas

Sistema moderno, escalável e em português para gestão de clínicas de pequeno, médio e grande porte.

## Funcionalidades atuais (MVP)

- Dashboard com estatísticas
- Gestão de Pacientes (cadastro e listagem)
- Agenda de Consultas
- Médicos pré-cadastrados

## Como executar

```bash
cd app
pip install -r ../requirements.txt
uvicorn main:app --reload
```

Acesse http://localhost:8000

## Próximos passos

- Prontuário eletrónico completo
- Autenticação e roles (admin, médico, recepção)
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
