import sounddevice as sd

print("=== AUDIO DEVICES CONFIGURATION ===\n")

devices = sd.query_devices()

print("OUTPUT DEVICES (Where sound plays):")
print("-" * 50)
for i, d in enumerate(devices):
    if d['max_output_channels'] > 0:
        print(f"{i}: {d['name']}")
        
print("\nINPUT DEVICES (What can be recorded):")
print("-" * 50)
for i, d in enumerate(devices):
    if d['max_input_channels'] > 0:
        print(f"{i}: {d['name']}")

print("\nDefault devices:")
print(f"  Input: {sd.default.device[0]}")
print(f"  Output: {sd.default.device[1]}")
