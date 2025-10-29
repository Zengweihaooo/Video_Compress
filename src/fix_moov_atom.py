#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
专门修复moov atom缺失的MP4文件
使用FFmpeg的force-frames选项强制重建索引
"""

import os
import sys
import subprocess
import time
from pathlib import Path


def fix_moov_atom(input_path, output_path=None):
    """修复缺失的moov atom"""
    
    if not os.path.exists(input_path):
        print(f"[ERROR] 文件不存在: {input_path}")
        return False
    
    if output_path is None:
        input_path_obj = Path(input_path)
        output_path = str(input_path_obj.with_name(f"{input_path_obj.stem}_fixed{input_path_obj.suffix}"))
    
    file_size = os.path.getsize(input_path)
    print(f"\n文件大小: {file_size / (1024*1024):.2f} MB")
    print(f"开始修复moov atom...")
    print(f"输出文件: {output_path}")
    
    # 方法1: 使用-discard-corrupt-ts和-force-key-frames
    print("\n方法1: 使用corrupt-tolerant模式...")
    cmd1 = [
        'ffmpeg', '-y',
        '-err_detect', 'ignore_err',
        '-fflags', '+discardcorrupt+genpts',
        '-i', input_path,
        '-c', 'copy',
        '-avoid_negative_ts', 'make_zero',
        '-movflags', '+faststart',
        output_path
    ]
    
    try:
        print(f"执行命令: {' '.join(cmd1)}")
        process = subprocess.Popen(cmd1, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        stdout, stderr = process.communicate()
        
        if process.returncode == 0 and os.path.exists(output_path):
            print("[SUCCESS] 方法1成功！")
            return True
        else:
            print("[FAILED] 方法1失败")
            if stderr:
                error_lines = stderr.split('\n')
                for line in error_lines[-10:]:
                    if 'error' in line.lower() or 'invalid' in line.lower():
                        print(f"  {line}")
    except Exception as e:
        print(f"[ERROR] 方法1执行失败: {e}")
    
    # 方法2: 强制重新编码（如果方法1失败）
    print("\n方法2: 强制重新编码...")
    cmd2 = [
        'ffmpeg', '-y',
        '-err_detect', 'ignore_err',
        '-fflags', '+discardcorrupt+genpts',
        '-i', input_path,
        '-c:v', 'libx264',
        '-preset', 'ultrafast',
        '-crf', '28',
        '-c:a', 'copy',
        '-avoid_negative_ts', 'make_zero',
        '-movflags', '+faststart',
        output_path
    ]
    
    try:
        print(f"执行命令: {' '.join(cmd2)}")
        start_time = time.time()
        process = subprocess.Popen(cmd2, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        stdout, stderr = process.communicate()
        end_time = time.time()
        
        if process.returncode == 0 and os.path.exists(output_path):
            print(f"[SUCCESS] 方法2成功！耗时: {end_time - start_time:.1f}秒")
            return True
        else:
            print("[FAILED] 方法2失败")
            if stderr:
                error_lines = stderr.split('\n')
                for line in error_lines[-10:]:
                    if 'error' in line.lower() or 'invalid' in line.lower():
                        print(f"  {line}")
    except Exception as e:
        print(f"[ERROR] 方法2执行失败: {e}")
    
    # 方法3: 尝试从原始流中提取H.264数据
    print("\n方法3: 尝试提取H.264原始流...")
    temp_h264 = output_path + '.h264'
    temp_aac = output_path + '.aac'
    
    try:
        # 提取视频流
        cmd_extract_video = [
            'ffmpeg', '-y',
            '-err_detect', 'ignore_err',
            '-i', input_path,
            '-c:v', 'copy',
            '-bsf:v', 'h264_mp4toannexb',
            '-f', 'h264',
            temp_h264
        ]
        
        print("提取视频流...")
        process = subprocess.Popen(cmd_extract_video, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        stdout, stderr = process.communicate()
        
        if process.returncode == 0 and os.path.exists(temp_h264):
            # 提取音频流
            cmd_extract_audio = [
                'ffmpeg', '-y',
                '-err_detect', 'ignore_err',
                '-i', input_path,
                '-c:a', 'copy',
                '-f', 'aac',
                temp_aac
            ]
            
            print("提取音频流...")
            process = subprocess.Popen(cmd_extract_audio, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            stdout, stderr = process.communicate()
            
            # 重新封装
            if os.path.exists(temp_aac):
                cmd_remux = [
                    'ffmpeg', '-y',
                    '-r', '30',  # 假设30fps
                    '-i', temp_h264,
                    '-i', temp_aac,
                    '-c:v', 'copy',
                    '-c:a', 'copy',
                    '-movflags', '+faststart',
                    output_path
                ]
            else:
                cmd_remux = [
                    'ffmpeg', '-y',
                    '-r', '30',
                    '-i', temp_h264,
                    '-c:v', 'copy',
                    '-movflags', '+faststart',
                    output_path
                ]
            
            print("重新封装...")
            process = subprocess.Popen(cmd_remux, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            stdout, stderr = process.communicate()
            
            # 清理临时文件
            if os.path.exists(temp_h264):
                os.remove(temp_h264)
            if os.path.exists(temp_aac):
                os.remove(temp_aac)
            
            if process.returncode == 0 and os.path.exists(output_path):
                print("[SUCCESS] 方法3成功！")
                return True
        else:
            print("[FAILED] 方法3无法提取视频流")
            
    except Exception as e:
        print(f"[ERROR] 方法3执行失败: {e}")
        # 清理临时文件
        if os.path.exists(temp_h264):
            os.remove(temp_h264)
        if os.path.exists(temp_aac):
            os.remove(temp_aac)
    
    print("\n[FAILED] 所有方法都失败了")
    return False


def main():
    if len(sys.argv) < 2:
        print("用法: python fix_moov_atom.py <输入文件> [输出文件]")
        print("\n示例:")
        print('  python fix_moov_atom.py "E:\\2024\\2024.09Done\\9.17\\2024-09-17_00-37-35.mp4"')
        sys.exit(1)
    
    input_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else None
    
    success = fix_moov_atom(input_path, output_path)
    
    if success:
        print("\n修复完成！")
        sys.exit(0)
    else:
        print("\n修复失败！")
        sys.exit(1)


if __name__ == '__main__':
    main()

