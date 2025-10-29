#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
压缩测试脚本
用于测试视频压缩和完整性检查功能
"""

import os
import sys
import json
import subprocess
import time
from pathlib import Path

def load_config():
    """加载配置"""
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"加载配置失败: {e}")
        return None

def find_video_files(directory):
    """查找视频文件"""
    supported_formats = {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v', '.3gp'}
    video_files = []
    
    if not os.path.exists(directory):
        print(f"目录不存在: {directory}")
        return video_files
    
    try:
        for root, dirs, files in os.walk(directory):
            for file in files:
                if Path(file).suffix.lower() in supported_formats:
                    video_files.append(os.path.join(root, file))
    except Exception as e:
        print(f"搜索视频文件失败: {e}")
    
    return video_files

def verify_video_integrity(video_path):
    """验证视频文件完整性"""
    try:
        print(f"正在验证视频完整性: {os.path.basename(video_path)}")
        
        # 使用ffprobe检查视频信息
        cmd = [
            'ffprobe', '-v', 'quiet', '-print_format', 'json',
            '-show_format', '-show_streams', video_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        
        if result.returncode != 0:
            print(f"❌ 视频完整性检查失败: {os.path.basename(video_path)}")
            print(f"错误信息: {result.stderr}")
            return False
        
        # 解析视频信息
        video_info = json.loads(result.stdout)
        
        # 检查是否有视频流
        video_streams = [s for s in video_info.get('streams', []) if s.get('codec_type') == 'video']
        if not video_streams:
            print(f"❌ 视频文件中没有视频流: {os.path.basename(video_path)}")
            return False
        
        # 检查视频流的基本信息
        video_stream = video_streams[0]
        duration = float(video_stream.get('duration', 0))
        width = int(video_stream.get('width', 0))
        height = int(video_stream.get('height', 0))
        
        if duration <= 0:
            print(f"❌ 视频时长异常: {os.path.basename(video_path)}")
            return False
        
        if width <= 0 or height <= 0:
            print(f"❌ 视频分辨率异常: {os.path.basename(video_path)}")
            return False
        
        print(f"✅ 视频完整性验证通过: {os.path.basename(video_path)}")
        print(f"  时长: {duration:.2f}秒, 分辨率: {width}x{height}")
        
        return True
        
    except Exception as e:
        print(f"❌ 视频完整性检查过程出错 {os.path.basename(video_path)}: {e}")
        return False

def get_video_duration(video_path):
    """获取视频时长"""
    try:
        cmd = ['ffprobe', '-v', 'quiet', '-show_entries', 'format=duration', 
               '-of', 'csv=p=0', video_path]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        
        if result.returncode != 0:
            return None
        
        return float(result.stdout.strip())
    except:
        return None

def compare_video_duration(original_path, compressed_path):
    """比较视频时长"""
    try:
        original_duration = get_video_duration(original_path)
        compressed_duration = get_video_duration(compressed_path)
        
        if original_duration is None or compressed_duration is None:
            print("❌ 无法获取视频时长信息")
            return False
        
        # 允许1秒的误差
        duration_diff = abs(original_duration - compressed_duration)
        
        if duration_diff > 1.0:
            print(f"❌ 视频时长差异过大: 原始{original_duration:.2f}秒, 压缩{compressed_duration:.2f}秒, 差异{duration_diff:.2f}秒")
            return False
        
        print(f"✅ 视频时长验证通过: 原始{original_duration:.2f}秒, 压缩{compressed_duration:.2f}秒")
        return True
        
    except Exception as e:
        print(f"❌ 视频时长比较失败: {e}")
        return False

def test_single_video_compression(config, video_path):
    """测试单个视频压缩"""
    print(f"\n{'='*60}")
    print(f"测试压缩: {os.path.basename(video_path)}")
    print(f"{'='*60}")
    
    # 生成输出路径
    input_path_obj = Path(video_path)
    stem = input_path_obj.stem
    suffix = input_path_obj.suffix
    output_path = input_path_obj.with_name(f"{stem}_compressed{suffix}")
    
    print(f"输入文件: {video_path}")
    print(f"输出文件: {output_path}")
    
    # 检查输出文件是否已存在
    if os.path.exists(output_path):
        print(f"⚠️ 输出文件已存在，跳过压缩")
        return True
    
    # 构建FFmpeg命令
    cmd = ['ffmpeg', '-y', '-i', video_path]
    
    # GPU选择
    if config.get('gpu_id', 0) >= 0:
        cmd.extend(['-gpu', str(config.get('gpu_id', 0))])
    
    # 编码器选择
    codec = config.get('codec', 'hevc_nvenc')
    
    # 视频编码参数
    video_params = [
        '-c:v', codec,
        '-preset', config.get('nvenc_preset', 'p7'),
        '-rc', 'vbr',
        '-cq', str(config.get('vbr_quality', 18)),
        '-b:v', '0',
        '-maxrate', '0',
        '-bufsize', '0',
        '-rc-lookahead', str(config.get('lookahead', 32)),
        '-aq-strength', str(config.get('aq_strength', 12)),
    ]
    
    # Spatial AQ
    if config.get('spatial_aq', True):
        video_params.extend(['-spatial_aq', '1'])
    
    # Temporal AQ
    if config.get('temporal_aq', True):
        video_params.extend(['-temporal_aq', '1'])
    
    # 多遍编码
    if config.get('multipass', True):
        video_params.extend(['-multipass', '2'])
    
    cmd.extend(video_params)
    
    # 音频编码
    if config.get('audio_codec', 'copy') == 'copy':
        cmd.extend(['-c:a', 'copy'])
    else:
        cmd.extend(['-c:a', 'aac', '-b:a', '128k'])
    
    # 字幕编码
    if config.get('subtitle_codec', 'copy') == 'copy':
        cmd.extend(['-c:s', 'copy'])
    
    # 其他参数
    cmd.extend(['-movflags', '+faststart'])
    cmd.append(str(output_path))
    
    print(f"执行命令: {' '.join(cmd)}")
    
    # 执行压缩
    start_time = time.time()
    try:
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        stdout, stderr = process.communicate()
        
        if process.returncode == 0:
            end_time = time.time()
            duration = end_time - start_time
            
            # 获取文件大小信息
            original_size = os.path.getsize(video_path)
            compressed_size = os.path.getsize(output_path)
            compression_ratio = (1 - compressed_size / original_size) * 100
            
            print(f"✅ 压缩完成")
            print(f"耗时: {duration:.2f}秒")
            print(f"原始大小: {original_size / (1024*1024):.2f}MB")
            print(f"压缩后大小: {compressed_size / (1024*1024):.2f}MB")
            print(f"压缩率: {compression_ratio:.2f}%")
            
            # 完整性检查
            print(f"\n开始完整性检查...")
            
            # 验证压缩视频的完整性
            if not verify_video_integrity(str(output_path)):
                print(f"❌ 压缩视频完整性检查失败，删除压缩文件")
                os.remove(output_path)
                return False
            
            # 比较视频时长
            if not compare_video_duration(video_path, str(output_path)):
                print(f"❌ 视频时长验证失败，删除压缩文件")
                os.remove(output_path)
                return False
            
            print(f"✅ 所有检查通过！")
            return True
            
        else:
            print(f"❌ 压缩失败")
            print(f"错误信息: {stderr}")
            return False
            
    except Exception as e:
        print(f"❌ 压缩过程出错: {e}")
        return False

def main():
    """主函数"""
    print("视频压缩测试工具")
    print("="*60)
    
    # 加载配置
    config = load_config()
    if not config:
        return
    
    source_dir = config.get('source_directory', '')
    if not source_dir:
        print("错误: 配置文件中缺少源目录设置")
        return
    
    print(f"源目录: {source_dir}")
    
    # 查找视频文件
    video_files = find_video_files(source_dir)
    if not video_files:
        print("未找到视频文件")
        return
    
    print(f"找到 {len(video_files)} 个视频文件")
    
    # 选择要测试的文件（取前3个）
    test_files = video_files[:3]
    print(f"将测试前 {len(test_files)} 个文件")
    
    successful = 0
    failed = 0
    
    for video_file in test_files:
        if test_single_video_compression(config, video_file):
            successful += 1
        else:
            failed += 1
    
    print(f"\n{'='*60}")
    print(f"测试完成！成功: {successful}, 失败: {failed}")
    print(f"{'='*60}")

if __name__ == '__main__':
    main()


