"""
conftest.py — pytest configuration for FundWise AI backend tests.
Adds the backend/ directory to sys.path so `app.*` imports resolve.
"""
import sys
import os

# Ensure the backend/ directory is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
