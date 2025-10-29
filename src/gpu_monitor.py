#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GPU监控工具
用于实时查看GPU使用率，帮助调整压缩参数
"""

import subprocess
import time
import sys
import json

def get_gpu_info():
    """获取GPU信息"""
    try:
        # 获取GPU基本信息
        cmd = ['nvidia-smi', '--query-gpu=index,name,memory.total,memory.used,utilization.gpu,temperature.gpu', '--format=csv,noheader,nounits']
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            lines = result.stdout.strip().split('\n')
            gpus = []
            for line in lines:
                parts = [p.strip() for p in line.split(',')]
                if len(parts) >= 6:
                    gpus.append({
                        'index': int(parts[0]),
                        'name': parts[1],
                        'memory_total': int(parts[2]),
                        'memory_used': int(parts[3]),
                        'utilization': float(parts[4]) if parts[4] != '[N/A]' else 0,
                        'temperature': float(parts[5]) if parts[5] != '[N/A]' else 0
                    })
            return gpus
    except Exception as e:
        print(f"获取GPU信息失败: {e}")
    return []

def monitor_gpu(interval=2, duration=60):
    """监控GPU使用率"""
    print("GPU监控工具 - 按Ctrl+C停止")
    print("=" * 80)
    
    start_time = time.time()
    max_usage = {}
    avg_usage = {}
    samples = {}
    
    try:
        while True:
            gpus = get_gpu_info()
            if not gpus:
                print("未检测到NVIDIA GPU或nvidia-smi不可用")
                break
            
            current_time = time.time()
            elapsed = current_time - start_time
            
            print(f"\n时间: {elapsed:.1f}s")
            print("-" * 80)
            
            for gpu in gpus:
                gpu_id = gpu['index']
                usage = gpu['utilization']
                memory_percent = (gpu['memory_used'] / gpu['memory_total']) * 100
                
                # 统计数据
                if gpu_id not in max_usage:
                    max_usage[gpu_id] = usage
                    avg_usage[gpu_id] = []
                    samples[gpu_id] = 0
                
                max_usage[gpu_id] = max(max_usage[gpu_id], usage)
                avg_usage[gpu_id].append(usage)
                samples[gpu_id] += 1
                
                current_avg = sum(avg_usage[gpu_id]) / len(avg_usage[gpu_id])
                
                print(f"GPU {gpu_id}: {gpu['name']}")
                print(f"  使用率: {usage:5.1f}% (平均: {current_avg:5.1f}%, 最高: {max_usage[gpu_id]:5.1f}%)")
                print(f"  显存:   {memory_percent:5.1f}% ({gpu['memory_used']}MB / {gpu['memory_total']}MB)")
                print(f"  温度:   {gpu['temperature']:5.1f}°C")
                
                # 使用率建议
                if usage > 90:
                    print(f"  建议:   GPU使用率过高，建议设置限制为80%")
                elif usage > 70:
                    print(f"  建议:   GPU使用率较高，建议设置限制为60%")
                elif usage > 50:
                    print(f"  建议:   GPU使用率中等，当前设置50%限制合适")
                else:
                    print(f"  建议:   GPU使用率较低，可以提高限制到70%")
            
            time.sleep(interval)
            
            # 检查是否达到监控时长
            if duration > 0 and elapsed >= duration:
                break
                
    except KeyboardInterrupt:
        print("\n监控已停止")
    
    # 显示统计摘要
    print("\n" + "=" * 80)
    print("监控摘要:")
    for gpu_id in max_usage:
        if avg_usage[gpu_id]:
            final_avg = sum(avg_usage[gpu_id]) / len(avg_usage[gpu_id])
            print(f"GPU {gpu_id}: 平均使用率 {final_avg:.1f}%, 最高使用率 {max_usage[gpu_id]:.1f}%, 采样次数 {samples[gpu_id]}")

def suggest_config():
    """建议配置参数"""
    print("分析当前GPU状态并建议配置参数...")
    
    gpus = get_gpu_info()
    if not gpus:
        print("未检测到NVIDIA GPU")
        return
    
    # 采样几次获取平均使用率
    usage_samples = []
    for _ in range(5):
        gpus = get_gpu_info()
        if gpus:
            usage_samples.append(gpus[0]['utilization'])
        time.sleep(1)
    
    if usage_samples:
        avg_usage = sum(usage_samples) / len(usage_samples)
        
        print(f"\n当前GPU平均使用率: {avg_usage:.1f}%")
        
        # 建议配置
        config_suggestions = {
            "gpu_usage_limit": 50,
            "max_workers": 1,
            "process_priority": "below_normal",
            "pause_between_files": 2.0
        }
        
        if avg_usage < 20:
            config_suggestions.update({
                "gpu_usage_limit": 70,
                "max_workers": 2,
                "process_priority": "normal"
            })
            print("建议: GPU负载较低，可以使用更激进的设置")
        elif avg_usage < 40:
            config_suggestions.update({
                "gpu_usage_limit": 60,
                "max_workers": 1,
                "process_priority": "below_normal"
            })
            print("建议: GPU负载适中，使用平衡的设置")
        else:
            config_suggestions.update({
                "gpu_usage_limit": 40,
                "max_workers": 1,
                "process_priority": "low",
                "pause_between_files": 3.0
            })
            print("建议: GPU负载较高，使用保守的设置")
        
        print("\n建议的config.json设置:")
        print(json.dumps(config_suggestions, indent=2, ensure_ascii=False))

def main():
    """主函数"""
    if len(sys.argv) > 1:
        if sys.argv[1] == 'suggest':
            suggest_config()
            return
        elif sys.argv[1] == 'monitor':
            duration = int(sys.argv[2]) if len(sys.argv) > 2 else 0
            monitor_gpu(duration=duration)
            return
    
    print("GPU监控工具")
    print("用法:")
    print("  python gpu_monitor.py              - 显示当前GPU状态")
    print("  python gpu_monitor.py monitor      - 持续监控GPU")
    print("  python gpu_monitor.py monitor 30   - 监控30秒")
    print("  python gpu_monitor.py suggest      - 建议配置参数")
    print()
    
    # 默认显示当前状态
    gpus = get_gpu_info()
    if gpus:
        print("当前GPU状态:")
        print("-" * 40)
        for gpu in gpus:
            memory_percent = (gpu['memory_used'] / gpu['memory_total']) * 100
            print(f"GPU {gpu['index']}: {gpu['name']}")
            print(f"  使用率: {gpu['utilization']:5.1f}%")
            print(f"  显存:   {memory_percent:5.1f}% ({gpu['memory_used']}MB / {gpu['memory_total']}MB)")
            print(f"  温度:   {gpu['temperature']:5.1f}°C")
            print()
    else:
        print("未检测到NVIDIA GPU或nvidia-smi不可用")

if __name__ == '__main__':
    main()
