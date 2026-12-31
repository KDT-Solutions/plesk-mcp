# Changelog

## Unreleased

- `GET /ha`: mit `HA_TOKEN` zusätzlich zur Adresse ein eigenes Bearer-Token.
- Leistungserfassung: ausführende Tools nehmen `work_ticket` und `work_purpose` entgegen, damit Arbeit dem richtigen Ticket zugeordnet wird.
- Leistungserfassung (optional, `WORKLOG_URL`): jeder Tool-Aufruf wird mit Zeitpunkt, Tool und Ziel an locationTime gemeldet (gelesen oder ausgeführt), ohne Befehle, Passwörter oder Inhalte. Ein Ausfall blockiert kein Tool.
- Neu: `GET /ha` liefert offene Shop-Bestellungen für ein Dashboard (`HA_ALLOWED_IPS`, `HA_SHOP_DB`, `HA_SHOP_DB_PREFIX`, siehe README). Ohne diese Variablen aus. Tests in `tests/test_ha.py`.
- `mail_service_set`: Status-Erkennung kennt jetzt auch "Enabled"/"Disabled" und "Not configured" (so zeigt Plesk 18.0.8x den Mail-Dienst an). Vorher meldete das Tool "unbekannt" und eine falsche Warnung "Zielzustand nicht erreicht", obwohl die Umstellung geklappt hatte.

## 0.48

- `pagespeed_insights`: neue Kategorie `agentic-browsing` (Lighthouse "Agentisches Browsing", API-Kategorie `AGENTIC_BROWSING`, u.a. Audit des ARD-Manifests `/.well-known/ard.json`). `categories="all"` umfasst jetzt alle fünf Kategorien. Neues Feld `agentic_browsing_audits` mit allen Audits der Kategorie samt Score (1, 0.9 bei Warnungen, 0, null = nicht anwendbar), Modus, Erklärung, Warnungen und Detail-Einträgen.
- Tests in `tests/test_pagespeed.py`.

## 0.47

- `wc_order_mark_shipped`: neuer Parameter `no_tracking` (alternativ `tracking_number` "ohne", "none" oder "-") für Sendungen ohne Tracking, z.B. als Brief. Es wird keine Sendungsnummer eingetragen und auch keine vom Label-Plugin übernommen, nur der Status gesetzt (mit WooCommerce-Kundenmail wie bisher). Bestellnotiz "Als verschickt markiert (plesk-mcp), ohne Sendungsnummer." Ohne Zielstatus (`set_completed=false` ohne `status`) Abbruch.
- Tests in `tests/test_wc_order.py`.

## 0.46

- Neues Tool `hosting_set_forwarding(domain, target_url, frame, confirm)`: Hosting-Typ einer Domain auf Weiterleitung stellen (Plesk-Boardmittel, `plesk bin domain --update <domain> -hosting true -hst_type std|frm -target_url <url>`), z.B. eine Alt-Domain per 301 auf die Hauptdomain. Nur für Domains ohne Hosting oder mit bestehender Weiterleitung (Ziel ändern); Domains mit Webhosting werden abgelehnt. Ziel-URL nur http(s). Vorschau ohne `confirm=true`, Kontrolle über `psa.domains.htype`/`forwarding`, Audit-Log.
- `hosting_set_forwarding`: neuer Parameter `ip`. Plesk verlangt beim Einschalten des Hostings (`-hosting true`) zwingend `-ip`; ohne Angabe wird die einzige Shared-IP des Servers verwendet, eine fremde IP wird abgelehnt. Die Vorschau zeigt die IP. Ein von Plesk angehängter Schrägstrich am Ziel (`https://example.com/`) löst keine Warnung mehr aus.
- Tests: `tests/test_hosting_forwarding.py`.

## 0.45

- Neues Tool `mail_service_set(domain, enabled, confirm)`: Mail-Dienst einer Domain ein/aus (`plesk bin domain --update <domain> -mail_service true|false`), z.B. nach dem Umzug der Postfächer zu Microsoft 365, damit Plesk Mails an die Domain nicht mehr lokal zustellt. Postfächer bleiben erhalten. Vorschau ohne `confirm=true`, Kontrolle per `domain --info`, Audit-Log.
- Tests: `tests/test_mail_service.py`.

## 0.44

- Neues Tool `mail_set_password(address, password, confirm)`: Passwort eines bestehenden Postfachs neu setzen (`plesk bin mail --update <adresse> -passwd ''`), z.B. für eine IMAP-Migration. Passwort wie bei `mail_create` über stdin und `PSA_PASSWORD`, nie in Kommandozeile oder Ausgabe; 12-128 Zeichen; Vorschau ohne `confirm=true`; Audit-Log ohne Passwort.
- Tests in `tests/test_mail_create.py`.

## 0.43

- `wp_comment_list` und `wp_comment_moderate`: jeder Eintrag hat das Feld `typ`, WooCommerce-Produktbewertungen zusätzlich `bewertung` (Sterne 1-5 aus dem Comment-Meta `rating`). Neuer Parameter `type` bei `wp_comment_list` (`""`, `comment`, `review`): WooCommerce blendet Bewertungen in der Standardliste aus, mit `type="review"` erscheinen sie.
- Plugin-Code tabside-mcp 2.6.1 übernommen (vorher 2.4.1).
- Neues Tool `wp_login_link_create(site, ttl_minutes, redirect, confirm)`: Einmal-Anmeldelink (Magic Link) für den wp-admin ohne Passwort, für den ersten Administrator der Seite. Gültig 1-30 Minuten (Vorgabe 10), einmalig, Bestätigungsseite vor dem Login, nur HMAC des Tokens gespeichert, höchstens 3 offene Links, `redirect` nur innerhalb wp-admin. Ohne aktives Plugin legt das Tool das Must-Use-Plugin `tabside-mcp-login-link.php` an (Quelltext aus `wpsite.login_link_mu_source()`, nur bei diesem Tool im Skript), das sich selbst löscht, sobald kein offener Link mehr da ist. Erzeugen und Einlösen stehen in `wp_audit_log`.
- Neues Tool `wp_elementor_template_create` (aus WordPress-MCP).
- `wptc_repair` liefert auch ohne nötige Reparatur `done` und `errors`.
- Tests: `tests/test_wpsite.py` (MU-Quelltext, Registrierung, optionaler Integrationstest ohne aktives Plugin).

