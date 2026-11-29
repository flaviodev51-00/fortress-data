#!/usr/bin/env bash

set -u

echo "=================================================="
echo "       AUDITORIA DE ENGENHARIA DE DADOS"
echo "=================================================="

echo
echo "=== 1. AMBIENTE ==="
uname -a
python --version 2>&1
free -h
df -h .
nproc

echo
echo "=== 2. FERRAMENTAS DISPONIVEIS ==="
for tool in python pytest ruff dbt airflow docker psql git; do
    if command -v "$tool" >/dev/null 2>&1; then
        printf "%-12s %s\n" "$tool" "INSTALADO"
    else
        printf "%-12s %s\n" "$tool" "NAO ENCONTRADO"
    fi
done

echo
echo "=== 3. ESTRUTURA DO PROJETO ==="
find src tests scripts -maxdepth 4 -type f \
    ! -path '*/__pycache__/*' \
    2>/dev/null | sort

echo
echo "=== 4. CONFIGURACOES ==="
for file in pyproject.toml requirements.txt \
            docker-compose.yml compose.yaml \
            Dockerfile Makefile README.md; do
    if [ -f "$file" ]; then
        echo "ENCONTRADO: $file"
    fi
done

echo
echo "=== 5. GIT ==="
git branch --show-current 2>/dev/null || true
git status --short 2>/dev/null || true
git log -1 --oneline 2>/dev/null || true

echo
echo "=== 6. TESTES AUTOMATIZADOS ==="
if command -v pytest >/dev/null 2>&1; then
    pytest -q
else
    echo "Pytest nao encontrado."
fi

echo
echo "=== 7. QUALIDADE DO CODIGO ==="
if command -v ruff >/dev/null 2>&1; then
    ruff check src tests scripts
    ruff format --check src tests scripts
else
    echo "Ruff nao encontrado."
fi

echo
echo "=================================================="
echo "AUDITORIA FINALIZADA"
echo "Nenhum arquivo do projeto foi modificado."
echo "=================================================="
