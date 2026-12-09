#!/bin/sh
# Dijalankan setiap container Laravel start.
set -e
cd /var/www/html

# Folder storage bisa kosong jika memakai persistent volume baru
mkdir -p storage/app/private storage/framework/cache/data storage/framework/sessions storage/framework/views storage/logs
chown -R www-data:www-data storage bootstrap/cache

# Update struktur database (aman dijalankan berulang)
php artisan migrate --force

# Cache config/route/view memakai environment variable dari Coolify
php artisan config:cache
php artisan route:cache
php artisan view:cache

exec apache2-foreground