## 0.42

- Neues Tool `mail_create(address, password, forward_to, confirm)`: Postfach auf einer bestehenden Domain (`plesk bin mail --create <adresse> -mailbox true -passwd ''`). Das Passwort geht als Zeile auf stdin an `bash -s` und über `PSA_PASSWORD` an Plesk, erscheint in keiner Kommandozeile und keiner Ausgabe; leer = zufällig auf dem Server. Optional `forward_to` für eine zusätzliche Weiterleitung.
- Neues Tool `mail_forward_create(address, forward_to, confirm)`: reine Weiterleitung bzw. Verteiler ohne Postfach (`-mailbox false -forwarding true -forwarding-addresses add:...`).
- Beide: Vorschau ohne `confirm=true`, Abbruch bei unbekannter Domain oder bestehender Adresse, Kontrolle per `mail --info`, Audit-Log (ohne Passwort).
- Tests: `tests/test_mail_create.py`.

## 0.41

- Neu: Nur-Lese-Modus (`MCP_READ_ONLY=true`). Registriert werden nur Tools mit `readOnlyHint=true`; schreibende Tools existieren für den Client nicht, `PUT /upload/{id}` antwortet mit `403`, das Papierkorb-Aufräumen beim Start läuft nicht. Die 37 lesenden Tools in `server.py` sind dafür als lesend markiert (`annotations=_READ_ONLY_TOOL`) - Clients sehen die Markierung auch im normalen Betrieb.
- Neu: Betrieb ohne root-Login (`PLESK_SSH_SUDO=true` mit eigenem `PLESK_SSH_USER`). Kommandos laufen als `sudo -n -H -- /bin/bash -c '<kommando>'`, SFTP über `sudo -n -H -- <sftp-server>`; lehnt sudo ab, kommt eine klare Fehlermeldung. Neue Variablen `PLESK_SSH_SUDO_SHELL` und `PLESK_SSH_SUDO_SFTP_SERVER`. Einrichtung und Grenzen (die Rechte bleiben die von root) im README unter "Betrieb ohne root".
- `get_version` meldet zusätzlich `read_only` und `ssh_sudo`.
- Lizenz: AGPL-3.0-only (`LICENSE`, Abschnitt "Lizenz" im README, Copyright KDT-Solutions GmbH). Der Lizenztext liegt auch im Docker-Image, `get_version` meldet `license` und `source` (Adresse des Quelltexts, über `SOURCE_URL` änderbar).
- Ohne die neuen Variablen ändert sich am Verhalten nichts.
- Tests: `tests/test_read_only.py`, `tests/test_ssh_sudo.py`.

## 0.40

- Fix `wc_coupon_get`, `wc_coupon_list`, `wc_coupon_create`, `wc_coupon_update` und `wc_coupon_delete`: `wp wc shop_coupon list` kennt kein `--status` ("unknown --status parameter"), dadurch schlugen alle Gutschein-Tools fehl, die per Code suchen. Gutschein-IDs kommen jetzt über `wp post list --post_type=shop_coupon` (inkl. Entwürfe/geplante), Details per ID mit `wp wc shop_coupon get`.
- Fix `wp_option_update`: Kontrolle nach dem Schreiben vergleicht einfache Werte textuell wie WordPress sie speichert (z.B. `1` -> `"1"`, `true` -> `"1"`); bisher meldete z.B. `blog_public=1` fälschlich "Teilweise fehlgeschlagen".
- Fix `db_create`: sed las sein Programm (mit dem DB-Passwort) als System-User über `-f /dev/stdin`; das Neu-Öffnen der root-eigenen Pipe nach `runuser` scheiterte mit "Permission denied" (DB und Benutzer waren angelegt, die `wp-config.php` blieb unverändert). Jetzt `sed -f -`, das das bereits offene stdin liest.
- Neues Tool `ssl_letsencrypt(domain, email, include_www, aliases, redirect_https, confirm)`: Let's-Encrypt-Zertifikat über die Plesk-Erweiterung (`plesk bin extension --exec letsencrypt cli.php -d ... -m ...`), optional inkl. Domain-Aliase im selben Zertifikat und HTTP->HTTPS-Weiterleitung (`site --update -ssl-redirect true`). Vorschau ohne `confirm=true`, Audit-Log.

## 0.39

- Neues Tool `customer_create(login, name, email, company, notify, confirm)`: neuer Plesk-Kundenaccount (`plesk bin customer --create ... -passwd ''`), Passwort zufällig auf dem Server über `PSA_PASSWORD`, nie ausgegeben. Vorschau ohne `confirm=true`, Kontrolle per `customer --info`, Audit-Log.

## 0.38

