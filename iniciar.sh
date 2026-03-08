#!/bin/bash
# ============================================
# SISTEMA DE FACTURACIÓN - Script de inicio
# ============================================
echo ""
echo "  ╔══════════════════════════════════════════╗"
echo "  ║      🧾 SISTEMA DE FACTURACIÓN           ║"
echo "  ║         Iniciando el servidor...          ║"
echo "  ╚══════════════════════════════════════════╝"
echo ""

# Instalar dependencias si no están
pip3 install flask werkzeug --quiet 2>/dev/null || pip install flask werkzeug --quiet 2>/dev/null

echo "  ✅  Servidor iniciado correctamente"
echo ""
echo "  🌐  Acceder en: http://localhost:5000"
echo "  📤  Compartir con otros en la red local:"
echo "      http://$(hostname -I | awk '{print $1}'):5000"
echo ""
echo "  👤  Usuario: admin@sistema.com"
echo "  🔑  Contraseña: admin123"
echo ""
echo "  Presiona CTRL+C para detener el servidor"
echo ""

python3 app.py
