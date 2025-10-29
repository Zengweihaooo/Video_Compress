#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从损坏的MP4文件中提取H.264数据
直接解析mdat box提取原始视频流
"""

import os
import sys
import struct


def find_atom_simple_search(file_obj, atom_type, file_size):
    """简单搜索整个文件查找atom"""
    try:
        atom_bytes = atom_type.encode('ascii')
        atoms = []
        chunk_size = 1024 * 1024  # 1MB chunks
        offset = 0
        
        while offset < file_size:
            file_obj.seek(offset)
            chunk = file_obj.read(min(chunk_size, file_size - offset))
            
            # 搜索atom标识
            pos = 0
            while True:
                idx = chunk.find(atom_bytes, pos)
                if idx == -1:
                    break
                
                # 检查前面是否有size字段
                if idx >= 4:
                    check_pos = offset + idx - 4
                    file_obj.seek(check_pos)
                    size_bytes = file_obj.read(4)
                    if len(size_bytes) == 4:
                        size = struct.unpack('>I', size_bytes)[0]
                        if 0 < size < file_size:  # 合理的size
                            atoms.append((check_pos, size))
                            pos = idx + 4
                            continue
                
                pos = idx + 1
            
            offset += chunk_size - 8  # 重叠8字节以避免跨chunk匹配
            
        return atoms
    except Exception as e:
        print(f"搜索atom时出错: {e}")
        return []


def extract_h264_direct_search(file_path, output_path):
    """直接从文件中搜索H.264 NAL单元，不依赖box结构"""
    print("\n直接在文件中搜索H.264 NAL单元...")
    
    file_size = os.path.getsize(file_path)
    chunk_size = 10 * 1024 * 1024  # 10MB chunks
    nal_start_codes = []
    
    try:
        with open(file_path, 'rb') as f:
            offset = 0
            
            while offset < file_size:
                f.seek(offset)
                chunk = f.read(min(chunk_size, file_size - offset))
                
                # 搜索NAL起始码
                pos = 0
                while pos < len(chunk) - 4:
                    if chunk[pos:pos+4] == b'\x00\x00\x00\x01':
                        nal_start_codes.append(offset + pos)
                        pos += 4
                    elif chunk[pos:pos+3] == b'\x00\x00\x01':
                        nal_start_codes.append(offset + pos)
                        pos += 3
                    else:
                        pos += 1
                
                offset += chunk_size
                
                if len(nal_start_codes) > 0:
                    print(f"  已搜索 {offset/(1024*1024):.1f}MB，找到 {len(nal_start_codes)} 个NAL单元...")
                    
                # 如果找到了足够的NAL单元，停止搜索
                if len(nal_start_codes) > 100:
                    break
        
        if len(nal_start_codes) == 0:
            print("[ERROR] 未找到H.264 NAL单元")
            return False
        
        print(f"\n找到 {len(nal_start_codes)} 个NAL单元")
        print("提取NAL单元...")
        
        # 提取NAL单元
        with open(file_path, 'rb') as f_in, open(output_path, 'wb') as f_out:
            for i, start_pos in enumerate(nal_start_codes):
                if i < len(nal_start_codes) - 1:
                    end_pos = nal_start_codes[i + 1]
                else:
                    end_pos = file_size
                
                f_in.seek(start_pos)
                nal_data = f_in.read(end_pos - start_pos)
                
                # 确保起始码格式正确
                if nal_data[:4] == b'\x00\x00\x00\x01':
                    f_out.write(nal_data)
                elif nal_data[:3] == b'\x00\x00\x01':
                    f_out.write(b'\x00\x00\x00\x01' + nal_data[3:])
                else:
                    f_out.write(b'\x00\x00\x00\x01' + nal_data)
                
                if (i + 1) % 100 == 0:
                    print(f"  已提取 {i + 1}/{len(nal_start_codes)} 个NAL单元...")
        
        print(f"\n[SUCCESS] 提取完成！输出文件: {output_path}")
        return True
        
    except Exception as e:
        print(f"[ERROR] 提取失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def extract_h264_from_mdat(file_path, output_path):
    """从mdat box中提取H.264 NAL单元"""
    
    print(f"分析文件: {file_path}")
    
    file_size = os.path.getsize(file_path)
    print(f"文件大小: {file_size / (1024*1024):.2f} MB")
    
    try:
        with open(file_path, 'rb') as f:
            # 查找mdat atoms
            print("\n查找mdat box...")
            mdat_atoms = find_atom_simple_search(f, 'mdat', file_size)
            
            if not mdat_atoms:
                print("[ERROR] 未找到mdat box")
                print("尝试直接在文件中搜索H.264数据...")
                # 如果找不到mdat，直接搜索H.264起始码
                return extract_h264_direct_search(file_path, output_path)
            
            print(f"找到 {len(mdat_atoms)} 个mdat box")
            
            # 读取第一个mdat的内容
            mdat_pos, mdat_size = mdat_atoms[0]
            print(f"mdat位置: {mdat_pos}, 大小: {mdat_size}")
            
            f.seek(mdat_pos + 8)  # 跳过atom头部
            mdat_data = f.read(mdat_size - 8)
            
            print(f"读取了 {len(mdat_data)} 字节的数据")
            
            # 查找H.264 NAL单元起始码 (0x00000001 或 0x000001)
            nal_start_codes = []
            pos = 0
            
            while pos < len(mdat_data) - 4:
                # 查找起始码
                if mdat_data[pos:pos+4] == b'\x00\x00\x00\x01':
                    nal_start_codes.append(pos)
                    pos += 4
                elif mdat_data[pos:pos+3] == b'\x00\x00\x01':
                    nal_start_codes.append(pos)
                    pos += 3
                else:
                    pos += 1
            
            print(f"找到 {len(nal_start_codes)} 个NAL单元")
            
            if len(nal_start_codes) == 0:
                print("[ERROR] 未找到H.264 NAL单元")
                return False
            
            # 提取所有NAL单元
            print("\n提取NAL单元...")
            with open(output_path, 'wb') as out:
                for i, start_pos in enumerate(nal_start_codes):
                    if i < len(nal_start_codes) - 1:
                        end_pos = nal_start_codes[i + 1]
                    else:
                        end_pos = len(mdat_data)
                    
                    nal_data = mdat_data[start_pos:end_pos]
                    
                    # 写入起始码和数据
                    if nal_data[:4] == b'\x00\x00\x00\x01':
                        out.write(nal_data)
                    elif nal_data[:3] == b'\x00\x00\x01':
                        out.write(b'\x00\x00\x00\x01' + nal_data[3:])
                    else:
                        out.write(b'\x00\x00\x00\x01' + nal_data)
                    
                    if (i + 1) % 100 == 0:
                        print(f"  已提取 {i + 1} 个NAL单元...")
            
            print(f"\n[SUCCESS] 提取完成！输出文件: {output_path}")
            print(f"提取的NAL单元数量: {len(nal_start_codes)}")
            
            return True
            
    except Exception as e:
        print(f"[ERROR] 提取失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    if len(sys.argv) < 2:
        print("用法: python extract_from_mdat.py <输入文件> [输出文件]")
        print("\n示例:")
        print('  python extract_from_mdat.py "损坏的.mp4"')
        sys.exit(1)
    
    input_path = sys.argv[1]
    
    if len(sys.argv) > 2:
        output_path = sys.argv[2]
    else:
        output_path = os.path.splitext(input_path)[0] + '.h264'
    
    if not os.path.exists(input_path):
        print(f"[ERROR] 文件不存在: {input_path}")
        sys.exit(1)
    
    success = extract_h264_from_mdat(input_path, output_path)
    
    if success:
        print("\n[SUCCESS] 提取成功！")
        print(f"\n现在可以使用以下命令重新封装:")
        print(f'  ffmpeg -f h264 -r 30 -i "{output_path}" -c:v copy -c:a copy output.mp4')
        sys.exit(0)
    else:
        print("\n[FAILED] 提取失败！")
        sys.exit(1)


if __name__ == '__main__':
    main()

