#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
视频文件诊断工具
分析损坏的视频文件，检测可能的修复方案
"""

import os
import subprocess
import sys
from pathlib import Path


def analyze_file(file_path):
    """分析视频文件"""
    print("=" * 80)
    print(f"文件分析: {file_path}")
    print("=" * 80)
    
    # 检查文件存在
    if not os.path.exists(file_path):
        print("[ERROR] 文件不存在")
        return
    
    # 获取文件大小
    file_size = os.path.getsize(file_path)
    print(f"\n文件大小: {file_size / (1024*1024):.2f} MB")
    
    # 尝试多种工具分析
    print("\n1. 尝试 FFprobe 分析...")
    try:
        cmd = ['ffprobe', '-v', 'error', '-show_format', '-show_streams', 
               '-print_format', 'json', file_path]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            print("[OK] FFprobe 可以读取文件")
            import json
            info = json.loads(result.stdout)
            
            # 显示格式信息
            if 'format' in info:
                format_info = info['format']
                print(f"  格式: {format_info.get('format_name', 'N/A')}")
                print(f"  时长: {format_info.get('duration', 'N/A')} 秒")
            
            # 显示流信息
            if 'streams' in info:
                print(f"  流数量: {len(info['streams'])}")
                for i, stream in enumerate(info['streams']):
                    codec_type = stream.get('codec_type', 'unknown')
                    codec_name = stream.get('codec_name', 'unknown')
                    print(f"  流 {i}: {codec_type} ({codec_name})")
        else:
            print("[ERROR] FFprobe 无法读取文件")
            print(f"  错误: {result.stderr[:500]}")
            
    except Exception as e:
        print(f"[ERROR] FFprobe 分析失败: {e}")
    
    # 尝试读取文件头部
    print("\n2. 检查文件头部...")
    try:
        with open(file_path, 'rb') as f:
            header = f.read(100)
            print(f"  文件头 (hex): {header[:16].hex()}")
            print(f"  文件头 (ascii): {header[:16]}")
            
            # 检查MP4标识
            if header[:4] == b'ftyp':
                print("  [OK] 找到 MP4 ftyp box")
            elif header[:4] == b'\x00\x00\x00\x20ftyp':
                print("  [OK] 找到 MP4 ftyp box (with size)")
            else:
                print("  [WARNING] 未找到有效的 MP4 头部")
                
    except Exception as e:
        print(f"[ERROR] 读取文件头失败: {e}")
    
    # 尝试读取文件尾部
    print("\n3. 检查文件尾部...")
    try:
        with open(file_path, 'rb') as f:
            f.seek(max(0, file_size - 100), 0)
            footer = f.read(100)
            print(f"  文件尾 (hex): {footer[-16:].hex()}")
            
            # 检查是否有moov在末尾
            if b'moov' in footer:
                print("  [WARNING] 找到 moov atom 在文件末尾")
                print("  [TIP] 建议: 使用 ffmpeg -i input.mp4 -c copy -movflags +faststart output.mp4")
            else:
                print("  [ERROR] 未找到 moov atom")
                
    except Exception as e:
        print(f"[ERROR] 读取文件尾失败: {e}")
    
    # 扫描文件中的关键字
    print("\n4. 扫描关键字...")
    try:
        with open(file_path, 'rb') as f:
            chunk_size = 1024 * 1024  # 1MB chunks
            bytes_read = 0
            keywords_found = {}
            
            while bytes_read < min(file_size, 10 * 1024 * 1024):  # 只扫描前10MB
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                
                # 查找MP4相关关键字
                for keyword in [b'moov', b'mdat', b'mvhd', b'trak', b'stsd', b'h264', b'avc1', b'hevc']:
                    if keyword in chunk:
                        keywords_found[keyword.decode('ascii', errors='ignore')] = True
                
                bytes_read += len(chunk)
            
            if keywords_found:
                print(f"  找到关键字: {', '.join(keywords_found.keys())}")
            else:
                print("  [ERROR] 未找到任何 MP4 关键字")
                
    except Exception as e:
        print(f"[ERROR] 扫描失败: {e}")
    
    print("\n" + "=" * 80)
    print("诊断完成")
    print("=" * 80)


def main():
    if len(sys.argv) < 2:
        print("用法: python video_fixer_diagnostics.py <视频文件路径>")
        sys.exit(1)
    
    file_path = sys.argv[1]
    analyze_file(file_path)


if __name__ == '__main__':
    main()

