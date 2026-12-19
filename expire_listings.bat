@echo off

cd /d D:\Django_project\bazarino

call .venv\Scripts\activate.bat

python manage.py expire_listings

deactivate