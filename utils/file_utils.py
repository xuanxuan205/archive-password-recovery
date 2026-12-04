import os
import zipfile
import struct
import time
import hashlib

def detect_file_type(file_path):
    file_path = str(file_path)
    if not os.path.exists(file_path):
        return "unknown"

    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".zip":
        return "zip"
    elif ext == ".rar":
        return "rar"
    elif ext == ".7z":
        return "7z"
    elif ext in [".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx"]:
        if ext.endswith("x"):
            return "office"
        else:
            return "office"
    elif ext == ".pdf":
        return "pdf"

    try:
        with open(file_path, 'rb') as f:
            header = f.read(8)

            if header.startswith(b'\x50\x4b\x03\x04') or \
               header.startswith(b'\x50\x4b\x05\x06') or \
               header.startswith(b'\x50\x4b\x07\x08'):
                return "zip"
            elif header.startswith(b'Rar!\x1a\x07\x00') or header.startswith(b'Rar!\x1a\x07\x01\x00'):
                return "rar"
            elif header.startswith(b'\x37\x7a\xbc\xaf\x27\x1c'):
                return "7z"
            elif header.startswith(b'%PDF-'):
                return "pdf"
            elif header.startswith(b'\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1'):
                return "office"

    except Exception:
        pass

    return "unknown"

