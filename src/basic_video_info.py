#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
基础视频信息分析工具
"""

import os
import subprocess
from pathlib import Path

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

def get_video_info_basic(video_path):
    """获取视频基本信息"""
    try:
        # 使用更简单的命令
        cmd = [
            'ffprobe', '-v', 'quiet', '-select_streams', 'v:0',
            '-show_entries', 'stream=width,height,r_frame_rate,codec_name',
            '-of', 'default=noprint_wrappers=1:nokey=1', video_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30, encoding='utf-8', errors='ignore')
        
        if result.returncode != 0 or not result.stdout.strip():
            return None
        
        lines = result.stdout.strip().split('\n')
        if len(lines) >= 4:
            width = lines[0].strip()
            height = lines[1].strip()
            fps_str = lines[2].strip()
            codec = lines[3].strip()
            
            # 解析帧率
            if '/' in fps_str:
                num, den = fps_str.split('/')
                fps = float(num) / float(den) if float(den) != 0 else 0
            else:
                fps = float(fps_str) if fps_str else 0
            
            return {
                'width': width,
                'height': height,
                'fps': round(fps, 2),
                'codec': codec,
                'resolution': f"{width}x{height}"
            }
        
        return None
        
    except Exception as e:
        print(f"获取视频信息失败 {os.path.basename(video_path)}: {e}")
        return None

def analyze_folder(folder_path):
    """分析单个文件夹"""
    print(f"\n{'='*60}")
    print(f"分析文件夹: {os.path.basename(folder_path)}")
    print(f"{'='*60}")
    
    video_files = find_video_files(folder_path)
    if not video_files:
        print("未找到视频文件")
        return {}
    
    print(f"找到 {len(video_files)} 个视频文件")
    
    # 统计信息
    resolution_stats = {}
    fps_stats = {}
    codec_stats = {}
    successful_analysis = 0
    
    # 只分析前几个文件作为示例
    sample_files = video_files[:5]  # 只分析前5个文件
    
    for video_file in sample_files:
        info = get_video_info_basic(video_file)
        if info:
            successful_analysis += 1
            
            # 统计分辨率
            res = info['resolution']
            resolution_stats[res] = resolution_stats.get(res, 0) + 1
            
            # 统计帧率
            fps = f"{info['fps']} fps"
            fps_stats[fps] = fps_stats.get(fps, 0) + 1
            
            # 统计编码器
            codec = info['codec']
            codec_stats[codec] = codec_stats.get(codec, 0) + 1
            
            print(f"  {os.path.basename(video_file)}: {info['resolution']}, {info['fps']} fps, {info['codec']}")
    
    if successful_analysis == 0:
        print("无法获取任何视频信息")
        return {}
    
    print(f"\n统计信息 (基于前{len(sample_files)}个文件):")
    print(f"成功分析: {successful_analysis}/{len(sample_files)} 个视频")
    
    if resolution_stats:
        print(f"\n分辨率分布:")
        for resolution, count in sorted(resolution_stats.items()):
            percentage = (count / successful_analysis) * 100
            print(f"  {resolution}: {count} 个 ({percentage:.1f}%)")
    
    if fps_stats:
        print(f"\n帧率分布:")
        for fps, count in sorted(fps_stats.items(), key=lambda x: float(x[0].split()[0])):
            percentage = (count / successful_analysis) * 100
            print(f"  {fps}: {count} 个 ({percentage:.1f}%)")
    
    if codec_stats:
        print(f"\n编码器分布:")
        for codec, count in sorted(codec_stats.items()):
            percentage = (count / successful_analysis) * 100
            print(f"  {codec}: {count} 个 ({percentage:.1f}%)")
    
    return {
        'folder': folder_path,
        'total_videos': len(video_files),
        'successful_analysis': successful_analysis,
        'resolution_stats': resolution_stats,
        'fps_stats': fps_stats,
        'codec_stats': codec_stats
    }

def main():
    """主函数"""
    print("基础视频信息分析工具")
    print("="*60)
    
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
        print(f"\n{'='*60}")
        print(f"总体统计")
        print(f"{'='*60}")
        
        total_videos = sum(r['total_videos'] for r in all_results)
        total_successful = sum(r['successful_analysis'] for r in all_results)
        
        print(f"总视频数: {total_videos}")
        print(f"成功分析: {total_successful}")
        
        # 合并所有统计
        all_resolutions = {}
        all_fps = {}
        all_codecs = {}
        
        for result in all_results:
            for res, count in result['resolution_stats'].items():
                all_resolutions[res] = all_resolutions.get(res, 0) + count
            for fps, count in result['fps_stats'].items():
                all_fps[fps] = all_fps.get(fps, 0) + count
            for codec, count in result['codec_stats'].items():
                all_codecs[codec] = all_codecs.get(codec, 0) + count
        
        if all_resolutions:
            print(f"\n📐 所有文件夹分辨率分布:")
            for resolution, count in sorted(all_resolutions.items()):
                percentage = (count / total_successful) * 100
                print(f"  {resolution}: {count} 个 ({percentage:.1f}%)")
        
        if all_fps:
            print(f"\n🎬 所有文件夹帧率分布:")
            for fps, count in sorted(all_fps.items(), key=lambda x: float(x[0].split()[0])):
                percentage = (count / total_successful) * 100
                print(f"  {fps}: {count} 个 ({percentage:.1f}%)")
        
        if all_codecs:
            print(f"\n🎥 所有文件夹编码器分布:")
            for codec, count in sorted(all_codecs.items()):
                percentage = (count / total_successful) * 100
                print(f"  {codec}: {count} 个 ({percentage:.1f}%)")

if __name__ == '__main__':
    main()
