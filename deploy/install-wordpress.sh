#!/usr/bin/env bash
# EcoDesk on WordPress: one-shot install on a fresh Ubuntu 24.04 VPS (run as root over SSH).
#
#   0. Cloudflare DNS: create A records for @ and www pointing at the droplet IP.
#      For SSL_MODE=letsencrypt (default) set both to "DNS only" (grey cloud) until step 3.
#   1. Upload this folder and the two zips from your computer:
#        python tools/package_wordpress.py
#        scp -r deploy wordpress/dist root@SERVER_IP:/root/ecodesk/
#   2. Run (the output doubles as the SSH command log for the report; passwords are kept out of it):
#        cd /root/ecodesk
#        DOMAIN=yourdomain.com ADMIN_EMAIL=you@example.com bash deploy/install-wordpress.sh 2>&1 | tee install-log.txt
#   3. Cloudflare: switch both DNS records to "Proxied" (orange cloud) and set
#      SSL/TLS > Overview > "Full (strict)". Let's Encrypt certificates are publicly trusted,
#      so Full (strict) works, and certbot renews them automatically (systemd timer).
#
# Options (environment variables):
#   SSL_MODE=letsencrypt  (default) Let's Encrypt certificate via Certbot, as in the handbook
#   SSL_MODE=origin-ca    Cloudflare Origin CA certificate: save it as
#                         /etc/ssl/certs/cloudflare_${DOMAIN}.pem and /etc/ssl/private/cloudflare_${DOMAIN}.key,
#                         then run: nginx -t && systemctl reload nginx
#   ADMIN_USER=...        WordPress admin username (default ecodesk_admin)
set -euo pipefail
set -x

DOMAIN="${DOMAIN:?set DOMAIN, e.g. DOMAIN=ecodesk.online}"
ADMIN_EMAIL="${ADMIN_EMAIL:?set ADMIN_EMAIL}"
ADMIN_USER="${ADMIN_USER:-ecodesk_admin}"
SSL_MODE="${SSL_MODE:-letsencrypt}"
WEBROOT=/var/www/ecodesk
ACME_ROOT=/var/www/letsencrypt
DB_NAME=ecodesk_db
DB_USER=ecodesk_usr
# Random secrets: never write real passwords into the report.
set +x
DB_PASS="$(openssl rand -base64 24 | tr -dc 'A-Za-z0-9' | head -c 24)"
ADMIN_PASS="$(openssl rand -base64 18 | tr -dc 'A-Za-z0-9' | head -c 18)"
set -x
HERE="$(cd "$(dirname "$0")/.." && pwd)"

# --- System, firewall, LEMP stack ---
timedatectl set-timezone Asia/Kolkata || true
apt-get update && apt-get -y upgrade
apt-get install -y nginx mariadb-server php8.3-fpm php8.3-mysql php8.3-curl php8.3-gd php8.3-intl \
    php8.3-mbstring php8.3-xml php8.3-zip php8.3-imagick unzip curl certbot
ufw allow OpenSSH && ufw allow 'Nginx Full' && ufw --force enable
sed -i 's/^upload_max_filesize.*/upload_max_filesize = 64M/; s/^post_max_size.*/post_max_size = 64M/; s/^memory_limit.*/memory_limit = 256M/' /etc/php/8.3/fpm/php.ini
systemctl restart php8.3-fpm
mysql_secure_installation_equivalent() {
    mariadb -e "DELETE FROM mysql.user WHERE User=''; DROP DATABASE IF EXISTS test; FLUSH PRIVILEGES;"
}
mysql_secure_installation_equivalent

# --- Database ---
set +x  # keep the password out of the log
mariadb -e "CREATE DATABASE IF NOT EXISTS ${DB_NAME} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
mariadb -e "CREATE USER IF NOT EXISTS '${DB_USER}'@'localhost' IDENTIFIED BY '${DB_PASS}';"
mariadb -e "GRANT ALL PRIVILEGES ON ${DB_NAME}.* TO '${DB_USER}'@'localhost'; FLUSH PRIVILEGES;"
set -x

# --- WP-CLI ---
curl -sSLo /usr/local/bin/wp https://raw.githubusercontent.com/wp-cli/builds/gh-pages/phar/wp-cli.phar
chmod +x /usr/local/bin/wp
WP="wp --path=${WEBROOT} --allow-root"

# --- WordPress core ---
mkdir -p "${WEBROOT}" "${ACME_ROOT}"
$WP core download --force
set +x
$WP config create --dbname="${DB_NAME}" --dbuser="${DB_USER}" --dbpass="${DB_PASS}" --skip-check --force
$WP core install --url="https://${DOMAIN}" --title="EcoDesk" --admin_user="${ADMIN_USER}" \
    --admin_password="${ADMIN_PASS}" --admin_email="${ADMIN_EMAIL}" --skip-email
