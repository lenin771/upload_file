from flask import Flask, render_template, request, redirect, url_for, flash, send_file
import os
from werkzeug.utils import secure_filename
import datetime
import json

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # Для flash сообщений

# Конфигурация
UPLOAD_FOLDER = 'uploads'
LOGS_FOLDER = 'logs'

ALLOWED_EXTENSIONS = {
    'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif',
    'doc', 'docx', 'xls', 'xlsx', 'zip', 'rar'
}

MAX_FILE_SIZE = 16 * 1024 * 1024  # 16MB

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE
app.config['LOGS_FOLDER'] = os.path.join('uploads', 'logs')


# Создаем папку для загрузок если её нет
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(os.path.join(UPLOAD_FOLDER, 'documents'), exist_ok=True)
os.makedirs(os.path.join(UPLOAD_FOLDER, 'images'), exist_ok=True)
os.makedirs(os.path.join(UPLOAD_FOLDER, 'logs'), exist_ok=True)

def allowed_file(filename):
    """Проверка расширения файла"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def file_subfolder(filename):
    file_ext = filename.rsplit('.', 1)[1].lower()
    return 'image' if file_ext in ['png', 'jpg', 'jpeg', 'gif'] else 'documents'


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
                subfolder = file_subfolder(filename)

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
    json_path = os.path.join(app.config['LOGS_FOLDER'], json_filename)

    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(form_data_dict, f, ensure_ascii=False, indent=2)

    return form_data_dict, json_path


@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        # Валидация формы
        if not request.form.get('name'):
            flash('Пожалуйста, введите имя', 'error')
            return redirect(request.url)

        if not request.form.get('email'):
            flash('Пожалуйста, введите email', 'error')
            return redirect(request.url)

        try:
            # Сохраняем данные
            form_data, json_path = save_form_data(request.form, request.files)

            flash(f'Форма успешно сохранена! Файлов: {len(form_data["files"])}', 'success')
            flash(f'Данные сохранены в: {json_path}', 'info')

            # Показываем результат
            return render_template('index.html',
                                 success=True,
                                 form_data=form_data)

        except Exception as e:
            flash(f'Ошибка при сохранении: {str(e)}', 'error')
            return redirect(request.url)

    return render_template('index.html')


@app.route('/uploads/<subfolder>/<filename>')
def download_file(subfolder, filename):
    """Скачивание файла"""
    try:
        path = os.path.join(app.config['UPLOAD_FOLDER'], subfolder)
        print(path)
        return send_file(path, as_attachment=True)
    except FileNotFoundError:
        flash('Файл не найден', 'error')
        return redirect(url_for('index'))


@app.route('/list-files')
def list_files():
    """Список всех сохраненных файлов"""
    all_files = []

    # Сканируем папки
    for root, dirs, files in os.walk(app.config['UPLOAD_FOLDER']):
        for file in files:
            if file.endswith('.json'):
                # Это метаданные формы
                continue

            filepath = os.path.join(root, file)
            relative_path = os.path.relpath(filepath, app.config['UPLOAD_FOLDER'])

            all_files.append({
                'name': file,
                'path': relative_path,
                'size': os.path.getsize(filepath),
                'modified': datetime.datetime.fromtimestamp(os.path.getmtime(filepath)),
                'type': 'image' if file.lower().endswith(('.png', '.jpg', '.jpeg', '.gif')) else 'document'
            })

    # Сортируем по дате изменения (новые первые)
    all_files.sort(key=lambda x: x['modified'], reverse=True)

    return render_template('files.html', files=all_files)


@app.route('/list-forms')
def list_forms():
    """Список всех сохраненных форм"""
    forms = []

    for filename in os.listdir(app.config['LOGS_FOLDER']):
        if filename.endswith('.json'):
            filepath = os.path.join(app.config['LOGS_FOLDER'], filename)

            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    form_data = json.load(f)
                    form_data['filepath'] = filepath
                    forms.append(form_data)
            except:
                continue

    # Сортируем по времени (новые первые)
    forms.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
    print(forms)

    return render_template('forms.html', forms=forms)


if __name__ == '__main__':
    app.run(debug=True, port=5000)