- Neue Tools für den Umzug einer Website auf den Server:
  - `subscription_create`: Subscription MIT Webhosting (`plesk bin subscription --create ... -hosting true -hst_type phys -login <system_user> -passwd ''`). Das Passwort des System-Users wird auf dem Server zufällig erzeugt und über `PSA_PASSWORD` übergeben, nie ausgegeben. Die Prüfungen von `domain_create` (Domain, Kunde, Paket, Shared-IP) sind in `_new_subscription_check` zusammengefasst.
  - `domain_alias_create`: Domain-Alias (`plesk bin domalias --create`), Standard 301-Weiterleitung auf die Hauptdomain, Mail und DNS aus.
  - `db_create`: Datenbank + Benutzer (`plesk bin database --create` / `--create-dbuser`), Zugangsdaten direkt in eine bestehende `wp-config.php` (sed als System-User, Programm über stdin), Kontrolle per Login und Passwortabgleich; Passwort nie im Chat oder in einer Kommandozeile. Optional `wp config shuffle-salts` (inkl. `WP_CACHE_KEY_SALT`).
  - `extract_archive`: ZIP bzw. zusammengesetzte Teilstücke als System-User entpacken; Einträge mit `..`, absolutem Pfad oder Symlinks werden abgelehnt, danach `chmod -R go-w`.
  - `wp_db_import`: `wp db import` als System-User mit den Zugangsdaten der `wp-config.php` (kann nur in diese Datenbank schreiben); bei vorhandenen Tabellen nur mit `replace_existing=true` und Backup.
  - `wp_search_replace`: `wp search-replace --all-tables-with-prefix --precise` mit Vorschau (`--dry-run`), Backup, `wp cache flush` und Kontrolle.
- Neue Umgebungsvariable `MIGRATE_TIMEOUT` (Standard 1800 s) für Entpacken/Import.
- Tests: `tests/test_site_migration.py`.

## 0.37

- Neues Tool `mail_dkim_set(domain, enabled, confirm)`: schaltet die DKIM-Signierung ausgehender Mails einer Domain ein/aus (`plesk bin domain_pref --update <domain> -sign_outgoing_mail true|false`). Vorschau ohne `confirm=true` (aktueller Status, vorhandene `_domainkey`-Records), danach Kontrolle des Status, Ausgabe der `_domainkey`-Records aus der Plesk-Zone und Eintrag im Audit-Log. Anlass: Ablehnungen durch Outlook/Hotmail ("Message lacks SPF/DKIM/DMARC Auth Records") bei Domains ohne DKIM.
- Tests: `tests/test_mail_dkim.py`.

## 0.36

- Neu: die WordPress-Tools des WordPress-MCP für alle WordPress-Seiten auf dem Plesk-Server, ohne Plugin auf der Seite (62 Tools, z.B. `wp_post_get`, `wp_post_update`, `wp_elementor_replace_text`, `wp_menu_get`, `wp_user_list`, `wp_user_update`, `wp_media_upload`). Der PHP-Code des Plugins `tabside-mcp` 2.4.1 liegt im Image (`wpsite/php/`) und läuft per `wp eval-file -` als System-User der Subscription, als erster Administrator der Seite. Parameter `site` = Domain oder `domain:<wp_path>`. Vorschau ohne `confirm=true`, Sicherungen und Protokoll in der Datenbank der Seite, zusätzlich Audit-Log `wpsite_write`. Vorhandene gleichnamige Tools des plesk-mcp bleiben unverändert (siehe README).
- Neue Abhängigkeiten `mammoth` und `beautifulsoup4` (für `wp_docx_to_content`); das Image kopiert zusätzlich `wpsite/`, Änderungen dort lösen den Build aus und zählen zur Version.
- Tests: `tests/test_wpsite.py` (inkl. optionalem Integrationstest gegen eine lokale WordPress-Installation).

## 0.35.2

- Sicherheit: Backups, die `write_vhost_file`, `replace_in_vhost_file(s)`, `upload_begin` und `move_vhost_file` (overwrite) als `<datei>.bak-<Zeitstempel>` neben der Datei anlegen, bekommen jetzt immer die Rechte `0600` (Besitzer bleibt der Abo-User). Vorher übernahmen sie die Rechte des Originals (meist `0644`) und lagen damit im Docroot für nginx/Apache lesbar: Die Kopie einer `.php`-Datei mit Zugangsdaten (z.B. `config.php`, `wp-config.php`) wurde unter `…/config.php.bak-…` als Klartext ausgeliefert.
- Wird ein `.bak-`Backup mit `move_vhost_file` zurückgespielt, bekommt die Datei wieder die Rechte der ersetzten Datei (bzw. `0644` bei neuem Namen), damit z.B. CSS/JS weiter ausgeliefert werden.
- Tests: Backup-Rechte bei Upload, Ersetzen und Zurückspielen.

## 0.35.1

- Brute-Force-Bremse für das Bearer-Token: nach `AUTH_MAX_FAILURES` (Standard 10) fehlgeschlagenen Token-Prüfungen innerhalb von `AUTH_FAILURE_WINDOW` Sekunden (Standard 600, gleitendes Fenster, prozessweit) antwortet der Server auf Requests ohne gültiges Token mit `429 {"error": "too many failed attempts"}` und `Retry-After` statt `401`. Requests mit gültigem Token werden nie gebremst; `/healthz` und `/upload/` (eigenes Rate-Limit) bleiben unverändert. Fehlversuche und Sperren werden als WARNING (Quelle, Pfad) geloggt, nie das Token. Ungültige Env-Werte fallen auf den Standard zurück.
- Tests: `tests/test_http_auth.py` (401 bis zur Grenze, 429 mit `Retry-After`, gültiges Token trotz Sperre, Env-Override).

## 0.35

