#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
交互式视频压缩工具
允许用户选择输入文件夹，自动设置输出文件夹在同一目录
"""

import os
import sys
import json
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
from video_compressor import VideoCompressor
import logging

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

class InteractiveCompressor:
    """交互式压缩器"""
    
    def __init__(self):
        """初始化"""
        self.root = tk.Tk()
        self.root.title("视频压缩工具 - 交互式版本")
        self.root.geometry("600x500")
        
        # 变量
        self.source_dir = tk.StringVar()
        self.output_dir = tk.StringVar()
        self.config = {}
        
        self.setup_ui()
        self.load_default_config()
    
    def setup_ui(self):
        """设置用户界面"""
        # 主框架
        main_frame = tk.Frame(self.root, padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = tk.Label(main_frame, text="视频压缩工具", 
                              font=("Arial", 16, "bold"))
        title_label.pack(pady=(0, 20))
        
        # 源目录选择
        source_frame = tk.Frame(main_frame)
        source_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(source_frame, text="选择要压缩的视频文件夹:", 
                font=("Arial", 10, "bold")).pack(anchor=tk.W)
        
        source_input_frame = tk.Frame(source_frame)
        source_input_frame.pack(fill=tk.X, pady=5)
        
        self.source_entry = tk.Entry(source_input_frame, textvariable=self.source_dir, 
                                    font=("Arial", 10), width=50)
        self.source_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        source_btn = tk.Button(source_input_frame, text="浏览...", 
                              command=self.select_source_folder, width=10)
        source_btn.pack(side=tk.RIGHT, padx=(5, 0))
        
        # 输出目录显示
        output_frame = tk.Frame(main_frame)
        output_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(output_frame, text="压缩后文件保存位置:", 
                font=("Arial", 10, "bold")).pack(anchor=tk.W)
        
        self.output_entry = tk.Entry(output_frame, textvariable=self.output_dir, 
                                    font=("Arial", 10), width=50, state="readonly")
        self.output_entry.pack(fill=tk.X, pady=5)
        
        # 压缩设置
        settings_frame = tk.LabelFrame(main_frame, text="压缩设置", 
                                      font=("Arial", 10, "bold"))
        settings_frame.pack(fill=tk.X, pady=10)
        
        # 编码器选择
        codec_frame = tk.Frame(settings_frame)
        codec_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(codec_frame, text="编码器:").pack(side=tk.LEFT)
        self.codec_var = tk.StringVar(value="hevc_nvenc")
        codec_combo = ttk.Combobox(codec_frame, textvariable=self.codec_var, 
                                  values=["hevc_nvenc", "h264_nvenc"], 
                                  state="readonly", width=15)
        codec_combo.pack(side=tk.LEFT, padx=(10, 0))
        
        # 质量设置
        quality_frame = tk.Frame(settings_frame)
        quality_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(quality_frame, text="质量 (0-51, 越小质量越好):").pack(side=tk.LEFT)
        self.quality_var = tk.StringVar(value="18")
        quality_spin = tk.Spinbox(quality_frame, from_=0, to=51, 
                                 textvariable=self.quality_var, width=10)
        quality_spin.pack(side=tk.LEFT, padx=(10, 0))
        
        # GPU使用率限制
        gpu_frame = tk.Frame(settings_frame)
        gpu_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(gpu_frame, text="GPU使用率限制 (%):").pack(side=tk.LEFT)
        self.gpu_limit_var = tk.StringVar(value="50")
        gpu_spin = tk.Spinbox(gpu_frame, from_=10, to=100, 
                             textvariable=self.gpu_limit_var, width=10)
        gpu_spin.pack(side=tk.LEFT, padx=(10, 0))
        
        # 按钮框架
        button_frame = tk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=20)
        
        # 开始压缩按钮
        self.start_btn = tk.Button(button_frame, text="开始压缩", 
                                  command=self.start_compression, 
                                  bg="#4CAF50", fg="white", 
                                  font=("Arial", 12, "bold"),
                                  height=2)
        self.start_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        # 查看进度按钮
        progress_btn = tk.Button(button_frame, text="查看进度", 
                                command=self.show_progress,
                                bg="#2196F3", fg="white",
                                font=("Arial", 12, "bold"),
                                height=2)
        progress_btn.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(5, 0))
        
        # 状态标签
        self.status_label = tk.Label(main_frame, text="请选择要压缩的视频文件夹", 
                                    fg="blue", font=("Arial", 10))
        self.status_label.pack(pady=10)
        
        # 进度条
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var, 
                                           maximum=100)
        self.progress_bar.pack(fill=tk.X, pady=5)
        
        # 日志显示区域
        log_frame = tk.LabelFrame(main_frame, text="压缩日志", 
                                 font=("Arial", 10, "bold"))
        log_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # 创建文本框和滚动条
        text_frame = tk.Frame(log_frame)
        text_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.log_text = tk.Text(text_frame, height=8, wrap=tk.WORD)
        scrollbar = tk.Scrollbar(text_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def load_default_config(self):
        """加载默认配置"""
        try:
            # 尝试加载新路径的配置
            config_paths = ['config/config.json', 'config.json']
            config_loaded = False
            for path in config_paths:
                if os.path.exists(path):
                    with open(path, 'r', encoding='utf-8') as f:
                        self.config = json.load(f)
                    config_loaded = True
                    break
            if not config_loaded:
                raise FileNotFoundError("未找到配置文件")
        except FileNotFoundError:
            # 使用默认配置
            self.config = {
                "codec": "hevc_nvenc",
                "nvenc_preset": "p7",
                "vbr_quality": 18,
                "aq_strength": 12,
                "lookahead": 32,
                "multipass": True,
                "temporal_aq": True,
                "spatial_aq": True,
                "gpu_id": 0,
                "max_workers": 1,
                "overwrite": False,
                "keep_original": True,
                "audio_codec": "copy",
                "subtitle_codec": "copy",
                "gpu_usage_limit": 50,
                "process_priority": "below_normal",
                "pause_between_files": 2.0,
                "enable_gpu_monitoring": True,
                "adaptive_workers": True
            }
    
    def select_source_folder(self):
        """选择源文件夹"""
        folder = filedialog.askdirectory(
            title="选择要压缩的视频文件夹",
            initialdir=os.path.expanduser("~")
        )
        
        if folder:
            self.source_dir.set(folder)
            # 自动设置输出文件夹在同一目录
            parent_dir = os.path.dirname(folder)
            folder_name = os.path.basename(folder)
            output_folder = os.path.join(parent_dir, f"{folder_name}_compressed")
            self.output_dir.set(output_folder)
            
            # 检查文件夹中是否有视频文件
            video_count = self.count_video_files(folder)
            if video_count > 0:
                self.status_label.config(text=f"找到 {video_count} 个视频文件", fg="green")
                self.start_btn.config(state=tk.NORMAL)
            else:
                self.status_label.config(text="未找到视频文件", fg="red")
                self.start_btn.config(state=tk.DISABLED)
    
    def count_video_files(self, directory):
        """统计视频文件数量"""
        supported_formats = {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v', '.3gp'}
        count = 0
        
        try:
            for root, dirs, files in os.walk(directory):
                for file in files:
                    if Path(file).suffix.lower() in supported_formats:
                        count += 1
        except Exception as e:
            logger.error(f"统计视频文件失败: {e}")
        
        return count
    
    def start_compression(self):
        """开始压缩"""
        if not self.source_dir.get():
            messagebox.showerror("错误", "请先选择要压缩的文件夹")
            return
        
        # 更新配置
        self.config['source_directory'] = self.source_dir.get()
        self.config['output_directory'] = self.output_dir.get()
        self.config['codec'] = self.codec_var.get()
        self.config['vbr_quality'] = int(self.quality_var.get())
        self.config['gpu_usage_limit'] = int(self.gpu_limit_var.get())
        
        # 保存配置到文件
        try:
            os.makedirs('config', exist_ok=True)
            with open('config/config.json', 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=4, ensure_ascii=False)
        except Exception as e:
            logger.error(f"保存配置失败: {e}")
        
        # 禁用开始按钮
        self.start_btn.config(state=tk.DISABLED, text="压缩中...")
        self.status_label.config(text="正在启动压缩...", fg="orange")
        
        # 在新线程中运行压缩
        import threading
        compression_thread = threading.Thread(target=self.run_compression)
        compression_thread.daemon = True
        compression_thread.start()
    
    def run_compression(self):
        """运行压缩（在后台线程中）"""
        try:
            # 重定向日志到GUI
            self.redirect_logs()
            
            # 开始压缩
            self.root.after(0, lambda: self.status_label.config(text="压缩进行中...", fg="orange"))
            
            # 直接调用压缩方法，不使用VideoCompressor类
            self.compress_directory_standalone()
            
            # 压缩完成
            self.root.after(0, lambda: self.status_label.config(text="压缩完成！", fg="green"))
            self.root.after(0, lambda: self.start_btn.config(state=tk.NORMAL, text="开始压缩"))
            
        except Exception as e:
            logger.error(f"压缩过程出错: {e}")
            self.root.after(0, lambda: self.status_label.config(text=f"压缩出错: {e}", fg="red"))
            self.root.after(0, lambda: self.start_btn.config(state=tk.NORMAL, text="开始压缩"))
    
    def compress_directory_standalone(self):
        """独立的目录压缩方法（完全避免信号处理）"""
        import subprocess
        import time
        
        source_dir = self.config['source_directory']
        output_dir = self.config['output_directory']
        
        if not os.path.exists(source_dir):
            logger.error(f"源目录不存在: {source_dir}")
            return
        
        # 检查FFmpeg
        try:
            result = subprocess.run(['ffmpeg', '-version'], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode != 0:
                logger.error("FFmpeg 不可用，请确保已正确安装FFmpeg")
                return
        except Exception as e:
            logger.error(f"FFmpeg 检查失败: {e}")
            return
        
        # 查找视频文件
        supported_formats = {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v', '.3gp'}
        video_files = []
        
        try:
            for root, dirs, files in os.walk(source_dir):
                for file in files:
                    if Path(file).suffix.lower() in supported_formats:
                        video_files.append(os.path.join(root, file))
        except Exception as e:
            logger.error(f"搜索视频文件失败: {e}")
            return
        
        if not video_files:
            logger.info("未找到视频文件")
            return
        
        logger.info(f"找到 {len(video_files)} 个视频文件")
        logger.info(f"开始批量压缩，共 {len(video_files)} 个文件")
        
        successful = 0
        failed = 0
        
        # 确保输出目录存在
        os.makedirs(output_dir, exist_ok=True)
        
        for i, input_path in enumerate(video_files):
            try:
                # 更新进度显示
                progress_percent = (i / len(video_files)) * 100
                self.root.after(0, lambda p=progress_percent: self.progress_var.set(p))
                
                # 生成输出路径
                input_path_obj = Path(input_path)
                source_dir_obj = Path(source_dir)
                output_dir_obj = Path(output_dir)
                
                # 保持相对路径结构
                relative_path = input_path_obj.relative_to(source_dir_obj)
                output_path = output_dir_obj / relative_path
                
                # 修改文件名添加压缩标识
                stem = output_path.stem
                suffix = output_path.suffix
                output_path = output_path.with_name(f"{stem}_compressed{suffix}")
                
                # 检查输出文件是否已存在
                if os.path.exists(output_path) and not self.config.get('overwrite', False):
                    logger.info(f"文件已存在，跳过: {output_path}")
                    successful += 1
                    continue
                
                # 确保输出目录存在
                os.makedirs(os.path.dirname(output_path), exist_ok=True)
                
                # 构建FFmpeg命令
                cmd = self.build_ffmpeg_command(input_path, str(output_path))
                
                logger.info(f"开始压缩: {input_path}")
                logger.info(f"执行命令: {' '.join(cmd)}")
                
                # 执行压缩
                start_time = time.time()
                process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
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
                    
                    successful += 1
                else:
                    logger.error(f"压缩失败: {input_path}")
                    logger.error(f"错误信息: {stderr}")
                    failed += 1
                
                # 文件间暂停
                if i < len(video_files) - 1:  # 不是最后一个文件
                    time.sleep(self.config.get('pause_between_files', 2.0))
                
            except Exception as e:
                logger.error(f"处理文件时出错 {input_path}: {e}")
                failed += 1
        
        # 显示最终统计
        logger.info(f"批量压缩完成！成功: {successful}, 失败: {failed}")
        
        # 更新最终进度
        self.root.after(0, lambda: self.progress_var.set(100))
    
    def build_ffmpeg_command(self, input_path, output_path):
        """构建FFmpeg命令"""
        cmd = ['ffmpeg', '-y', '-i', input_path]
        
        # GPU选择
        if self.config.get('gpu_id', 0) >= 0:
            cmd.extend(['-gpu', str(self.config.get('gpu_id', 0))])
        
        # 编码器选择
        codec = self.config.get('codec', 'hevc_nvenc')
        
        # 视频编码参数
        video_params = [
            '-c:v', codec,
            '-preset', self.config.get('nvenc_preset', 'p7'),
            '-rc', 'vbr',
            '-cq', str(self.config.get('vbr_quality', 18)),
            '-b:v', '0',
            '-maxrate', '0',
            '-bufsize', '0',
            '-rc-lookahead', str(self.config.get('lookahead', 32)),
            '-aq-strength', str(self.config.get('aq_strength', 12)),
        ]
        
        # Spatial AQ
        if self.config.get('spatial_aq', True):
            video_params.extend(['-spatial_aq', '1'])
        
        # Temporal AQ
        if self.config.get('temporal_aq', True):
            video_params.extend(['-temporal_aq', '1'])
        
        # 多遍编码
        if self.config.get('multipass', True):
            video_params.extend(['-multipass', '2'])
        
        cmd.extend(video_params)
        
        # 音频编码
        if self.config.get('audio_codec', 'copy') == 'copy':
            cmd.extend(['-c:a', 'copy'])
        else:
            cmd.extend(['-c:a', 'aac', '-b:a', '128k'])
        
        # 字幕编码
        if self.config.get('subtitle_codec', 'copy') == 'copy':
            cmd.extend(['-c:s', 'copy'])
        
        # 其他参数
        cmd.extend(['-movflags', '+faststart'])
        cmd.append(output_path)
        
        return cmd
    
    def compress_directory_safe(self, compressor):
        """安全的目录压缩方法（无信号处理）"""
        source_dir = compressor.config['source_directory']
        output_dir = compressor.config['output_directory']
        
        if not os.path.exists(source_dir):
            logger.error(f"源目录不存在: {source_dir}")
            return
        
        # 检查系统环境
        if not compressor.check_ffmpeg():
            logger.error("FFmpeg 不可用，请确保已正确安装FFmpeg")
            return
        
        if not compressor.check_nvenc_support():
            logger.error("NVENC 不可用，请确保有NVIDIA显卡并安装最新驱动")
            return
        
        # 查找视频文件
        all_video_files = compressor.find_video_files(source_dir)
        if not all_video_files:
            logger.info("未找到视频文件")
            return
        
        # 开始新的压缩会话
        logger.info("开始新的压缩会话...")
        video_files = all_video_files
        compressor.progress_manager.start_new_session(source_dir, output_dir, len(video_files))
        
        # 开始批量压缩
        logger.info(f"开始批量压缩，共 {len(video_files)} 个文件")
        logger.info(f"GPU使用率限制: {compressor.config.get('gpu_usage_limit', 50)}%")
        logger.info(f"进程优先级: {compressor.config.get('process_priority', 'below_normal')}")
        
        successful = 0
        failed = 0
        
        # 使用单线程处理以避免复杂性
        max_workers = 1
        
        logger.info(f"使用并发数: {max_workers}")
        
        try:
            # 逐个处理文件
            for i, input_path in enumerate(video_files):
                if compressor.shutdown_requested:
                    break
                
                output_path = compressor.get_output_path(input_path)
                
                # 更新进度显示
                progress_percent = (i / len(video_files)) * 100
                self.root.after(0, lambda p=progress_percent: self.progress_var.set(p))
                
                if compressor.compress_video(input_path, output_path):
                    successful += 1
                else:
                    failed += 1
                
                # 定期显示进度
                if (successful + failed) % 5 == 0:  # 每5个文件显示一次进度
                    progress_info = compressor.progress_manager.get_progress_info()
                    if progress_info:
                        logger.info(f"进度: {progress_info['progress_percent']:.1f}% "
                                  f"({progress_info['completed_files']}/{progress_info['total_files']})")
            
        except Exception as e:
            logger.error(f"批量压缩过程出错: {e}")
        
        # 显示最终统计
        compressor.progress_manager.print_progress_summary()
        logger.info(f"批量压缩完成！成功: {successful}, 失败: {failed}")
        
        # 导出失败文件列表
        if failed > 0:
            compressor.progress_manager.export_failed_list()
    
    def redirect_logs(self):
        """重定向日志到GUI"""
        class GUILogHandler(logging.Handler):
            def __init__(self, text_widget):
                super().__init__()
                self.text_widget = text_widget
            
            def emit(self, record):
                msg = self.format(record)
                self.text_widget.after(0, lambda: self.text_widget.insert(tk.END, msg + '\n'))
                self.text_widget.after(0, lambda: self.text_widget.see(tk.END))
        
        # 添加GUI日志处理器
        gui_handler = GUILogHandler(self.log_text)
        gui_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
        logger.addHandler(gui_handler)
    
    def show_progress(self):
        """显示进度"""
        try:
            compressor = VideoCompressor('config/config.json')
            compressor.progress_manager.load_progress()
            compressor.progress_manager.print_progress_summary()
            
            # 在GUI中显示进度信息
            progress_info = compressor.progress_manager.get_progress_info()
            if progress_info:
                progress_text = f"进度: {progress_info['progress_percent']:.1f}% " \
                              f"({progress_info['completed_files']}/{progress_info['total_files']})"
                self.status_label.config(text=progress_text, fg="blue")
                self.progress_var.set(progress_info['progress_percent'])
            else:
                self.status_label.config(text="暂无进度信息", fg="gray")
        except Exception as e:
            messagebox.showerror("错误", f"获取进度失败: {e}")
    
    def run(self):
        """运行GUI"""
        self.root.mainloop()

def main():
    """主函数"""
    try:
        app = InteractiveCompressor()
        app.run()
    except Exception as e:
        logger.error(f"程序运行出错: {e}")
        messagebox.showerror("错误", f"程序运行出错: {e}")

if __name__ == '__main__':
    main()
