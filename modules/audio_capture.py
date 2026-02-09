"""
Audio Capture Module - Capture system audio for video translation
Uses WASAPI loopback to record what the user is hearing
"""
import sounddevice as sd
import numpy as np
import queue
import threading


class AudioCapture:
    def __init__(self, sample_rate=16000, channels=1):
        """
        Initialize audio capture
        
        Args:
            sample_rate: Sample rate in Hz (16000 is good for speech recognition)
            channels: Number of audio channels (1=mono, 2=stereo)
        """
        self.sample_rate = sample_rate
        self.channels = channels
        self.is_recording = False
        self.audio_queue = queue.Queue()
        self.stream = None
        
        # Audio monitoring
        self.current_level = 0.0
        self.peak_level = 0.0
        self.monitoring_enabled = True
        
    def list_devices(self):
        """List all available audio devices"""
        print("\n=== Available Audio Devices ===")
        devices = sd.query_devices()
        for i, device in enumerate(devices):
            print(f"{i}: {device['name']}")
            print(f"   Max Input Channels: {device['max_input_channels']}")
            print(f"   Max Output Channels: {device['max_output_channels']}")
            print(f"   Default Sample Rate: {device['default_samplerate']}")
        return devices
    
    def find_wasapi_loopback_device(self):
        """
        Find a WASAPI loopback device (captures system audio)
        This works with VB-Cable or searches for default speakers
        Returns device index or None
        """
        try:
            devices = sd.query_devices()
            host_apis = sd.query_hostapis()
            
            # Find WASAPI host API
            wasapi_info = None
            for i, api in enumerate(host_apis):
                if 'WASAPI' in api['name']:
                    wasapi_info = (i, api)
                    break
            
            if not wasapi_info:
                print("[WARN] WASAPI not found, trying alternative methods...")
                return self._find_loopback_fallback()
            
            wasapi_index, wasapi_api = wasapi_info
            print(f"[OK] Found WASAPI host API: {wasapi_api['name']}")
            
            # Look for loopback-capable devices
            # Priority: VB-Cable Output > Stereo Mix > Default Speakers
            candidates = []
            
            for i, device in enumerate(devices):
                # Only consider WASAPI devices with input channels
                if device['hostapi'] == wasapi_index and device['max_input_channels'] > 0:
                    name_lower = device['name'].lower()
                    
                    # Check for known loopback devices
                    if 'cable output' in name_lower or 'cable input' in name_lower:
                        candidates.append((0, i, device))  # Highest priority
                    elif 'stereo mix' in name_lower or 'wave out' in name_lower:
                        candidates.append((1, i, device))  # Medium priority
                    elif 'speakers' in name_lower or 'headphones' in name_lower:
                        candidates.append((2, i, device))  # Lower priority
            
            # Sort by priority and try each device
            candidates.sort(key=lambda x: x[0])
            
            for priority, idx, device in candidates:
                try:
                    # Test device
                    test_stream = sd.InputStream(
                        device=idx,
                        channels=1,
                        samplerate=self.sample_rate,
                        blocksize=1024
                    )
                    test_stream.close()
                    print(f"[OK] Using WASAPI loopback device: {device['name']}")
                    return idx
                except Exception as e:
                    print(f"[WARN] Cannot use {device['name']}: {e}")
                    continue
            
            # If no device worked, try fallback
            return self._find_loopback_fallback()
            
        except Exception as e:
            print(f"[ERROR] Error finding WASAPI device: {e}")
            return self._find_loopback_fallback()
    
    def _find_loopback_fallback(self):
        """Fallback method to find any loopback device"""
        devices = sd.query_devices()
        
        for i, device in enumerate(devices):
            if device['max_input_channels'] > 0:
                name_lower = device['name'].lower()
                # Look for any loopback indicator
                if any(kw in name_lower for kw in ['cable', 'stereo mix', 'wave out', 'what u hear', 'loopback']):
                    try:
                        test_stream = sd.InputStream(device=i, channels=1, samplerate=self.sample_rate, blocksize=1024)
                        test_stream.close()
                        print(f"[OK] Using fallback loopback device: {device['name']}")
                        return i
                    except:
                        continue
        
        print("[ERROR] No loopback device found!")
        print("[ERROR] Please ensure:")
        print("[ERROR]   1. VB-Cable is installed and set as default playback device")
        print("[ERROR]   2. OR Stereo Mix is enabled in Windows Sound settings")
        return None
    
    def audio_callback(self, indata, frames, time, status):
        """Callback function for audio stream with level monitoring"""
        if status:
            print(f"[WARN] Audio callback status: {status}")
        
        # Monitor audio levels
        if self.monitoring_enabled:
            audio_level = np.sqrt(np.mean(indata ** 2))
            self.current_level = float(audio_level)
            if audio_level > self.peak_level:
                self.peak_level = float(audio_level)
        
        # Add audio data to queue
        self.audio_queue.put(indata.copy())
    
    def start_recording(self, callback=None):
        """
        Start recording system audio
        
        Args:
            callback: Optional callback function called with audio chunks
        """
        if self.is_recording:
            print("[WARN] Already recording")
            return False
        
        try:
            # Find WASAPI loopback device
            device = self.find_wasapi_loopback_device()
            
            if device is None:
                print("[ERROR] Cannot start audio recording - no loopback device available")
                return False
            
            print(f"[OK] Starting system audio capture...")
            
            # Start audio stream
            self.stream = sd.InputStream(
                device=device,
                channels=self.channels,
                samplerate=self.sample_rate,
                callback=self.audio_callback,
                blocksize=int(self.sample_rate * 0.25)  # 0.25 second chunks
            )
            
            self.stream.start()
            self.is_recording = True
            print(f"[OK] Recording system audio at {self.sample_rate}Hz")
            print(f"[OK] Capturing: YouTube, VLC, Meet, and all system audio")
            
            # Start processing thread if callback provided
            if callback:
                self.processing_thread = threading.Thread(
                    target=self._process_audio,
                    args=(callback,),
                    daemon=True
                )
                self.processing_thread.start()
            
            return True
            
        except Exception as e:
            print(f"[ERROR] Failed to start audio recording: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _process_audio(self, callback):
        """Process audio chunks from queue"""
        while self.is_recording:
            try:
                # Get audio chunk from queue (with timeout)
                audio_chunk = self.audio_queue.get(timeout=1.0)
                
                # Convert to mono if stereo
                if audio_chunk.shape[1] > 1:
                    audio_chunk = np.mean(audio_chunk, axis=1)
                
                # Call the callback with audio data
                callback(audio_chunk)
                
            except queue.Empty:
                continue
            except Exception as e:
                print(f"[ERROR] Audio processing error: {e}")
    
    def stop_recording(self):
        """Stop recording audio"""
        if not self.is_recording:
            return
        
        self.is_recording = False
        
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None
        
        # Clear the queue
        while not self.audio_queue.empty():
            try:
                self.audio_queue.get_nowait()
            except queue.Empty:
                break
        
        print("[OK] Stopped audio recording")
    
    def get_audio_chunk(self, timeout=1.0):
        """
        Get the next audio chunk from the queue
        
        Args:
            timeout: Timeout in seconds
            
        Returns:
            numpy array of audio data or None
        """
        try:
            return self.audio_queue.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def get_audio_level(self):
        """
        Get current audio level (RMS)
        
        Returns:
            tuple: (current_level, peak_level)
        """
        return self.current_level, self.peak_level
    
    def reset_peak_level(self):
        """Reset the peak level counter"""
        self.peak_level = 0.0
