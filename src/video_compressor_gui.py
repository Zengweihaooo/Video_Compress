#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
视频压缩工具 - 增强版图形界面
支持完整的参数调节和任务管理
"""

import os
import sys
import json
import tkinter as tk
from tkinter import filedialog, messagebox, ttk, scrolledtext
from pathlib import Path
import threading
import logging

# 设置日志
os.makedirs('logs', exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/video_compression.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class VideoCompressorGUI:
    """视频压缩工具GUI"""
    
    def __init__(self):
        """初始化GUI"""
        self.root = tk.Tk()
        self.root.title("视频压缩工具 v2.0")
        self.root.geometry("900x700")
        self.root.resizable(True, True)
        
        # 配置变量
        self.config = {}
        self.compression_thread = None
        self.is_running = False
        
        self.setup_ui()
        self.load_config()
    
    def setup_ui(self):
        """设置用户界面"""
        # 创建主容器
        main_container = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 左侧面板 - 配置区域
        left_panel = ttk.Frame(main_container)
        main_container.add(left_panel, weight=1)
        
        # 右侧面板 - 日志区域
        right_panel = ttk.Frame(main_container)
        main_container.add(right_panel, weight=1)
        
        self.setup_left_panel(left_panel)
        self.setup_right_panel(right_panel)
    
    def setup_left_panel(self, parent):
        """设置左侧配置面板"""
        # 标题
        title = tk.Label(parent, text="视频压缩工具", 
                        font=("Arial", 18, "bold"), 
                        fg="#2196F3")
        title.pack(pady=10)
        
        # 创建Notebook来组织配置项
        notebook = ttk.Notebook(parent)
        notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 基础设置页
        basic_frame = ttk.Frame(notebook)
        notebook.add(basic_frame, text="基础设置")
        self.setup_basic_settings(basic_frame)
        
        # 编码设置页
        codec_frame = ttk.Frame(notebook)
        notebook.add(codec_frame, text="编码设置")
        self.setup_codec_settings(codec_frame)
        
        # 高级设置页
        advanced_frame = ttk.Frame(notebook)
        notebook.add(advanced_frame, text="高级设置")
        self.setup_advanced_settings(advanced_frame)
        
        # 按钮区域
        self.setup_button_area(parent)
    
    def setup_basic_settings(self, parent):
        """设置基础设置页面"""
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 源目录
        ttk.Label(frame, text="源目录:", font=("Arial", 10, "bold")).grid(row=0, column=0, sticky=tk.W, pady=5)
        self.source_dir = tk.StringVar()
        ttk.Entry(frame, textvariable=self.source_dir, width=40).grid(row=0, column=1, sticky=tk.EW, padx=5)
        ttk.Button(frame, text="浏览...", command=self.select_source_dir).grid(row=0, column=2, padx=5)
        
        # 输出目录
        ttk.Label(frame, text="输出目录:", font=("Arial", 10, "bold")).grid(row=1, column=0, sticky=tk.W, pady=5)
        self.output_dir = tk.StringVar()
        ttk.Entry(frame, textvariable=self.output_dir, width=40).grid(row=1, column=1, sticky=tk.EW, padx=5)
        ttk.Button(frame, text="浏览...", command=self.select_output_dir).grid(row=1, column=2, padx=5)
        
        # 视频文件统计
        self.file_count_label = ttk.Label(frame, text="未选择目录", foreground="gray")
        self.file_count_label.grid(row=2, column=0, columnspan=3, pady=5)
        
        frame.columnconfigure(1, weight=1)
    
    def setup_codec_settings(self, parent):
        """设置编码设置页面"""
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        row = 0
        
        # 编码器选择
        ttk.Label(frame, text="编码器:", font=("Arial", 10, "bold")).grid(row=row, column=0, sticky=tk.W, pady=5)
        self.codec_var = tk.StringVar(value="hevc_nvenc")
        codec_combo = ttk.Combobox(frame, textvariable=self.codec_var, 
                                   values=["hevc_nvenc", "h264_nvenc"], 
                                   state="readonly", width=20)
        codec_combo.grid(row=row, column=1, sticky=tk.W, padx=5)
        ttk.Label(frame, text="HEVC体积更小，H.264兼容性更好", 
                 foreground="gray", font=("Arial", 8)).grid(row=row, column=2, sticky=tk.W)
        row += 1
        
        # Preset
        ttk.Label(frame, text="Preset:", font=("Arial", 10, "bold")).grid(row=row, column=0, sticky=tk.W, pady=5)
        self.preset_var = tk.StringVar(value="p7")
        preset_combo = ttk.Combobox(frame, textvariable=self.preset_var, 
                                    values=["p1", "p2", "p3", "p4", "p5", "p6", "p7"], 
                                    state="readonly", width=20)
        preset_combo.grid(row=row, column=1, sticky=tk.W, padx=5)
        ttk.Label(frame, text="P7质量最高，P1速度最快", 
                 foreground="gray", font=("Arial", 8)).grid(row=row, column=2, sticky=tk.W)
        row += 1
        
        # VBR质量
        ttk.Label(frame, text="VBR质量 (CQ):", font=("Arial", 10, "bold")).grid(row=row, column=0, sticky=tk.W, pady=5)
        self.quality_var = tk.StringVar(value="18")
        quality_spin = ttk.Spinbox(frame, from_=0, to=51, textvariable=self.quality_var, width=17)
        quality_spin.grid(row=row, column=1, sticky=tk.W, padx=5)
        ttk.Label(frame, text="数值越小质量越好 (推荐17-19)", 
                 foreground="gray", font=("Arial", 8)).grid(row=row, column=2, sticky=tk.W)
        row += 1
        
        # AQ强度
        ttk.Label(frame, text="AQ强度:", font=("Arial", 10, "bold")).grid(row=row, column=0, sticky=tk.W, pady=5)
        self.aq_strength_var = tk.StringVar(value="12")
        aq_spin = ttk.Spinbox(frame, from_=1, to=15, textvariable=self.aq_strength_var, width=17)
        aq_spin.grid(row=row, column=1, sticky=tk.W, padx=5)
        ttk.Label(frame, text="自适应量化强度 (1-15)", 
                 foreground="gray", font=("Arial", 8)).grid(row=row, column=2, sticky=tk.W)
        row += 1
        
        # Lookahead
        ttk.Label(frame, text="Lookahead:", font=("Arial", 10, "bold")).grid(row=row, column=0, sticky=tk.W, pady=5)
        self.lookahead_var = tk.StringVar(value="32")
        lookahead_spin = ttk.Spinbox(frame, from_=0, to=32, textvariable=self.lookahead_var, width=17)
        lookahead_spin.grid(row=row, column=1, sticky=tk.W, padx=5)
        ttk.Label(frame, text="前瞻帧数", 
                 foreground="gray", font=("Arial", 8)).grid(row=row, column=2, sticky=tk.W)
        row += 1
        
        # 空间AQ
        self.spatial_aq_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(frame, text="启用空间AQ (Spatial AQ)", 
                       variable=self.spatial_aq_var).grid(row=row, column=0, columnspan=2, sticky=tk.W, pady=5)
        row += 1
        
        # 时域AQ
        self.temporal_aq_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(frame, text="启用时域AQ (Temporal AQ)", 
                       variable=self.temporal_aq_var).grid(row=row, column=0, columnspan=2, sticky=tk.W, pady=5)
        row += 1
        
        # 多遍编码
        self.multipass_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(frame, text="启用多遍编码 (Multipass)", 
                       variable=self.multipass_var).grid(row=row, column=0, columnspan=2, sticky=tk.W, pady=5)
        row += 1
    
    def setup_advanced_settings(self, parent):
        """设置高级设置页面"""
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        row = 0
        
        # GPU使用率限制
        ttk.Label(frame, text="GPU使用率限制:", font=("Arial", 10, "bold")).grid(row=row, column=0, sticky=tk.W, pady=5)
        self.gpu_limit_var = tk.StringVar(value="50")
        gpu_spin = ttk.Spinbox(frame, from_=10, to=100, textvariable=self.gpu_limit_var, width=17)
        gpu_spin.grid(row=row, column=1, sticky=tk.W, padx=5)
        ttk.Label(frame, text="%(防止系统卡顿)", 
                 foreground="gray", font=("Arial", 8)).grid(row=row, column=2, sticky=tk.W)
        row += 1
        
        # 进程优先级
        ttk.Label(frame, text="进程优先级:", font=("Arial", 10, "bold")).grid(row=row, column=0, sticky=tk.W, pady=5)
        self.priority_var = tk.StringVar(value="below_normal")
        priority_combo = ttk.Combobox(frame, textvariable=self.priority_var, 
                                     values=["low", "below_normal", "normal", "above_normal", "high"], 
                                     state="readonly", width=17)
        priority_combo.grid(row=row, column=1, sticky=tk.W, padx=5)
        row += 1
        
        # 并发数
        ttk.Label(frame, text="并发数:", font=("Arial", 10, "bold")).grid(row=row, column=0, sticky=tk.W, pady=5)
        self.workers_var = tk.StringVar(value="1")
        workers_spin = ttk.Spinbox(frame, from_=1, to=4, textvariable=self.workers_var, width=17)
        workers_spin.grid(row=row, column=1, sticky=tk.W, padx=5)
        ttk.Label(frame, text="建议设为1避免过载", 
                 foreground="gray", font=("Arial", 8)).grid(row=row, column=2, sticky=tk.W)
        row += 1
        
        # 文件间暂停
        ttk.Label(frame, text="文件间暂停:", font=("Arial", 10, "bold")).grid(row=row, column=0, sticky=tk.W, pady=5)
        self.pause_var = tk.StringVar(value="2.0")
        pause_spin = ttk.Spinbox(frame, from_=0, to=10, increment=0.5, 
                                textvariable=self.pause_var, width=17)
        pause_spin.grid(row=row, column=1, sticky=tk.W, padx=5)
        ttk.Label(frame, text="秒", 
                 foreground="gray", font=("Arial", 8)).grid(row=row, column=2, sticky=tk.W)
        row += 1
        
        # 自适应并发
        self.adaptive_workers_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(frame, text="启用自适应并发", 
                       variable=self.adaptive_workers_var).grid(row=row, column=0, columnspan=2, sticky=tk.W, pady=5)
        row += 1
        
        # GPU监控
        self.gpu_monitoring_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(frame, text="启用GPU监控", 
                       variable=self.gpu_monitoring_var).grid(row=row, column=0, columnspan=2, sticky=tk.W, pady=5)
        row += 1
        
        # 完整性检查
        self.integrity_check_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(frame, text="启用完整性检查", 
                       variable=self.integrity_check_var).grid(row=row, column=0, columnspan=2, sticky=tk.W, pady=5)
        row += 1
        
        # 覆盖已存在文件
        self.overwrite_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(frame, text="覆盖已存在文件", 
                       variable=self.overwrite_var).grid(row=row, column=0, columnspan=2, sticky=tk.W, pady=5)
        row += 1
    
    def setup_button_area(self, parent):
        """设置按钮区域"""
        button_frame = ttk.Frame(parent)
        button_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # 开始按钮
        self.start_btn = tk.Button(button_frame, text="开始压缩", 
                                   command=self.start_compression,
                                   bg="#4CAF50", fg="white", 
                                   font=("Arial", 12, "bold"),
                                   height=2, state=tk.DISABLED)
        self.start_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)
        
        # 暂停按钮
        self.pause_btn = tk.Button(button_frame, text="暂停", 
                                   command=self.pause_compression,
                                   bg="#FF9800", fg="white", 
                                   font=("Arial", 12, "bold"),
                                   height=2, state=tk.DISABLED)
        self.pause_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)
        
        # 查看进度按钮
        self.progress_btn = tk.Button(button_frame, text="查看进度", 
                                      command=self.show_progress,
                                      bg="#2196F3", fg="white", 
                                      font=("Arial", 12, "bold"),
                                      height=2)
        self.progress_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)
        
        # 保存配置按钮
        self.save_btn = tk.Button(button_frame, text="保存配置", 
                                  command=self.save_config,
                                  bg="#9C27B0", fg="white", 
                                  font=("Arial", 12, "bold"),
                                  height=2)
        self.save_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)
    
    def setup_right_panel(self, parent):
        """设置右侧日志面板"""
        # 状态信息
        status_frame = ttk.LabelFrame(parent, text="状态信息")
        status_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.status_label = tk.Label(status_frame, text="就绪", 
                                     font=("Arial", 10), 
                                     fg="green", anchor=tk.W)
        self.status_label.pack(fill=tk.X, padx=5, pady=5)
        
        # 进度条
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(status_frame, variable=self.progress_var, 
                                            maximum=100, length=300)
        self.progress_bar.pack(fill=tk.X, padx=5, pady=5)
        
        # 日志显示
        log_frame = ttk.LabelFrame(parent, text="压缩日志")
        log_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=25, wrap=tk.WORD,
                                                  font=("Consolas", 9))
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
    
    def select_source_dir(self):
        """选择源目录"""
        folder = filedialog.askdirectory(title="选择要压缩的视频文件夹")
        if folder:
            self.source_dir.set(folder)
            # 自动设置输出目录
            parent_dir = os.path.dirname(folder)
            folder_name = os.path.basename(folder)
            output_folder = os.path.join(parent_dir, f"{folder_name}_compressed")
            self.output_dir.set(output_folder)
            
            # 统计视频文件
            count = self.count_video_files(folder)
            if count > 0:
                self.file_count_label.config(text=f"找到 {count} 个视频文件", foreground="green")
                self.start_btn.config(state=tk.NORMAL)
            else:
                self.file_count_label.config(text="未找到视频文件", foreground="red")
                self.start_btn.config(state=tk.DISABLED)
    
    def select_output_dir(self):
        """选择输出目录"""
        folder = filedialog.askdirectory(title="选择输出文件夹")
        if folder:
            self.output_dir.set(folder)
    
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
    
    def load_config(self):
        """加载配置"""
        try:
            config_paths = ['config/config.json', 'config.json']
            for path in config_paths:
                if os.path.exists(path):
                    with open(path, 'r', encoding='utf-8') as f:
                        self.config = json.load(f)
                    
                    # 更新GUI控件
                    self.source_dir.set(self.config.get('source_directory', ''))
                    self.output_dir.set(self.config.get('output_directory', ''))
                    self.codec_var.set(self.config.get('codec', 'hevc_nvenc'))
                    self.preset_var.set(self.config.get('nvenc_preset', 'p7'))
                    self.quality_var.set(str(self.config.get('vbr_quality', 18)))
                    self.aq_strength_var.set(str(self.config.get('aq_strength', 12)))
                    self.lookahead_var.set(str(self.config.get('lookahead', 32)))
                    self.spatial_aq_var.set(self.config.get('spatial_aq', True))
                    self.temporal_aq_var.set(self.config.get('temporal_aq', True))
                    self.multipass_var.set(self.config.get('multipass', True))
                    self.gpu_limit_var.set(str(self.config.get('gpu_usage_limit', 50)))
                    self.priority_var.set(self.config.get('process_priority', 'below_normal'))
                    self.workers_var.set(str(self.config.get('max_workers', 1)))
                    self.pause_var.set(str(self.config.get('pause_between_files', 2.0)))
                    self.adaptive_workers_var.set(self.config.get('adaptive_workers', True))
                    self.gpu_monitoring_var.set(self.config.get('enable_gpu_monitoring', True))
                    self.integrity_check_var.set(self.config.get('enable_integrity_check', True))
                    self.overwrite_var.set(self.config.get('overwrite', False))
                    
                    break
        except Exception as e:
            logger.error(f"加载配置失败: {e}")
            self.log_message(f"加载配置失败: {e}")
    
    def save_config(self):
        """保存配置"""
        try:
            os.makedirs('config', exist_ok=True)
            
            self.config.update({
                'source_directory': self.source_dir.get(),
                'output_directory': self.output_dir.get(),
                'codec': self.codec_var.get(),
                'nvenc_preset': self.preset_var.get(),
                'vbr_quality': int(self.quality_var.get()),
                'aq_strength': int(self.aq_strength_var.get()),
                'lookahead': int(self.lookahead_var.get()),
                'spatial_aq': self.spatial_aq_var.get(),
                'temporal_aq': self.temporal_aq_var.get(),
                'multipass': self.multipass_var.get(),
                'gpu_usage_limit': int(self.gpu_limit_var.get()),
                'process_priority': self.priority_var.get(),
                'max_workers': int(self.workers_var.get()),
                'pause_between_files': float(self.pause_var.get()),
                'adaptive_workers': self.adaptive_workers_var.get(),
                'enable_gpu_monitoring': self.gpu_monitoring_var.get(),
                'enable_integrity_check': self.integrity_check_var.get(),
                'overwrite': self.overwrite_var.get(),
            })
            
            with open('config/config.json', 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=4, ensure_ascii=False)
            
            messagebox.showinfo("成功", "配置已保存！")
            self.log_message("配置已保存到 config/config.json")
        except Exception as e:
            logger.error(f"保存配置失败: {e}")
            messagebox.showerror("错误", f"保存配置失败: {e}")
    
    def start_compression(self):
        """开始压缩"""
        if not self.source_dir.get():
            messagebox.showerror("错误", "请先选择源目录")
            return
        
        if not self.output_dir.get():
            messagebox.showerror("错误", "请先选择输出目录")
            return
        
        if self.is_running:
            messagebox.showwarning("警告", "压缩任务正在运行中")
            return
        
        # 保存配置
        self.save_config()
        
        # 更新UI状态
        self.is_running = True
        self.start_btn.config(state=tk.DISABLED, text="运行中...")
        self.pause_btn.config(state=tk.NORMAL)
        self.status_label.config(text="正在压缩...", fg="orange")
        
        # 在新线程中运行压缩
        self.compression_thread = threading.Thread(target=self.run_compression)
        self.compression_thread.daemon = True
        self.compression_thread.start()
    
    def run_compression(self):
        """运行压缩（在后台线程中）"""
        try:
            # 调用命令行工具
            import subprocess
            cmd = [sys.executable, 'src/video_compressor.py']
            
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, 
                                     stderr=subprocess.STDOUT, 
                                     text=True, bufsize=1)
            
            # 实时读取输出
            for line in iter(process.stdout.readline, ''):
                if line:
                    self.root.after(0, lambda l=line: self.log_message(l.strip()))
            
            process.wait()
            
            # 压缩完成
            self.root.after(0, self.compression_finished)
            
        except Exception as e:
            logger.error(f"压缩过程出错: {e}")
            self.root.after(0, lambda: self.log_message(f"错误: {e}"))
            self.root.after(0, self.compression_finished)
    
    def compression_finished(self):
        """压缩完成"""
        self.is_running = False
        self.start_btn.config(state=tk.NORMAL, text="开始压缩")
        self.pause_btn.config(state=tk.DISABLED)
        self.status_label.config(text="压缩完成！", fg="green")
        self.progress_var.set(100)
        messagebox.showinfo("完成", "压缩任务已完成！")
    
    def pause_compression(self):
        """暂停压缩"""
        messagebox.showinfo("提示", "请使用Ctrl+C在命令行中暂停，进度会自动保存")
    
    def show_progress(self):
        """显示进度"""
        try:
            from progress_manager import ProgressManager
            pm = ProgressManager()
            pm.load_progress()
            progress_info = pm.get_progress_info()
            
            if progress_info:
                self.log_message(f"进度: {progress_info['progress_percent']:.1f}%")
                self.log_message(f"已完成: {progress_info['completed_files']}/{progress_info['total_files']}")
                self.progress_var.set(progress_info['progress_percent'])
            else:
                self.log_message("暂无进度信息")
        except Exception as e:
            logger.error(f"获取进度失败: {e}")
            self.log_message(f"获取进度失败: {e}")
    
    def log_message(self, message):
        """添加日志消息"""
        self.log_text.insert(tk.END, message + '\n')
        self.log_text.see(tk.END)
    
    def run(self):
        """运行GUI"""
        self.root.mainloop()


def main():
    """主函数"""
    try:
        app = VideoCompressorGUI()
        app.run()
    except Exception as e:
        logger.error(f"程序运行出错: {e}")
        messagebox.showerror("错误", f"程序运行出错: {e}")


if __name__ == '__main__':
    main()

