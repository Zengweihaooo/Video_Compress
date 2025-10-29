#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件夹比对工具
比较原始文件夹和压缩文件夹，找出未压缩的文件
"""

import os
import json
from pathlib import Path
from typing import List, Dict, Set

def get_video_files(directory: str, filename_filter: str = "") -> Set[str]:
    """获取目录中的视频文件"""
    supported_formats = {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v', '.3gp'}
    video_files = set()
    
    try:
        for root, dirs, files in os.walk(directory):
            for file in files:
                if Path(file).suffix.lower() in supported_formats:
                    # 应用文件名过滤
                    if filename_filter:
                        if filename_filter.lower() in file.lower():
                            video_files.add(os.path.join(root, file))
                    else:
                        video_files.add(os.path.join(root, file))
    except Exception as e:
        print(f"搜索视频文件失败: {e}")
    
    return video_files

def get_compressed_files(directory: str) -> Set[str]:
    """获取压缩文件夹中的文件，并还原原始文件名"""
    supported_formats = {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v', '.3gp'}
    compressed_files = set()
    
    try:
        for root, dirs, files in os.walk(directory):
            for file in files:
                if Path(file).suffix.lower() in supported_formats:
                    # 移除 _compressed 后缀，还原原始文件名
                    if '_compressed' in file:
                        original_name = file.replace('_compressed', '')
                        compressed_files.add(os.path.join(root, original_name))
                    else:
                        compressed_files.add(os.path.join(root, file))
    except Exception as e:
        print(f"搜索压缩文件失败: {e}")
    
    return compressed_files

def compare_folders(source_dir: str, compressed_dir: str, filename_filter: str = ""):
    """比较两个文件夹"""
    print("="*80)
    print("文件夹比对工具")
    print("="*80)
    print(f"源目录: {source_dir}")
    print(f"压缩目录: {compressed_dir}")
    if filename_filter:
        print(f"文件名过滤: {filename_filter}")
    print("="*80)
    
    # 获取原始视频文件
    print("正在扫描原始视频文件...")
    original_files = get_video_files(source_dir, filename_filter)
    print(f"找到 {len(original_files)} 个原始视频文件")
    
    # 获取压缩文件
    print("正在扫描压缩文件...")
    compressed_files = get_compressed_files(compressed_dir)
    print(f"找到 {len(compressed_files)} 个压缩文件")
    
    # 找出未压缩的文件
    uncompressed_files = original_files - compressed_files
    
    print("\n" + "="*80)
    print("比对结果")
    print("="*80)
    print(f"原始文件总数: {len(original_files)}")
    print(f"已压缩文件数: {len(compressed_files)}")
    print(f"未压缩文件数: {len(uncompressed_files)}")
    print(f"压缩完成率: {len(compressed_files)/len(original_files)*100:.1f}%" if original_files else "0%")
    
    if uncompressed_files:
        print("\n" + "="*80)
        print("未压缩的文件列表:")
        print("="*80)
        for i, file in enumerate(sorted(uncompressed_files), 1):
            # 显示相对路径
            try:
                rel_path = os.path.relpath(file, source_dir)
                file_size = os.path.getsize(file) / (1024*1024)  # MB
                print(f"{i:3d}. {rel_path} ({file_size:.1f}MB)")
            except:
                print(f"{i:3d}. {file}")
        
        # 保存未压缩文件列表
        output_file = "uncompressed_files.txt"
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write("未压缩文件列表\n")
                f.write("="*50 + "\n")
                f.write(f"源目录: {source_dir}\n")
                f.write(f"压缩目录: {compressed_dir}\n")
                f.write(f"文件名过滤: {filename_filter}\n")
                f.write(f"生成时间: {__import__('datetime').datetime.now()}\n")
                f.write("="*50 + "\n\n")
                
                for file in sorted(uncompressed_files):
                    try:
                        rel_path = os.path.relpath(file, source_dir)
                        file_size = os.path.getsize(file) / (1024*1024)
                        f.write(f"{rel_path} ({file_size:.1f}MB)\n")
                    except:
                        f.write(f"{file}\n")
            
            print(f"\n未压缩文件列表已保存到: {output_file}")
        except Exception as e:
            print(f"保存文件列表失败: {e}")
    else:
        print("\n✅ 所有文件都已压缩完成！")
    
    # 显示一些统计信息
    if original_files:
        total_size = sum(os.path.getsize(f) for f in original_files if os.path.exists(f)) / (1024*1024*1024)
        uncompressed_size = sum(os.path.getsize(f) for f in uncompressed_files if os.path.exists(f)) / (1024*1024*1024)
        print(f"\n文件大小统计:")
        print(f"原始文件总大小: {total_size:.2f}GB")
        print(f"未压缩文件大小: {uncompressed_size:.2f}GB")
        print(f"未压缩比例: {uncompressed_size/total_size*100:.1f}%" if total_size > 0 else "0%")

def main():
    """主函数"""
    # 从配置文件读取设置
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        source_dir = config.get('source_directory', '')
        compressed_dir = config.get('output_directory', '')
        filename_filter = config.get('filename_filter', '')
        
        if not source_dir or not compressed_dir:
            print("错误: 配置文件中缺少源目录或输出目录设置")
            return
        
        if not os.path.exists(source_dir):
            print(f"错误: 源目录不存在: {source_dir}")
            return
        
        if not os.path.exists(compressed_dir):
            print(f"错误: 压缩目录不存在: {compressed_dir}")
            return
        
        compare_folders(source_dir, compressed_dir, filename_filter)
        
    except FileNotFoundError:
        print("错误: 找不到配置文件 config.json")
    except Exception as e:
        print(f"程序运行出错: {e}")

if __name__ == '__main__':
    main()


