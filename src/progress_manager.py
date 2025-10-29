#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
进度管理器
负责保存和恢复视频压缩的进度状态，支持断点续传
"""

import json
import os
import time
import threading
from pathlib import Path
from typing import Dict, List, Optional, Set
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class ProgressManager:
    """进度管理器类"""
    
    def __init__(self, progress_file: str = 'compression_progress.json'):
        """初始化进度管理器"""
        self.progress_file = progress_file
        self.progress_data = {
            'session_id': None,
            'start_time': None,
            'last_update': None,
            'source_directory': None,
            'output_directory': None,
            'total_files': 0,
            'completed_files': [],
            'failed_files': [],
            'skipped_files': [],
            'current_file': None,
            'paused': False,
            'statistics': {
                'total_original_size': 0,
                'total_compressed_size': 0,
                'total_time_spent': 0,
                'average_compression_ratio': 0
            }
        }
        self.lock = threading.Lock()
        self.pause_event = threading.Event()
        self.pause_event.set()  # 默认不暂停
        
    def load_progress(self) -> bool:
        """加载进度文件"""
        try:
            if os.path.exists(self.progress_file):
                with open(self.progress_file, 'r', encoding='utf-8') as f:
                    self.progress_data = json.load(f)
                logger.info(f"已加载进度文件: {self.progress_file}")
                
                # 如果上次是暂停状态，恢复为非暂停
                if self.progress_data.get('paused', False):
                    self.progress_data['paused'] = False
                    self.pause_event.set()
                
                return True
        except Exception as e:
            logger.error(f"加载进度文件失败: {e}")
        return False
    
    def save_progress(self):
        """保存进度到文件"""
        try:
            with self.lock:
                self.progress_data['last_update'] = datetime.now().isoformat()
                with open(self.progress_file, 'w', encoding='utf-8') as f:
                    json.dump(self.progress_data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"保存进度文件失败: {e}")
    
    def start_new_session(self, source_dir: str, output_dir: str, total_files: int):
        """开始新的压缩会话"""
        session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        with self.lock:
            self.progress_data.update({
                'session_id': session_id,
                'start_time': datetime.now().isoformat(),
                'source_directory': source_dir,
                'output_directory': output_dir,
                'total_files': total_files,
                'completed_files': [],
                'failed_files': [],
                'skipped_files': [],
                'current_file': None,
                'paused': False,
                'statistics': {
                    'total_original_size': 0,
                    'total_compressed_size': 0,
                    'total_time_spent': 0,
                    'average_compression_ratio': 0
                }
            })
        
        self.save_progress()
        logger.info(f"开始新会话: {session_id}")
    
    def can_resume(self, source_dir: str, output_dir: str) -> bool:
        """检查是否可以恢复上次的会话"""
        if not self.progress_data.get('session_id'):
            return False
        
        return (self.progress_data.get('source_directory') == source_dir and 
                self.progress_data.get('output_directory') == output_dir)
    
    def get_remaining_files(self, all_files: List[str]) -> List[str]:
        """获取剩余需要处理的文件列表"""
        completed = set(self.progress_data.get('completed_files', []))
        skipped = set(self.progress_data.get('skipped_files', []))
        processed = completed.union(skipped)
        
        remaining = [f for f in all_files if f not in processed]
        return remaining
    
    def mark_file_start(self, file_path: str):
        """标记文件开始处理"""
        with self.lock:
            self.progress_data['current_file'] = file_path
        self.save_progress()
    
    def mark_file_completed(self, file_path: str, original_size: int, compressed_size: int, process_time: float):
        """标记文件完成"""
        with self.lock:
            if file_path not in self.progress_data['completed_files']:
                self.progress_data['completed_files'].append(file_path)
            
            # 更新统计信息
            stats = self.progress_data['statistics']
            stats['total_original_size'] += original_size
            stats['total_compressed_size'] += compressed_size
            stats['total_time_spent'] += process_time
            
            # 计算平均压缩率
            if stats['total_original_size'] > 0:
                stats['average_compression_ratio'] = (1 - stats['total_compressed_size'] / stats['total_original_size']) * 100
            
            self.progress_data['current_file'] = None
        
        self.save_progress()
    
    def mark_file_failed(self, file_path: str, error_msg: str = ""):
        """标记文件失败"""
        with self.lock:
            fail_entry = {
                'file': file_path,
                'error': error_msg,
                'timestamp': datetime.now().isoformat()
            }
            self.progress_data['failed_files'].append(fail_entry)
            self.progress_data['current_file'] = None
        
        self.save_progress()
    
    def mark_file_skipped(self, file_path: str, reason: str = ""):
        """标记文件跳过"""
        with self.lock:
            skip_entry = {
                'file': file_path,
                'reason': reason,
                'timestamp': datetime.now().isoformat()
            }
            self.progress_data['skipped_files'].append(skip_entry)
        
        self.save_progress()
    
    def pause(self):
        """暂停处理"""
        with self.lock:
            self.progress_data['paused'] = True
        self.pause_event.clear()
        self.save_progress()
        logger.info("处理已暂停")
    
    def resume(self):
        """恢复处理"""
        with self.lock:
            self.progress_data['paused'] = False
        self.pause_event.set()
        self.save_progress()
        logger.info("处理已恢复")
    
    def is_paused(self) -> bool:
        """检查是否暂停"""
        return self.progress_data.get('paused', False)
    
    def wait_if_paused(self):
        """如果暂停则等待"""
        self.pause_event.wait()
    
    def get_progress_info(self) -> Dict:
        """获取进度信息"""
        with self.lock:
            completed_count = len(self.progress_data.get('completed_files', []))
            failed_count = len(self.progress_data.get('failed_files', []))
            skipped_count = len(self.progress_data.get('skipped_files', []))
            total_count = self.progress_data.get('total_files', 0)
            
            processed_count = completed_count + failed_count + skipped_count
            remaining_count = total_count - processed_count
            
            progress_percent = (processed_count / total_count * 100) if total_count > 0 else 0
            
            return {
                'session_id': self.progress_data.get('session_id'),
                'start_time': self.progress_data.get('start_time'),
                'total_files': total_count,
                'completed_files': completed_count,
                'failed_files': failed_count,
                'skipped_files': skipped_count,
                'remaining_files': remaining_count,
                'current_file': self.progress_data.get('current_file'),
                'progress_percent': progress_percent,
                'paused': self.progress_data.get('paused', False),
                'statistics': self.progress_data.get('statistics', {})
            }
    
    def print_progress_summary(self):
        """打印进度摘要"""
        info = self.get_progress_info()
        
        print("\n" + "="*60)
        print("压缩进度摘要")
        print("="*60)
        print(f"会话ID: {info['session_id']}")
        print(f"开始时间: {info['start_time']}")
        print(f"总文件数: {info['total_files']}")
        print(f"已完成: {info['completed_files']}")
        print(f"失败: {info['failed_files']}")
        print(f"跳过: {info['skipped_files']}")
        print(f"剩余: {info['remaining_files']}")
        print(f"进度: {info['progress_percent']:.1f}%")
        
        if info['paused']:
            print("状态: 已暂停")
        elif info['current_file']:
            print(f"当前处理: {Path(info['current_file']).name}")
        
        stats = info['statistics']
        if stats.get('total_original_size', 0) > 0:
            print(f"\n统计信息:")
            print(f"原始总大小: {stats['total_original_size'] / (1024**3):.2f}GB")
            print(f"压缩后大小: {stats['total_compressed_size'] / (1024**3):.2f}GB")
            print(f"平均压缩率: {stats['average_compression_ratio']:.1f}%")
            print(f"总耗时: {stats['total_time_spent'] / 3600:.1f}小时")
        
        print("="*60)
    
    def cleanup_progress(self):
        """清理进度文件"""
        try:
            if os.path.exists(self.progress_file):
                os.remove(self.progress_file)
                logger.info("进度文件已清理")
        except Exception as e:
            logger.error(f"清理进度文件失败: {e}")
    
    def export_failed_list(self, output_file: str = 'failed_files.txt'):
        """导出失败文件列表"""
        try:
            failed_files = self.progress_data.get('failed_files', [])
            if failed_files:
                with open(output_file, 'w', encoding='utf-8') as f:
                    f.write("失败的文件列表:\n")
                    f.write("="*50 + "\n")
                    for entry in failed_files:
                        f.write(f"文件: {entry['file']}\n")
                        f.write(f"错误: {entry['error']}\n")
                        f.write(f"时间: {entry['timestamp']}\n")
                        f.write("-"*30 + "\n")
                
                logger.info(f"失败文件列表已导出到: {output_file}")
                return True
        except Exception as e:
            logger.error(f"导出失败文件列表失败: {e}")
        return False
