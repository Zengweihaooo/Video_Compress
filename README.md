# 视频压缩工具

一个基于FFmpeg和NVENC的高效视频压缩工具，专为批量处理视频文件而设计。

## 功能特点

- 🚀 使用NVIDIA NVENC硬件加速编码
- 🎯 支持高质量压缩参数：
  - **HEVC/H.265编码** - 体积比H.264小60-70%
  - Preset P7 (最高质量)
  - VBR CQ 18 (HEVC优化质量)
  - AQ Strength 12 (HEVC推荐)
  - Spatial & Temporal AQ (空间和时域自适应量化)
  - Lookahead 32 (前瞻分析)
  - Multipass encoding (多遍编码)
- 📁 批量处理整个目录
- 🔄 智能并发处理，防止系统卡顿
- 🎛️ **GPU使用率限制** - 可设置50%等限制防止系统卡顿
- ⚡ **进程优先级控制** - 降低对系统性能的影响
- 📊 详细的压缩统计信息
- 📝 完整的日志记录
- 🔍 GPU监控工具
- 💾 **断点续传** - 支持暂停和恢复压缩任务
- 🎮 **交互式控制** - 提供友好的控制界面

## 系统要求

### 必需组件

1. **Python 3.7+**
2. **FFmpeg** - 视频处理核心
   - Windows: 从 [FFmpeg官网](https://ffmpeg.org/download.html) 下载
   - 或使用包管理器：
     ```bash
     # Chocolatey
     choco install ffmpeg
     
     # Scoop
     scoop install ffmpeg
     ```
3. **NVIDIA GPU** - 支持NVENC编码器
   - 安装最新的NVIDIA驱动程序
   - 支持的GPU：GTX 600系列及以上

### Python依赖

```bash
pip install -r requirements.txt
```

**必需依赖:**
- `psutil` - 系统监控和进程控制

**推荐安装:**
- `pynvml` - 更精确的GPU监控

## 快速开始

### 方式一：使用图形界面（推荐）

双击运行 `start_gui.bat` 或在命令行执行：

```bash
python src/video_compressor_gui.py
```

图形界面提供：
- 📁 直观的文件夹选择
- ⚙️ 完整的参数调节界面
- 📊 实时压缩日志显示
- 💾 配置保存和加载
- 📈 进度跟踪

### 方式二：使用命令行

#### 1. 配置设置

编辑 `config/config.json` 文件：

```json
{
    "source_directory": "H:/2023/2023.08Done",
    "output_directory": "H:/2023/2023.08Done_compressed",
    "codec": "hevc_nvenc",
    "nvenc_preset": "p7",
    "vbr_quality": 18,
    "aq_strength": 12,
    "lookahead": 32,
    "multipass": true,
    "temporal_aq": true,
    "spatial_aq": true,
    "gpu_usage_limit": 50,
    "process_priority": "below_normal",
    "max_workers": 1
}
```

### 2. 运行压缩

```bash
# 使用默认配置
python src/video_compressor.py

# 指定配置文件
python src/video_compressor.py -c config/my_config.json

# 命令行覆盖参数
python src/video_compressor.py -s "H:/videos" -o "H:/compressed" --preset p7 --quality 17

# 设置GPU使用率限制为50%
python src/video_compressor.py --gpu-limit 50

# 监控GPU使用情况
python src/gpu_monitor.py monitor

# 恢复上次中断的压缩任务
python src/video_compressor.py --resume

# 使用交互式控制器
python src/compression_controller.py

# 选择编码器
python src/video_compressor.py --codec hevc_nvenc  # 推荐：体积更小
python src/video_compressor.py --codec h264_nvenc  # 兼容性更好
```

### 3. 查看结果

- 压缩后的文件保存在指定的输出目录
- 详细日志保存在 `logs/video_compression.log`
- 原文件默认保留不变

## 配置说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `source_directory` | 源视频目录 | `H:/2023/2023.08Done` |
| `output_directory` | 输出目录 | `H:/2023/2023.08Done_compressed` |
| `nvenc_preset` | NVENC预设 (p1-p7) | `p7` |
| `vbr_quality` | VBR质量 (0-51) | `17` |
| `aq_strength` | AQ强度 (1-15) | `15` |
| `lookahead` | 前瞻帧数 | `32` |
| `two_pass` | 双通道编码 | `true` |
| `codec` | 视频编码器 | `hevc_nvenc` |
| `temporal_aq` | 时域AQ | `true` |
| `spatial_aq` | 空间AQ | `true` |
| `multipass` | 多遍编码 | `true` |
| `gpu_usage_limit` | GPU使用率限制 (%) | `50` |
| `process_priority` | 进程优先级 | `below_normal` |
| `max_workers` | 并发处理数 | `1` |
| `adaptive_workers` | 自适应并发数 | `true` |
| `enable_gpu_monitoring` | 启用GPU监控 | `true` |
| `pause_between_files` | 文件间暂停(秒) | `2.0` |
| `overwrite` | 覆盖已存在文件 | `false` |

## 支持的视频格式

- MP4 (.mp4)
- AVI (.avi)
- MKV (.mkv)
- MOV (.mov)
- WMV (.wmv)
- FLV (.flv)
- WebM (.webm)
- M4V (.m4v)
- 3GP (.3gp)

## 使用示例

### 基本用法

```bash
# 压缩指定目录的所有视频
python src/video_compressor.py
```

### 高级用法

```bash
# 自定义源目录和输出目录
python src/video_compressor.py -s "D:/MyVideos" -o "D:/Compressed"

# 使用不同的质量设置
python src/video_compressor.py --quality 20

# 使用不同的预设
python src/video_compressor.py --preset p5

# 限制GPU使用率防止卡顿
python src/video_compressor.py --gpu-limit 30 --priority low

# 禁用GPU监控（不推荐）
python src/video_compressor.py --no-gpu-monitor

# 断点续传相关命令
python src/video_compressor.py --resume           # 恢复上次任务
python src/video_compressor.py --progress         # 查看进度
python src/video_compressor.py --clean-progress   # 清理进度文件
python src/video_compressor.py --export-failed failed.txt  # 导出失败列表
```

## 编码器选择指南

### HEVC vs H.264 对比

| 特性 | HEVC (H.265) | H.264 |
|------|--------------|-------|
| **压缩效率** | 🏆 高60-70% | 标准 |
| **文件大小** | 🏆 显著更小 | 较大 |
| **质量** | 🏆 相同质量下更小 | 良好 |
| **编码速度** | 稍慢 | 🏆 更快 |
| **兼容性** | 较新设备 | 🏆 广泛支持 |
| **推荐场景** | 🏆 存储优先 | 兼容性优先 |

### 参数推荐

**HEVC (推荐):**
- CQ值: 17-19 (18为最佳平衡点)
- AQ强度: 12
- 预期压缩: 原文件的30-40%

**H.264 (兼容性):**
- CQ值: 16-18 (17为最佳平衡点)  
- AQ强度: 15
- 预期压缩: 原文件的50-60%

### 使用建议

✅ **选择HEVC如果:**
- 主要用于存储和归档
- 设备支持HEVC播放
- 希望最小的文件体积

✅ **选择H.264如果:**
- 需要在老设备上播放
- 对兼容性要求很高
- 编码速度优先于文件大小
```

## 断点续传功能

### 基本使用

压缩过程中按 `Ctrl+C` 可以优雅中断并保存进度：

```bash
# 开始压缩
python src/video_compressor.py

# 按 Ctrl+C 中断后，选择：
# p - 暂停并保存进度
# q - 立即退出  
# c - 继续处理

# 恢复上次的任务
python src/video_compressor.py --resume
```

### 交互式控制器

使用友好的图形界面控制压缩过程：

```bash
python src/compression_controller.py
```

功能包括：
- 🚀 开始新任务
- ▶️ 恢复任务
- ⏸️ 暂停/恢复
- 📊 查看进度
- 🔧 修改配置
- 📋 导出失败列表

### 进度管理

```bash
# 查看当前进度
python src/video_compressor.py --progress

# 清理进度文件（完成后）
python src/video_compressor.py --clean-progress

# 导出失败文件列表
python src/video_compressor.py --export-failed failed_files.txt
```

## GPU监控工具

为了帮助你找到最佳的GPU使用率设置，工具包含了一个GPU监控脚本：

```bash
# 查看当前GPU状态
python src/gpu_monitor.py

# 持续监控GPU使用率
python src/gpu_monitor.py monitor

# 监控30秒并获取建议配置
python src/gpu_monitor.py monitor 30

# 获取配置建议
python src/gpu_monitor.py suggest
```

## 性能优化建议

### 防止系统卡顿的设置

1. **GPU使用率限制**: 设置为30-50%可有效防止系统卡顿
2. **进程优先级**: 使用 `low` 或 `below_normal` 优先级
3. **并发数**: 建议设为1，避免GPU过载
4. **文件间暂停**: 设置2-3秒的暂停时间

### 性能调优

1. **GPU选择**: 如有多个GPU，在配置中指定 `gpu_id`
2. **预设选择**: P7提供最高质量，P5-P6平衡质量和速度
3. **质量设置**: 17-23为推荐范围，数值越低质量越高
4. **自适应模式**: 启用 `adaptive_workers` 自动调整并发数

## 故障排除

### FFmpeg未找到
```
错误: FFmpeg 不可用
解决: 确保FFmpeg已安装并添加到系统PATH
```

### NVENC不可用
```
错误: NVENC 不可用
解决: 
1. 确保使用NVIDIA GPU
2. 更新显卡驱动
3. 检查GPU是否支持NVENC
```

### 系统卡顿
```
解决: 
1. 降低GPU使用率限制到30%
2. 设置进程优先级为 low
3. 减少并发数到1
4. 增加文件间暂停时间
```

### GPU使用率过高
```
解决: 
1. 使用GPU监控工具查看使用情况
2. 调整gpu_usage_limit参数
3. 启用adaptive_workers自动调节
```

### 内存不足
```
解决: 降低 max_workers 数量或使用更低的预设
```

## 日志文件

所有操作都会记录在 `logs/video_compression.log` 文件中，包括：
- 处理进度
- 压缩统计
- 错误信息
- 性能数据

## 项目结构

```
Video_Compress/
├── src/                          # 源代码目录
│   ├── video_compressor.py       # 主压缩脚本
│   ├── video_fixer.py            # 视频修复工具
│   ├── progress_manager.py       # 进度管理器
│   ├── compression_controller.py # 交互式控制器
│   ├── gpu_monitor.py            # GPU监控工具
│   └── ...                       # 其他工具脚本
├── bin/                          # 二进制文件目录
│   ├── ffmpeg.exe                # FFmpeg主程序
│   ├── ffprobe.exe               # FFprobe工具
│   └── *.dll                     # FFmpeg依赖库
├── config/                       # 配置文件目录
│   └── config.json               # 主配置文件
├── logs/                         # 日志文件目录
│   ├── video_compression.log     # 压缩日志
│   └── video_fixer.log           # 修复日志
├── scripts/                      # 脚本目录
│   ├── run_compression.bat       # 压缩批处理脚本
│   └── run_video_fixer.bat       # 修复批处理脚本
├── tests/                        # 测试文件目录
├── README.md                     # 项目说明文档
└── requirements.txt              # Python依赖
```

## 注意事项

1. 首次运行会自动创建配置文件
2. **支持安全中断** - 可以随时按Ctrl+C暂停，进度会自动保存
3. 确保输出目录有足够的存储空间
4. 建议在压缩前备份重要文件
5. 进度文件会自动保存，意外断电也能恢复

## 许可证

MIT License - 可自由使用和修改
