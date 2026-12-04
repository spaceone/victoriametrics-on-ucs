# VictoriaMetrics on UCS

Community integration for UCS 5.2. No warranty or commercial support.

## Installation

Build on UCS with `dpkg-buildpackage -us -uc -b`, install the resulting package and run the pending join script.
Set `victoriametrics/server/retention=240` **before** importing ten years of history, then run `victoriametrics-ucs-apply`.
The default is 12 months.
The database and vmauth start independently of the optional vmagent.
All published ports are loopback-only; Apache exposes only authenticated query/write paths through vmauth.
Local root and local users able to access loopback are trusted: the raw database port is not authenticated.
Do not deploy on a host with untrusted local users without additional isolation.
Containers currently run as root to read private bind-mounted credentials; no privileged mode is used.

## Migration

1. Back up Prometheus and ensure sufficient free disk space. Confirm the actual retention of the running VictoriaMetrics process and the age of the oldest source block.
2. Run `victoriametrics-ucs-migrate enable-remote-write`. This uses the original UCS `custom-prometheus.yml` global fragment mechanism and updates the generated file immediately, validates with promtool and signals reload. It refuses patched `scrape_config_files` configurations and existing remote_write sections. Do not run concurrent App Center configuration operations. Check Prometheus logs and remote-write queue metrics; wait for successful live writes before taking a snapshot.
3. Temporarily enable `--web.enable-admin-api` using the Prometheus App Center setting `prometheus/generic/server/parameters` (preserve other arguments). **First block external access to the Prometheus admin API in Apache**, including any alternate routes. The migration helper does not change this setting or the proxy automatically. Run `victoriametrics-ucs-migrate snapshot`, then disable the admin API again. The helper accesses the container network namespace locally. Alternatively provide an existing consistent TSDB snapshot with `--snapshot /path/to/snapshot`.
4. Run `victoriametrics-ucs-migrate import`. vmctl reads the host snapshot directly, read-only. The default 1ms deduplication handles identical timestamps, not independently scraped samples. Never import a live TSDB directory. Repeated imports are not transactional.
5. Run `victoriametrics-ucs-migrate verify` (smoke test only). Compare historical raw samples, labels, earliest/latest timestamps, monthly and yearly energy queries manually before cutover. No automatic deletion or cutover is performed. Keep Prometheus and the snapshot until verification and backup restore tests succeed.
6. `victoriametrics-ucs-migrate disable-remote-write` removes only the managed fragment if it remains unchanged at the end of the generated configuration. Inspect logs after reload. The password file is retained deliberately.

## Grafana

`victoriametrics-ucs-grafana install` adds a separate datasource to the local admin-dashboard app and restarts its container.
The provisioning file is stored in the host app data directory with the existing provisioning file's owner and mode 0600.
It uses a dedicated generated read-only password, not the existing LDAP machine password.
`remove` provisions deletion of the configured datasource name; do not change the name before removing.
Existing UCS datasource and dashboards remain untouched.
Confirm the actual container can read the file.
The default UID is `victoriametrics`.

## Collector

Only enable `victoriametrics/agent/enabled=yes` after deciding how to stop duplicate scraping.
The listener writes deterministic file discovery targets; existing UCS labels are intended to be preserved.
The collector does not evaluate recording or alerting rules.
Migrate those separately before retiring Prometheus.
Add scrape jobs in `/etc/victoriametrics-ucs/scrape.d/*.yaml` or `scrape.local.yaml` using a top-level `scrape_configs` list; duplicate job names are rejected.
Target files are mounted at `/targets`.
Apply changes with `victoriametrics-ucs-apply`.
The default remote-write destination uses the private Compose network; remote endpoints requiring authentication need additional configuration (not yet implemented).

## Backups

`victoriametrics-ucs-backup` uses vmbackup and a local destination under `/var/univention-backup/victoriametrics`.
Enable daily backups with `victoriametrics/backup/enabled=yes` and apply.
Copy backups off-host and test restoration.
Stop the database before `victoriametrics-ucs-restore --confirm-replace`; this is destructive.
Back up configuration and credentials separately.
Package removal preserves data.
No automatic retention cleanup of selected metric families is provided.

## Limitations

Pinned initial upstream version v1.120.0 is a proposed baseline, not a claim of latest release.
Verify image availability and security updates before deployment.
