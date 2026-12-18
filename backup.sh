#!/bin/sh
# Backup automático da base de dados ClínicaGest

BACKUP_DIR="/app/backups"
DB_PATH="/app/data/clinica.db"
DATE=$(date +%Y%m%d_%H%M%S)

mkdir -p "$BACKUP_DIR"

if [ -f "$DB_PATH" ]; then
    cp "$DB_PATH" "$BACKUP_DIR/clinica_$DATE.db"
    echo "Backup criado: clinica_$DATE.db"
    # Mantém apenas os últimos 7 backups
    ls -t "$BACKUP_DIR"/clinica_*.db | tail -n +8 | xargs -r rm
else
    echo "Base de dados não encontrada"
fi
