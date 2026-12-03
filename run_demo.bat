@echo off
python src\migrate.py
python -m unittest discover -s tests -v
pause