- `wc_order_get`: liefert pro Position `backordered` (Menge im Lieferrückstand, WooCommerce-Positions-Meta "Backordered" in der Shop-Sprache) und für die Bestellung `backordered` true/false, dazu `label_tracking_list` mit allen Etiketten der Bestellung (Label-Plugin, eine Nummer pro Etikett, das letzte zuletzt; `label_tracking` bleibt das zuletzt erstellte).
- `wc_order_mark_shipped`: neuer Parameter `status` (Slug ohne `wc-`, z.B. `partial-shipped` für "Teilweise versendet" bei Teillieferungen mit Rückstand). Der Status muss im Shop registriert sein (`wc_get_order_statuses`), sonst Abbruch ohne Statusänderung; leer = wie bisher nach `set_completed`. Vorschau zeigt `status_ziel`.
- Tests: `tests/test_wc_order.py` (Validierung, PHP-Vorlagen gegen WooCommerce-Stubs).

## 0.34

- Neues Tool `wp_sites_overview(filter, max_backup_age_days)`: findet alle WordPress-Installationen auf dem Server (wp-config.php unter /var/www/vhosts, unabhängig vom WP Toolkit) und liefert pro Installation `domain` + `wp_path` für die übrigen `wp_*`-Tools, URL, WordPress-Version, Datenbank sowie - wenn WP Time Capsule installiert ist - Speicherdauer, Backup-Ziel und letzte erfolgreiche Sicherung (`backup_alt`, wenn älter als `max_backup_age_days`). Rein lesend.
- Neues Tool `wp_core_update(domain, wp_path, version, minor_only, confirm)`: WordPress-Core-Update per WP-CLI als System-User. Vorher Datenbank-Export unter `.plesk-mcp/wp-core-backups/<backup_id>/`, danach `wp core update-db`, Kontrolle von Version und Startseite; bei neuem 5xx automatisches Zurückstellen auf die alte Version inkl. Datenbank. Ohne `confirm=true` nur Vorschau, Eintrag im Audit-Log.
- Neues Tool `wptc_set_revision_limit(domain, wp_path, days, confirm)`: setzt die WPTC-Speicherdauer (1..365 Tage) in der WPTC-Tabelle der Installation, mit Vorschau, Kontrolle und Audit-Log.
- Tests: `tests/test_wp_core_wptc.py`.

## 0.33

- Neues Tool `domain_create(domain, owner, service_plan, ip, notify, confirm)`: legt eine Domain als neue Subscription ohne Hosting an (`plesk bin subscription --create <domain> -owner <login> -service-plan <plan> -ip <ip> -hosting false -notify false`). Danach können die DNS-Records mit den `dns_*`-Tools gesetzt werden.
  - Prüft vorher: Domain existiert noch nicht, Kundenaccount vorhanden (oder `admin`), Servicepaket vorhanden (Liste aus `psa.Templates`), IP ist eine Shared-IP des Servers; ohne `ip` wird die einzige Shared-IP genommen, bei mehreren muss sie angegeben werden.
  - Ohne `confirm=true` nur Vorschau. Danach Kontrolle der Subscription, Ausgabe der angelegten DNS-Zone und Eintrag im Audit-Log.
- Tests: `tests/test_domain_create.py`.

## 0.32

- Neues Tool `wc_order_create`: legt eine WooCommerce-Bestellung über die WooCommerce-API an (`wc_create_order`, `add_product`, `set_address`, Versandposition, `calculate_totals`, `update_status`, Lagerabbau), damit alle Hooks wie bei einer Shop-Bestellung laufen (z.B. Druck- und ERP-Plugins bei "processing").
  - Parameter: Rechnungs- und Lieferadresse (Lieferadresse leer = Rechnungsadresse), Positionen mit Produkt- oder Variations-ID, Menge und optionalem Stückpreis (z.B. 0 für Muster), Versandart als `<methode>:<instanz>` mit optionalen Versandkosten, Status (Standard `processing`), `suppress_customer_emails`, Kundenhinweis und interne Notiz.
  - Ohne `confirm=true` nur Vorschau: Positionen mit Shop- und Bestellpreis, Lager, Adressen, Versandart, Status, Mailverhalten, verfügbare Versandarten und Bestellungen derselben E-Mail der letzten 24 Stunden.
  - `suppress_customer_emails=true` schaltet beim Anlegen alle WooCommerce-Kundenmails ab, Admin-Mails bleiben. Gilt nur für diesen Aufruf.
  - Fester PHP-Code per `wp eval`, alle Werte geprüft als JSON per stdin, Eintrag im Audit-Log.
- Tests: `tests/test_wc_order_create.py` (Validierung, Vorschau, `php -l` und Ablauf der PHP-Templates gegen WooCommerce-Stubs).

## 0.31.x

- `wc_order_get` / `wc_order_mark_shipped`: unterstützen neben WooCommerce Shipment Tracking (`wc_st_add_tracking_number`) auch Advanced Shipment Tracking ab 4.x (`ast_add_tracking_number`, Anbieter-Slug, Status setzt weiterhin das Tool). `tracking_function` liefert jetzt den Namen der gefundenen Funktion statt true/false.

## 0.31

- Neue Tools `wc_stock_get` und `wc_stock_update` für den WooCommerce-Lagerbestand. Produkt per ID oder Artikelnummer (SKU, z.B. EAN-13). `wc_stock_update` setzt den Bestand (`quantity`) oder erhöht/verringert ihn (`change`, max. ±10000), optional nur wenn der aktuelle Bestand `expected` entspricht. Gebucht wird über `wc_update_product_stock` (atomar; bei Varianten mit Lager auf dem Hauptprodukt dort), nur bei aktiver Lagerverwaltung. Fester PHP-Code per `wp eval`, Werte als JSON per stdin, ohne `confirm=true` nur Vorschau, danach Kontrolle und Eintrag im Audit-Log (Produkt, Aktion, vorher/nachher, Grund).
- Tests: `tests/test_wc_stock.py`.

