@echo off
echo.
echo  ============================================
echo   SISTEMA DE FACTURACION - Inicio
echo  ============================================
echo.
echo  Instalando dependencias...
pip install flask werkzeug --quiet

echo  Iniciando servidor...
echo.
echo  Acceder en: http://localhost:5000
echo  Usuario: admin@sistema.com
echo  Contrasena: admin123
echo.
echo  Para compartir con otros en la red, usa tu IP local:
echo  Ejemplo: http://192.168.1.X:5000
echo.
python app.py
pause