set -x
$WP config set FORCE_SSL_ADMIN true --raw
$WP config set DISALLOW_FILE_EDIT true --raw
$WP option update timezone_string 'Asia/Kolkata'
# Cloudflare "Full (strict)" connects to the origin over HTTPS, so PHP already sees HTTPS=on.

# --- Plugins and theme ---
$WP plugin install woocommerce --activate
$WP plugin install "${HERE}/dist/ecodesk-core.zip" --activate --force
$WP theme install "${HERE}/dist/ecodesk-theme.zip" --activate --force
# Milestone II plugins: SEO (Rank Math), backup (UpdraftPlus), page cache (WP Super Cache),
# image compression (Smush). Finish their settings in wp-admin: see docs/milestone-2-runbook.md.
$WP plugin install seo-by-rank-math updraftplus wp-super-cache wp-smushit --activate

# --- Content ---
$WP ecodesk import
$WP rewrite structure '/%postname%/' --hard
$WP rewrite flush --hard

# --- Permissions ---
chown -R www-data:www-data "${WEBROOT}"
find "${WEBROOT}" -type d -exec chmod 755 {} \;
find "${WEBROOT}" -type f -exec chmod 644 {} \;
chmod 640 "${WEBROOT}/wp-config.php"

# --- TLS certificate ---
mkdir -p /var/cache/nginx/ecodesk
rm -f /etc/nginx/sites-enabled/default
if [ "${SSL_MODE}" = "letsencrypt" ]; then
    # Temporary HTTP-only server so Let's Encrypt can reach the challenge folder.
    cat > /etc/nginx/sites-available/ecodesk-acme <<EOF
server {
    listen 80;
    listen [::]:80;
    server_name ${DOMAIN} www.${DOMAIN};
    location ^~ /.well-known/acme-challenge/ { root ${ACME_ROOT}; default_type text/plain; }
    location / { return 404; }
}
EOF
    ln -sf /etc/nginx/sites-available/ecodesk-acme /etc/nginx/sites-enabled/ecodesk-acme
    nginx -t && systemctl reload nginx
    certbot certonly --webroot -w "${ACME_ROOT}" -d "${DOMAIN}" -d "www.${DOMAIN}" \
        --email "${ADMIN_EMAIL}" --agree-tos --non-interactive --deploy-hook "systemctl reload nginx"
    rm -f /etc/nginx/sites-enabled/ecodesk-acme /etc/nginx/sites-available/ecodesk-acme
    SSL_CERT="/etc/letsencrypt/live/${DOMAIN}/fullchain.pem"
    SSL_KEY="/etc/letsencrypt/live/${DOMAIN}/privkey.pem"
else
    SSL_CERT="/etc/ssl/certs/cloudflare_${DOMAIN}.pem"
    SSL_KEY="/etc/ssl/private/cloudflare_${DOMAIN}.key"
fi

# --- Nginx site ---
sed -e "s/__DOMAIN__/${DOMAIN}/g" -e "s#__SSL_CERT__#${SSL_CERT}#g" -e "s#__SSL_KEY__#${SSL_KEY}#g" \
    "${HERE}/deploy/nginx-wordpress.conf" > /etc/nginx/sites-available/ecodesk
ln -sf /etc/nginx/sites-available/ecodesk /etc/nginx/sites-enabled/ecodesk
if [ -f "${SSL_CERT}" ]; then
    nginx -t && systemctl reload nginx
fi

# --- Evidence for the report (versions and status) ---
nginx -v
php -v | head -1
mariadb --version
$WP core version
$WP plugin list --fields=name,status,version
systemctl is-active nginx php8.3-fpm mariadb || true
if [ "${SSL_MODE}" = "letsencrypt" ]; then
    certbot certificates
    systemctl list-timers certbot.timer --no-pager || true
fi
curl -sI "https://${DOMAIN}/" --resolve "${DOMAIN}:443:127.0.0.1" -k | head -5 || true

# The admin password goes to a root-only file, never to stdout, so install-log.txt is safe to share.
set +x
umask 077
printf 'WordPress admin for https://%s/wp-admin\nuser: %s\npassword: %s\n' "${DOMAIN}" "${ADMIN_USER}" "${ADMIN_PASS}" > /root/ecodesk-admin.txt
echo
echo "================================================================"
echo " WordPress installed at https://${DOMAIN}"
echo " Admin:    https://${DOMAIN}/wp-admin   user: ${ADMIN_USER}"
echo " Password: saved in /root/ecodesk-admin.txt (read it with: cat /root/ecodesk-admin.txt,"
echo "           store it in a password manager, then delete the file)"
if [ "${SSL_MODE}" = "letsencrypt" ]; then
    echo " Next: in Cloudflare switch @ and www to Proxied and set SSL/TLS to Full (strict)."
else
    echo " Next: install the Cloudflare Origin CA certificate at ${SSL_CERT} / ${SSL_KEY},"
    echo "       then: nginx -t && systemctl reload nginx"
fi
echo " Then follow docs/milestone-2-runbook.md (Rank Math, cache, Smush, GA4, GSC, UpdraftPlus)."
echo "================================================================"