## 0.30

Security-Härtung nach Review (Minor, weil `run_diagnostic` restriktiver wird und `write_vhost_file`/`replace_*` neue Pflichten haben).

- **`run_diagnostic`: Positiv-Listen je Utility** statt reiner Blacklist. Bisher liessen sich u.a. `plesk bin domain -r <domain>` (= `--remove`), `-c`/`-u` (= `--create`/`--update`), `plesk bin extension -i <zip>` (= `--install`), beliebige WP-CLI-Schreibaktionen über `plesk ext wp-toolkit --wp-cli`, `journalctl --vacuum-*`/`--rotate`, `dmesg -C` und `hostname <name>` ausführen - alles ohne `confirm`. Jetzt:
  - `plesk`: nur `plesk version`, `plesk bin <utility> -i|--info|-l|--list|--show-*` (`-i` nur bei Domain-/Kunden-Utilities, `--show-password` gesperrt) und `plesk ext <name> --list|--info`; `-c/-u/-r/-i/-e`, weitere `--`-Optionen nach der Aktion und `--wp-cli`/`-wp-cli` gesperrt (WP-Änderungen nur über die `wp_*`-Tools).
  - `systemctl`: nur `status`, `is-active`, `list-units`, `show`, `cat` (`list-timers`, `is-enabled`, `list-unit-files` u.a. nicht mehr).
  - `journalctl`: `--vacuum-size/-time/-files`, `--rotate`, `--flush`, `--sync`, `--relinquish-var`, `--setup-keys`, `--cursor-file`, `-f/--follow` gesperrt; `dmesg`: `-C/-c/--clear/--read-clear/-n/-D/-E/-w/-W` gesperrt; `tail`: `-f/-F/--follow/--pid/--retry` gesperrt; `hostname` nur ohne Argumente.
  - `find`, `du` und `grep -r`/`zgrep -r` nur mit mindestens einem absoluten Pfad ohne Shell-Expansionen (`$`, `{}`, `~`) unterhalb von `/var/www/vhosts`, `/var/log`, `/etc/nginx`, `/etc/httpd` oder `/usr/local/psa`; `find` ohne `-exec/-execdir/-ok/-okdir/-delete/-fprint*/-fls` und ohne `-L/-H/-follow`; `du` ohne `-L/-D/-H/--files0-from`; `grep -R`/`--dereference-recursive` gesperrt.
  - `/dev/zero`, `/dev/urandom`, `/dev/random`, `/dev/mem`, `/proc/kcore`, `/proc/kmsg` u.ä. sind in jeder Position gesperrt (auch `--file=/dev/zero`).
  - Pipes werden auch ohne Leerzeichen (`cat x|plesk ...`) segmentweise geprüft (`shlex` mit `punctuation_chars`).
  - Das Kommando läuft auf dem Server unter `timeout -k 5 <DIAG_TIMEOUT> sh -c '...'` (neue Variable `DIAG_TIMEOUT`, Standard 60 s), dazu harte Deadline im Container.
