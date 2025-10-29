@echo off
chcp 65001 >nul
echo =====================================
echo   视频压缩工具 - 图形界面启动器
echo =====================================
echo.

REM 切换到项目根目录
cd /d "%~dp0\.."

REM 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到Python，请先安装Python 3.7+
    pause
    exit /b 1
)

echo 正在启动图形界面...
echo.

REM 启动GUI应用
python src/video_compressor_gui.py

if errorlevel 1 (
    echo.
    echo 启动失败，请检查错误信息
    pause
)

