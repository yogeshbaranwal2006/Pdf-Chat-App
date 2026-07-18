#!/bin/bash
set -e

# Create the pdfchat_db database if it doesn't exist
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    -- Tables and extensions will be created by Alembic
EOSQL

echo "Database $POSTGRES_DB initialized successfully"