- **SSH-Ausgabe begrenzt:** `_ssh_exec`/`_client_exec` lesen chunkweise mit Inaktivitäts-Timeout, harter Gesamtlaufzeit (neue Variable `PLESK_SSH_MAX_RUNTIME`, Standard 1800 s; lange Tools haben eigene Werte) und 4 MB Obergrenze je Strom - danach wird der Kanal geschlossen und `[Ausgabe gekürzt auf 4 MB - Kommando abgebrochen]` angehängt. Vorher las `stdout.read()` unbegrenzt in den RAM (OOM bei `cat /dev/zero`, `find /`). `search_log`/`search_main_nginx_log` klemmen `lines` auf 1..5000 (`lines=-1` ergab `tail -n -1` = ganze Datei).
- **`write_vhost_file`, `replace_in_vhost_file`, `replace_in_vhost_files`** durchlaufen dieselbe Prüfkette wie `upload_begin`/`fetch_to_vhost`/`move_vhost_file`/`delete_vhost_file`: `domain` muss die Hauptdomain einer Subscription sein (`_vhost_ctx`), geschützte Bereiche (`conf`, `logs`, `.ssh`, `statistics`, Mail-Ordner, Dotfiles im Vhost-Root, Docroot selbst, `cgi-bin`, chroot-Skelett) werden abgelehnt, ausführbare Dateien (`.php`, `.htaccess`, `.user.ini`, ... - bei `replace_in_vhost_files` auch als glob-Treffer) nur mit dem **neuen Parameter `allow_executable=true`**. Vorher konnte z.B. `.ssh/authorized_keys` im Vhost-Root oder `.htaccess` ohne Flag geschrieben werden. `write_vhost_file` ist auf `UPLOAD_MAX_BYTES` begrenzt und prüft den freien Platz (`UPLOAD_MIN_FREE_MB`) wie der Upload. **Breaking:** Bestehende Aufrufe von `write_vhost_file`/`replace_*` auf `.php`/`.htaccess` brauchen neu `allow_executable=true`.
- **DB-Passwort nicht mehr in der Kommandozeile:** `db_list`/`db_query`/`db_search` lesen das Plesk-Admin-Passwort erst auf dem Server (`MYSQL_PWD="$(cat /etc/psa/.psa.shadow)" mysql ...`). Bisher stand `MYSQL_PWD='<passwort>'` im Kommandostring der Remote-Shell (`/proc/<pid>/cmdline`, für alle lokalen User lesbar) und das Passwort wurde in den Container übertragen; `_db_admin_password` (das die Ausgabe von `cat` in Fehlermeldungen übernommen hätte) entfällt.
- **SSH-Host-Key Pflicht:** Ohne `PLESK_SSH_HOST_KEY` oder `PLESK_SSH_KNOWN_HOSTS` startet der Server nicht mehr (wie bei fehlendem `MCP_API_KEY`); `AutoAddPolicy` entfernt. **Breaking** für Setups ohne gepinnten Key.
- **`MCP_API_KEY` mindestens 32 Zeichen** (sonst kein Start, Meldung mit Erzeugungsbeispiel); Bearer-Vergleich zeitkonstant mit `hmac.compare_digest`.
- **Upload-Rate-Limit** zählt nur noch Fehlversuche (ungültiges/abgelaufenes Token) und greift erst nach der Token-Prüfung - ein gültiger Upload wird nicht mehr durch fremde Fehlversuche aus demselben Proxy-Bucket blockiert. Warnung beim Start, wenn `PUBLIC_BASE_URL` gesetzt, aber `UPLOAD_TRUSTED_PROXIES` leer ist.
- **`plesk_api_get`:** Pfad auf `[A-Za-z0-9_/-]` begrenzt, `..`, `?`, `#` abgelehnt (httpx hätte `..` normalisiert und Requests ausserhalb von `/api/v2/` erlaubt).
- **Docker:** Container läuft als Non-Root-User (UID 10001, wie infra-mcp); `requirements.txt` exakt gepinnt (`mcp[cli]==2.3.0`, `paramiko==5.1.0`, `httpx==0.28.1`, `starlette==1.8.0`, `uvicorn==0.54.0`). Gemountete Secrets/Audit-Log müssen für UID 10001 lesbar bzw. schreibbar sein.
- Tests: `tests/test_diagnostic.py` (Umgehungen aus dem Review abgelehnt, übliche Diagnosekommandos erlaubt, `search_log`-Klemmung, `_mysql_exec`, `plesk_api_get`), `tests/test_ssh_exec.py` (lokaler paramiko-Mini-SSH-Server: Host-Key-Pinning, Ausgabe-Kürzung, Deadline, Inaktivitäts-Timeout, `timeout`-Wrapper), Erweiterungen in `tests/test_http_auth.py` (Token-Länge, `compare_digest`, Startprüfungen), `tests/test_vhost_files.py` (`write_vhost_file` auf `.ssh/authorized_keys`/`.htaccess`, Grössenlimit, Rate-Limit nur Fehlversuche) und `tests/test_replace.py` (`allow_executable`, geschützte Pfade).

## 0.29

- Neue Tools `wc_order_get` und `wc_order_mark_shipped` für WooCommerce-Bestellungen. `wc_order_get` zeigt Status, Betrag, Adressen, Positionen, eingetragene Sendungsverfolgung und die Sendungsnummer eines Label-Plugins (`_spap_tracking`). `wc_order_mark_shipped` trägt die Sendungsnummer über das Shipment-Tracking-Plugin ein (`wc_st_add_tracking_number`, Provider-Standard `swiss-post`, leer = Nummer aus dem Label-Plugin) und setzt den Status auf "Abgeschlossen" (`set_completed=false`: nur Tracking). Fester PHP-Code per `wp eval`, Werte als JSON per stdin, ohne `confirm=true` nur Vorschau, danach Kontrolle. Ersetzt Einmal-PHP-Skripte im Webroot.
- Tests: `tests/test_wc_order.py`.

## 0.28

- WP-CLI startet mit dem `memory_limit` der Domain: Alle WP-CLI-Aufrufe (`wp_option_*`, `wp_custom_css_*`, `wp_comment_*`, `wp_plugin_*`, `wp_theme_*`, `wc_coupon_*`) laufen über eine gemeinsame Funktion und rufen die WP-CLI-Phar als `<php der Domain> -d memory_limit=<wert> -d display_errors=stderr <wp-cli> ...` auf. Vorher lief WP-CLI mit dem PHP-CLI-Standard (128M) und brach bei grösseren Installationen (z.B. WooCommerce plus Jetpack) mit "Allowed memory size ... exhausted" ab.
  - Wert aus `plesk bin site --show-php-settings` ("Additional directives" vor den Standardfeldern), mindestens 256M, `-1` bzw. über 2048M wird zu 2048M. Strikte Prüfung (Zahl plus optional K/M/G), kein Shell-Interpolieren.
  - Nicht ermittelbar: 512M, im Ergebnis als `hinweis_memory_limit` vermerkt. Der verwendete Wert steht als `php_memory_limit` im Ergebnis.
  - Massgebend ist der Exit-Code: PHP-/WP-CLI-Warnungen (Warning, Notice, Deprecated) werden aus der Ausgabe entfernt, machen einen erfolgreichen Aufruf nicht mehr zum Fehler und stehen separat unter `warnungen`. Fehlermeldungen enthalten die letzten Zeilen ohne diese Warnungen.
