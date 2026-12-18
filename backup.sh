#!/bin/sh
# Backup automático da base de dados ClínicaGest
# Com notificação de falha

BACKUP_DIR="/app/backups"
DB_PATH="/app/data/clinica.db"
DATE=$(date +%Y%m%d_%H%M%S)
LOG_FILE="/app/backups/backup.log"

mkdir -p "$BACKUP_DIR"

echo "[$DATE] Início do backup" >> "$LOG_FILE"

if [ -f "$DB_PATH" ]; then
    if cp "$DB_PATH" "$BACKUP_DIR/clinica_$DATE.db" 2>>"$LOG_FILE"; then
        echo "[$DATE] Backup criado com sucesso: clinica_$DATE.db" >> "$LOG_FILE"
        # Mantém apenas os últimos 7 backups
        ls -t "$BACKUP_DIR"/clinica_*.db 2>/dev/null | tail -n +8 | xargs -r rm
        exit 0
    else
        echo "[$DATE] ERRO: Falha ao copiar a base de dados" >> "$LOG_FILE"
        # Aqui podes adicionar notificação (email, WhatsApp, webhook, etc.)
        echo "ALERTA: Backup do ClínicaGest falhou em $DATE" > /tmp/backup_error.txt
        exit 1
    fi
else
    echo "[$DATE] ERRO: Base de dados não encontrada em $DB_PATH" >> "$LOG_FILE"
    exit 1
fi
