@echo off
title P3-STE Desktop Web App Launcher
color 0B
echo ===================================================
echo     PT KERETA API INDONESIA (PERSERO) - SINTELIS
echo        P3-STE DESKTOP INTERACTIVE WEB APPLICATION
echo ===================================================
echo.
echo [*] Memulai Local Backend Server pada port 8765 ...
start /B python web_server.py
timeout /t 2 /nobreak >nul
echo [+] Membuka antarmuka aplikasi di browser ...
start http://localhost:8765
echo.
echo [i] Aplikasi sedang berjalan di latar belakang!
echo     Tekan sembarang tombol untuk menutup launcher ini...
pause >nul