def analyze_file_metadata(file_path):
    metadata = {
        "is_encrypted": False, 
        "file_size": 0, 
        "num_files": 0, 
        "notes": "",
        "file_type": "unknown",
        "encryption_method": "未知",
        "compression_method": "未知",
        "file_list": []
    }
    file_path = str(file_path)

    if not os.path.exists(file_path):
        return metadata

    metadata["file_size"] = os.path.getsize(file_path)
    file_type = detect_file_type(file_path)
    metadata["file_type"] = file_type

    if file_type == "zip":
        try:
            with zipfile.ZipFile(file_path, 'r') as zf:
                file_list = zf.namelist()
                metadata["num_files"] = len(file_list)
                metadata["file_list"] = file_list[:10]
                metadata["notes"] = zf.comment.decode('utf-8', errors='ignore') if zf.comment else ""
                
                encrypted_count = 0
                for info in zf.infolist():
                    if info.flag_bits & 0x1:
                        metadata["is_encrypted"] = True
                        encrypted_count += 1
                        if info.flag_bits & 0x40:
                            metadata["encryption_method"] = "AES"
                        else:
                            metadata["encryption_method"] = "ZIP传统加密"
                
                if encrypted_count > 0:
                    metadata["encrypted_files_count"] = encrypted_count
                    metadata["encryption_method"] = metadata.get("encryption_method", "ZIP传统加密")
                
                if zf.namelist():
                    first_file = zf.getinfo(zf.namelist()[0])
                    compression_map = {
                        zipfile.ZIP_STORED: "无压缩",
                        zipfile.ZIP_DEFLATED: "Deflate",
                        zipfile.ZIP_BZIP2: "BZIP2",
                        zipfile.ZIP_LZMA: "LZMA"
                    }
                    metadata["compression_method"] = compression_map.get(first_file.compress_type, "未知")
                    
        except zipfile.BadZipFile:
            metadata["is_encrypted"] = True
            metadata["encryption_method"] = "可能加密"
        except RuntimeError as e:
            if "password" in str(e).lower() or "encrypted" in str(e).lower():
                metadata["is_encrypted"] = True
                metadata["encryption_method"] = "密码保护"
        except Exception as e:
            if "password" in str(e).lower() or "encrypted" in str(e).lower():
                metadata["is_encrypted"] = True
                metadata["encryption_method"] = "需要密码"
    
    elif file_type == "rar":
        try:
            import rarfile
            
            file_size = os.path.getsize(file_path)
            
            try:
                with rarfile.RarFile(file_path) as rf:
                    namelist = rf.namelist()
                    metadata["num_files"] = len(namelist)
                    metadata["file_list"] = namelist[:10]
                    metadata["notes"] = rf.comment if rf.comment else ""
                    
                    if len(namelist) == 0:
                        if file_size > 100 * 1024:
                            metadata["is_encrypted"] = True
                            metadata["encryption_method"] = "RAR加密（文件名加密）"
                        elif file_size > 0:
                            metadata["is_encrypted"] = True
                            metadata["encryption_method"] = "RAR加密（文件列表无法读取）"
                    else:
                        for info in rf.infolist():
                            if hasattr(info, 'password_required') and info.password_required:
                                metadata["is_encrypted"] = True
                                metadata["encryption_method"] = "RAR加密"
                                break
                        
                        if not metadata["is_encrypted"]:
                            test_file = namelist[0]
                            try:
                                rf.read(test_file)
                            except Exception as e:
                                error_msg = str(e).lower()
                                if "password" in error_msg or "encrypted" in error_msg or "wrong password" in error_msg:
                                    metadata["is_encrypted"] = True
                                    metadata["encryption_method"] = "RAR加密"
                                
            except Exception as e:
                error_msg = str(e).lower()
                if "password" in error_msg or "encrypted" in error_msg or "need password" in error_msg:
                    metadata["is_encrypted"] = True
                    metadata["encryption_method"] = "RAR加密"
                else:
                    with open(file_path, 'rb') as f:
                        header = f.read(512)
                        
                        if header[:7] == b'Rar!\x1a\x07\x00':
                            offset = 7
                            while offset + 7 < len(header):
                                block_type = struct.unpack('<H', header[offset:offset+2])[0]
                                block_size = struct.unpack('<I', header[offset+2:offset+6])[0]
                                
                                if block_type == 0x24:
                                    metadata["is_encrypted"] = True
                                    metadata["encryption_method"] = "RAR 5.0 AES加密"
                                    break
                                
                                offset += block_size
                        
                        elif header[:6] == b'Rar!\x1a\x07':
                            if len(header) >= 14:
                                block_type = struct.unpack('<H', header[10:12])[0]
                                block_flags = struct.unpack('<H', header[12:14])[0]
                                
                                if block_type == 0x73 or block_type == 0x3C73:
                                    if block_flags & 0x0080 or block_flags & 0x1000:
                                        metadata["is_encrypted"] = True
                                        metadata["encryption_method"] = "RAR 4.x加密"
                                
                                offset = 6 + struct.unpack('<H', header[6:8])[0]
                                while offset + 15 < len(header) and offset < 512:
                                    b_type = struct.unpack('<H', header[offset+10:offset+12])[0]
                                    b_flags = struct.unpack('<H', header[offset+12:offset+14])[0]
                                    
                                    if b_type == 0x73 or b_type == 0x3C73:
                                        if b_flags & 0x0080 or b_flags & 0x1000:
                                            metadata["is_encrypted"] = True
                                            metadata["encryption_method"] = "RAR 4.x加密"
                                            break
                                    
                                    offset += struct.unpack('<H', header[offset+6:offset+8])[0]
                                
                        if not metadata["is_encrypted"] and file_size > 100 * 1024:
                            metadata["is_encrypted"] = True
                            metadata["encryption_method"] = "RAR加密（文件名加密）"
                            
        except ImportError:
            file_size = os.path.getsize(file_path)
            try:
                with open(file_path, 'rb') as f:
                    header = f.read(512)
                    
                    if header[:7] == b'Rar!\x1a\x07\x00':
                        offset = 7
                        while offset + 7 < len(header):
                            block_type = struct.unpack('<H', header[offset:offset+2])[0]
                            block_size = struct.unpack('<I', header[offset+2:offset+6])[0]
                            
                            if block_type == 0x24:
                                metadata["is_encrypted"] = True
                                metadata["encryption_method"] = "RAR 5.0 AES加密"
                                break
                            
                            offset += block_size
                    
                    elif header[:6] == b'Rar!\x1a\x07':
                        if len(header) >= 14:
                            block_flags = struct.unpack('<H', header[12:14])[0]
                            if block_flags & 0x0080 or block_flags & 0x1000:
                                metadata["is_encrypted"] = True
                                metadata["encryption_method"] = "RAR 4.x加密"
                        
                        if not metadata["is_encrypted"] and file_size > 100 * 1024:
                            metadata["is_encrypted"] = True
                            metadata["encryption_method"] = "RAR加密（文件名加密）"
                            
            except Exception as header_e:
                pass
    
    elif file_type == "7z":
        try:
            import py7zr
            import tempfile
            import shutil
            import io
            
            try:
                with py7zr.SevenZipFile(file_path, mode='r') as archive:
                    files = archive.getnames()
                    metadata["num_files"] = len(files)
                    metadata["file_list"] = files[:10]
                    
                    if files:
                        test_file = files[0]
                        temp_dir = None
                        extraction_failed = False
                        
                        try:
                            try:
                                archive.readall()
                            except Exception as readall_e:
                                extraction_failed = True
                                error_msg = str(readall_e).lower()
                                error_type = type(readall_e).__name__.lower()
                                error_repr = repr(readall_e).lower()
                                
                                password_keywords = [
                                    "password", "wrong password", "password required",
                                    "bad password", "incorrect password", "need password",
                                    "password is", "decrypt", "encrypted", "aes", "cipher"
                                ]
                                if any(keyword in error_msg for keyword in password_keywords) or \
                                   any(keyword in error_type for keyword in password_keywords) or \
                                   any(keyword in error_repr for keyword in password_keywords):
                                    metadata["is_encrypted"] = True
                                    metadata["encryption_method"] = "7Z AES加密"
                            
                            if not extraction_failed and not metadata["is_encrypted"]:
                                temp_dir = tempfile.mkdtemp()
                                try:
                                    archive.extract(path=temp_dir, targets=[test_file])
                                    extracted_path = os.path.join(temp_dir, test_file)
                                    if not os.path.exists(extracted_path) or os.path.getsize(extracted_path) == 0:
                                        pass
                                except Exception as extract_e:
                                    error_msg = str(extract_e).lower()
                                    error_type = type(extract_e).__name__.lower()
                                    error_repr = repr(extract_e).lower()
                                    
                                    password_keywords = [
                                        "password", "wrong password", "password required",
                                        "bad password", "incorrect password", "need password",
                                        "password is", "decrypt", "encrypted", "aes", "cipher"
                                    ]
                                    
                                    if any(keyword in error_msg for keyword in password_keywords) or \
                                       any(keyword in error_type for keyword in password_keywords) or \
                                       any(keyword in error_repr for keyword in password_keywords):
                                        metadata["is_encrypted"] = True
                                        metadata["encryption_method"] = "7Z AES加密"
                        finally:
                            if temp_dir and os.path.exists(temp_dir):
                                try:
                                    shutil.rmtree(temp_dir)
                                except:
                                    pass
            except py7zr.Bad7zFile:
                metadata.setdefault("encryption_method", "可能损坏或不支持的7Z格式")
            except Exception as open_e:
                error_msg = str(open_e).lower()
                error_type = type(open_e).__name__.lower()
                error_repr = repr(open_e).lower()
                
                password_keywords = [
                    "password", "wrong password", "password required",
                    "bad password", "incorrect password", "need password",
                    "password is", "decrypt", "encrypted", "aes"
                ]
                
                if any(keyword in error_msg for keyword in password_keywords) or \
                   any(keyword in error_type for keyword in password_keywords) or \
                   any(keyword in error_repr for keyword in password_keywords):
                    metadata["is_encrypted"] = True
                    metadata["encryption_method"] = "7Z AES加密"
        except ImportError:
            pass
        except Exception as e:
            error_msg = str(e).lower()
            error_type = type(e).__name__.lower()
            error_repr = repr(e).lower()
            
            password_keywords = ["password", "decrypt", "encrypted", "aes"]
            if any(keyword in error_msg for keyword in password_keywords) or \
               any(keyword in error_type for keyword in password_keywords) or \
               any(keyword in error_repr for keyword in password_keywords):
                metadata["is_encrypted"] = True
                metadata["encryption_method"] = "7Z加密"
    
    elif file_type == "office":
        try:
            ext = os.path.splitext(file_path)[1].lower()
            if ext.endswith('x'):
                try:
                    with zipfile.ZipFile(file_path, 'r') as zf:
                        if 'EncryptionInfo' in zf.namelist() or 'EncryptedPackage' in zf.namelist():
                            metadata["is_encrypted"] = True
                            metadata["encryption_method"] = "Office加密 (AES)"
                        metadata["num_files"] = len(zf.namelist())
                except:
                    metadata["is_encrypted"] = True
            else:
                try:
                    with open(file_path, 'rb') as f:
                        header = f.read(512)
                        if b'\x13\x00\x13\x00' in header or b'\x01\x00\xFE\xFF' in header:
                            pass
                except:
                    pass
        except Exception as e:
            if "password" in str(e).lower() or "encrypted" in str(e).lower():
                metadata["is_encrypted"] = True
                metadata["encryption_method"] = "Office加密"
    
    elif file_type == "pdf":
        try:
            with open(file_path, 'rb') as f:
                content = f.read(8192)
                content_str = content.decode('latin-1', errors='ignore')
                
                if '/Encrypt' in content_str:
                    metadata["is_encrypted"] = True
                    if '/Filter/Standard' in content_str:
                        metadata["encryption_method"] = "PDF标准加密"
                    elif '/Filter/Adobe' in content_str:
                        metadata["encryption_method"] = "Adobe加密"
                    else:
                        metadata["encryption_method"] = "PDF加密"
                    
                    if '/V 1' in content_str:
                        metadata["encryption_method"] += " (RC4)"
                    elif '/V 2' in content_str:
                        metadata["encryption_method"] += " (RC4)"
                    elif '/V 3' in content_str:
                        metadata["encryption_method"] += " (RC4)"
                    elif '/V 4' in content_str:
                        metadata["encryption_method"] += " (AES-128)"
                    elif '/V 5' in content_str:
                        metadata["encryption_method"] += " (AES-256)"
        except Exception as e:
            if "password" in str(e).lower() or "encrypted" in str(e).lower():
                metadata["is_encrypted"] = True
                metadata["encryption_method"] = "PDF加密"

    return metadata

