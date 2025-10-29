#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
视频压缩工具
使用NVENC编码器压缩视频文件
支持Preset P7 + VBR HQ 17 + AQ(15) + Temporal AQ + Lookahead 32 + 2pass
"""

import os
import sys
import subprocess
import json
import time
from pathlib import Path
from typing import List, Dict, Optional
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
import argparse
import threading
import psutil
import signal
from progress_manager import ProgressManager

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/video_compression.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class VideoCompressor:
    """视频压缩器类"""
    
    def __init__(self, config_file: str = 'config/config.json'):
        """初始化压缩器"""
        self.config = self.load_config(config_file)
        self.supported_formats = {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v', '.3gp'}
        self.gpu_monitor_active = False
        self.current_processes = []
        self.gpu_usage_history = []
        self.progress_manager = ProgressManager()
        self.shutdown_requested = False
        
        # 设置信号处理器
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        # 获取FFmpeg工具路径
        self.ffmpeg_path = self._get_ffmpeg_path('ffmpeg')
        self.ffprobe_path = self._get_ffmpeg_path('ffprobe')
    
    def _get_ffmpeg_path(self, tool: str) -> str:
        """获取FFmpeg工具路径"""
        # 首先尝试bin目录下的本地版本
        local_path = os.path.join('bin', f'{tool}.exe')
        if os.path.exists(local_path):
            return local_path
        
        # 如果在bin目录找不到，尝试使用系统PATH中的版本
        return tool
        
    def load_config(self, config_file: str) -> Dict:
        """加载配置文件"""
        default_config = {
            "source_directory": "H:/2023/2023.08Done",
            "output_directory": "H:/2023/2023.08Done_compressed",
            "codec": "hevc_nvenc", # 编码器：h264_nvenc/hevc_nvenc
            "nvenc_preset": "p7",  # P7 preset
            "vbr_quality": 17,     # VBR HQ质量 (画质优先推荐17)
            "aq_strength": 12,     # AQ strength (HEVC推荐12)
            "lookahead": 32,       # Lookahead 32
            "multipass": True,     # NVENC多遍编码
            "temporal_aq": True,   # Temporal AQ
            "spatial_aq": True,    # Spatial AQ
            "gpu_id": 0,           # GPU ID
            "max_workers": 1,      # 并发处理数（降低以减少GPU负载）
            "overwrite": False,    # 是否覆盖已存在文件
            "keep_original": True, # 保留原文件
            "audio_codec": "copy", # 音频编码：copy/aac
            "subtitle_codec": "copy", # 字幕编码：copy/srt
            "gpu_usage_limit": 50, # GPU使用率限制 (%)
            "process_priority": "below_normal", # 进程优先级：low/below_normal/normal/above_normal/high
            "pause_between_files": 2.0, # 文件间暂停时间（秒）
            "enable_gpu_monitoring": True, # 启用GPU监控
            "adaptive_workers": True, # 自适应并发数
            "filename_filter": "", # 文件名过滤（空字符串表示不过滤）
            "filter_mode": "contains", # 过滤模式：contains/startswith/endswith/regex
            "enable_integrity_check": True, # 启用完整性检查
            "delete_source_after_verify": True, # 验证后删除源文件
            "backup_source_before_delete": True # 删除前备份源文件
        }
        
        # 尝试加载配置文件（支持新路径和旧路径）
        config_paths = [config_file]
        if config_file == 'config/config.json':
            config_paths.append('config.json')  # 向后兼容
        elif config_file == 'config.json':
            config_paths.append('config/config.json')  # 尝试新路径
        
        config_loaded = False
        for path in config_paths:
            if os.path.exists(path):
                try:
                    with open(path, 'r', encoding='utf-8') as f:
                        user_config = json.load(f)
                    default_config.update(user_config)
                    logger.info(f"已加载配置文件: {path}")
                    config_loaded = True
                    break
                except Exception as e:
                    logger.error(f"加载配置文件失败 {path}: {e}")
        
        if not config_loaded:
            # 创建默认配置文件到新位置
            config_dir = os.path.dirname(config_file)
            if config_dir:
                os.makedirs(config_dir, exist_ok=True)
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(default_config, f, indent=4, ensure_ascii=False)
            logger.info(f"已创建默认配置文件: {config_file}")
        
        return default_config
    
    def _signal_handler(self, signum, frame):
        """信号处理器，用于优雅退出"""
        logger.info(f"接收到信号 {signum}，准备优雅退出...")
        self.shutdown_requested = True
        self.progress_manager.pause()
        
        # 给用户选择的机会
        print("\n检测到中断信号！")
        print("选择操作:")
        print("1. 暂停并保存进度 (输入 'p' 或 'pause')")
        print("2. 立即退出 (输入 'q' 或 'quit')")
        print("3. 继续处理 (输入 'c' 或 'continue')")
        
        try:
            choice = input("请选择 (p/q/c): ").lower().strip()
            if choice in ['p', 'pause']:
                logger.info("用户选择暂停，进度已保存")
                self.progress_manager.save_progress()
                sys.exit(0)
            elif choice in ['q', 'quit']:
                logger.info("用户选择退出")
                sys.exit(0)
            elif choice in ['c', 'continue']:
                logger.info("用户选择继续")
                self.shutdown_requested = False
                self.progress_manager.resume()
            else:
                logger.info("无效选择，继续处理")
                self.shutdown_requested = False
                self.progress_manager.resume()
        except (EOFError, KeyboardInterrupt):
            logger.info("强制退出")
            sys.exit(0)
    
    def pause_compression(self):
        """暂停压缩"""
        self.progress_manager.pause()
        logger.info("压缩已暂停。输入 'resume' 继续或 'quit' 退出")
    
    def resume_compression(self):
        """恢复压缩"""
        self.progress_manager.resume()
        logger.info("压缩已恢复")
    
    def is_paused(self) -> bool:
        """检查是否暂停"""
        return self.progress_manager.is_paused()
    
    def check_ffmpeg(self) -> bool:
        """检查FFmpeg是否可用"""
        try:
            result = subprocess.run([self.ffmpeg_path, '-version'], 
                                  capture_output=True, text=True, timeout=10,
                                  encoding='utf-8', errors='ignore')
            if result.returncode == 0:
                logger.info(f"FFmpeg 检查通过: {self.ffmpeg_path}")
                return True
        except Exception as e:
            logger.error(f"FFmpeg 检查失败: {e}")
        return False
    
    def check_nvenc_support(self) -> bool:
        """检查NVENC支持"""
        try:
            result = subprocess.run([self.ffmpeg_path, '-hide_banner', '-encoders'], 
                                  capture_output=True, text=True, timeout=10,
                                  encoding='utf-8', errors='ignore')
            
            h264_support = 'h264_nvenc' in result.stdout
            hevc_support = 'hevc_nvenc' in result.stdout
            
            if h264_support and hevc_support:
                logger.info("NVENC H.264 和 HEVC 编码器都可用")
                return True
            elif h264_support:
                logger.info("NVENC H.264 编码器可用")
                if self.config.get('codec') == 'hevc_nvenc':
                    logger.warning("HEVC编码器不可用，将使用H.264")
                    self.config['codec'] = 'h264_nvenc'
                return True
            else:
                logger.error("NVENC 编码器不可用")
                return False
        except Exception as e:
            logger.error(f"检查NVENC支持失败: {e}")
            return False
    
    def get_gpu_usage(self) -> float:
        """获取GPU使用率（尝试多种方法）"""
        try:
            # 方法1: 使用nvidia-ml-py (如果安装了)
            try:
                import pynvml
                pynvml.nvmlInit()
                handle = pynvml.nvmlDeviceGetHandleByIndex(self.config['gpu_id'])
                util = pynvml.nvmlDeviceGetUtilizationRates(handle)
                return float(util.gpu)
            except ImportError:
                pass
            
            # 方法2: 使用nvidia-smi命令
            cmd = ['nvidia-smi', '--query-gpu=utilization.gpu', '--format=csv,noheader,nounits', f'--id={self.config["gpu_id"]}']
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5,
                                  encoding='utf-8', errors='ignore')
            if result.returncode == 0:
                return float(result.stdout.strip())
            
        except Exception as e:
            logger.debug(f"获取GPU使用率失败: {e}")
        
        return 0.0
    
    def set_process_priority(self, process):
        """设置进程优先级"""
        try:
            priority_map = {
                'low': psutil.IDLE_PRIORITY_CLASS,
                'below_normal': psutil.BELOW_NORMAL_PRIORITY_CLASS,
                'normal': psutil.NORMAL_PRIORITY_CLASS,
                'above_normal': psutil.ABOVE_NORMAL_PRIORITY_CLASS,
                'high': psutil.HIGH_PRIORITY_CLASS
            }
            
            priority = priority_map.get(self.config.get('process_priority', 'below_normal'), psutil.BELOW_NORMAL_PRIORITY_CLASS)
            
            if hasattr(process, 'pid'):
                p = psutil.Process(process.pid)
                p.nice(priority)
                logger.debug(f"设置进程优先级: {self.config.get('process_priority', 'below_normal')}")
        except Exception as e:
            logger.debug(f"设置进程优先级失败: {e}")
    
    def should_pause_for_gpu(self) -> bool:
        """检查是否需要暂停以控制GPU使用率"""
        if not self.config.get('enable_gpu_monitoring', True):
            return False
        
        gpu_usage = self.get_gpu_usage()
        gpu_limit = self.config.get('gpu_usage_limit', 50)
        
        self.gpu_usage_history.append(gpu_usage)
        # 保留最近10次的记录
        if len(self.gpu_usage_history) > 10:
            self.gpu_usage_history.pop(0)
        
        # 计算平均使用率
        avg_usage = sum(self.gpu_usage_history) / len(self.gpu_usage_history)
        
        if avg_usage > gpu_limit:
            logger.info(f"GPU使用率过高 ({avg_usage:.1f}% > {gpu_limit}%)，暂停处理...")
            return True
        
        return False
    
    def adaptive_sleep(self):
        """自适应睡眠控制"""
        if self.should_pause_for_gpu():
            # GPU使用率过高时，暂停更长时间
            time.sleep(5.0)
        else:
            # 正常情况下的短暂暂停
            pause_time = self.config.get('pause_between_files', 2.0)
            if pause_time > 0:
                time.sleep(pause_time)
    
    def get_video_info(self, video_path: str) -> Optional[Dict]:
        """获取视频信息"""
        try:
            cmd = [
                self.ffprobe_path, '-v', 'quiet', '-print_format', 'json',
                '-show_format', '-show_streams', video_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30,
                                  encoding='utf-8', errors='ignore')
            if result.returncode == 0:
                return json.loads(result.stdout)
        except Exception as e:
            logger.error(f"获取视频信息失败 {video_path}: {e}")
        return None
    
    def build_ffmpeg_command(self, input_path: str, output_path: str) -> List[str]:
        """构建FFmpeg命令 - 画质优先配置"""
        cmd = [self.ffmpeg_path, '-y', '-i', input_path]
        
        # GPU选择
        if self.config['gpu_id'] >= 0:
            cmd.extend(['-gpu', str(self.config['gpu_id'])])
        
        # 编码器选择
        codec = self.config.get('codec', 'hevc_nvenc')
        
        # 视频编码参数 - 画质优先配置
        video_params = [
            '-c:v', codec,
            '-preset', self.config['nvenc_preset'],  # P7 preset
            '-rc', 'vbr_hq',                        # VBR HQ mode (高质量VBR)
            '-cq', str(self.config['vbr_quality']), # VBR quality (16-17)
            '-maxrate', '35M',                      # 最大码率
            '-bufsize', '70M',                     # 缓冲区大小
            '-rc-lookahead', str(self.config['lookahead']),  # Lookahead 32
            '-aq-strength', str(self.config['aq_strength']), # AQ strength
            '-g', '240',                           # GOP大小
            '-bf', '4',                            # B帧数量
            '-b_ref_mode', 'middle',               # B帧参考模式
            '-refs', '4',                          # 参考帧数
        ]
        
        # 10bit编码（HEVC推荐）
        if codec == 'hevc_nvenc':
            video_params.extend([
                '-profile:v', 'main10',            # HEVC Main10 profile
                '-pix_fmt', 'p010le'               # 10bit像素格式
            ])
        
        # Spatial AQ (空间自适应量化)
        if self.config.get('spatial_aq', True):
            video_params.extend(['-spatial_aq', '1'])
        
        # Temporal AQ (时域自适应量化)
        if self.config.get('temporal_aq', True):
            video_params.extend(['-temporal_aq', '1'])
        
        # 多遍编码 (NVENC使用multipass而不是2pass)
        if self.config.get('multipass', True):
            video_params.extend(['-multipass', '2'])
        
        cmd.extend(video_params)
        
        # 音频编码
        if self.config['audio_codec'] == 'copy':
            cmd.extend(['-c:a', 'copy'])
        else:
            cmd.extend(['-c:a', 'aac', '-b:a', '128k'])
        
        # 字幕编码
        if self.config['subtitle_codec'] == 'copy':
            cmd.extend(['-c:s', 'copy'])
        
        # 其他参数
        cmd.extend(['-movflags', '+faststart'])  # 优化网络播放
        cmd.append(output_path)
        
        return cmd
    
    def verify_video_integrity(self, video_path: str) -> bool:
        """验证视频文件完整性"""
        try:
            logger.info(f"正在验证视频完整性: {video_path}")
            
            # 使用ffprobe检查视频信息
            cmd = [
                self.ffprobe_path, '-v', 'quiet', '-print_format', 'json',
                '-show_format', '-show_streams', video_path
            ]
            
            # 修复编码问题：使用utf-8并忽略错误
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60, 
                                  encoding='utf-8', errors='ignore')
            
            if result.returncode != 0:
                logger.warning(f"视频完整性检查失败: {video_path}")
                logger.warning(f"错误信息: {result.stderr}")
                return False
            
            # 检查是否有输出
            if not result.stdout:
                logger.warning(f"视频完整性检查无输出: {video_path}")
                return False
            
            # 解析视频信息
            video_info = json.loads(result.stdout)
            
            # 检查是否有视频流
            video_streams = [s for s in video_info.get('streams', []) if s.get('codec_type') == 'video']
            if not video_streams:
                logger.error(f"视频文件中没有视频流: {video_path}")
                return False
            
            # 检查视频流的基本信息
            video_stream = video_streams[0]
            duration = float(video_stream.get('duration', 0))
            width = int(video_stream.get('width', 0))
            height = int(video_stream.get('height', 0))
            
            if duration <= 0:
                logger.error(f"视频时长异常: {video_path}")
                return False
            
            if width <= 0 or height <= 0:
                logger.error(f"视频分辨率异常: {video_path}")
                return False
            
            logger.info(f"视频完整性验证通过: {video_path}")
            logger.info(f"  时长: {duration:.2f}秒, 分辨率: {width}x{height}")
            
            return True
            
        except Exception as e:
            logger.error(f"视频完整性检查过程出错 {video_path}: {e}")
            return False
    
    def compare_video_duration(self, original_path: str, compressed_path: str) -> bool:
        """比较原始视频和压缩视频的时长"""
        try:
            # 获取原始视频时长
            cmd1 = [self.ffprobe_path, '-v', 'quiet', '-show_entries', 'format=duration', 
                   '-of', 'csv=p=0', original_path]
            result1 = subprocess.run(cmd1, capture_output=True, text=True, timeout=30,
                                   encoding='utf-8', errors='ignore')
            
            # 获取压缩视频时长
            cmd2 = [self.ffprobe_path, '-v', 'quiet', '-show_entries', 'format=duration', 
                   '-of', 'csv=p=0', compressed_path]
            result2 = subprocess.run(cmd2, capture_output=True, text=True, timeout=30,
                                    encoding='utf-8', errors='ignore')
            
            if result1.returncode != 0 or result2.returncode != 0:
                logger.error(f"无法获取视频时长信息")
                return False
            
            original_duration = float(result1.stdout.strip())
            compressed_duration = float(result2.stdout.strip())
            
            # 允许1秒的误差
            duration_diff = abs(original_duration - compressed_duration)
            
            if duration_diff > 1.0:
                logger.error(f"视频时长差异过大: 原始{original_duration:.2f}秒, 压缩{compressed_duration:.2f}秒, 差异{duration_diff:.2f}秒")
                return False
            
            logger.info(f"视频时长验证通过: 原始{original_duration:.2f}秒, 压缩{compressed_duration:.2f}秒")
            return True
            
        except Exception as e:
            logger.error(f"视频时长比较失败: {e}")
            return False
    
    def backup_source_file(self, source_path: str) -> str:
        """备份源文件"""
        try:
            backup_dir = os.path.join(os.path.dirname(source_path), "backup")
            os.makedirs(backup_dir, exist_ok=True)
            
            filename = os.path.basename(source_path)
            backup_path = os.path.join(backup_dir, filename)
            
            # 如果备份文件已存在，添加时间戳
            if os.path.exists(backup_path):
                name, ext = os.path.splitext(filename)
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                backup_path = os.path.join(backup_dir, f"{name}_{timestamp}{ext}")
            
            import shutil
            shutil.copy2(source_path, backup_path)
            logger.info(f"源文件已备份到: {backup_path}")
            return backup_path
            
        except Exception as e:
            logger.error(f"备份源文件失败: {e}")
            return ""
    
    def compress_video(self, input_path: str, output_path: str) -> bool:
        """压缩单个视频文件"""
        try:
            # 检查是否需要退出
            if self.shutdown_requested:
                return False
            
            # 等待如果暂停
            self.progress_manager.wait_if_paused()
            
            # 标记文件开始处理
            self.progress_manager.mark_file_start(input_path)
            
            logger.info(f"开始压缩: {input_path}")
            
            # GPU使用率检查和自适应暂停
            if self.config.get('enable_gpu_monitoring', True):
                while self.should_pause_for_gpu():
                    logger.info("等待GPU使用率降低...")
                    time.sleep(3.0)
                    # 再次检查暂停状态
                    self.progress_manager.wait_if_paused()
            
            # 检查输出文件是否已存在
            if os.path.exists(output_path) and not self.config['overwrite']:
                logger.info(f"文件已存在，跳过: {output_path}")
                self.progress_manager.mark_file_skipped(input_path, "文件已存在")
                return True
            
            # 确保输出目录存在
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # 构建FFmpeg命令
            cmd = self.build_ffmpeg_command(input_path, output_path)
            
            logger.info(f"执行命令: {' '.join(cmd)}")
            
            # 执行压缩
            start_time = time.time()
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, 
                                     text=True, encoding='utf-8', errors='ignore')
            
            # 设置进程优先级
            self.set_process_priority(process)
            
            # 等待进程完成
            stdout, stderr = process.communicate()
            
            if process.returncode == 0:
                end_time = time.time()
                duration = end_time - start_time
                
                # 获取文件大小信息
                original_size = os.path.getsize(input_path)
                compressed_size = os.path.getsize(output_path)
                compression_ratio = (1 - compressed_size / original_size) * 100
                
                logger.info(f"压缩完成: {input_path}")
                logger.info(f"耗时: {duration:.2f}秒")
                logger.info(f"原始大小: {original_size / (1024*1024):.2f}MB")
                logger.info(f"压缩后大小: {compressed_size / (1024*1024):.2f}MB")
                logger.info(f"压缩率: {compression_ratio:.2f}%")
                
                # 完整性检查和验证（仅提示，不删除文件）
                if self.config.get('enable_integrity_check', True):
                    logger.info("开始视频完整性检查...")
                    
                    # 验证压缩视频的完整性
                    integrity_ok = self.verify_video_integrity(output_path)
                    duration_ok = self.compare_video_duration(input_path, output_path)
                    
                    if integrity_ok and duration_ok:
                        logger.info("✅ 视频完整性验证通过")
                    else:
                        logger.warning("⚠️ 视频完整性检查有警告，但文件已保留")
                        if not integrity_ok:
                            logger.warning("  - 完整性检查失败")
                        if not duration_ok:
                            logger.warning("  - 时长验证失败")
                        # 不删除文件，继续标记为成功
                
                # 标记文件完成
                self.progress_manager.mark_file_completed(
                    input_path, original_size, compressed_size, duration
                )
                
                # 删除源文件（如果启用）
                if self.config.get('delete_source_after_verify', False):
                    try:
                        # 备份源文件（如果启用）
                        if self.config.get('backup_source_before_delete', True):
                            backup_path = self.backup_source_file(input_path)
                            if backup_path:
                                logger.info(f"源文件已备份到: {backup_path}")
                        
                        # 删除源文件
                        os.remove(input_path)
                        logger.info(f"✅ 源文件已删除: {input_path}")
                        
                    except Exception as e:
                        logger.error(f"删除源文件失败: {e}")
                        # 即使删除失败，压缩仍然算成功
                
                # 压缩完成后自适应暂停
                self.adaptive_sleep()
                
                return True
            else:
                logger.error(f"压缩失败: {input_path}")
                logger.error(f"错误信息: {stderr}")
                self.progress_manager.mark_file_failed(input_path, stderr[:500])  # 限制错误信息长度
                return False
                
        except Exception as e:
            logger.error(f"压缩过程出错 {input_path}: {e}")
            self.progress_manager.mark_file_failed(input_path, str(e))
            return False
    
    def find_video_files(self, directory: str) -> List[str]:
        """查找目录中的视频文件"""
        video_files = []
        filename_filter = self.config.get('filename_filter', '')
        filter_mode = self.config.get('filter_mode', 'contains')
        
        try:
            for root, dirs, files in os.walk(directory):
                for file in files:
                    if Path(file).suffix.lower() in self.supported_formats:
                        # 应用文件名过滤
                        if filename_filter:
                            if self._matches_filter(file, filename_filter, filter_mode):
                                video_files.append(os.path.join(root, file))
                        else:
                            video_files.append(os.path.join(root, file))
            
            if filename_filter:
                logger.info(f"找到 {len(video_files)} 个包含 '{filename_filter}' 的视频文件")
            else:
                logger.info(f"找到 {len(video_files)} 个视频文件")
            return video_files
            
        except Exception as e:
            logger.error(f"搜索视频文件失败: {e}")
            return []
    
    def _matches_filter(self, filename: str, filter_text: str, filter_mode: str) -> bool:
        """检查文件名是否匹配过滤条件"""
        filename_lower = filename.lower()
        filter_lower = filter_text.lower()
        
        if filter_mode == "contains":
            return filter_lower in filename_lower
        elif filter_mode == "startswith":
            return filename_lower.startswith(filter_lower)
        elif filter_mode == "endswith":
            return filename_lower.endswith(filter_lower)
        elif filter_mode == "regex":
            import re
            try:
                return bool(re.search(filter_text, filename, re.IGNORECASE))
            except re.error:
                logger.warning(f"无效的正则表达式: {filter_text}")
                return False
        else:
            logger.warning(f"未知的过滤模式: {filter_mode}，使用默认的 contains 模式")
            return filter_lower in filename_lower
    
    def get_output_path(self, input_path: str) -> str:
        """生成输出文件路径"""
        input_path_obj = Path(input_path)
        source_dir = Path(self.config['source_directory'])
        output_dir = Path(self.config['output_directory'])
        
        # 保持相对路径结构
        relative_path = input_path_obj.relative_to(source_dir)
        output_path = output_dir / relative_path
        
        # 修改文件名添加压缩标识
        stem = output_path.stem
        suffix = output_path.suffix
        output_path = output_path.with_name(f"{stem}_compressed{suffix}")
        
        return str(output_path)
    
    def compress_directory(self, resume_mode: bool = False) -> None:
        """压缩目录中的所有视频文件"""
        source_dir = self.config['source_directory']
        output_dir = self.config['output_directory']
        
        if not os.path.exists(source_dir):
            logger.error(f"源目录不存在: {source_dir}")
            return
        
        # 检查系统环境
        if not self.check_ffmpeg():
            logger.error("FFmpeg 不可用，请确保已正确安装FFmpeg")
            return
        
        if not self.check_nvenc_support():
            logger.error("NVENC 不可用，请确保有NVIDIA显卡并安装最新驱动")
            return
        
        # 查找视频文件
        all_video_files = self.find_video_files(source_dir)
        if not all_video_files:
            logger.info("未找到视频文件")
            return
        
        # 检查是否可以恢复会话
        can_resume = False
        if resume_mode:
            self.progress_manager.load_progress()
            can_resume = self.progress_manager.can_resume(source_dir, output_dir)
        
        if can_resume:
            logger.info("检测到之前的会话，恢复处理...")
            video_files = self.progress_manager.get_remaining_files(all_video_files)
            self.progress_manager.print_progress_summary()
            
            if not video_files:
                logger.info("所有文件已处理完成！")
                return
            
            logger.info(f"剩余 {len(video_files)} 个文件待处理")
        else:
            logger.info("开始新的压缩会话...")
            video_files = all_video_files
            self.progress_manager.start_new_session(source_dir, output_dir, len(video_files))
        
        # 开始批量压缩
        logger.info(f"开始批量压缩，共 {len(video_files)} 个文件")
        logger.info(f"GPU使用率限制: {self.config.get('gpu_usage_limit', 50)}%")
        logger.info(f"进程优先级: {self.config.get('process_priority', 'below_normal')}")
        
        successful = 0
        failed = 0
        
        # 自适应并发数
        max_workers = self.config['max_workers']
        if self.config.get('adaptive_workers', True):
            # 根据GPU使用率限制自动调整并发数
            gpu_limit = self.config.get('gpu_usage_limit', 50)
            if gpu_limit <= 30:
                max_workers = min(max_workers, 1)
            elif gpu_limit <= 60:
                max_workers = min(max_workers, 2)
        
        logger.info(f"使用并发数: {max_workers}")
        
        try:
            # 使用线程池并发处理
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                # 提交任务
                future_to_file = {}
                for input_path in video_files:
                    if self.shutdown_requested:
                        break
                    
                    output_path = self.get_output_path(input_path)
                    future = executor.submit(self.compress_video, input_path, output_path)
                    future_to_file[future] = input_path
                
                # 处理结果
                for future in as_completed(future_to_file):
                    if self.shutdown_requested:
                        break
                    
                    input_path = future_to_file[future]
                    try:
                        if future.result():
                            successful += 1
                        else:
                            failed += 1
                    except Exception as e:
                        logger.error(f"处理文件时出错 {input_path}: {e}")
                        self.progress_manager.mark_file_failed(input_path, str(e))
                        failed += 1
                    
                    # 定期显示进度
                    progress_info = self.progress_manager.get_progress_info()
                    if (successful + failed) % 5 == 0:  # 每5个文件显示一次进度
                        logger.info(f"进度: {progress_info['progress_percent']:.1f}% "
                                  f"({progress_info['completed_files']}/{progress_info['total_files']})")
            
        except KeyboardInterrupt:
            logger.info("用户中断，保存进度...")
            self.progress_manager.save_progress()
            return
        
        # 显示最终统计
        self.progress_manager.print_progress_summary()
        logger.info(f"批量压缩完成！成功: {successful}, 失败: {failed}")
        
        # 导出失败文件列表
        if failed > 0:
            self.progress_manager.export_failed_list()
        
        # 询问是否清理进度文件
        if not self.shutdown_requested and successful > 0:
            try:
                clean_progress = input("\n是否清理进度文件？(y/N): ").lower().strip()
                if clean_progress in ['y', 'yes']:
                    self.progress_manager.cleanup_progress()
            except (EOFError, KeyboardInterrupt):
                pass

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='视频压缩工具')
    parser.add_argument('-c', '--config', default='config/config.json', help='配置文件路径')
    parser.add_argument('-s', '--source', help='源目录路径')
    parser.add_argument('-o', '--output', help='输出目录路径')
    parser.add_argument('--preset', choices=['p1', 'p2', 'p3', 'p4', 'p5', 'p6', 'p7'], help='NVENC预设')
    parser.add_argument('--quality', type=int, help='VBR质量 (0-51)')
    parser.add_argument('--gpu-limit', type=int, help='GPU使用率限制 (1-100)')
    parser.add_argument('--priority', choices=['low', 'below_normal', 'normal', 'above_normal', 'high'], help='进程优先级')
    parser.add_argument('--workers', type=int, help='并发处理数')
    parser.add_argument('--no-gpu-monitor', action='store_true', help='禁用GPU监控')
    parser.add_argument('--resume', action='store_true', help='恢复上次的压缩会话')
    parser.add_argument('--progress', action='store_true', help='显示当前进度信息')
    parser.add_argument('--clean-progress', action='store_true', help='清理进度文件')
    parser.add_argument('--export-failed', help='导出失败文件列表到指定文件')
    parser.add_argument('--codec', choices=['h264_nvenc', 'hevc_nvenc'], help='视频编码器选择')
    parser.add_argument('--filter', help='文件名过滤（例如：DJI）')
    parser.add_argument('--filter-mode', choices=['contains', 'startswith', 'endswith', 'regex'], 
                       default='contains', help='过滤模式')
    parser.add_argument('--no-integrity-check', action='store_true', help='禁用完整性检查')
    parser.add_argument('--delete-source', action='store_true', help='验证后删除源文件')
    parser.add_argument('--no-backup', action='store_true', help='删除源文件前不备份')
    
    args = parser.parse_args()
    
    # 创建压缩器
    compressor = VideoCompressor(args.config)
    
    # 命令行参数覆盖配置
    if args.source:
        compressor.config['source_directory'] = args.source
    if args.output:
        compressor.config['output_directory'] = args.output
    if args.preset:
        compressor.config['nvenc_preset'] = args.preset
    if args.quality:
        compressor.config['vbr_quality'] = args.quality
    if args.gpu_limit:
        compressor.config['gpu_usage_limit'] = args.gpu_limit
    if args.priority:
        compressor.config['process_priority'] = args.priority
    if args.workers:
        compressor.config['max_workers'] = args.workers
    if args.no_gpu_monitor:
        compressor.config['enable_gpu_monitoring'] = False
    if args.codec:
        compressor.config['codec'] = args.codec
    if args.filter:
        compressor.config['filename_filter'] = args.filter
    if args.filter_mode:
        compressor.config['filter_mode'] = args.filter_mode
    if args.no_integrity_check:
        compressor.config['enable_integrity_check'] = False
    if args.delete_source:
        compressor.config['delete_source_after_verify'] = True
    if args.no_backup:
        compressor.config['backup_source_before_delete'] = False
    
    # 处理特殊命令
    if args.progress:
        # 显示进度信息
        compressor.progress_manager.load_progress()
        compressor.progress_manager.print_progress_summary()
        return
    
    if args.clean_progress:
        # 清理进度文件
        compressor.progress_manager.cleanup_progress()
        logger.info("进度文件已清理")
        return
    
    if args.export_failed:
        # 导出失败文件列表
        compressor.progress_manager.load_progress()
        if compressor.progress_manager.export_failed_list(args.export_failed):
            logger.info(f"失败文件列表已导出到: {args.export_failed}")
        else:
            logger.info("没有失败的文件或导出失败")
        return
    
    # 开始压缩
    try:
        compressor.compress_directory(resume_mode=args.resume)
    except KeyboardInterrupt:
        logger.info("用户中断操作")
        compressor.progress_manager.save_progress()
    except Exception as e:
        logger.error(f"程序执行出错: {e}")
        compressor.progress_manager.save_progress()

if __name__ == '__main__':
    main()
