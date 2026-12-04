import json
import os
import tempfile

import ldap
import listener
import univention.uldap

name = 'victoriametrics-targets'
description = 'Update VictoriaMetrics scrape targets'
filter = '(univentionService=metrics-*)'
attributes = ['cn', 'associatedDomain', 'univentionService']


def handler(dn, new, old):
    pass


def postrun():
    listener.setuid(0)
    try:
        try:
            lo = univention.uldap.getMachineConnection(ldap_master=False)
        except ldap.SERVER_DOWN:
            lo = univention.uldap.getMachineConnection()
        targets = set()
        for dn, attrs in lo.search(filter):
            if not attrs.get('cn') or not attrs.get('associatedDomain'):
                continue
            fqdn = b'.'.join((attrs['cn'][0], attrs['associatedDomain'][0]))
            for service in attrs.get('univentionService', []):
                if service.startswith(b'metrics-') and service != b'metrics-prometheus':
                    targets.add((service + b'.' + fqdn).decode())
        directory = '/etc/victoriametrics-ucs/targets.d'
        with tempfile.NamedTemporaryFile(mode='w', dir=directory, delete=False) as f:
            json.dump([{'targets': sorted(targets)}], f)
            os.fchmod(f.fileno(), 0o644)
        os.replace(f.name, directory + '/ucs.json')
    finally:
        listener.unsetuid()
