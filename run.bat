@echo off
title YouTube Downloader Runner
cd /d "%~dp0"

echo ====================================================
echo  YouTube Premium Downloader 실행기
echo ====================================================
echo.
echo [정보] 유튜브 다운로더를 구동하고 있습니다...
echo.

:: 1. 파이썬 설치 여부 확인
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [오류] 시스템에서 파이썬(Python)을 찾을 수 없습니다.
    echo 파이썬이 설치되어 있고 환경 변수(PATH)에 등록되어 있는지 확인해 주세요.
    echo.
    pause
    exit /b
)

:: 2. 프로그램 실행
python main.py

:: 3. 에러 처리
if %errorlevel% neq 0 (
    echo.
    echo [오류] 프로그램 실행 도중 오류가 발생했습니다.
    echo 파이썬 라이브러리 설치 또는 FFmpeg 작동 상태를 점검해 주세요.
    echo.
    pause
)
