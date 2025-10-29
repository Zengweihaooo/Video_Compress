#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
压缩控制器
提供交互式界面来控制视频压缩过程，支持暂停、恢复、查看进度等
"""

import os
import sys
import time
import threading
import subprocess
from pathlib import Path
from progress_manager import ProgressManager
import json

class CompressionController:
    """压缩控制器"""
    
    def __init__(self):
        """初始化控制器"""
        self.progress_manager = ProgressManager()
        self.compression_process = None
        self.monitoring = False
        
    def show_menu(self):
        """显示主菜单"""
        print("\n" + "="*60)
        print("           视频压缩控制器")
        print("="*60)
        print("1. 开始新的压缩任务")
        print("2. 恢复上次的压缩任务")
        print("3. 查看当前进度")
        print("4. 暂停当前任务")
        print("5. 恢复当前任务")
        print("6. 导出失败文件列表")
        print("7. 清理进度文件")
        print("8. 监控GPU使用率")
        print("9. 配置设置")
        print("0. 退出")
        print("="*60)
    
    def start_new_compression(self):
        """开始新的压缩任务"""
        print("\n开始新的压缩任务...")
        
        # 检查是否有未完成的任务
        self.progress_manager.load_progress()
        if self.progress_manager.progress_data.get('session_id'):
            print("检测到未完成的任务！")
            choice = input("是否继续上次的任务？(y/N): ").lower().strip()
            if choice in ['y', 'yes']:
                self.resume_compression()
                return
        
        # 启动新的压缩进程
        try:
            cmd = [sys.executable, 'video_compressor.py']
            self.compression_process = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, 
                text=True, bufsize=1, universal_newlines=True
            )
            
            print("压缩任务已启动！")
            print("提示：按 Ctrl+C 可以暂停任务")
            
            # 监控进程输出
            self.monitor_compression_output()
            
        except Exception as e:
            print(f"启动压缩任务失败: {e}")
    
    def resume_compression(self):
        """恢复压缩任务"""
        print("\n恢复压缩任务...")
        
        try:
            cmd = [sys.executable, 'video_compressor.py', '--resume']
            self.compression_process = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, bufsize=1, universal_newlines=True
            )
            
            print("压缩任务已恢复！")
            print("提示：按 Ctrl+C 可以暂停任务")
            
            # 监控进程输出
            self.monitor_compression_output()
            
        except Exception as e:
            print(f"恢复压缩任务失败: {e}")
    
    def monitor_compression_output(self):
        """监控压缩进程输出"""
        try:
            while True:
                output = self.compression_process.stdout.readline()
                if output == '' and self.compression_process.poll() is not None:
                    break
                if output:
                    print(output.strip())
                
                # 定期显示进度
                if self.compression_process.poll() is None:
                    time.sleep(0.1)
            
            # 进程结束
            return_code = self.compression_process.poll()
            if return_code == 0:
                print("\n✅ 压缩任务完成！")
            else:
                print(f"\n❌ 压缩任务异常结束，返回码: {return_code}")
                
        except KeyboardInterrupt:
            print("\n⏸️ 用户中断，正在优雅退出...")
            if self.compression_process:
                self.compression_process.terminate()
                self.compression_process.wait()
    
    def show_progress(self):
        """显示当前进度"""
        print("\n查看当前进度...")
        self.progress_manager.load_progress()
        self.progress_manager.print_progress_summary()
    
    def pause_compression(self):
        """暂停压缩"""
        if self.compression_process and self.compression_process.poll() is None:
            print("\n⏸️ 正在暂停压缩任务...")
            self.compression_process.terminate()
            self.compression_process.wait()
            print("压缩任务已暂停，进度已保存")
        else:
            print("没有正在运行的压缩任务")
    
    def resume_current_task(self):
        """恢复当前任务"""
        if self.compression_process and self.compression_process.poll() is None:
            print("压缩任务正在运行中")
        else:
            self.resume_compression()
    
    def export_failed_files(self):
        """导出失败文件列表"""
        print("\n导出失败文件列表...")
        filename = input("输入文件名 (默认: failed_files.txt): ").strip()
        if not filename:
            filename = "failed_files.txt"
        
        self.progress_manager.load_progress()
        if self.progress_manager.export_failed_list(filename):
            print(f"✅ 失败文件列表已导出到: {filename}")
        else:
            print("没有失败的文件或导出失败")
    
    def cleanup_progress(self):
        """清理进度文件"""
        print("\n清理进度文件...")
        confirm = input("确定要清理进度文件吗？这将删除所有保存的进度信息！(y/N): ").lower().strip()
        if confirm in ['y', 'yes']:
            self.progress_manager.cleanup_progress()
            print("✅ 进度文件已清理")
        else:
            print("操作已取消")
    
    def monitor_gpu(self):
        """监控GPU使用率"""
        print("\n启动GPU监控...")
        try:
            subprocess.run([sys.executable, 'gpu_monitor.py', 'monitor'], check=True)
        except subprocess.CalledProcessError:
            print("启动GPU监控失败")
        except KeyboardInterrupt:
            print("GPU监控已停止")
    
    def configure_settings(self):
        """配置设置"""
        print("\n配置设置...")
        config_file = 'config.json'
        
        if os.path.exists(config_file):
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
        else:
            print("配置文件不存在")
            return
        
        print("\n当前配置:")
        print("-" * 40)
        print(f"源目录: {config.get('source_directory', 'N/A')}")
        print(f"输出目录: {config.get('output_directory', 'N/A')}")
        print(f"GPU使用率限制: {config.get('gpu_usage_limit', 50)}%")
        print(f"进程优先级: {config.get('process_priority', 'below_normal')}")
        print(f"并发数: {config.get('max_workers', 1)}")
        print(f"编码器: {config.get('codec', 'hevc_nvenc')}")
        print(f"NVENC预设: {config.get('nvenc_preset', 'p7')}")
        print(f"VBR质量: {config.get('vbr_quality', 18)}")
        
        print("\n修改选项:")
        print("1. 修改GPU使用率限制")
        print("2. 修改并发数")
        print("3. 修改进程优先级")
        print("4. 修改源目录")
        print("5. 修改输出目录")
        print("6. 修改编码器 (H.264/HEVC)")
        print("7. 修改VBR质量")
        print("0. 返回主菜单")
        
        choice = input("\n选择要修改的选项: ").strip()
        
        if choice == '1':
            try:
                limit = int(input(f"输入新的GPU使用率限制 (1-100, 当前: {config.get('gpu_usage_limit', 50)}): "))
                if 1 <= limit <= 100:
                    config['gpu_usage_limit'] = limit
                    print(f"✅ GPU使用率限制已设置为: {limit}%")
                else:
                    print("❌ 无效的数值范围")
                    return
            except ValueError:
                print("❌ 无效的数值")
                return
        
        elif choice == '2':
            try:
                workers = int(input(f"输入新的并发数 (1-4, 当前: {config.get('max_workers', 1)}): "))
                if 1 <= workers <= 4:
                    config['max_workers'] = workers
                    print(f"✅ 并发数已设置为: {workers}")
                else:
                    print("❌ 无效的数值范围")
                    return
            except ValueError:
                print("❌ 无效的数值")
                return
        
        elif choice == '3':
            priorities = ['low', 'below_normal', 'normal', 'above_normal', 'high']
            print("可选优先级:")
            for i, p in enumerate(priorities, 1):
                print(f"{i}. {p}")
            
            try:
                p_choice = int(input("选择优先级: ")) - 1
                if 0 <= p_choice < len(priorities):
                    config['process_priority'] = priorities[p_choice]
                    print(f"✅ 进程优先级已设置为: {priorities[p_choice]}")
                else:
                    print("❌ 无效的选择")
                    return
            except ValueError:
                print("❌ 无效的数值")
                return
        
        elif choice == '4':
            new_dir = input(f"输入新的源目录 (当前: {config.get('source_directory', 'N/A')}): ").strip()
            if new_dir and os.path.exists(new_dir):
                config['source_directory'] = new_dir
                print(f"✅ 源目录已设置为: {new_dir}")
            elif new_dir:
                print("❌ 目录不存在")
                return
            else:
                print("操作已取消")
                return
        
        elif choice == '5':
            new_dir = input(f"输入新的输出目录 (当前: {config.get('output_directory', 'N/A')}): ").strip()
            if new_dir:
                config['output_directory'] = new_dir
                print(f"✅ 输出目录已设置为: {new_dir}")
            else:
                print("操作已取消")
                return
        
        elif choice == '6':
            codecs = ['hevc_nvenc', 'h264_nvenc']
            print("可选编码器:")
            print("1. hevc_nvenc (HEVC/H.265 - 推荐，体积更小)")
            print("2. h264_nvenc (H.264 - 兼容性更好)")
            
            try:
                c_choice = int(input("选择编码器: ")) - 1
                if 0 <= c_choice < len(codecs):
                    config['codec'] = codecs[c_choice]
                    # 根据编码器调整推荐质量
                    if codecs[c_choice] == 'hevc_nvenc':
                        config['vbr_quality'] = 18
                        config['aq_strength'] = 12
                        print(f"✅ 编码器已设置为: {codecs[c_choice]} (HEVC)")
                        print("  同时调整质量参数为HEVC推荐值: CQ=18, AQ=12")
                    else:
                        config['vbr_quality'] = 17
                        config['aq_strength'] = 15
                        print(f"✅ 编码器已设置为: {codecs[c_choice]} (H.264)")
                        print("  同时调整质量参数为H.264推荐值: CQ=17, AQ=15")
                else:
                    print("❌ 无效的选择")
                    return
            except ValueError:
                print("❌ 无效的数值")
                return
        
        elif choice == '7':
            current_codec = config.get('codec', 'hevc_nvenc')
            if current_codec == 'hevc_nvenc':
                recommended = "17-19 (HEVC推荐)"
            else:
                recommended = "16-18 (H.264推荐)"
            
            try:
                quality = int(input(f"输入新的VBR质量 (0-51, {recommended}, 当前: {config.get('vbr_quality', 18)}): "))
                if 0 <= quality <= 51:
                    config['vbr_quality'] = quality
                    print(f"✅ VBR质量已设置为: {quality}")
                else:
                    print("❌ 无效的数值范围")
                    return
            except ValueError:
                print("❌ 无效的数值")
                return
        
        elif choice == '0':
            return
        
        else:
            print("❌ 无效的选择")
            return
        
        # 保存配置
        try:
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            print("✅ 配置已保存")
        except Exception as e:
            print(f"❌ 保存配置失败: {e}")
    
    def run(self):
        """运行控制器"""
        print("欢迎使用视频压缩控制器！")
        
        while True:
            self.show_menu()
            choice = input("\n请选择操作 (0-9): ").strip()
            
            if choice == '1':
                self.start_new_compression()
            elif choice == '2':
                self.resume_compression()
            elif choice == '3':
                self.show_progress()
            elif choice == '4':
                self.pause_compression()
            elif choice == '5':
                self.resume_current_task()
            elif choice == '6':
                self.export_failed_files()
            elif choice == '7':
                self.cleanup_progress()
            elif choice == '8':
                self.monitor_gpu()
            elif choice == '9':
                self.configure_settings()
            elif choice == '0':
                print("再见！")
                if self.compression_process and self.compression_process.poll() is None:
                    print("正在停止压缩任务...")
                    self.compression_process.terminate()
                    self.compression_process.wait()
                break
            else:
                print("❌ 无效的选择，请重试")
            
            input("\n按回车键继续...")

def main():
    """主函数"""
    try:
        controller = CompressionController()
        controller.run()
    except KeyboardInterrupt:
        print("\n\n用户中断，退出程序")
    except Exception as e:
        print(f"\n程序出错: {e}")

if __name__ == '__main__':
    main()
