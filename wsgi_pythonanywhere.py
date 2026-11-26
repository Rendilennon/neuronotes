# Isi file WSGI di tab Web PythonAnywhere (ganti USERNAME):
import sys
path = "/home/USERNAME/journal-app"
if path not in sys.path:
    sys.path.insert(0, path)

from app import app as application
