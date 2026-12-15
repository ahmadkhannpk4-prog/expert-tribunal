import sys
print("Hello from Expert Tribunal!")
print("Python executable:", sys.executable)
try:
    import httpx
    print("httpx version:", httpx.__version__)
    print("VENV OK: httpx is importable")
except ImportError as e:
    print("VENV PROBLEM:", e)
