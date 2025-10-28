# Deployment Guide

This guide covers deploying the Quote Management System to a production environment.

## Pre-Deployment Checklist

### 1. Security Configuration

Update `quote/settings.py`:

```python
# Set DEBUG to False
DEBUG = False

# Configure allowed hosts
ALLOWED_HOSTS = ['yourdomain.com', 'www.yourdomain.com', 'your-server-ip']

# Use environment variables for sensitive data
import os

SECRET_KEY = os.environ.get('SECRET_KEY')

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': os.environ.get('DB_NAME'),
        'USER': os.environ.get('DB_USER'),
        'PASSWORD': os.environ.get('DB_PASSWORD'),
        'HOST': os.environ.get('DB_HOST', 'localhost'),
        'PORT': os.environ.get('DB_PORT', '3306'),
    }
}
```

### 2. Static Files Configuration

Add to `settings.py`:

```python
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
STATIC_URL = '/static/'
```

Collect static files:

```bash
python manage.py collectstatic
```

### 3. Database Setup

1. Create production database:
   ```sql
   CREATE DATABASE quote_system_prod CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```

2. Run migrations:
   ```bash
   python manage.py migrate
   ```

3. Execute schema and data scripts:
   ```bash
   mysql -u root -p quote_system_prod < database/scheme_script.txt
   ```

## Deployment Options

### Option 1: Traditional Server (Apache/Nginx + Gunicorn)

#### Install Gunicorn

```bash
pip install gunicorn
```

#### Create Gunicorn service file

Create `/etc/systemd/system/quote-system.service`:

```ini
[Unit]
Description=Quote Management System
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/path/to/quoteSystem-main
Environment="PATH=/path/to/venv/bin"
ExecStart=/path/to/venv/bin/gunicorn --workers 3 --bind 127.0.0.1:8000 quote.wsgi:application

[Install]
WantedBy=multi-user.target
```

#### Configure Nginx

Create `/etc/nginx/sites-available/quote-system`:

```nginx
server {
    listen 80;
    server_name yourdomain.com;

    location = /favicon.ico { access_log off; log_not_found off; }
    
    location /static/ {
        root /path/to/quoteSystem-main;
    }

    location / {
        include proxy_params;
        proxy_pass http://127.0.0.1:8000;
    }
}
```

#### Start services

```bash
sudo systemctl start quote-system
sudo systemctl enable quote-system
sudo systemctl restart nginx
```

### Option 2: Docker Deployment

#### Create Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    default-libmysqlclient-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Collect static files
RUN python manage.py collectstatic --noinput

# Run migrations (optional, can be done separately)
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "quote.wsgi:application"]
```

#### Create docker-compose.yml

```yaml
version: '3.8'

services:
  web:
    build: .
    command: gunicorn quote.wsgi:application --bind 0.0.0.0:8000
    volumes:
      - .:/app
      - static_volume:/app/staticfiles
    ports:
      - "8000:8000"
    env_file:
      - .env
    depends_on:
      - db

  db:
    image: mysql:8.0
    volumes:
      - mysql_data:/var/lib/mysql
    environment:
      - MYSQL_DATABASE=quote_system
      - MYSQL_ROOT_PASSWORD=${DB_PASSWORD}
    ports:
      - "3306:3306"

  nginx:
    image: nginx:alpine
    volumes:
      - ./nginx.conf:/etc/nginx/conf.d/default.conf
      - static_volume:/static
    ports:
      - "80:80"
    depends_on:
      - web

volumes:
  mysql_data:
  static_volume:
```

## Environment Variables

Create a `.env` file (DO NOT commit to git):

```bash
SECRET_KEY=your-secret-key-here
DEBUG=False
DB_NAME=quote_system_prod
DB_USER=your_db_user
DB_PASSWORD=your_db_password
DB_HOST=localhost
DB_PORT=3306
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
```

## SSL/HTTPS Configuration

### Using Let's Encrypt (Recommended)

```bash
sudo apt-get install certbot python3-certbot-nginx
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com
```

Update `settings.py`:

```python
# Force HTTPS
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
```

## Monitoring and Logging

### Configure Logging

Add to `settings.py`:

```python
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'ERROR',
            'class': 'logging.FileHandler',
            'filename': '/var/log/django/quote-system-error.log',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['file'],
            'level': 'ERROR',
            'propagate': True,
        },
    },
}
```

## Backup Strategy

### Database Backups

Create a backup script `/scripts/backup.sh`:

```bash
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backups/mysql"
DB_NAME="quote_system_prod"

mkdir -p $BACKUP_DIR
mysqldump -u root -p$DB_PASSWORD $DB_NAME | gzip > $BACKUP_DIR/backup_$DATE.sql.gz

# Keep only last 30 days of backups
find $BACKUP_DIR -name "backup_*.sql.gz" -mtime +30 -delete
```

Add to crontab:

```bash
0 2 * * * /scripts/backup.sh
```

## Performance Optimization

1. **Enable Database Query Optimization**
   - Add database indexes for frequently queried fields
   - Use `select_related()` and `prefetch_related()` in queries

2. **Enable Caching**
   ```python
   CACHES = {
       'default': {
           'BACKEND': 'django.core.cache.backends.redis.RedisCache',
           'LOCATION': 'redis://127.0.0.1:6379/1',
       }
   }
   ```

3. **Configure Gunicorn Workers**
   - Workers = (2 × CPU cores) + 1
   - For 4 core server: `--workers 9`

## Troubleshooting

### Common Issues

1. **Static files not loading**
   ```bash
   python manage.py collectstatic --clear
   ```

2. **Database connection errors**
   - Check database credentials in `.env`
   - Verify MySQL service is running
   - Check firewall rules

3. **Permission errors**
   ```bash
   sudo chown -R www-data:www-data /path/to/project
   ```

## Post-Deployment

1. Create admin user:
   ```bash
   python manage.py createsuperuser
   ```

2. Test all functionality:
   - Login/logout
   - Quote creation
   - Report generation
   - Order processing

3. Monitor logs for errors:
   ```bash
   sudo tail -f /var/log/nginx/error.log
   sudo journalctl -u quote-system -f
   ```

## Maintenance

### Regular Tasks

- Weekly database backups verification
- Monthly dependency updates
- Quarterly security audits
- Regular log rotation

### Updating the Application

```bash
# Pull latest code
git pull origin main

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Collect static files
python manage.py collectstatic --noinput

# Restart services
sudo systemctl restart quote-system
```

## Support

For deployment issues, check:
- Django logs
- Nginx/Apache logs
- MySQL logs
- Application error logs

