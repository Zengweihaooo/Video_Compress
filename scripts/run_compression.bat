@echo off
chcp 65001 >nul
echo =====================================
echo     视频压缩工具 - 批处理启动器
echo =====================================
echo.

REM 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到Python，请先安装Python 3.7+
    pause
    exit /b 1
)

REM 检查FFmpeg是否安装
ffmpeg -version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到FFmpeg，请先安装FFmpeg
    echo 下载地址: https://ffmpeg.org/download.html
    pause
    exit /b 1
)

echo 系统检查通过...
echo.
echo 开始视频压缩...
echo 源目录: H:\2023\2023.08Done
echo 输出目录: H:\2023\2023.08Done_compressed
echo.
echo 压缩参数:
echo - 编码器: HEVC (H.265) - 体积显著减小
echo - Preset: P7 (最高质量)
echo - VBR Quality: 18 (HEVC优化)
echo - AQ Strength: 12 (HEVC推荐)
echo - Lookahead: 32
echo - Multipass: 启用 (双遍编码)
echo - Spatial/Temporal AQ: 启用
echo - GPU使用率限制: 50%%
echo - 进程优先级: 低于正常
echo - 预期压缩率: 60-70%% (相比原文件)
echo.

echo 选择运行模式:
echo 1. 开始新的压缩任务
echo 2. 恢复上次的压缩任务  
echo 3. 使用交互式控制器
echo 4. 查看当前进度
echo.

set /p mode="请选择模式 (1-4): "

if "%mode%"=="1" (
    echo 开始新的压缩任务...
    python src/video_compressor.py
) else if "%mode%"=="2" (
    echo 恢复上次的压缩任务...
    python src/video_compressor.py --resume
) else if "%mode%"=="3" (
    echo 启动交互式控制器...
    python src/compression_controller.py
) else if "%mode%"=="4" (
    echo 显示当前进度...
    python src/video_compressor.py --progress
    goto end
) else (
    echo 无效的选择，使用默认模式...
    python src/video_compressor.py
)

if errorlevel 1 (
    echo.
    echo 压缩过程中出现错误，请检查日志文件: logs/video_compression.log
    echo 进度已自动保存，可以使用 --resume 参数恢复
) else (
    echo.
    echo 压缩完成！
)

:end
echo.
pause
