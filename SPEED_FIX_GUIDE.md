# 🚀 Quick Fix: Speed Up Live Captions

## Problem
The 'small' Whisper model is too slow for real-time video translation - captions lag behind the video.

## ✅ SOLUTION 1: Changed Default to 'Base' Model

**I've updated your config to use 'base' model instead of 'small'**

### Base Model:
- **Speed**: ⚡ Very Fast (2-3x faster than small)
- **Accuracy**: 85-90% (still very good!)
- **Size**: ~150 MB
- **Best for**: Real-time video translation

### How to Apply:
1. **Stop** live captions if running
2. **Restart** the application (close and run `python main.py` again)
3. **Start** live captions again
4. Captions should now keep up with video! 🎉

---

## 🎯 SOLUTION 2: Install Faster-Whisper (Recommended)

**Faster-Whisper = Same accuracy, 4x faster!**

### Install:
```bash
pip install faster-whisper
```

### Benefits:
- Same accuracy as regular Whisper
- 4x faster processing
- Uses CTranslate2 (optimized inference)
- Can use 'small' model in real-time!

**I can implement Faster-Whisper integration if you want the best of both worlds!**

---

## 📊 Model Speed Comparison

| Model | Processing Speed | Recommended For |
|-------|-----------------|-----------------|
| **Tiny** | Fastest (Real-time guaranteed) | Older PCs, instant captions |
| **Base** | Very Fast (Real-time) ✅ **NEW DEFAULT** | Best balance for most users |
| **Small** | Fast (may lag on some videos) | Offline processing |
| **Small + Faster-Whisper** | Very Fast (Real-time) 🌟 | Best accuracy + speed |

---

## 🔧 To Change Model Manually

1. Right-click tray icon → **Settings**
2. Whisper Model dropdown → Select **"Base"** or **"Tiny"**
3. Click **Save**
4. Restart live captions

---

## 💡 Quick Recommendation

**For real-time video translation:**
- Use **Base** model (already set as default now)
- Or install Faster-Whisper and use **Small** model

**Current Status:** ✅ Changed to 'base' - restart app to apply!
