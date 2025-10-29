@echo off
chcp 65001 >nul
echo ========================================
echo 视频修复工具
echo ========================================
echo.

if "%1"=="" (
    echo 用法:
    echo   run_video_fixer.bat "视频文件路径"
    echo   run_video_fixer.bat "目录路径" [-o 输出目录]
    echo.
    echo 示例:
    echo   run_video_fixer.bat "E:\2024\2024.09Done\9.17\2024-09-17_00-37-35.mp4"
    echo   run_video_fixer.bat "E:\2024\2024.09Done\9.17" -o "E:\fixed"
    echo.
    pause
    exit /b
)

python src/video_fixer.py %*

pause

