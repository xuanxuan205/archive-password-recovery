
import time
import threading
import queue
import os
import sys
import numpy as np

class GPUAccelerator:
    
    def __init__(self, log_callback=None):
        self.log_callback = log_callback or (lambda msg: print(msg))
        self.gpu_available = False
        self.gpu_type = None
        self.gpu_device = None
        self.gpu_context = None
        self.gpu_queue = None
        self.monitor_thread = None
        self.stop_monitoring = threading.Event()
        
        self.max_temperature = 85
        self.max_usage = 95
        self.current_temperature = 50
        self.current_usage = 0
        
        self.temp_fail_count = 0
        self.last_temp_error_time = 0
        self.temp_error_interval = 30
        
        self.is_intel_gpu = False
        
        self.temp_supported = True
        
        self._detect_gpu()
        
        if self.is_intel_gpu:
            self.current_temperature = 50
            self.temp_supported = False
    
    def _detect_gpu(self):
        self.gpu_list = []
        
        try:
            import pycuda.driver as cuda
            import pycuda.autoinit
            cuda.init()
            gpu_count = cuda.Device.count()
            if gpu_count > 0:
                for i in range(gpu_count):
                    try:
                        device = cuda.Device(i)
                        device_name = device.name()
                        self.gpu_list.append({
                            'index': i,
                            'name': device_name,
                            'type': 'cuda',
                            'device': device
                        })
                        self.log_callback(f"[GPU检测] 发现NVIDIA GPU #{i}: {device_name}")
                    except Exception as e:
                        self.log_callback(f"[GPU检测] GPU #{i} 信息获取失败: {e}")
                
                if self.gpu_list:
                    self.gpu_device = self.gpu_list[0]['device']
                    self.gpu_type = 'cuda'
                    self.gpu_available = True
                    self.log_callback(f"[GPU检测] 共检测到 {len(self.gpu_list)} 个NVIDIA GPU，使用GPU #0: {self.gpu_list[0]['name']}")
                    return
        except ImportError:
            pass
        except Exception as e:
            self.log_callback(f"[GPU检测] CUDA检测失败: {e}")
        
        try:
            import pyopencl as cl
            platforms = cl.get_platforms()
            for platform_idx, platform in enumerate(platforms):
                devices = platform.get_devices(cl.device_type.GPU)
                for device_idx, device in enumerate(devices):
                    try:
                        device_name = device.name
                        global_idx = len(self.gpu_list)
                        self.gpu_list.append({
                            'index': global_idx,
                            'name': device_name,
                            'type': 'opencl',
                            'device': device,
                            'platform_idx': platform_idx,
                            'device_idx': device_idx
                        })
                        self.log_callback(f"[GPU检测] 发现GPU (OpenCL) #{global_idx}: {device_name}")
                    except Exception as e:
                        self.log_callback(f"[GPU检测] OpenCL GPU #{device_idx} 信息获取失败: {e}")
            
            if self.gpu_list:
                main_gpu = self.gpu_list[0]
                self.gpu_device = main_gpu['device']
                self.gpu_type = 'opencl'
                self.gpu_available = True
                self.gpu_context = cl.Context([self.gpu_device])
                self.gpu_queue = cl.CommandQueue(self.gpu_context)
                
                gpu_name = main_gpu['name'].lower()
                if 'intel' in gpu_name or 'integrated' in gpu_name:
                    self.is_intel_gpu = True
                    self.current_temperature = 50
                    self.temp_supported = False
                    self.log_callback(f"[GPU检测] 检测到Intel核显: {main_gpu['name']}（使用默认温度值，不影响使用）")
                else:
                    self.log_callback(f"[GPU检测] 共检测到 {len(self.gpu_list)} 个GPU，使用GPU #0: {main_gpu['name']}")
                return
        except ImportError:
            pass
        except Exception as e:
            self.log_callback(f"[GPU检测] OpenCL检测失败: {e}")
        
        if not self.gpu_available:
            try:
                import subprocess
                creation_flags = 0
                if sys.platform == 'win32':
                    creation_flags = subprocess.CREATE_NO_WINDOW

                result = subprocess.run(
                    ['nvidia-smi', '--query-gpu=name', '--format=csv,noheader'],
                    capture_output=True,
                    text=True,
                    timeout=2,
                    creationflags=creation_flags
                )

                if result.returncode == 0 and result.stdout.strip():
                    names = [ln.strip() for ln in result.stdout.splitlines() if ln.strip()]
                    self.gpu_list = []
                    for idx, name in enumerate(names):
                        self.gpu_list.append({
                            'index': idx,
                            'name': name,
                            'type': 'opencl',
                            'device': None
                        })

                    try:
                        import pyopencl as cl
                        platforms = cl.get_platforms()
                        for platform in platforms:
                            devices = platform.get_devices(cl.device_type.GPU)
                            if devices:
                                self.gpu_device = devices[0]
                                self.gpu_context = cl.Context([self.gpu_device])
                                self.gpu_queue = cl.CommandQueue(self.gpu_context)
                                break
                    except Exception:
                        pass

                    self.gpu_type = 'opencl'
                    self.gpu_available = True
                    self.temp_supported = True
                    self.log_callback(f"[GPU检测] 通过 nvidia-smi 识别到 {len(names)} 个NVIDIA GPU，主GPU: {names[0]}")
                    return
            except Exception:
                pass

            self.log_callback("[GPU检测] 未检测到可用GPU，将使用CPU模式")
    
    def get_gpu_info(self):
        if not self.gpu_available:
            return None
        
        if self.current_temperature == 0:
            self.current_temperature = 50
        if self.current_usage < 0:
            self.current_usage = 0
        
        if self.is_intel_gpu or not self.temp_supported:
            try:
                if self.gpu_type == 'opencl':
                    try:
                        import GPUtil
                        gpus = GPUtil.getGPUs()
                        if gpus and gpus[0].load is not None:
                            self.current_usage = int(gpus[0].load * 100)
                    except:
                        pass
            except:
                pass
        else:
            try:
                if self.gpu_type == 'cuda':
                    self._monitor_cuda()
                elif self.gpu_type == 'opencl':
                    self._monitor_opencl()
            except Exception:
                if self.current_temperature == 0:
                    self.current_temperature = 50
                if self.current_usage < 0:
                    self.current_usage = 0
        
        if self.current_temperature < 0 or self.current_temperature > 120:
            self.current_temperature = 50
        if self.current_usage < 0:
            self.current_usage = 0
        if self.current_usage > 100:
            self.current_usage = 100
        
        gpu_info_list = []
        try:
            if hasattr(self, 'gpu_list') and self.gpu_list:
                for gpu_item in self.gpu_list:
                    gpu_info = {
                        'index': gpu_item['index'],
                        'name': gpu_item['name'],
                        'type': gpu_item['type'],
                        'temperature': self.current_temperature if gpu_item['index'] == 0 else 50,
                        'usage': self.current_usage if gpu_item['index'] == 0 else 0
                    }
                    gpu_info_list.append(gpu_info)
        except Exception:
            pass
        
        info = {
            'available': True,
            'type': self.gpu_type or 'unknown',
            'name': '',
            'temperature': self.current_temperature,
            'usage': self.current_usage,
            'gpu_count': len(self.gpu_list) if hasattr(self, 'gpu_list') and self.gpu_list else 1,
            'gpu_list': gpu_info_list,
            'temp_supported': self.temp_supported
        }
        
        try:
            if self.gpu_type == 'cuda' and self.gpu_device:
                info['name'] = self.gpu_device.name()
            elif self.gpu_type == 'opencl' and self.gpu_device:
                info['name'] = self.gpu_device.name
            elif hasattr(self, 'gpu_list') and self.gpu_list:
                info['name'] = self.gpu_list[0]['name']
        except Exception:
            info['name'] = '未知GPU'
        
        return info
    
    def start_monitoring(self):
        if not self.gpu_available:
            return
        
        self.stop_monitoring.clear()
        self.monitor_thread = threading.Thread(target=self._monitor_gpu, daemon=True)
        self.monitor_thread.start()
    
    def stop_monitoring(self):
        try:
            if hasattr(self, 'monitor_thread') and self.monitor_thread and self.monitor_thread.is_alive():
                self.stop_monitoring.set()
                self.monitor_thread.join(timeout=1)
                if self.monitor_thread.is_alive():
                    pass
        except Exception as e:
            pass
    
    def _monitor_gpu(self):
        self.log_callback(f"[GPU监控] 监控线程已启动，GPU类型: {self.gpu_type}")
        while not self.stop_monitoring.is_set():
            try:
                if self.stop_monitoring.is_set():
                    break
                    
                if self.gpu_type == 'cuda':
                    self._monitor_cuda()
                elif self.gpu_type == 'opencl':
                    self._monitor_opencl()
                
                if self.stop_monitoring.is_set():
                    break
                
                if self.current_temperature > self.max_temperature:
                    self.log_callback(f"[GPU警告] 温度过高: {self.current_temperature}°C，暂停GPU加速")
                    for _ in range(20):
                        if self.stop_monitoring.is_set():
                            break
                        time.sleep(0.1)
                elif self.current_usage > self.max_usage:
                    self.log_callback(f"[GPU警告] 使用率过高: {self.current_usage}%，降低负载")
                    for _ in range(10):
                        if self.stop_monitoring.is_set():
                            break
                        time.sleep(0.1)
                
                for _ in range(5):
                    if self.stop_monitoring.is_set():
                        break
                    time.sleep(0.1)
            except Exception as e:
                if self.stop_monitoring.is_set():
                    break
                if self.temp_fail_count == 0:
                    try:
                        self.log_callback(f"[GPU监控] 监控异常（已自动恢复）: {str(e)[:50]}")
                    except:
                        pass
                self.temp_fail_count += 1
                for _ in range(20):
                    if self.stop_monitoring.is_set():
                        break
                    time.sleep(0.1)
        
        self.log_callback("[GPU监控] 监控线程已停止")
    
    def _monitor_cuda(self):
        temp_acquired = False
        try:
            try:
                import GPUtil
                gpus = GPUtil.getGPUs()
                if gpus and gpus[0].temperature is not None:
                    self.current_temperature = gpus[0].temperature
                    self.current_usage = int(gpus[0].load * 100)
                    temp_acquired = True
                    self.temp_fail_count = 0
            except ImportError:
                if not temp_acquired:
                    try:
                        import pynvml
                        pynvml.nvmlInit()
                        handle = pynvml.nvmlDeviceGetHandleByIndex(0)
                        temp = pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)
                        self.current_temperature = temp
                        util = pynvml.nvmlDeviceGetUtilizationRates(handle)
                        self.current_usage = util.gpu
                        temp_acquired = True
                        self.temp_fail_count = 0
                    except (ImportError, Exception):
                        pass
            except Exception:
                pass
            
            if not temp_acquired:
                if self.current_temperature == 0:
                    self.current_temperature = 50
                if self.current_usage == 0:
                    self.current_usage = 50
                
                current_time = time.time()
                if (self.temp_fail_count == 0 or 
                    current_time - self.last_temp_error_time > self.temp_error_interval):
                    self.last_temp_error_time = current_time
                self.temp_fail_count += 1
                
        except Exception as e:
            if self.current_temperature == 0:
                self.current_temperature = 50
            if self.current_usage == 0:
                self.current_usage = 50
            
            current_time = time.time()
            if (self.temp_fail_count == 0 or 
                current_time - self.last_temp_error_time > self.temp_error_interval):
                self.last_temp_error_time = current_time
            self.temp_fail_count += 1
    
    def _monitor_opencl(self):
        
        if self.is_intel_gpu or not self.temp_supported:
            if self.current_temperature == 0:
                self.current_temperature = 50
            try:
                import GPUtil
                gpus = GPUtil.getGPUs()
                if gpus and gpus[0].load is not None:
                    self.current_usage = int(gpus[0].load * 100)
                    self.temp_fail_count = 0
            except:
                if self.current_usage == 0:
                    self.current_usage = 0
            return
        
        temp_acquired = False
        try:
            if self._try_nvidia_smi():
                temp_acquired = True
                return
            
            if not temp_acquired:
                try:
                    import GPUtil
                    gpus = GPUtil.getGPUs()
                    if gpus and gpus[0].temperature is not None:
                        self.current_temperature = gpus[0].temperature
                        self.current_usage = int(gpus[0].load * 100)
                        temp_acquired = True
                        self.temp_fail_count = 0
                        return
                except ImportError:
                    pass
                except Exception:
                    pass
            
            if not temp_acquired:
                try:
                    import pynvml
                    pynvml.nvmlInit()
                    handle = pynvml.nvmlDeviceGetHandleByIndex(0)
                    temp = pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)
                    self.current_temperature = temp
                    util = pynvml.nvmlDeviceGetUtilizationRates(handle)
                    self.current_usage = util.gpu
                    temp_acquired = True
                    self.temp_fail_count = 0
                    return
                except (ImportError, Exception):
                    pass
            
            if not temp_acquired and sys.platform == 'win32':
                try:
                    import wmi
                    w = wmi.WMI(namespace="root\\wmi")
                    temperature_info = w.MSAcpi_ThermalZoneTemperature()
                    if temperature_info:
                        temp_kelvin = temperature_info[0].CurrentTemperature / 10.0
                        temp_celsius = temp_kelvin - 273.15
                        if 0 < temp_celsius < 120:
                            self.current_temperature = int(temp_celsius)
                            temp_acquired = True
                            self.temp_fail_count = 0
                except (ImportError, Exception):
                    pass
            
            if not temp_acquired:
                if self.current_temperature == 0:
                    self.current_temperature = 50
                if self.current_usage == 0:
                    self.current_usage = 50
                
                current_time = time.time()
                if (self.temp_fail_count == 0 or 
                    current_time - self.last_temp_error_time > self.temp_error_interval):
                    self.last_temp_error_time = current_time
                self.temp_fail_count += 1
                
        except Exception as e:
            if self.current_temperature == 0:
                self.current_temperature = 50
            if self.current_usage == 0:
                self.current_usage = 50
            
            current_time = time.time()
            if (self.temp_fail_count == 0 or 
                current_time - self.last_temp_error_time > self.temp_error_interval):
                self.last_temp_error_time = current_time
            self.temp_fail_count += 1
    
    def _try_nvidia_smi(self):
        if hasattr(self, 'stop_monitoring') and self.stop_monitoring.is_set():
            return False
        try:
            import subprocess
            creation_flags = 0
            if sys.platform == 'win32':
                creation_flags = subprocess.CREATE_NO_WINDOW
            result = subprocess.run(['nvidia-smi', '--query-gpu=temperature.gpu,utilization.gpu', '--format=csv,noheader,nounits'], 
                                  capture_output=True, text=True, timeout=1, 
                                  creationflags=creation_flags)
            if result.returncode == 0 and result.stdout.strip():
                parts = result.stdout.strip().split(', ')
                if len(parts) >= 1:
                    temp = int(parts[0].strip())
                    if 0 < temp < 120:
                        old_temp = self.current_temperature
                        self.current_temperature = temp
                        
                        if len(parts) >= 2:
                            try:
                                self.current_usage = int(parts[1].strip())
                            except:
                                pass
                        return True
        except FileNotFoundError:
            pass
        except (subprocess.TimeoutExpired, ValueError, Exception) as e:
            pass
        
        return False
    
    def generate_passwords_gpu(self, charset_str, min_length, max_length, batch_size=10000):
        if not self.gpu_available:
            return None
        
        try:
            if self.gpu_type == 'cuda':
                try:
                    gpu_generator = self._generate_passwords_cuda(charset_str, min_length, max_length, batch_size)
                    return gpu_generator
                except Exception as e:
                    self.log_callback(f"[GPU错误] CUDA生成器创建失败: {e}")
            elif self.gpu_type == 'opencl':
                try:
                    gpu_generator = self._generate_passwords_opencl(charset_str, min_length, max_length, batch_size)
                    return gpu_generator
                except Exception as e:
                    self.log_callback(f"[GPU错误] OpenCL生成器创建失败: {e}")
            
            self.log_callback("[GPU警告] GPU加速失败，使用优化的CPU实现")
            return self._generate_passwords_cpu(charset_str, min_length, max_length, batch_size)
        except Exception as e:
            self.log_callback(f"[GPU错误] 密码生成失败: {e}")
            return self._generate_passwords_cpu(charset_str, min_length, max_length, batch_size)
    
    def _generate_passwords_cuda(self, charset_str, min_length, max_length, batch_size):
        try:
            import pycuda.driver as cuda
            import pycuda.autoinit
            from pycuda.compiler import SourceModule
            
            cuda_code = """
            __global__ void generate_passwords(char* charset, int charset_len, int password_len, 
                                            char* output, int batch_size, long long start_idx)
            {
                int idx = blockIdx.x * blockDim.x + threadIdx.x;
                if (idx >= batch_size) return;
                
                long long current_idx = start_idx + idx;
                char password[16]; // 最大密码长度16
                
                // 生成密码
                long long temp = current_idx;
                for (int i = password_len - 1; i >= 0; i--) {
                    password[i] = charset[temp % charset_len];
                    temp /= charset_len;
                }
                
                // 复制到输出
                for (int i = 0; i < password_len; i++) {
                    output[idx * password_len + i] = password[i];
                }
            }
            """
            
            mod = SourceModule(cuda_code)
            generate_kernel = mod.get_function("generate_passwords")
            
            for length in range(min_length, max_length + 1):
                total = len(charset_str) ** length
                current = 0
                
                while current < total:
                    current_batch_size = min(batch_size, total - current)
                    
                    charset_gpu = cuda.mem_alloc(len(charset_str))
                    output_gpu = cuda.mem_alloc(current_batch_size * length)
                    
                    cuda.memcpy_htod(charset_gpu, charset_str.encode('utf-8'))
                    
                    block_size = min(1024, current_batch_size)
                    grid_size = (current_batch_size + block_size - 1) // block_size
                    
                    generate_kernel(
                        charset_gpu,
                        len(charset_str),
                        length,
                        output_gpu,
                        current_batch_size,
                        current,
                        block=(block_size, 1, 1),
                        grid=(grid_size, 1)
                    )
                    
                    output_host = bytearray(current_batch_size * length)
                    cuda.memcpy_dtoh(output_host, output_gpu)
                    
                    batch = []
                    for i in range(current_batch_size):
                        password_bytes = output_host[i * length : (i + 1) * length]
                        try:
                            password = password_bytes.decode('utf-8')
                            batch.append(password)
                        except:
                            pass
                    
                    if batch:
                        yield batch
                    
                    current += current_batch_size
                    
                    charset_gpu.free()
                    output_gpu.free()
        except Exception as e:
            self.log_callback(f"[GPU错误] CUDA密码生成失败: {e}")
    
    def _generate_passwords_opencl(self, charset_str, min_length, max_length, batch_size):
        try:
            import pyopencl as cl
            
            opencl_code = """
            __kernel void generate_passwords(__global const char* charset, int charset_len, 
                                           int password_len, __global char* output, 
                                           int batch_size, long start_idx)
            {
                int idx = get_global_id(0);
                if (idx >= batch_size) return;
                
                long current_idx = start_idx + idx;
                char password[16]; // 最大密码长度16
                
                // 生成密码
                long temp = current_idx;
                for (int i = password_len - 1; i >= 0; i--) {
                    password[i] = charset[temp % charset_len];
                    temp /= charset_len;
                }
                
                // 复制到输出
                for (int i = 0; i < password_len; i++) {
                    output[idx * password_len + i] = password[i];
                }
            }
            """
            
            if not self.gpu_context or not self.gpu_queue:
                return None
            
            prg = cl.Program(self.gpu_context, opencl_code).build()
            generate_kernel = prg.generate_passwords
            
            for length in range(min_length, max_length + 1):
                total = len(charset_str) ** length
                current = 0
                
                while current < total:
                    current_batch_size = min(batch_size, total - current)
                    
                    charset_buf = cl.Buffer(self.gpu_context, cl.mem_flags.READ_ONLY | cl.mem_flags.COPY_HOST_PTR,
                                          hostbuf=charset_str.encode('utf-8'))
                    output_buf = cl.Buffer(self.gpu_context, cl.mem_flags.WRITE_ONLY,
                                         current_batch_size * length)
                    
                    generate_kernel(self.gpu_queue, (current_batch_size,), None,
                                  charset_buf, np.int32(len(charset_str)), np.int32(length),
                                  output_buf, np.int32(current_batch_size), np.int64(current))
                    
                    output_host = bytearray(current_batch_size * length)
                    cl.enqueue_copy(self.gpu_queue, output_host, output_buf)
                    self.gpu_queue.finish()
                    
                    charset_buf.release()
                    output_buf.release()
                    
                    batch = []
                    for i in range(current_batch_size):
                        password_bytes = output_host[i * length : (i + 1) * length]
                        try:
                            password = password_bytes.decode('utf-8')
                            batch.append(password)
                        except:
                            pass
                    
                    if batch:
                        yield batch
                    
                    current += current_batch_size
        except Exception as e:
            self.log_callback(f"[GPU错误] OpenCL密码生成失败: {e}")
            return None
    
    def _generate_passwords_cpu(self, charset_str, min_length, max_length, batch_size):
        import itertools
        for length in range(min_length, max_length + 1):
            batch = []
            for pwd_tuple in itertools.product(charset_str, repeat=length):
                batch.append(''.join(pwd_tuple))
                if len(batch) >= batch_size:
                    yield batch
                    batch = []
            if batch:
                yield batch
    
    def is_safe_to_use(self):
        if not self.gpu_available:
            return False
        return self.current_temperature < self.max_temperature and self.current_usage < self.max_usage

