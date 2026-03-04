# Деплой Birthday Bot на VPS

## Подготовка сервера

1. Обновите систему:
```bash
sudo apt update && sudo apt upgrade -y
```

2. Установите Python 3.11 и pip:
```bash
sudo apt install python3.11 python3.11-venv python3.11-dev python3-pip -y
```

3. Установите git:
```bash
sudo apt install git -y
```

## Клонирование и настройка проекта

1. Клонируйте репозиторий:
```bash
git clone https://github.com/yourusername/birthday-bot.git
cd birthday-bot
```

2. Создайте виртуальное окружение:
```bash
python3.11 -m venv venv
source venv/bin/activate
```

3. Установите зависимости:
```bash
pip install -r requirements.txt
```

4. Настройте переменные окружения:
```bash
cp .env.example .env
nano .env
```

Заполните файл `.env`:
```
BOT_TOKEN=your_telegram_bot_token_here
FIREBASE_CREDENTIALS_PATH=/path/to/firebase_credentials.json
ADMIN_CHAT_ID=your_admin_chat_id_here
SERVER_TIMEZONE=Europe/Moscow
```

5. Загрузите файл учетных данных Firebase:
```bash
# Скопируйте ваш файл firebase_credentials.json в нужную директорию
scp firebase_credentials.json user@your_vps_ip:/path/to/firebase_credentials.json
```

## Создание systemd сервиса

1. Создайте файл сервиса:
```bash
sudo nano /etc/systemd/system/birthday-bot.service
```

2. Добавьте следующее содержимое (замените пути и пользователя):
```ini
[Unit]
Description=Birthday Bot Service
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/home/your_username/birthday-bot
EnvironmentFile=/home/your_username/birthday-bot/.env
ExecStart=/home/your_username/birthday-bot/venv/bin/python bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

3. Перезагрузите конфигурацию systemd:
```bash
sudo systemctl daemon-reload
```

4. Запустите сервис:
```bash
sudo systemctl start birthday-bot
```

5. Включите автозапуск при старте системы:
```bash
sudo systemctl enable birthday-bot
```

## Мониторинг и логирование

1. Проверьте статус сервиса:
```bash
sudo systemctl status birthday-bot
```

2. Просмотр логов:
```bash
sudo journalctl -u birthday-bot -f
```

3. Для остановки/перезапуска:
```bash
sudo systemctl stop birthday-bot    # остановить
sudo systemctl restart birthday-bot # перезапустить
```

## Безопасность

1. Убедитесь, что порты, используемые вашим приложением, защищены брандмауэром (если требуется).

2. Установите и настройте ufw при необходимости:
```bash
sudo ufw allow OpenSSH
sudo ufw enable
```

## Обновление

Для обновления приложения:

1. Остановите сервис:
```bash
sudo systemctl stop birthday-bot
```

2. Обновите код:
```bash
git pull origin main
source venv/bin/activate
pip install -r requirements.txt
```

3. Запустите сервис:
```bash
sudo systemctl start birthday-bot
```

## Рекомендации по масштабированию

1. Для высоконагруженных случаев рассмотрите использование нескольких экземпляров бота с разными токенами.

2. При большом количестве пользователей подумайте об использовании webhook вместо polling.

3. Настройте резервное копирование базы данных Firestore.

4. Используйте мониторинг производительности и алертинг для обнаружения проблем.

5. При необходимости настройте балансировку нагрузки между несколькими инстансами бота.