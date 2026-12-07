@echo off
title YUNO TECH - Node.js License & Relay Server
cd /d "%~dp0"
if not exist node_modules npm install
npm start
pause