- Neue Tools `wp_theme_list`, `wp_theme_update` und `wp_theme_rollback` analog zu den Plugin-Tools: Vorschau ohne `confirm`, tar.gz-Backup je Theme unter `/var/www/vhosts/<domain>/.plesk-mcp/wp-theme-backups/<backup_id>/`, Kontrolle von Versionen und Startseite, automatisches Zurückstellen bei neuem 5xx (deutlich gemeldet), Hinweis bei aktivem Child-Theme mit aktualisiertem Parent-Theme. Plugin- und Theme-Tools nutzen denselben Unterbau.
- Version: Der Patch-Teil zählt jetzt die Commits seit der letzten Änderung von `_VERSION_BASE` (lokal und im GitHub-Workflow). Eine neue Basis beginnt damit bei `.0`, diese Version ist `0.28.0`.
- Tests: `tests/test_wp_cli_memory.py`, `tests/test_wp_theme.py`.

## 0.27

- Neue Tools `wp_plugin_list`, `wp_plugin_update` und `wp_plugin_rollback` für WordPress-Plugin-Updates per WP-CLI (als System-User der Subscription, nie root).
  - `wp_plugin_list` zeigt Status, installierte Version und verfügbares Update je Plugin (`only_updates=true` nur Plugins mit Update).
  - `wp_plugin_update`: einzelne Plugins (`plugins`, Slugs) oder `all_updates=true` für alle mit verfügbarem Update; optional `version` für genau ein Plugin (auch Downgrade). Must-use-Plugins und Drop-ins werden übersprungen. Ohne `confirm=true` nur Vorschau alt/neu.
  - Mit `confirm=true` vorher Backup jedes Plugins als tar.gz unter `/var/www/vhosts/<domain>/.plesk-mcp/wp-plugin-backups/<backup_id>/` (0600, mit Manifest), dann `wp plugin update`, danach Kontrolle der Versionen und der Startseite. Liefert die Startseite vorher keinen 5xx-Fehler und danach schon, werden die Plugins automatisch zurückgestellt.
  - `wp_plugin_rollback(backup_id)` stellt alle oder einzelne Plugins aus dem Backup wieder her und sichert vorher den aktuellen Stand. Datenbank-Änderungen eines Updates werden nicht zurückgestellt.
  - Neue Umgebungsvariable `WP_PLUGIN_UPDATE_TIMEOUT` (Standard 600 Sekunden).
- Tests: `tests/test_wp_plugin.py` (Validierung ohne Serverzugriff).

## 0.26

- Neue Tools `wp_custom_css_show`, `wp_custom_css_update` und `wp_custom_css_rollback` für das "Zusätzliche CSS" des WordPress-Customizers (Design > Customizer > Zusätzliches CSS, `custom_css`-Post je Theme). Damit landet CSS dort, wo es auch im Backend sichtbar und editierbar ist, statt als mu-Plugin oder Theme-Datei.
  - Läuft wie `wp_option_update` über WP-CLI als System-User der Subscription (nie root): `wp eval` mit festem PHP-Code (`wp_get_custom_css`/`wp_update_custom_css_post`), das CSS wird per stdin übergeben und steht nie im Code; der Theme-Name nur nach Regex-Prüfung als Literal. WordPress legt dabei wie im Customizer eine Revision an.
  - `mode`: `replace` (Standard) oder `append`; `stylesheet` leer = aktives Theme, sonst Theme-Verzeichnis (Hinweis, wenn es nicht das aktive ist).
  - Ohne `confirm=true` nur Vorschau mit Unified-Diff alt/neu; mit `confirm=true` vorher JSON-Backup des alten CSS unter `/var/www/vhosts/<domain>/.plesk-mcp/wp-custom-css-backups/<backup_id>.json` (0600, Subscription-User), dann Schreiben, erneut Lesen und Kontrolle, danach `wp cache flush` (best effort). Grenzen: 512 KB, kein Nullbyte, kein `</style`.
  - `wp_custom_css_rollback(backup_id)` stellt das damalige komplette CSS wieder her und legt vorher selbst ein Backup an.
- Neue Tools `wp_comment_list` und `wp_comment_moderate` zur Kommentar-Moderation per WP-CLI (z.B. Spam-Kommentare aus "Bitte moderiere"-Mails erledigen). `wp_comment_list` listet Kommentare nach Status (`hold`/`approve`/`spam`/`trash`/`all`, max. 200, Textsuche, Inhalt auf 300 Zeichen gekürzt) plus Zähler. `wp_comment_moderate` führt `spam`, `trash`, `approve`, `unapprove`, `unspam`, `untrash` oder `delete` (endgültig, `--force`) für 1-200 IDs aus - ohne `confirm=true` nur Vorschau mit Autor/E-Mail/Inhalt/Status, mit `confirm=true` Ausführung als Subscription-User und Statuskontrolle je Kommentar danach; WordPress-Hooks (Akismet) laufen mit.
- Neue Tools `wc_coupon_list`, `wc_coupon_get`, `wc_coupon_create`, `wc_coupon_update`, `wc_coupon_rollback` und `wc_coupon_delete` für WooCommerce-Gutscheine über die WooCommerce-CLI (`wp wc shop_coupon`, mit `--user` = erster Administrator der Installation, damit die WooCommerce-Validierung und -Hooks greifen). Felder gegen eine Whitelist geprüft (Code, Typ `percent`/`fixed_cart`/`fixed_product`, Betrag, Ablaufdatum, Limits, Produkt-/Kategorie-IDs, E-Mail-Einschränkungen, Status). `create` prüft vorher, ob der Code schon existiert; `update` zeigt alt/neu je Feld, legt ein JSON-Backup unter `/var/www/vhosts/<domain>/.plesk-mcp/wc-coupon-backups/` an und kontrolliert danach; `delete` verschiebt in den Papierkorb, `permanent=true` löscht endgültig (`--force`), jeweils mit Backup. Alle schreibenden Tools ohne `confirm=true` nur Vorschau.
- Neues Tool `customer_update_email(login, email, confirm)`: setzt die Kontakt-E-Mail eines Plesk-Kundenaccounts per `plesk bin customer --update <login> -email <mail>`. Login und Adresse werden strikt validiert, `admin` ist ausgeschlossen, ohne `confirm=true` nur Vorschau (aktuelle vs. neue Adresse).
- Neue Tools `subscription_suspend(domain, confirm)` und `subscription_activate(domain, confirm)`: sperren bzw. aktivieren eine komplette Subscription per `plesk bin subscription --webspace-off`/`--webspace-on` (z.B. nach Kündigung). Ohne `confirm=true` nur Vorschau mit Inhaber und Status, danach wird der neue Status gelesen und zurückgegeben.
- Neues Tool `subscription_delete(domain, confirm_domain, confirm)`: löscht eine Subscription endgültig (`plesk bin subscription --remove`). Ohne `confirm=true` Vorschau mit Inhaber, Status, Grösse und Mailboxen; ausgeführt wird nur mit `confirm=true` und `confirm_domain` = exakt derselbe Domainname. Danach Kontrolle, ob die Subscription weg ist. Zusatzdomains ohne eigene Subscription werden abgelehnt.
- Neues Tool `customer_delete(login, confirm_login, confirm)`: löscht einen Kundenaccount ohne Domains (`plesk bin customer --remove`), z.B. alte Kontakte. Kunden mit Domains und `admin` werden abgelehnt; ausgeführt wird nur mit `confirm=true` und `confirm_login` = exakt derselbe Login, danach Kontrolle.
- Tests: `tests/test_wp_custom_css.py`, `tests/test_wp_comment.py`, `tests/test_wc_coupon.py`, `tests/test_customer_email.py`, `tests/test_subscription.py` (Validierung ohne Serverzugriff).

