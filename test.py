from flask import Flask, render_template, request, redirect, url_for, flash, send_file
import os
from werkzeug.utils import secure_filename
import datetime
import json


app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # Для flash сообщений


# Конфигурация
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {
    'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif',
    'doc', 'docx', 'xls', 'xlsx', 'zip', 'rar'
}
MAX_FILE_SIZE = 16 * 1024 * 1024  # 16MB


app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE


# Создаем папку для загрузок если её нет
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(os.path.join(UPLOAD_FOLDER, 'documents'), exist_ok=True)
os.makedirs(os.path.join(UPLOAD_FOLDER, 'images'), exist_ok=True)


def allowed_file(filename):
    """Проверка расширения файла"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def save_form_data(form_data, files):
    """Сохранение данных формы и файлов"""
    timestamp = datetime.datetime.now().strftime("%d%m%Y_%H%M%S")

    # 1. Сохраняем данные формы в JSON
    form_data_dict = {
        'timestamp': timestamp,
        'name': form_data.get('name'),
        'email': form_data.get('email'),
        'phone': form_data.get('phone'),
        'message': form_data.get('message'),
        'files': []
    }

    # 2. Сохраняем файлы
    saved_files = []
    for file in files.getlist('files'):
        if file and file.filename:
            if allowed_file(file.filename):
                # Создаем безопасное имя файла
                original_filename = secure_filename(file.filename)
                filename = f"{timestamp}_{original_filename}"

                # Определяем тип файла для подпапки
                file_ext = original_filename.rsplit('.', 1)[1].lower()
                if file_ext in ['png', 'jpg', 'jpeg', 'gif']:
                    subfolder = 'images'
                else:
                    subfolder = 'documents'

                # Полный путь для сохранения
                save_path = os.path.join(app.config['UPLOAD_FOLDER'], subfolder, filename)
                file.save(save_path)

                saved_files.append({
                    'original_name': original_filename,
                    'saved_name': filename,
                    'path': save_path,
                    'type': subfolder,
                    'size': os.path.getsize(save_path)
                })

    form_data_dict['files'] = saved_files

    # 3. Сохраняем метаданные в JSON
    json_filename = f"form_data_{timestamp}.json"
    json_path = os.path.join(app.config['UPLOAD_FOLDER'], json_filename)

    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(form_data_dict, f, ensure_ascii=False, indent=2)

    return form_data_dict, json_path

