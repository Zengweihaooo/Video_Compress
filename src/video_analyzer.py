#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
视频分析工具
分析文件夹中视频的分辨率、帧率等信息
"""

import os
import json
import subprocess
from pathlib import Path
from collections import defaultdict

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

def get_video_info(video_path):
    """获取视频信息"""
    try:
        cmd = [
            'ffprobe', '-v', 'quiet', '-print_format', 'json',
            '-show_format', '-show_streams', video_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        
        if result.returncode != 0:
            return None
        
        video_info = json.loads(result.stdout)
        
        # 查找视频流
        video_streams = [s for s in video_info.get('streams', []) if s.get('codec_type') == 'video']
        if not video_streams:
            return None
        
        video_stream = video_streams[0]
        
        # 提取信息
        width = int(video_stream.get('width', 0))
        height = int(video_stream.get('height', 0))
        duration = float(video_stream.get('duration', 0))
        
        # 获取帧率
        fps_str = video_stream.get('r_frame_rate', '0/1')
        if '/' in fps_str:
            num, den = fps_str.split('/')
            fps = float(num) / float(den) if float(den) != 0 else 0
        else:
            fps = float(fps_str)
        
        # 获取编码器
        codec = video_stream.get('codec_name', 'unknown')
        
        # 获取文件大小
        file_size = os.path.getsize(video_path)
        
        return {
            'width': width,
            'height': height,
            'duration': duration,
            'fps': fps,
            'codec': codec,
            'file_size': file_size,
            'resolution': f"{width}x{height}",
            'fps_rounded': round(fps, 2)
        }
        
    except Exception as e:
        print(f"获取视频信息失败 {os.path.basename(video_path)}: {e}")
        return None

def analyze_folder(folder_path):
    """分析单个文件夹"""
    print(f"\n{'='*80}")
    print(f"分析文件夹: {folder_path}")
    print(f"{'='*80}")
    
    video_files = find_video_files(folder_path)
    if not video_files:
        print("未找到视频文件")
        return {}
    
    print(f"找到 {len(video_files)} 个视频文件")
    
    # 统计信息
    resolution_stats = defaultdict(int)
    fps_stats = defaultdict(int)
    codec_stats = defaultdict(int)
    total_duration = 0
    total_size = 0
    video_details = []
    
    for video_file in video_files:
        info = get_video_info(video_file)
        if info:
            resolution_stats[info['resolution']] += 1
            fps_stats[f"{info['fps_rounded']} fps"] += 1
            codec_stats[info['codec']] += 1
            total_duration += info['duration']
            total_size += info['file_size']
            
            video_details.append({
                'filename': os.path.basename(video_file),
                'resolution': info['resolution'],
                'fps': info['fps_rounded'],
                'duration': info['duration'],
                'codec': info['codec'],
                'size_mb': round(info['file_size'] / (1024*1024), 2)
            })
    
    if not video_details:
        print("无法获取任何视频信息")
        return {}
    
    # 显示统计信息
    print(f"\n📊 统计信息:")
    print(f"总视频数: {len(video_details)}")
    print(f"总时长: {total_duration/3600:.2f} 小时")
    print(f"总大小: {total_size/(1024*1024*1024):.2f} GB")
    
    print(f"\n📐 分辨率分布:")
    for resolution, count in sorted(resolution_stats.items()):
        percentage = (count / len(video_details)) * 100
        print(f"  {resolution}: {count} 个 ({percentage:.1f}%)")
    
    print(f"\n🎬 帧率分布:")
    for fps, count in sorted(fps_stats.items(), key=lambda x: float(x[0].split()[0])):
        percentage = (count / len(video_details)) * 100
        print(f"  {fps}: {count} 个 ({percentage:.1f}%)")
    
    print(f"\n🎥 编码器分布:")
    for codec, count in sorted(codec_stats.items()):
        percentage = (count / len(video_details)) * 100
        print(f"  {codec}: {count} 个 ({percentage:.1f}%)")
    
    # 显示详细列表
    print(f"\n📋 详细列表:")
    print(f"{'文件名':<40} {'分辨率':<12} {'帧率':<8} {'时长(分)':<10} {'大小(MB)':<10} {'编码器':<10}")
    print("-" * 100)
    
    for video in sorted(video_details, key=lambda x: x['filename']):
        duration_min = video['duration'] / 60
        print(f"{video['filename']:<40} {video['resolution']:<12} {video['fps']:<8} {duration_min:<10.1f} {video['size_mb']:<10} {video['codec']:<10}")
    
    return {
        'folder': folder_path,
        'total_videos': len(video_details),
        'total_duration_hours': total_duration/3600,
        'total_size_gb': total_size/(1024*1024*1024),
        'resolution_stats': dict(resolution_stats),
        'fps_stats': dict(fps_stats),
        'codec_stats': dict(codec_stats),
        'videos': video_details
    }

def main():
    """主函数"""
    print("视频分析工具")
    print("="*80)
    
    base_path = r"E:\2023\2023.07Done\7.2-7.9日本"
    
    if not os.path.exists(base_path):
        print(f"基础路径不存在: {base_path}")
        return
    
    # 获取所有子文件夹
    subfolders = []
    try:
        for item in os.listdir(base_path):
            item_path = os.path.join(base_path, item)
            if os.path.isdir(item_path):
                subfolders.append(item_path)
    except Exception as e:
        print(f"读取目录失败: {e}")
        return
    
    if not subfolders:
        print("未找到子文件夹")
        return
    
    subfolders.sort()
    
    print(f"找到 {len(subfolders)} 个子文件夹:")
    for folder in subfolders:
        print(f"  - {os.path.basename(folder)}")
    
    all_results = []
    
    # 分析每个子文件夹
    for folder_path in subfolders:
        result = analyze_folder(folder_path)
        if result:
            all_results.append(result)
    
    # 显示总体统计
    if all_results:
        print(f"\n{'='*80}")
        print(f"总体统计")
        print(f"{'='*80}")
        
        total_videos = sum(r['total_videos'] for r in all_results)
        total_duration = sum(r['total_duration_hours'] for r in all_results)
        total_size = sum(r['total_size_gb'] for r in all_results)
        
        print(f"总视频数: {total_videos}")
        print(f"总时长: {total_duration:.2f} 小时")
        print(f"总大小: {total_size:.2f} GB")
        
        # 合并所有分辨率统计
        all_resolutions = defaultdict(int)
        all_fps = defaultdict(int)
        all_codecs = defaultdict(int)
        
        for result in all_results:
            for res, count in result['resolution_stats'].items():
                all_resolutions[res] += count
            for fps, count in result['fps_stats'].items():
                all_fps[fps] += count
            for codec, count in result['codec_stats'].items():
                all_codecs[codec] += count
        
        print(f"\n📐 所有文件夹分辨率分布:")
        for resolution, count in sorted(all_resolutions.items()):
            percentage = (count / total_videos) * 100
            print(f"  {resolution}: {count} 个 ({percentage:.1f}%)")
        
        print(f"\n🎬 所有文件夹帧率分布:")
        for fps, count in sorted(all_fps.items(), key=lambda x: float(x[0].split()[0])):
            percentage = (count / total_videos) * 100
            print(f"  {fps}: {count} 个 ({percentage:.1f}%)")
        
        print(f"\n🎥 所有文件夹编码器分布:")
        for codec, count in sorted(all_codecs.items()):
            percentage = (count / total_videos) * 100
            print(f"  {codec}: {count} 个 ({percentage:.1f}%)")

if __name__ == '__main__':
    main()








