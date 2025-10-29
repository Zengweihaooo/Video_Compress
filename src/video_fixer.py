#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
视频修复工具
用于修复无法播放但包含内容的MP4文件
支持多种修复策略：快速修复、重新编码、尝试修复索引等
"""

import os
import sys
import subprocess
import json
import time
from pathlib import Path
from typing import List, Dict, Optional
import logging
import argparse
import threading
import psutil
import signal
from datetime import datetime

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/video_fixer.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class VideoFixer:
    """视频修复器类"""
    
    def __init__(self):
        """初始化修复器"""
        self.supported_formats = {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v', '.3gp'}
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
    
    def _signal_handler(self, signum, frame):
        """信号处理器，用于优雅退出"""
        logger.info(f"接收到信号 {signum}，准备退出...")
        self.shutdown_requested = True
    
    def check_ffmpeg(self) -> bool:
        """检查FFmpeg是否可用"""
        try:
            result = subprocess.run([self.ffmpeg_path, '-version'], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                logger.info(f"FFmpeg 检查通过: {self.ffmpeg_path}")
                return True
        except Exception as e:
            logger.error(f"FFmpeg 检查失败: {e}")
        return False
    
    def get_video_info(self, video_path: str) -> Optional[Dict]:
        """获取视频信息"""
        try:
            cmd = [
                self.ffprobe_path, '-v', 'quiet', '-print_format', 'json',
                '-show_format', '-show_streams', video_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if result.returncode == 0:
                return json.loads(result.stdout)
        except Exception as e:
            logger.debug(f"获取视频信息失败 {video_path}: {e}")
        return None
    
    def is_video_playable(self, video_path: str) -> bool:
        """检查视频是否可以播放"""
        try:
            cmd = [
                self.ffprobe_path, '-v', 'error', '-select_streams', 'v:0',
                '-show_entries', 'stream=codec_name,width,height,duration',
                '-of', 'json', video_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            return result.returncode == 0
        except Exception as e:
            logger.debug(f"检查视频可播放性失败: {e}")
            return False
    
    def fix_method_1_copy_streams(self, input_path: str, output_path: str) -> bool:
        """
        修复方法1：直接复制流（最快，保持原始质量）
        用于修复容器损坏但内容完整的情况
        """
        try:
            logger.info("尝试方法1：复制流修复...")
            cmd = [
                self.ffmpeg_path, '-y',
                '-i', input_path,
                '-c', 'copy',  # 复制所有流，不重新编码
                '-movflags', '+faststart',  # 优化播放
                output_path
            ]
            
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            stdout, stderr = process.communicate()
            
            if process.returncode == 0:
                logger.info("方法1成功：流复制修复完成")
                return True
            else:
                logger.warning(f"方法1失败")
                # 显示更多错误信息
                if stderr:
                    error_lines = stderr.split('\n')
                    # 提取关键错误信息
                    for line in error_lines:
                        if 'error' in line.lower() or 'unable' in line.lower() or 'invalid' in line.lower():
                            logger.warning(f"  {line}")
                return False
                
        except Exception as e:
            logger.error(f"方法1执行失败: {e}")
            return False
    
    def fix_method_2_error_resilient(self, input_path: str, output_path: str) -> bool:
        """
        修复方法2：错误容错模式重新封装 + 深度扫描
        跳过损坏的帧，保持可解码的帧
        """
        try:
            logger.info("尝试方法2：错误容错模式+深度扫描修复...")
            cmd = [
                self.ffmpeg_path, '-y',
                '-err_detect', 'ignore_err',  # 忽略错误
                '-analyzeduration', '2147483647',  # 最大分析时长
                '-probesize', '2147483647',  # 最大探测大小
                '-i', input_path,
                '-c', 'copy',  # 仍然尝试复制流
                '-avoid_negative_ts', 'make_zero',  # 修复时间戳
                '-fflags', '+genpts',  # 生成时间戳
                '-movflags', '+faststart',
                output_path
            ]
            
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            stdout, stderr = process.communicate()
            
            if process.returncode == 0:
                logger.info("方法2成功：错误容错修复完成")
                return True
            else:
                logger.warning(f"方法2失败")
                # 显示更多错误信息
                if stderr:
                    error_lines = stderr.split('\n')
                    # 提取关键错误信息
                    for line in error_lines:
                        if 'error' in line.lower() or 'unable' in line.lower() or 'invalid' in line.lower():
                            logger.warning(f"  {line}")
                return False
                
        except Exception as e:
            logger.error(f"方法2执行失败: {e}")
            return False
    
    def fix_method_3_reencode_video(self, input_path: str, output_path: str) -> bool:
        """
        修复方法3：重新编码视频流（最慢但最可靠）
        用于严重损坏的情况，会重新编码视频
        """
        try:
            logger.info("尝试方法3：重新编码视频流修复（深度扫描）...")
            
            # 获取视频信息（使用深度扫描）
            try:
                cmd_probe = [
                    self.ffprobe_path, '-v', 'quiet', '-print_format', 'json',
                    '-show_format', '-show_streams',
                    '-analyzeduration', '2147483647',
                    '-probesize', '2147483647',
                    input_path
                ]
                result = subprocess.run(cmd_probe, capture_output=True, text=True, timeout=30)
                if result.returncode == 0:
                    video_info = json.loads(result.stdout)
                else:
                    video_info = None
            except:
                video_info = None
            
            if not video_info:
                logger.warning("无法获取视频信息，尝试强制模式...")
                video_streams = []
            else:
                # 检查是否有视频流
                video_streams = [s for s in video_info.get('streams', []) if s.get('codec_type') == 'video']
            
            # 检查NVENC是否可用
            encoders_result = subprocess.run([self.ffmpeg_path, '-hide_banner', '-encoders'], 
                                           capture_output=True, text=True, timeout=10)
            has_nvenc = 'h264_nvenc' in encoders_result.stdout
            
            cmd = [
                self.ffmpeg_path, '-y',
                '-err_detect', 'ignore_err',
                '-analyzeduration', '2147483647',
                '-probesize', '2147483647',
                '-i', input_path,
            ]
            
            # 视频编码选择
            if has_nvenc:
                cmd.extend([
                    '-c:v', 'h264_nvenc',
                    '-preset', 'p7',
                    '-rc', 'vbr',
                    '-cq', '23',  # 高质量
                    '-b:v', '0',
                    '-maxrate', '0',
                    '-bufsize', '0',
                ])
            else:
                # 使用CPU编码
                cmd.extend([
                    '-c:v', 'libx264',
                    '-preset', 'medium',
                    '-crf', '23',  # 高质量
                ])
            
            # 音频处理
            cmd.extend([
                '-c:a', 'copy',  # 音频直接复制
                '-movflags', '+faststart',
                output_path
            ])
            
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            stdout, stderr = process.communicate()
            
            if process.returncode == 0:
                logger.info("方法3成功：重新编码修复完成")
                return True
            else:
                logger.warning(f"方法3失败")
                # 显示更多错误信息
                if stderr:
                    error_lines = stderr.split('\n')
                    # 提取关键错误信息
                    for line in error_lines:
                        if 'error' in line.lower() or 'unable' in line.lower() or 'invalid' in line.lower():
                            logger.warning(f"  {line}")
                return False
                
        except Exception as e:
            logger.error(f"方法3执行失败: {e}")
            return False
    
    def fix_method_6_raw_demux(self, input_path: str, output_path: str) -> bool:
        """
        修复方法6：强制raw格式提取
        最后手段，尝试将文件作为raw数据读取
        """
        try:
            logger.info("尝试方法6：强制raw格式提取...")
            
            # 检查NVENC是否可用
            encoders_result = subprocess.run([self.ffmpeg_path, '-hide_banner', '-encoders'], 
                                           capture_output=True, text=True, timeout=10)
            has_nvenc = 'h264_nvenc' in encoders_result.stdout
            
            # 尝试多种格式和编码器
            attempts = [
                # 尝试1: h264
                {
                    'format': 'h264',
                    'decoder': 'h264',
                    'encoder': 'h264_nvenc' if has_nvenc else 'libx264'
                },
                # 尝试2: hevc
                {
                    'format': 'hevc',
                    'decoder': 'hevc',
                    'encoder': 'hevc_nvenc' if has_nvenc else 'libx265'
                },
                # 尝试3: mpeg4
                {
                    'format': 'mpeg4',
                    'decoder': 'mpeg4',
                    'encoder': 'h264_nvenc' if has_nvenc else 'libx264'
                },
            ]
            
            for attempt in attempts:
                try:
                    logger.info(f"尝试格式: {attempt['format']}")
                    
                    cmd = [
                        'ffmpeg', '-y',
                        '-err_detect', 'ignore_err',
                        '-fflags', '+genpts+discardcorrupt',
                        '-f', attempt['format'],
                        '-framerate', '30',  # 假设30fps，可以尝试其他值
                        '-i', input_path,
                    ]
                    
                    # 编码器
                    if 'nvenc' in attempt['encoder']:
                        cmd.extend([
                            '-c:v', attempt['encoder'],
                            '-preset', 'p1',
                            '-rc', 'vbr',
                            '-cq', '28',
                        ])
                    else:
                        cmd.extend([
                            '-c:v', attempt['encoder'],
                            '-preset', 'ultrafast',
                            '-crf', '28',
                        ])
                    
                    cmd.extend([
                        '-c:a', 'copy',
                        '-avoid_negative_ts', 'make_zero',
                        '-movflags', '+faststart',
                        output_path
                    ])
                    
                    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                    stdout, stderr = process.communicate()
                    
                    if process.returncode == 0:
                        logger.info(f"方法6成功：使用{attempt['format']}格式提取成功")
                        return True
                        
                except Exception as e:
                    logger.debug(f"格式{attempt['format']}失败: {e}")
                    continue
            
            # 尝试从mdat box直接提取 - 使用mp4 demuxer但允许错误
            logger.info("尝试使用mp4 demuxer + 错误容忍...")
            try:
                cmd = [
                    'ffmpeg', '-y',
                    '-err_detect', 'ignore_err',
                    '-fflags', '+genpts+discardcorrupt',
                    '-i', input_path,
                    '-c:v', 'h264_nvenc' if has_nvenc else 'libx264',
                    '-preset', 'p1' if has_nvenc else 'ultrafast',
                    '-crf', '28',
                    '-c:a', 'copy',
                    '-avoid_negative_ts', 'make_zero',
                    '-movflags', '+faststart',
                    output_path
                ]
                
                process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                stdout, stderr = process.communicate()
                
                if process.returncode == 0:
                    logger.info("方法6成功：使用mp4 demuxer提取成功")
                    return True
                    
            except Exception as e:
                logger.debug(f"mp4 demuxer失败: {e}")
            
            logger.warning(f"方法6失败：所有格式尝试都失败")
            return False
                
        except Exception as e:
            logger.error(f"方法6执行失败: {e}")
            return False
    
    def fix_method_5_moov_repair(self, input_path: str, output_path: str) -> bool:
        """
        修复方法5：修复缺失的moov atom
        专门处理moov atom损坏或缺失的情况
        """
        try:
            logger.info("尝试方法5：修复moov atom...")
            
            # 检查NVENC是否可用
            encoders_result = subprocess.run([self.ffmpeg_path, '-hide_banner', '-encoders'], 
                                           capture_output=True, text=True, timeout=10)
            has_nvenc = 'h264_nvenc' in encoders_result.stdout
            
            cmd = [
                self.ffmpeg_path, '-y',
                '-err_detect', 'ignore_err',
                '-fflags', '+genpts',  # 生成时间戳
                '-i', input_path,
            ]
            
            # 视频编码 - 使用快速编码以重建索引
            if has_nvenc:
                cmd.extend([
                    '-c:v', 'h264_nvenc',
                    '-preset', 'p1',  # 最快预设
                    '-rc', 'vbr',
                    '-cq', '28',  # 低质量快速处理
                    '-b:v', '0',
                    '-maxrate', '0',
                    '-bufsize', '0',
                ])
            else:
                cmd.extend([
                    '-c:v', 'libx264',
                    '-preset', 'ultrafast',  # 最快预设
                    '-crf', '28',  # 低质量快速处理
                ])
            
            # 音频处理
            cmd.extend([
                '-c:a', 'copy',  # 音频直接复制
                '-map', '0:v',   # 映射视频流
                '-map', '0:a?',  # 映射音频流（如果存在）
                '-movflags', '+faststart',  # 将moov atom移到开头
                output_path
            ])
            
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            stdout, stderr = process.communicate()
            
            if process.returncode == 0:
                logger.info("方法5成功：moov atom修复完成")
                return True
            else:
                logger.warning(f"方法5失败")
                # 显示更多错误信息
                if stderr:
                    error_lines = stderr.split('\n')
                    # 提取关键错误信息
                    for line in error_lines:
                        if 'error' in line.lower() or 'unable' in line.lower() or 'invalid' in line.lower():
                            logger.warning(f"  {line}")
                return False
                
        except Exception as e:
            logger.error(f"方法5执行失败: {e}")
            return False
    
    def fix_method_4_full_reencode(self, input_path: str, output_path: str) -> bool:
        """
        修复方法4：完全重新编码（音频+视频）
        最后的尝试，会重新编码所有内容
        """
        try:
            logger.info("尝试方法4：完全重新编码修复（深度扫描）...")
            
            # 检查NVENC是否可用
            encoders_result = subprocess.run([self.ffmpeg_path, '-hide_banner', '-encoders'], 
                                           capture_output=True, text=True, timeout=10)
            has_nvenc = 'h264_nvenc' in encoders_result.stdout
            
            cmd = [
                self.ffmpeg_path, '-y',
                '-err_detect', 'ignore_err',
                '-analyzeduration', '2147483647',
                '-probesize', '2147483647',
                '-i', input_path,
            ]
            
            # 视频编码
            if has_nvenc:
                cmd.extend([
                    '-c:v', 'h264_nvenc',
                    '-preset', 'p7',
                    '-rc', 'vbr',
                    '-cq', '23',
                    '-b:v', '0',
                    '-maxrate', '0',
                    '-bufsize', '0',
                ])
            else:
                cmd.extend([
                    '-c:v', 'libx264',
                    '-preset', 'medium',
                    '-crf', '23',
                ])
            
            # 音频编码
            cmd.extend([
                '-c:a', 'aac',
                '-b:a', '128k',
                '-movflags', '+faststart',
                output_path
            ])
            
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            stdout, stderr = process.communicate()
            
            if process.returncode == 0:
                logger.info("方法4成功：完全重新编码修复完成")
                return True
            else:
                logger.warning(f"方法4失败")
                # 显示更多错误信息
                if stderr:
                    error_lines = stderr.split('\n')
                    # 提取关键错误信息
                    for line in error_lines:
                        if 'error' in line.lower() or 'unable' in line.lower() or 'invalid' in line.lower():
                            logger.warning(f"  {line}")
                return False
                
        except Exception as e:
            logger.error(f"方法4执行失败: {e}")
            return False
    
    def verify_fixed_video(self, video_path: str) -> bool:
        """验证修复后的视频是否可播放"""
        try:
            logger.info(f"验证修复后的视频: {video_path}")
            
            # 使用ffprobe检查视频信息
            cmd = [
                self.ffprobe_path, '-v', 'quiet', '-print_format', 'json',
                '-show_format', '-show_streams', video_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            if result.returncode != 0:
                logger.error(f"修复后的视频无法被ffprobe读取")
                return False
            
            # 解析视频信息
            video_info = json.loads(result.stdout)
            
            # 检查是否有视频流
            video_streams = [s for s in video_info.get('streams', []) if s.get('codec_type') == 'video']
            if not video_streams:
                logger.error(f"修复后的视频中没有视频流")
                return False
            
            # 检查视频流的基本信息
            video_stream = video_streams[0]
            duration = float(video_stream.get('duration', 0))
            width = int(video_stream.get('width', 0))
            height = int(video_stream.get('height', 0))
            
            if duration <= 0:
                logger.error(f"修复后的视频时长异常")
                return False
            
            if width <= 0 or height <= 0:
                logger.error(f"修复后的视频分辨率异常")
                return False
            
            logger.info(f"✅ 修复后的视频验证通过")
            logger.info(f"  时长: {duration:.2f}秒, 分辨率: {width}x{height}")
            
            return True
            
        except Exception as e:
            logger.error(f"验证修复后的视频过程出错: {e}")
            return False
    
    def fix_video(self, input_path: str, output_path: Optional[str] = None, 
                  methods: Optional[List[int]] = None) -> bool:
        """
        修复视频文件
        尝试多种修复方法，直到成功
        """
        if self.shutdown_requested:
            return False
        
        try:
            logger.info(f"=" * 80)
            logger.info(f"开始修复视频: {input_path}")
            
            # 检查文件是否存在
            if not os.path.exists(input_path):
                logger.error(f"文件不存在: {input_path}")
                return False
            
            # 检查文件是否已可播放
            if self.is_video_playable(input_path):
                logger.info(f"视频已可播放，无需修复")
                return True
            
            # 确定输出路径
            if output_path is None:
                input_path_obj = Path(input_path)
                output_path = str(input_path_obj.with_name(f"{input_path_obj.stem}_fixed{input_path_obj.suffix}"))
            
            # 确保输出目录存在
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # 默认尝试所有方法
            if methods is None:
                methods = [1, 2, 3, 4, 5, 6]
            
            # 记录原始文件大小
            original_size = os.path.getsize(input_path)
            logger.info(f"原始文件大小: {original_size / (1024*1024):.2f}MB")
            
            # 尝试各种修复方法
            for method_num in methods:
                if self.shutdown_requested:
                    return False
                
                logger.info(f"尝试修复方法 {method_num}...")
                start_time = time.time()
                
                # 临时输出路径
                temp_output = f"{output_path}.tmp"
                
                # 调用对应的修复方法
                success = False
                if method_num == 1:
                    success = self.fix_method_1_copy_streams(input_path, temp_output)
                elif method_num == 2:
                    success = self.fix_method_2_error_resilient(input_path, temp_output)
                elif method_num == 3:
                    success = self.fix_method_3_reencode_video(input_path, temp_output)
                elif method_num == 4:
                    success = self.fix_method_4_full_reencode(input_path, temp_output)
                elif method_num == 5:
                    success = self.fix_method_5_moov_repair(input_path, temp_output)
                elif method_num == 6:
                    success = self.fix_method_6_raw_demux(input_path, temp_output)
                
                end_time = time.time()
                duration = end_time - start_time
                
                if success and os.path.exists(temp_output):
                    # 验证修复后的视频
                    if self.verify_fixed_video(temp_output):
                        # 验证通过，移动文件
                        import shutil
                        shutil.move(temp_output, output_path)
                        
                        fixed_size = os.path.getsize(output_path)
                        logger.info(f"✅ 修复成功！")
                        logger.info(f"修复方法: 方法{method_num}")
                        logger.info(f"耗时: {duration:.2f}秒")
                        logger.info(f"修复后大小: {fixed_size / (1024*1024):.2f}MB")
                        logger.info(f"修复后文件: {output_path}")
                        
                        return True
                    else:
                        # 验证失败，删除临时文件
                        logger.warning(f"方法{method_num}修复的文件验证失败")
                        if os.path.exists(temp_output):
                            os.remove(temp_output)
                else:
                    logger.warning(f"方法{method_num}修复失败")
                    if os.path.exists(temp_output):
                        os.remove(temp_output)
            
            logger.error(f"❌ 所有修复方法都失败了")
            return False
            
        except Exception as e:
            logger.error(f"修复过程出错 {input_path}: {e}")
            return False
    
    def fix_directory(self, directory: str, output_dir: Optional[str] = None,
                     methods: Optional[List[int]] = None, recursive: bool = True) -> None:
        """修复目录中的所有视频文件"""
        if not os.path.exists(directory):
            logger.error(f"目录不存在: {directory}")
            return
        
        # 检查系统环境
        if not self.check_ffmpeg():
            logger.error("FFmpeg 不可用，请确保已正确安装FFmpeg")
            return
        
        # 查找视频文件
        video_files = []
        try:
            if recursive:
                for root, dirs, files in os.walk(directory):
                    for file in files:
                        if Path(file).suffix.lower() in self.supported_formats:
                            video_files.append(os.path.join(root, file))
            else:
                for file in os.listdir(directory):
                    if Path(file).suffix.lower() in self.supported_formats:
                        video_files.append(os.path.join(directory, file))
            
            logger.info(f"找到 {len(video_files)} 个视频文件")
        except Exception as e:
            logger.error(f"搜索视频文件失败: {e}")
            return
        
        if not video_files:
            logger.info("未找到视频文件")
            return
        
        # 开始批量修复
        logger.info(f"开始批量修复，共 {len(video_files)} 个文件")
        
        successful = 0
        failed = 0
        skipped = 0
        
        for video_file in video_files:
            if self.shutdown_requested:
                break
            
            # 检查是否已可播放
            if self.is_video_playable(video_file):
                logger.info(f"跳过已可播放的文件: {video_file}")
                skipped += 1
                continue
            
            # 确定输出路径
            if output_dir:
                input_path_obj = Path(video_file)
                relative_path = input_path_obj.relative_to(Path(directory))
                output_path = os.path.join(output_dir, str(relative_path))
                os.makedirs(os.path.dirname(output_path), exist_ok=True)
            else:
                output_path = None  # 使用默认命名
            
            # 修复视频
            if self.fix_video(video_file, output_path, methods):
                successful += 1
            else:
                failed += 1
            
            # 显示进度
            logger.info(f"进度: 成功={successful}, 失败={failed}, 跳过={skipped}, 总计={len(video_files)}")
        
        # 显示最终统计
        logger.info("=" * 80)
        logger.info(f"批量修复完成！")
        logger.info(f"成功: {successful}")
        logger.info(f"失败: {failed}")
        logger.info(f"跳过: {skipped}")
        logger.info(f"总计: {len(video_files)}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='视频修复工具')
    parser.add_argument('input', help='输入文件或目录路径')
    parser.add_argument('-o', '--output', help='输出文件或目录路径')
    parser.add_argument('-m', '--methods', nargs='+', type=int, choices=[1, 2, 3, 4, 5, 6],
                       help='指定使用的修复方法 (1-6，可多个)')
    parser.add_argument('--no-recursive', action='store_true', help='不递归搜索子目录')
    parser.add_argument('--single', action='store_true', help='单文件模式（默认自动检测）')
    
    args = parser.parse_args()
    
    # 创建修复器
    fixer = VideoFixer()
    
    try:
        input_path = args.input
        
        # 判断是文件还是目录
        if os.path.isfile(input_path):
            # 单文件模式
            logger.info("单文件修复模式")
            output_path = args.output
            methods = args.methods
            
            success = fixer.fix_video(input_path, output_path, methods)
            if success:
                logger.info("修复完成！")
            else:
                logger.error("修复失败！")
                sys.exit(1)
                
        elif os.path.isdir(input_path):
            # 目录模式
            logger.info("批量修复模式")
            output_dir = args.output
            methods = args.methods
            recursive = not args.no_recursive
            
            fixer.fix_directory(input_path, output_dir, methods, recursive)
            
        else:
            logger.error(f"输入路径无效: {input_path}")
            sys.exit(1)
            
    except KeyboardInterrupt:
        logger.info("用户中断操作")
    except Exception as e:
        logger.error(f"程序执行出错: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()