def export_result(file_path, password):
    output_dir = "crack_results"
    os.makedirs(output_dir, exist_ok=True)
    
    file_name = os.path.basename(file_path)
    result_file = os.path.join(output_dir, f"{os.path.splitext(file_name)[0]}_cracked.txt")
    
    file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
    file_type = detect_file_type(file_path)
    
    if file_size < 1024:
        size_str = f"{file_size} B"
    elif file_size < 1024 * 1024:
        size_str = f"{file_size / 1024:.2f} KB"
    elif file_size < 1024 * 1024 * 1024:
        size_str = f"{file_size / (1024 * 1024):.2f} MB"
    else:
        size_str = f"{file_size / (1024 * 1024 * 1024):.2f} GB"

    current_time = time.strftime("%Y-%m-%d %H:%M:%S")

    with open(result_file, 'a', encoding='utf-8') as f:
        f.write("\n" + "="*80 + "\n")
        f.write(" " * 30 + "🔓 密码破解结果 🔓\n")
        f.write("="*80 + "\n")
        f.write(f"文件路径: {file_path}\n")
        f.write(f"文件名:   {file_name}\n")
        f.write(f"文件类型: {file_type.upper()}\n")
        f.write(f"文件大小: {size_str}\n")
        f.write(f"破解密码: {password}\n")
        f.write(f"破解时间: {current_time}\n")
        f.write("-"*80 + "\n\n") 