## 0.25

- Neuer Endpunkt `GET /healthz` ohne Auth, liefert nur `{"status": "ok"}`. Prüft nur, ob der Prozess antwortet, nicht Plesk oder die SSH-Verbindung. Alle anderen Pfade brauchen weiterhin `MCP_API_KEY` (bzw. `/upload/{id}` das Einmal-Token).
- `HEALTHCHECK` im Dockerfile (Python/urllib auf `/healthz`, interval 30s, timeout 5s, start_period 15s, retries 3).

## 0.24

- Fix `web_server_settings_rollback` für `nginx-directives`, wenn die Datei vor dem Update nicht existierte: Nach dem Entfernen von `vhost_nginx.conf` lief `nginx -t` noch vor dem Reconfigure und schlug fehl, weil die Domain-Konfiguration die Datei noch per `include` einbindet ("No such file or directory"). Der Rollback wurde dadurch abgebrochen und der alte Stand wiederhergestellt. Beim Entfernen entfällt jetzt der Test vor dem Reconfigure; `nginx -t` läuft danach.

## 0.23

- Fix `nginx-directives` in `web_server_settings_update`: `plesk bin domain --update-web-server-settings` kennt keine Option `-nginx-directives` ("Unrecognized option"), Plesk kann die zusätzlichen nginx-Anweisungen per CLI nur anzeigen. Das Tool schreibt jetzt direkt in `/var/www/vhosts/system/<domain>/conf/vhost_nginx.conf`:
  - atomar (Temp-Datei im selben Ordner + rename), Besitzer/Rechte wie die bestehende Datei, neue Datei `root:nginx` `0600`
  - danach `nginx -t`; bei Fehler alte Datei zurück, nichts neu geladen
  - erst dann `plesk sbin httpdmng --reconfigure-domain <domain>`, danach Datei, `nginx -t` und Startseite (5xx) prüfen; bei Fehler alte Datei zurück und erneut Reconfigure
  - Domainname strikt geprüft, Pfad nur unter `/var/www/vhosts/system/<domain>/conf/`, keine Symlinks
  - `nginx-directives` muss allein gesetzt werden
- Rollback-Logik: Wurde nichts geschrieben, läuft kein Rollback mehr und es wird "FEHLER - nichts geändert" gemeldet statt "Zurückstellen fehlgeschlagen" (gilt auch für die übrigen Optionen).
- `web_server_settings_rollback` schreibt für `nginx-directives`-Backups den damaligen Dateistand zurück (bzw. entfernt die Datei, wenn es sie damals nicht gab), mit demselben Ablauf aus Test und Reconfigure.

## 0.22

- `web_server_settings_update`: neue Option `nginx-directives` für die zusätzlichen nginx-Anweisungen einer Domain (Plesk "Zusätzliche nginx-Anweisungen", `vhost_nginx.conf`).
  - Whitelist: nur `add_header`, `expires` und `location`-Blöcke, die ausschliesslich `add_header`/`expires` enthalten; Kommentare und Leerzeilen erlaubt, alles andere wird abgelehnt.
  - Neuer Parameter `mode`: `replace` (Standard, kompletter Inhalt) oder `append` (an den bestehenden Inhalt anhängen).
  - Vorschau und Ergebnis zeigen alt/neu als `diff`, mit Hinweis, wenn bestehende Zeilen ersetzt werden.
  - Mit `confirm=true`: `nginx -t` vorher, Backup, Schreiben per `-nginx-directives <datei>`, danach `nginx -t` und HTTP-Prüfung der Startseite; bei Fehler automatisch zurück auf den alten Stand.
- `web_server_settings_rollback` stellt die nginx-Anweisungen nur zurück, wenn das zugehörige Update sie geändert hat.
- `web_server_settings_show` listet `nginx-directives` unter `aenderbar`; der Inhalt steht weiterhin unter `additional nginx settings`.
