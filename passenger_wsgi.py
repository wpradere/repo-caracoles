#!/usr/bin/python3
import sys
import os

# Add your project directory to the sys.path
sys.path.insert(0, "/home/u123456789/domains/maxfinanzas.co/public_html/")

from app import app as application

if __name__ == "__main__":
    application.run()
